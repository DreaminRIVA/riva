"""Scalar continuation for long transparent spans in the DOS 1.12 renderer."""

import struct


def build_long_span(start, *, vertical):
    """Keep the original unrolled path for supported span lengths."""
    if vertical:
        entry = 0x1850E0
        original = bytes.fromhex("6b c9 d8 81 ef 00 01 00 00")
        # The vertical table contains 200 stores, including the end pixel.
        max_distance, target, save_target, tail = 199, 0x1850EB, 0x1850EF, 0x187067
    else:
        entry = 0x181DDD
        original = bytes.fromhex("6b c9 d8 81 c1")
        # The horizontal table contains 320 stores, including the end pixel.
        max_distance, target, save_target, tail = 319, 0x181DE2, 0x181DE6, 0x18501E

    code = bytearray()
    labels = {}
    links = []

    def emit(hex_bytes):
        code.extend(bytes.fromhex(hex_bytes))

    def operand(value):
        code.extend(struct.pack("<I", value))

    def mark(name):
        labels[name] = start + len(code)

    def field(name, reference):
        links.append((len(code), name, reference))
        operand(0)

    def branch(opcode, name):
        emit(opcode)
        field(name, start + len(code) + 4)

    def address_in_eax():
        emit("e8 00 00 00 00")
        pc = start + len(code)
        emit("58")
        return pc

    emit("81 f9")
    operand(max_distance)
    branch("0f 87", "long")
    # Recreate the dispatch address with the existing relocated operand.
    code.extend(original if vertical else original[:3])
    emit("50")
    pc = address_in_eax()
    emit("03 88")
    field(target, pc)
    emit("58")
    branch("e9", save_target)

    mark("long")
    emit("50")
    pc = address_in_eax()
    if vertical:
        # Undo the old 200-row origin bias and move from bottom to top.
        emit("50 8b 80")
        field(0x1850DC, pc)
        emit("03 38 58 50 8b 80")
        field(0x1750EF, pc)
        emit("51 0f af 08 29 cf 59 58")
    else:
        # Undo the old displacement from the right edge to the span start.
        emit("29 cf 81 c7 3f 02 00 00")
    emit("41 89 88")
    field("count", pc)
    emit("8d 88")
    field("scalar", pc)
    emit("58")
    branch("e9", save_target)

    mark("scalar")
    emit("56 e8 00 00 00 00")
    pc = start + len(code)
    emit("5e ff b6")
    field("count", pc)
    emit("8b b6")
    field(0x181DC8, pc)  # Relocated address of the adjacent U and V accumulators.
    mark("pixel")
    emit("8a 46 02 8a 66 06 23 c1 01 16 8a 1c 28 8b 44 24 04 01 46 04 84 db")
    branch("0f 84", "skip")
    emit("8a 1b 88 1f")
    mark("skip")
    if vertical:
        emit("03 be")
        code.extend(struct.pack("<i", 0x1A9A60 - 0x1B461C))
    else:
        emit("47")
    emit("ff 0c 24")
    branch("0f 85", "pixel")
    emit("83 c4 04 5e")
    branch("e9", tail)
    mark("count")
    operand(0)

    for offset, key, reference in links:
        target_address = labels[key] if isinstance(key, str) else key
        struct.pack_into("<i", code, offset, target_address - reference)
    return entry, original, code
