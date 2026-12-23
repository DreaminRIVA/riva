"""Move Riva 1.12's DOS raster edge tables into reserved space in a test EXE."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "werkzeuge"))
from r3_reloc import original_fixups


ORIGINAL_MD5 = "fb8f5fc3ba5454c7344c17aaf362de35"
DOS4GW_PREFIX_SIZE = 0x38D64
EDGE_BASE = 0x1C9588
LEGACY_ROWS = 320
EDGE_BYTES = 20
TABLES = 2
LEGACY_EDGE_STRIDE = LEGACY_ROWS * EDGE_BYTES
RIGHT_EDGE_BASE = EDGE_BASE + LEGACY_EDGE_STRIDE
RECIPROCAL_BASE = 0x1CC7B8
FIXUP_COUNTS = {EDGE_BASE: 9, RIGHT_EDGE_BASE: 2, RECIPROCAL_BASE: 13, RECIPROCAL_BASE - 4: 1}

# Instruction operands using the distance from a left edge to its right edge.
# Grouped by the offset of the field in the 20-byte edge record.
EDGE_STRIDE_OPERANDS = {
    0: (0x173B16, 0x1759C6, 0x175C15, 0x175E50, 0x176310, 0x180CD4,
        0x180F94, 0x181217, 0x1817A6, 0x181DC2, 0x1850C6, 0x1870E7, 0x1875EB),
    4: (0x173B26, 0x1759A4, 0x175BF3, 0x175E56, 0x176316, 0x180CB2,
        0x180F72, 0x18121D, 0x1817AC, 0x181DA0, 0x1850A4, 0x1870ED, 0x1875F1),
    8: (0x173ADC, 0x173B5F, 0x174D5C, 0x1759E4, 0x1759ED, 0x175C33,
        0x175C3C, 0x175E30, 0x175E39, 0x1762F0, 0x1762F9, 0x180C9B,
        0x180F5B, 0x181302, 0x181898, 0x181DF9, 0x181E02, 0x185102,
        0x18510B, 0x1870C7, 0x1870D0, 0x1875CB, 0x1875D4),
    10: (0x175887, 0x175913, 0x17598F, 0x175BD7, 0x175F14, 0x1763D4,
         0x180C84, 0x180F3D, 0x1812DB, 0x18186A, 0x181D8B, 0x185086,
         0x1871AB, 0x1876AF),
    12: (0x173B43, 0x175E9F, 0x17635F, 0x181266, 0x1817F5, 0x187136, 0x18763A),
    16: (0x173B53, 0x175EA5, 0x176365, 0x18126C, 0x1817FB, 0x18713C, 0x187640),
}
EDGE_INDEX_OPERANDS = (0x173F49, 0x174028, 0x174F7A)
RECIPROCAL_INIT_LIMIT = 0x163FF5


def extend_code(image, extra_pages):
    """Use the gap before DGROUP in the German 1.12 LE, without rebasing it."""
    le = image.index(b"LE\0\0", 0x30000)

    def field(offset):
        return struct.unpack_from("<I", image, le + offset)[0]

    obj = field(0x40)
    pages, page_size = field(0x14), field(0x28)
    count = field(obj + 16)
    if (field(0x44), pages, count, page_size, field(obj + 36)) != (2, 427, 398, 4096, 399):
        raise ValueError("Unexpected German LE object layout")
    if extra_pages < 1 or field(obj + 4) + (count + extra_pages) * page_size > field(obj + 28):
        raise ValueError("Additional code pages would overlap DGROUP")

    # The physical pages are sequential. Extend the map at its end, then
    # insert empty logical fixup ranges immediately before the data pages.
    start = DOS4GW_PREFIX_SIZE + field(0x80)
    end = le + field(0x78) + 1
    delta = 4 * extra_pages
    mapping = le + field(0x48)
    boundary = le + field(0x68) + count * 4
    if (end + 2 * delta > start or any(image[end:start]) or
            image[mapping:mapping + pages * 4] != b"".join(
                struct.pack(">I", n << 8) for n in range(1, pages + 1))):
        raise ValueError("Unexpected LE page map or header padding")
    result = bytearray(image)
    result[end:end + 2 * delta] = b""
    result[boundary:boundary] = image[boundary:boundary + 4] * extra_pages
    tail = mapping + pages * 4
    result[tail:tail] = b"".join(struct.pack(">I", n << 8)
                                 for n in range(pages + 1, pages + extra_pages + 1))
    for offset in (0x14, obj + 16, obj + 36):
        struct.pack_into("<I", result, le + offset, field(offset) + extra_pages)
    for offset in (0x30, 0x50, 0x58, 0x5c, 0x68, 0x6c, 0x70, 0x78):
        shift = 2 * delta if offset >= 0x6c else delta
        struct.pack_into("<I", result, le + offset, field(offset) + shift)
    data = start + count * page_size
    result[data:data] = bytes(extra_pages * page_size)
    if original_fixups(result) != original_fixups(image):
        raise ValueError("LE relocation mismatch after extending code")
    return result


def reserve_edges(image: bytes, capacity: int) -> tuple[bytes, int]:
    """Extend DGROUP for both edge tables and the reciprocal lookup.

    Rewrite the loader's relocation targets before emitting any new code.
    Return the image and number of distinct target records touched. A single
    chained record can update several instruction sites.
    """
    if hashlib.md5(image).hexdigest() != ORIGINAL_MD5:
        raise ValueError("Erwartet wird der bytegleiche deutsche Riva-Build 1.12.")
    if not LEGACY_ROWS <= capacity <= 2048:
        raise ValueError(f"Tabellenkapazitaet muss zwischen {LEGACY_ROWS} und 2048 liegen.")

    exe = bytearray(image)
    le = image.index(b"LE\0\0", 0x30000)

    def field(offset):
        return struct.unpack_from("<I", image, le + offset)[0]

    # The supported build has code in object 1 and DGROUP in object 2.
    data_object = le + field(0x40) + 24
    old_size, data_base = struct.unpack_from("<II", image, data_object)
    reserve_offset = (old_size + 15) & ~15
    stride = capacity * EDGE_BYTES
    reciprocal_count = max(1024, capacity)
    reciprocal_offset = reserve_offset + TABLES * stride + 4
    reserve_end = reciprocal_offset + reciprocal_count * 4
    replacement_offsets = {
        EDGE_BASE: reserve_offset,
        RIGHT_EDGE_BASE: reserve_offset + stride,
        RECIPROCAL_BASE: reciprocal_offset,
        RECIPROCAL_BASE - 4: reciprocal_offset - 4,
    }
    page_table = le + field(0x68)
    records_base = le + field(0x6C)
    expected = original_fixups(image)
    changed = dict.fromkeys(FIXUP_COUNTS, 0)
    visited = set()

    for page in range(field(0x14)):
        start, end = struct.unpack_from("<II", image, page_table + page * 4)
        cursor = records_base + start
        while cursor < records_base + end:
            kind, flags = image[cursor:cursor + 2]
            cursor += 2
            chain = bool(kind & 0x20)
            if chain:
                sites = image[cursor]
                cursor += 1
            else:
                sites = 1
                cursor += 2
            index_size = 2 if flags & 0x40 else 1
            target_index = int.from_bytes(image[cursor:cursor + index_size], "little")
            cursor += index_size
            if kind & 15 != 2:
                offset_size = 4 if flags & 0x10 else 2
                offset = int.from_bytes(image[cursor:cursor + offset_size], "little")
                address = data_base + offset
                if target_index == 2 and address in changed:
                    if kind & 15 != 7 or offset_size != 4:
                        raise ValueError(f"Unerwarteter Kantentabellen-Fixup bei {cursor:#x}.")
                    struct.pack_into("<I", exe, cursor, replacement_offsets[address])
                    visited.add(cursor)
                    changed[address] += sites
                cursor += offset_size
            if chain:
                cursor += sites * 2
        if cursor != records_base + end:
            raise ValueError("Unerwartetes LE-Fixup-Layout.")

    if changed != FIXUP_COUNTS:
        raise ValueError(f"Unerwartete Anzahl an Kantentabellen-Fixups: {changed}.")

    code_base = struct.unpack_from("<I", image, le + field(0x40) + 4)[0]
    code_start = DOS4GW_PREFIX_SIZE + field(0x80)

    def replace_operand(address, old, updated):
        pos = code_start + address - code_base
        if struct.unpack_from("<I", exe, pos)[0] != old:
            raise ValueError(f"Unerwarteter Raster-Operand bei {address:#x}.")
        struct.pack_into("<I", exe, pos, updated)

    for member_offset, addresses in EDGE_STRIDE_OPERANDS.items():
        for address in addresses:
            replace_operand(address, LEGACY_EDGE_STRIDE + member_offset, stride + member_offset)
    for address in EDGE_INDEX_OPERANDS:
        replace_operand(address, LEGACY_ROWS, capacity)
    replace_operand(RECIPROCAL_INIT_LIMIT, LEGACY_ROWS, reciprocal_count)

    struct.pack_into("<I", exe, data_object, reserve_end)
    redirected = [
        (site, kind, data_base + replacement_offsets[target] if target in changed else target)
        for site, kind, target in expected
    ]
    if original_fixups(exe) != redirected:
        raise ValueError("Die Fixup-Ziele stimmen nach der Verlegung nicht ueberein.")
    return bytes(exe), len(visited)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--capacity", type=int, default=768)
    args = parser.parse_args()
    try:
        image, records = reserve_edges(args.source.read_bytes(), args.capacity)
        with args.destination.open("xb") as output:
            output.write(image)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Fehler: {error}\n")
    print(f"{records} LE-Fixup-Saetze verlegt; {args.capacity} Zeilen je Kantentabelle eingerichtet.")


if __name__ == "__main__":
    main()
