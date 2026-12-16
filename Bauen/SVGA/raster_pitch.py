"""Use the configured DOS render pitch in the unrolled vertical raster stores."""

import struct


LEGACY_PITCH = 320
SKY_STORES = (0x175274, 15, 8, b"\x88\x87")
VERTICAL_SPAN_STORES = (
    (0x175CAB, 36, 8, b"\x88\x87"),
    (0x1764E2, 36, 16, b"\x88\x97"),
    (0x18102E, 48, 8, b"\x88\x87"),
    (0x1819A3, 48, 16, b"\x88\x87"),
    (0x1877C5, 40, 16, b"\x88\x97"),
)


def patch_vertical_pitch(image, code_start, code_base, pitch, *, sky_only=False):
    """Patch the test build for the pitch used by its pixelmap allocator."""
    if not 1 <= pitch <= 32767:
        raise ValueError("The DOS pixelmap pitch must fit in a positive signed word.")

    stores = (SKY_STORES,) if sky_only else (SKY_STORES, *VERTICAL_SPAN_STORES)
    changes = []
    for first, instruction_spacing, rows_per_block, opcode in stores:
        for row in range(1, rows_per_block):
            address = first + (row - 1) * instruction_spacing
            offset = code_start + address - code_base
            expected = opcode + struct.pack("<I", row * LEGACY_PITCH)
            if image[offset - 2:offset + 4] != expected:
                raise ValueError(f"Unexpected vertical store at {address - 2:#x}.")
            changes.append((offset, row * pitch))

    for offset, displacement in changes:
        struct.pack_into("<I", image, offset, displacement)


def patch_transparent_span_pitch(image, code_start, code_base, data_start, data_base, pitch):
    """Keep the original 200-row transparent span's stores and origin in step."""
    if not 1 <= pitch <= 32767:
        raise ValueError("The DOS pixelmap pitch must fit in a positive signed word.")

    span_rows = 200
    store_bias = 256
    origin_offset = data_start + 0x1B4680 - data_base
    if struct.unpack_from("<I", image, origin_offset)[0] != span_rows * LEGACY_PITCH:
        raise ValueError("Unexpected transparent-span origin bias.")

    offsets = []
    for row in range(1, span_rows + 1):
        address = 0x18514B + (row - 1) * 40
        offset = code_start + address - code_base
        expected = b"\x88\x9f" + struct.pack("<I", store_bias + row * LEGACY_PITCH)
        if image[offset - 2:offset + 4] != expected:
            raise ValueError(f"Unexpected transparent vertical store at {address - 2:#x}.")
        offsets.append(offset)

    for row, offset in enumerate(offsets, start=1):
        struct.pack_into("<I", image, offset, store_bias + row * pitch)
    struct.pack_into("<I", image, origin_offset, span_rows * pitch)
