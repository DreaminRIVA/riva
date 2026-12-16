"""Use the 3D framebuffer pitch for DOS overlay blits into that framebuffer."""

import struct


FRAMEBUFFER_SLOT = 0x164B9B
PITCH_SLOT = 0x1750EF


def build_overlay_address_code(start, *, reading):
    """Return one thunk and the original instruction range it replaces."""
    if reading:
        entry = 0x156AF3
        original = bytes.fromhex("66 bb 40 01 66 f7 e3")
        resume = 0x156B01
        buffer = 0xEC
    else:
        entry = 0x1569B4
        original = bytes.fromhex("31 c0 66 8b 45 f8")
        resume = 0x1569CC
        buffer = 0xE4

    code = bytearray()

    def emit(hex_bytes):
        code.extend(bytes.fromhex(hex_bytes))

    def rel32(address):
        code.extend(struct.pack("<i", address - start - len(code) - 4))

    emit("52 e8 00 00 00 00")  # Save EDX and obtain the runtime code address.
    anchor = start + len(code)
    emit("5a 8b 82")
    code.extend(struct.pack("<i", FRAMEBUFFER_SLOT - anchor))
    emit("8b 00 39 45")
    code.append(buffer)
    emit("75")
    other_buffer = len(code)
    code.append(0)

    # y * pitch + x, with 32-bit arithmetic even when the offset exceeds 64 KiB.
    emit("8b 82")
    code.extend(struct.pack("<i", PITCH_SLOT - anchor))
    emit("8b 10 81 fa 40 01 00 00 74")
    legacy_pitch = len(code)
    code.append(0)
    emit("0f b7 45 f8 0f af c2 0f bf 55 fc 01 d0 03 45")
    code.append(buffer)
    if not reading:
        emit("0f b7 55 ec 01 d0")  # Skip clipped source columns.
    emit("5a 66 bb 40 01 e9")
    rel32(resume)

    # Menus and the ordinary VGA path retain the original arithmetic.
    for skip in (other_buffer, legacy_pitch):
        code[skip] = len(code) - skip - 1
    if reading:
        emit("8b 45 f8")  # Reload the row that the original MUL receives in AX.
    emit("5a")
    code.extend(original)
    emit("e9")
    rel32(entry + len(original))
    return entry, original, code
