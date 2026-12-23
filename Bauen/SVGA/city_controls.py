"""Adapt the original 1.12 portrait loop and button feedback to the live city."""
import struct


def emit_controls(address, code, hooks, emit, u32, mark, branch, disp, fixups,
                  layout, bank):
    width, height = layout.width, layout.height
    # Both addresses are original LE fixups. Resolve the relocated pointers
    # at run time, so moving the DOS load base cannot affect composition.
    assert (0x1750c7, 0x1a9920) in fixups
    assert (0x13e241, 0x1c114c) in fixups

    def here():
        return address + len(code)

    def call_at(site, original):
        hooks.append((site, b"\xe8" + struct.pack("<i", original - site - 5), here(), 0xe8))

    # Entry through a call only. Restore EBP and leave flags describing VESA.
    def mode():
        emit("55 e8 00 00 00 00")
        pc = here()
        emit("5d 83 bd")
        disp("vesa_active", pc)
        emit("00 5d")

    def refresh(x, y, w, h, dest_x, dest_y, name):
        # The original loop waits without a new 3D frame. Copy just the changed
        # rectangle into the displayed city buffer and use Riva's VBE uploader.
        assert 0 <= x <= 320-w and 0 <= y <= 200-h and w % 4 == 0
        assert 0 <= dest_x <= width-w and 0 <= dest_y <= height-h
        emit("60 fc e8 00 00 00 00")
        pc = here()
        emit("5d be")
        u32(0xa0000 + y * 320 + x)
        emit("8b 85")
        disp(0x1750c7, pc)
        emit("8b 00 8d b8")
        u32(dest_y * width + dest_x)
        emit("bb")
        u32(h)
        mark(name)
        emit("b9")
        u32(w // 4)
        emit("f3 a5 81 c6")
        u32(320 - w)
        emit("81 c7")
        u32(width - w)
        emit("4b")
        branch("75", name, short=True)
        emit("8b b5")
        disp(0x13e241, pc)
        emit("ff 36 c7 06 01 00 00 00 31 d2 31 db 31 c9")
        for value in (width, height, width):
            emit("68")
            u32(value)
        branch("e8", 0x13e690)
        emit(f"6a {bank:02x} 58")
        branch("e8", 0x13e250)
        emit("8b b5")
        disp(0x13e241, pc)
        emit("8f 06 61")

    # While an icon is depressed, the original code waits for 50 ms.
    call_at(0xdad5c, 0x149cf0)
    mode()
    branch("0f 84", "panel_wait")
    refresh(240, 56, 80, 81, width-80, 56, "panel_lines")
    mark("panel_wait")
    branch("e9", 0x149cf0)

    # Keep physical driver coordinates throughout the drag. The original loop
    # stores mouseX - slotX on the stack, including the offset of the new strip.
    mark("grab_offset")
    u32(0)
    call_at(0x41eba, 0xd2f40)
    mode()
    branch("0f 84", 0xd2f40)
    emit("60 e8 00 00 00 00")
    pc = here()
    # Original [ESP+2Ch] plus return address and PUSHAD = [ESP+50h].
    emit("5d 0f bf 44 24 50 89 85")
    disp("grab_offset", pc)
    # The physical pointer never snapped to slotX. Cancel the compensating
    # add in the original mouse warp at the end of the drag.
    emit("c7 44 24 50 00 00 00 00")
    # The original routine has just stored its 320-wide drag boundaries.
    # Driver coordinates must stay physical, even before the first move.
    emit("31 c0 31 d2 bb")
    u32(width - 1)
    emit("b9")
    u32(height - 1)
    branch("e8", 0xd3950)
    emit("61 c3")

    # Both the blits and the original drop search use logical portrait origins.
    # Clamp to the original range to protect the 320-byte VGA row and slot table.
    mark("logical_portrait")
    emit("55 e8 00 00 00 00")
    pc = here()
    emit("5d 2b 9d")
    disp("grab_offset", pc)
    emit("5d 83 fb 03")
    branch("7d", "above_min", short=True)
    emit("bb 03 00 00 00")
    mark("above_min")
    emit("81 fb db 00 00 00")
    branch("7e", "below_max", short=True)
    emit("bb db 00 00 00")
    mark("below_max")
    emit("c3")

    for site, target in ((0x41f02, 0xfade0), (0x41f1f, 0xfafb0),
                         (0x41f37, 0xfade0), (0x41f76, 0xfade0)):
        call_at(site, target)
        mode()
        branch("0f 84", target)
        emit("53")
        branch("e8", "logical_portrait")
        branch("e8", target)
        emit("5b")
        if site == 0x41f37:
            refresh(0, 156, 320, 44, (width-320)//2, height-44, "portrait_lines")
        emit("c3")

    hooks.append((0x41f93, bytes.fromhex("83 c2 19 39 da"), here(), 0xe9))
    mode()
    branch("74", "compare_slot", short=True)
    emit("87 da")
    branch("e8", "logical_portrait")
    emit("87 da")
    mark("compare_slot")
    emit("83 c2 19 39 da")
    branch("e9", 0x41f98)

    # Drop restores VGA limits by direct stores. Restore SVGA before the warp.
    call_at(0x4216c, 0xd2f40)
    mode()
    branch("0f 84", 0xd2f40)
    emit("60 31 c0 31 d2 bb")
    u32(width-1)
    emit("b9")
    u32(height-1)
    branch("e8", 0xd3950)
    emit("61")
    branch("e9", 0xd2f40)

    # f_120c60 tests the saved double-click position separately from the
    # mouse tables. Use the actual framed viewport before dispatching Space.
    # Preserve the original test in VGA and the original fullscreen path.
    hooks.append((0x120c66, bytes.fromhex("e8 95 2b fb ff"), here(), 0xe9))
    branch("e8", 0x0d3800)
    emit("85 c0")
    branch("0f 84", 0x120cbd)
    mode()
    branch("0f 84", 0x120c6b)
    assert (0x120c70, 0x1bfb1c) in fixups
    emit("50 55 e8 00 00 00 00")
    pc = here()
    emit("5d 8b 85")
    disp(0x120c70, pc)
    emit("80 38 00")
    branch("75", "original_fullscreen_click", short=True)
    view_width, view_height = layout.view
    for slot, coordinate, origin, size in (
        (0x120c7e, 0x1bf4f8, layout.left, view_width),
        (0x120c98, 0x1bf4fa, layout.top, view_height),
    ):
        assert (slot, coordinate) in fixups
        emit("8b 85")
        disp(slot, pc)
        emit("0f bf 00 2d")
        u32(origin)
        emit("3d")
        u32(size)
        branch("73", "outside_city_view", short=True)
    emit("5d 58")
    branch("e9", 0x120caf)
    mark("outside_city_view")
    emit("5d 58")
    branch("e9", 0x120cbd)
    mark("original_fullscreen_click")
    emit("5d 58")
    branch("e9", 0x120c6b)
