"""Generate DOS x86 routines for the city, banked output, input and captures.

Use build_riva_640.py for the tested combinations. The CLI here also exposes
intermediate experiments. Addresses below are LE virtual addresses in the
German 1.12 image. See README.md for the control flow and regression tests.
"""

import struct
from pathlib import Path

from raster_workspace import DOS4GW_PREFIX_SIZE, extend_code, original_fixups
from raster_pitch import patch_transparent_span_pitch, patch_vertical_pitch
from overlay_pitch import build_overlay_address_code, FRAMEBUFFER_SLOT, PITCH_SLOT
from span_limits import build_long_span


# VBE 101h, packed 8-bit pixels. The original drawing routines use a
# separate fixed VGA canvas. The banked blitter requires a 64 KiB window.
VBE_MODE = 0x101
SVGA_SIZE = (640, 480)
WIDTH, HEIGHT = SVGA_SIZE
UI_WIDTH, UI_HEIGHT = 320, 200
UI_BYTES = UI_WIDTH * UI_HEIGHT
BANK_BYTES = 65536
UI_BANK = (WIDTH * HEIGHT + BANK_BYTES - 1) // BANK_BYTES


def build(source, *, fullscreen, allocation=None, before_blit=False, pitch_fix=None,
          overlay_fix=None, turn=0, native_height=None, long_spans=False, vesa=False,
          modal=False, ui_test=None, mouse=False, banked_cursor=False,
          screensaver=False, saver_test=False, center_compass=False, trace_modes=False,
          defer_map_event_mode=False, click_zones=False, restore_location=False, trace_interaction=False, svga_ui=False,
          menu_scale=None, framed=False):
    """Return a patched copy of the image prepared by reserve_edges().

    Labels refer to the end of the original code object plus a byte offset.
    Resolve branches after emitting all routines. Patch existing instructions
    before extending the LE page map, while data file offsets are still valid.
    """
    frame_layout = None
    if framed:
        from city_frame import CityFrame
        if svga_ui or not (fullscreen and vesa and modal and allocation == SVGA_SIZE and native_height == HEIGHT):
            raise ValueError("The framed preview needs the standard SVGA build with VGA dialogs")
        frame_layout = CityFrame(*SVGA_SIZE)
        mask_w, mask_h = frame_layout.view
    if menu_scale is not None and (not svga_ui or menu_scale not in (1, 2)):
        raise ValueError("Integer scaling requires SVGA menus and scale 1 or 2")
    if menu_scale:
        if (UI_BYTES > BANK_BYTES or WIDTH != 2 * UI_WIDTH or HEIGHT < 2 * UI_HEIGHT
                or UI_BANK >= 128 or UI_BYTES % 4):
            raise ValueError("Unsupported bank or menu geometry")
        left = (WIDTH - UI_WIDTH * menu_scale) // 2
        top = (HEIGHT - UI_HEIGHT * menu_scale) // 2
        origin = (top << 16) | left
    if svga_ui and (not (mouse and modal and vesa and native_height == HEIGHT and allocation == SVGA_SIZE)
                    or saver_test or trace_interaction or ui_test):
        raise ValueError("SVGA menus need the 640x480 mouse and modal hooks without step probes")
    image = bytearray(source)
    le = source.index(b"LE\0\0", 0x30000)

    def field(offset):
        return struct.unpack_from("<I", source, le + offset)[0]

    obj = le + field(0x40)
    size, base, _, _, pages = struct.unpack_from("<IIIII", source, obj)
    code_start = DOS4GW_PREFIX_SIZE + field(0x80)
    address = base + size
    fixups = {(site, target) for site, _, target in original_fixups(source)}
    assert (0x1750c1, 0x1cdb48) in fixups
    assert (0x154b61, 0x1c72f8) in fixups
    assert (0x1750f5, 0x1a9984) in fixups
    assert (0x1750d2, 0x1a9988) in fixups
    code = bytearray()
    labels = {}
    branches = []
    displacements = []

    def emit(hex_bytes):
        code.extend(bytes.fromhex(hex_bytes))

    def u32(value):
        code.extend(struct.pack("<I", value))

    def mark(label):
        labels[label] = address + len(code)

    def branch(opcode, label, *, short=False, compact=False):
        # Only shorten verified local branches for the space-constrained UI build.
        # The signed-byte fixup below rejects out-of-range displacements.
        if compact and svga_ui:
            opcode = {"0f 84": "74", "0f 85": "75", "0f 82": "72", "0f 86": "76", "e9": "eb"}[opcode]
            short = True
        emit(opcode)
        fmt = "<b" if short else "<i"
        size = struct.calcsize(fmt)
        branches.append((len(code), label, address + len(code) + size, fmt))
        code.extend(bytes(size))

    def disp(label, reference):
        # Address relative to a runtime anchor (usually CALL/POP into EBP).
        # A slot can itself contain an address relocated by DOS/4GW.
        displacements.append((len(code), label, reference))
        u32(0)

    def use_canvas(anchor, width, height):
        for slot, expected, value in ((0x1648ce, 0x1a998c, width), (0x1648d8, 0x1a9990, height)):
            assert (slot, expected) in fixups
            emit("8b 85")
            disp(slot, anchor)
            emit("c7 00")
            u32(value)

    # The menu presenter reuses the space occupied by STEP.BIN diagnostics.
    def write_step(value):
        if svga_ui:
            return
        emit("50 b8")
        u32(value)
        branch("e8", "write_step_record")
        emit("58")

    def write_step_record():
        mark("write_step_record")
        emit("9c 60 e8 00 00 00 00")
        runtime_slot = address + len(code)
        emit("68")
        u32(runtime_slot)
        emit("50")
        emit("e8 00 00 00 00")
        step_pc = address + len(code)
        emit("5d 8d 95")
        disp("step_name", step_pc)
        emit("31 c9 b8 00 3c 00 00 cd 21 89 c3 89 e2 b9 0c 00 00 00")
        emit("b8 00 40 00 00 cd 21 b8 00 3e 00 00 cd 21 83 c4 0c 61 9d c3")

    def write_frame(length, label="write_frame_loop"):
        # A protected-mode DOS write uses an 8 KiB transfer buffer.
        n_chunks, remainder = divmod(length, 8000)
        emit("bf")
        u32(n_chunks)
        mark(label)
        emit("89 f2 b9 40 1f 00 00 b8 00 40 00 00 cd 21 81 c6 40 1f 00 00 4f")
        branch("0f 85", label, compact=True)
        if remainder:
            emit("89 f2 b9")
            u32(remainder)
            emit("b8 00 40 00 00 cd 21")

    def mouse_rectangle(width, height, function, opcode="e8"):
        if menu_scale and function == 0x0d3950 and opcode == "e8":
            branch("e8", f"mouse_range_{width}")
            return
        emit("31 c0 31 d2 bb")
        u32(width - 1)
        emit("b9")
        u32(height - 1)
        branch(opcode, function)

    def finish_capture(pc, *, vga=False, include_palette=True):
        # Share the palette and viewport trailer in the space-limited UI build.
        if svga_ui:
            branch("e8", "capture_metadata")
        elif include_palette:
            for operand in (0x154b61, 0x1750f5, 0x1750d2, 0x1750ef):
                emit("8b 95")
                disp(operand, pc)
                emit("b9")
                u32(1024 if operand == 0x154b61 else 4)
                emit("b8 00 40 00 00 cd 21")
        if vga and allocation:
            assert (0x164b6a, 0x1a9a5c) in fixups
            emit("8b 95")
            disp(0x164b6a, pc)
            emit("b9 04 00 00 00 b8 00 40 00 00 cd 21")
        emit("b8 00 3e 00 00 cd 21")

    def blit_vesa():
        """Emit mode setup, banked upload, diagnostic readback and VGA recovery."""
        assert native_height == HEIGHT
        assert (0x13e241, 0x1c114c) in fixups
        emit("60 e8 00 00 00 00")
        pc = address + len(code)
        emit("5d 83 bd")
        disp("vesa_active", pc)
        emit("00")
        branch("0f 85", "vesa_upload", compact=True)
        if frame_layout:
            # A VGA dialog may have repainted the window before VBE is back.
            # Page two is scratch after composition. Carry the VGA mask over.
            emit("8b 85")
            disp(0x1750f5,pc)
            emit("81 38")
            u32(mask_w)
            branch("75","mask_saved",short=True)
            branch("e8", "save_city_mask")
            mark("mask_saved")
        emit("b8")
        u32(VBE_MODE)
        branch("e8", 0x13dba0)
        emit("84 c0")
        branch("0f 84", "vesa_fallback")
        emit("b8")
        u32(VBE_MODE)
        branch("e8", 0x13e140)
        emit("84 c0")
        branch("0f 84", "vesa_fallback")
        emit("c7 85")
        disp("vesa_active", pc)
        u32(1)
        if modal:
            emit("c7 85")
            disp("vesa_seen", pc)
            u32(1)
        if frame_layout:
            branch("e8", "restore_city_output")
        else:
            emit("8b 85")
            disp(0x154b61, pc)
            emit("ba 00 01 00 00")
            branch("e8", 0x17684a)
            if mouse:
                mouse_rectangle(WIDTH, HEIGHT, 0x0d3950)
        mark("vesa_upload")
        if frame_layout:
            # A restored DOS mouse rectangle may still describe mode 13h.
            # Only repair the full VGA rectangle while presenting a city.
            # Leave intentional subregions and VGA dialog input untouched.
            assert (0x0d38b8,0x1bf528) in fixups
            emit("8b b5")
            disp(0x0d38b8,pc)
            emit("83 3e 00")
            branch("75","range_ready",short=True)
            emit("81 7e 04")
            u32((UI_HEIGHT-1)<<16 | (UI_WIDTH-1))
            branch("74","range_restore",short=True)
            # If only the DOS driver lost the range, Riva's copy is still
            # full-sized. Reassert it at the old driver limit as well.
            emit("81 7e 04")
            u32((HEIGHT-1)<<16 | (WIDTH-1))
            branch("75","range_ready",short=True)
            assert (0x0d3211,0x1bf4f0) in fixups
            emit("8b b5")
            disp(0x0d3211,pc)
            emit("66 81 3e")
            code.extend(struct.pack("<H", UI_WIDTH - 1))
            branch("74","range_restore",short=True)
            emit("66 81 7e 02")
            code.extend(struct.pack("<H", UI_HEIGHT - 1))
            branch("75","range_ready",short=True)
            mark("range_restore")
            mouse_rectangle(WIDTH,HEIGHT,0x0d3950)
            mark("range_ready")

        emit("8b 85")
        disp(0x13e241, pc)
        emit("c7 00 01 00 00 00")
        emit("8b 85")
        disp(0x1750c7, pc)
        emit("8b 00")
        emit("31 d2 31 db 31 c9")
        for value in (WIDTH, HEIGHT, WIDTH):
            emit("68")
            u32(value)
        branch("e8", 0x13e690)
        emit("83 bd")
        disp("frame", pc)
        emit("3b")
        branch("0f 84", "vesa_first_capture", compact=True)
        if ui_test:
            emit("83 bd")
            disp("frame", pc)
            emit("59")
            branch("0f 85", "vesa_restore")
            emit("8d 95")
            disp("return_name", pc)
            branch("e9", "vesa_capture")
        else:
            branch("e9", "vesa_restore")
        # Read the actual VESA banks after frame 60. The tested S3 profile
        # reports a 64 KiB bank granularity and a 640-byte scanline.
        mark("vesa_first_capture")
        emit("8d 95")
        disp("vesa_name", pc)
        mark("vesa_capture")
        emit("31 c9 b8 00 3c 00 00 cd 21")
        branch("0f 82", "vesa_restore")
        emit("89 c3 31 ff")
        mark("read_vesa_bank")
        emit("89 f8")
        branch("e8", 0x13e250)
        emit("be 00 00 0a 00 b9 08 00 00 00 83 ff 04")
        branch("0f 85", "read_vesa_rows", compact=True)
        emit("b9 05 00 00 00")
        mark("read_vesa_rows")
        emit("51 89 f2 b9 00 20 00 00 b8 00 40 00 00 cd 21 59 81 c6 00 20 00 00 49")
        branch("0f 85", "read_vesa_rows", compact=True)
        emit("47 83 ff 05")
        branch("0f 85", "read_vesa_bank", compact=True)
        emit("89 f2 b9 00 10 00 00 b8 00 40 00 00 cd 21")
        finish_capture(pc)
        mark("vesa_restore")
        if frame_layout:
            # Keep all ordinary A000 writes off the displayed VESA page.
            emit(f"6a {UI_BANK:02x} 58")
            branch("e8",0x13e250)
        # Keep the existing overlay paths rendering to their RAM surface.
        emit("8b 85")
        disp(0x13e241, pc)
        emit("c7 00 00 00 00 00")
        branch("e9", "vesa_done", compact=True)
        mark("vesa_fallback")
        emit("b8 13 00 00 00")
        branch("e8", 0x13e140)
        if frame_layout:
            # Rebuild the VGA mask behind a real dialog, also on VGA-only hardware.
            emit("8b 85")
            disp(0x121d88,pc)
            emit("80 38 01")
            branch("74","fallback_free",short=True)
            branch("e8",0x121f10)
            branch("eb","fallback_ready",short=True)
            mark("fallback_free")
        resize_viewport(UI_WIDTH, UI_HEIGHT)
        if frame_layout:
            mark("fallback_ready")
        emit("8b 85")
        disp(0x154b61, pc)
        emit("ba 00 01 00 00")
        branch("e8", 0x17684a)
        mark("vesa_done")
        if frame_layout:
            emit("31 c0 87 85")
            disp("mask_cursor_hidden", pc)
            emit("85 c0")
            branch("74", "mask_cursor_ready", short=True)
            branch("e8", 0x0d31c0)
            mark("mask_cursor_ready")
            emit("31 c0 87 85")
            disp("initial_mouse",pc)
            emit("85 c0")
            branch("74","mouse_ready",short=True)
            branch("e8",0x0d26e0)
            mark("mouse_ready")
        emit("61")

    def resize_viewport(width, height, opcode="e8"):
        if menu_scale and opcode == "e8":
            branch("e8", f"viewport_{width}")
            return
        emit("b8")
        u32(width)
        emit("ba")
        u32(height)
        emit("31 db 31 c9")
        branch(opcode, 0x164880)

    def queue_key(scancode_and_ascii):
        emit("60 b8 00 05 00 00 b9")
        u32(scancode_and_ascii)
        emit("cd 16 61")

    if before_blit:
        assert fullscreen
        assert (0x1750c7, 0x1a9920) in fixups
        emit("9c 60 e8 00 00 00 00")
        pre_anchor = address + len(code)
        emit("5d 83 bd")
        disp("frame", pre_anchor)
        emit("3b")
        branch("0f 85", "before_done", compact=True)
        emit("8d 95")
        disp("before_name", pre_anchor)
        emit("31 c9 b8 00 3c 00 00 cd 21")
        branch("0f 82", "before_done", compact=True)
        emit("89 c3 8b b5")
        disp(0x1750c7, pre_anchor)
        emit("8b 36")
        size_to_dump = (allocation[0] if allocation else UI_WIDTH) * (native_height or UI_HEIGHT)
        write_frame(size_to_dump)
        finish_capture(pre_anchor, include_palette=bool(native_height))
        mark("before_done")
        emit("61 9d")

    # Never send the larger viewport through the 64 KiB VGA blit.
    if native_height:
        emit("9c 60 e8 00 00 00 00")
        check_anchor = address + len(code)
        emit("5d 8b 85")
        disp(0x1750f5, check_anchor)
        if frame_layout:
            emit("81 38")
            u32(mask_w)
            branch("0f 84","skip_legacy")
        emit("81 38")
        u32(WIDTH)
        branch("0f 84", "skip_legacy", compact=True)
        if vesa:
            emit("83 bd")
            disp("vesa_active", check_anchor)
            emit("00")
            branch("0f 84", "legacy_ready", compact=True)
            emit("c7 85")
            disp("vesa_active", check_anchor)
            u32(0)
            emit("b8 13 00 00 00")
            branch("e8", 0x13e140)
            if mouse:
                mouse_rectangle(UI_WIDTH, UI_HEIGHT, 0x0d3950)
            emit("8b 85")
            disp(0x154b61, check_anchor)
            emit("ba 00 01 00 00")
            branch("e8", 0x17684a)
            mark("legacy_ready")
        emit("61 9d")
    branch("e8", "legacy")
    if native_height:
        branch("e9", "after_blit")
        mark("skip_legacy")
        if vesa:
            blit_vesa()
        emit("61 9d")
        mark("after_blit")
    emit("9c 60 e8 00 00 00 00")
    anchor = address + len(code)
    emit("5d ff 85")
    disp("frame", anchor)
    if fullscreen:
        emit("83 bd")
        disp("frame", anchor)
        emit("14")
        branch("0f 85", "capture_next", compact=True)
        if frame_layout:
            # Keep the original VGA window and cursor intact on VGA-only systems.
            emit("b8")
            u32(VBE_MODE)
            branch("e8", 0x13dba0)
            emit("84 c0")
            branch("0f 84", "done")
            # Honour the saved setting instead of forcing the free city.
            emit("8b 85")
            disp(0x121d88,anchor)
            emit("80 38 01")
            branch("74","start_free",short=True)
            # Restore the VGA pointer background before changing viewport/pitch.
            branch("e8",0x0d3860)
            emit("89 85")
            disp("initial_mouse",anchor)
            branch("e8",0x0d2710)
            use_canvas(anchor,WIDTH,HEIGHT)
            resize_viewport(mask_w,mask_h)
            branch("e9","done")
            mark("start_free")
        branch("e8", 0x122020)
        branch("e8", 0x11fc00)
        if native_height:
            write_step(1)
            use_canvas(anchor, WIDTH, native_height)
            write_step(2)
            resize_viewport(WIDTH, HEIGHT)
            write_step(3)
        branch("e9", "done")
        mark("capture_next")
    if turn:
        assert fullscreen and (0x12265f, 0x1c0004) in fixups
        emit("83 bd")
        disp("frame", anchor)
        emit("23")  # Turn after frame 35 using the game's yaw setter.
        branch("0f 85", "after_turn")
        emit("8b 85")
        disp(0x12265f, anchor)
        emit("8b 00 50")
        branch("e8", 0x0de8c0)
        emit("66 05")
        code.extend(struct.pack("<H", turn & 0xffff))
        emit("0f b7 d0 58 50")
        branch("e8", 0x0de8d0)
        emit("58 ba 01 00 00 00")
        branch("e8", 0x0de930)
        branch("e9", "done")
        mark("after_turn")
    if ui_test:
        emit("83 bd")
        disp("frame", anchor)
        emit("41")
        branch("0f 85", "after_ui_key")
        queue_key(0x4100 if ui_test == "menu" else 0x011b)
        mark("after_ui_key")
    if saver_test:
        assert native_height and (0x0f0135, 0x1bfb04) in fixups
        assert (0x0f0163, 0x1c016c) in fixups
        emit("b9 04 00 00 00 83 bd")
        disp("frame", anchor)
        emit("68")  # Frame 104, test stage 4.
        branch("0f 84", "arm_idle")
        emit("41 81 bd")
        disp("frame", anchor)
        u32(174)  # Frame 174, test stage 5.
        branch("0f 85", "after_idle")
        mark("arm_idle")
        # Advance the real idle counter. The game's own timer still
        # activates the normal screensaver and handles wake-up.
        emit("8b 85")
        disp(0x0f0135, anchor)
        emit("c6 00 01")
        emit("8b 85")
        disp(0x0f0163, anchor)
        emit("c7 00")
        u32(1081)
        emit("89 c8")
        branch("e8", "write_step_record")
        mark("after_idle")
    if not svga_ui:
        emit("83 bd")
        disp("frame", anchor)
        emit("08")
        branch("0f 84", "early")
    emit("83 bd")
    disp("frame", anchor)
    emit("3c")
    branch("0f 85", "done")
    emit("8d 95")
    disp("later_name", anchor)
    if not svga_ui:
        branch("e9", "create")
        mark("early")
        emit("8d 95")
        disp("early_name", anchor)
    mark("create")
    # Use an independently opened file so output is flushed before game exit.
    emit("31 c9 b8 00 3c 00 00 cd 21")
    branch("0f 82", "done")
    emit("89 c3")
    # VGA screen followed by palette (256 RGBA entries).
    # DOS/4GW limits a single redirected write to its 8 KiB transfer buffer.
    if svga_ui:
        emit("be 00 00 0a 00")
        write_frame(UI_BYTES, "write_vga_loop")
    else:
        for offset in range(0, UI_BYTES, 8000):
            emit("ba")
            u32(0xa0000 + offset)
            emit("b9 40 1f 00 00 b8 00 40 00 00 cd 21")
    finish_capture(anchor, vga=True)
    mark("done")
    emit("61 9d c3")
    mark("legacy")
    emit("66 60 fc e8 00 00 00 00")
    anchor = address + len(code)
    emit("5a 8b 92")
    disp(0x1750c1, anchor)
    emit("8b 12")
    branch("e9", 0x1750c5)
    mark("frame")
    u32(0)
    if not svga_ui:
        mark("early_name")
        code.extend(b"C:\\EARLY.BIN\x00")
    mark("later_name")
    code.extend(b"C:\\LATER.BIN\x00")
    if before_blit:
        mark("before_name")
        code.extend(b"C:\\PRE.BIN\x00")
    if native_height and not svga_ui:
        mark("step_name")
        code.extend(b"C:\\STEP.BIN\x00")
        write_step_record()
    if vesa:
        mark("vesa_active")
        u32(0)
        mark("vesa_name")
        code.extend(b"C:\\SVGA.BIN\x00")
    modal_hooks = []
    if modal:
        assert vesa
        assert (0x121d88, 0x1bfb1c) in fixups
        if frame_layout:
            mark("initial_mouse")
            u32(0)
            mark("mask_cursor_hidden")
            u32(0)
            mark("hide_mask_cursor")
            emit("60 e8 00 00 00 00")
            hide_pc = address + len(code)
            emit("5d b8 01 00 00 00 87 85")
            disp("mask_cursor_hidden", hide_pc)
            emit("85 c0")
            branch("75", "mask_cursor_already_hidden", short=True)
            branch("e8", 0x0d3150)
            mark("mask_cursor_already_hidden")
            emit("61 c3")
        mark("vesa_seen")
        u32(0)
        stub = address + len(code)
        # Reinitializing a loaded 3D scene calls the original fullscreen
        # viewport setter. Keep VGA during initial startup or on VGA-only hardware.
        emit("55 e8 00 00 00 00")
        reload_pc = address + len(code)
        emit("5d 83 bd")
        disp("vesa_seen", reload_pc)
        emit("00")
        branch("74", "reload_viewport", short=True)
        if restore_location:
            # Keep nested VGA dialogs small until the outer guard releases.
            emit("83 bd")
            disp("modal_token", reload_pc)
            emit("00")
            branch("75", "reload_viewport", short=True)
        use_canvas(reload_pc, WIDTH, native_height)
        emit("b8")
        u32(WIDTH)
        emit("ba")
        u32(HEIGHT)
        mark("reload_viewport")
        emit("5d")
        branch("e9", 0x164880)
        modal_hooks.append((0x1218d2, bytes.fromhex("e8 a9 2f 04 00"), stub, 0xe8))
        # f_121fd0 restores the fullscreen city after temporary location views.
        if restore_location:
            modal_hooks.append((0x121fec, bytes.fromhex("e8 8f 28 04 00"), stub, 0xe8))
            # Ctrl+V leaves the framed city via f_122020, a separate fullscreen setter.
            modal_hooks.append((0x12203d, bytes.fromhex("e8 3e 28 04 00"), stub, 0xe8))
        if frame_layout:
            # Original framed setup: keep game state, resource selection and
            # UI handlers intact. Only change the native 3D rectangle.
            stub = address + len(code)
            emit("55 e8 00 00 00 00")
            win_pc = address+len(code)
            emit("5d 83 bd")
            disp("vesa_seen",win_pc)
            emit("00")
            branch("74","window_set",short=True)
            emit("83 bd")
            disp("modal_token",win_pc)
            emit("00")
            branch("75","window_set",short=True)
            use_canvas(win_pc,WIDTH,HEIGHT)
            emit("b8")
            u32(mask_w)
            emit("ba")
            u32(mask_h)
            emit("31 db 31 c9")
            mark("window_set")
            emit("5d")
            branch("e9",0x164880)
            for site in (0x121f34,0x121dbc,0x12182e,0x12115c,0x121ee2):
                modal_hooks.append((site,b"\xe8"+struct.pack("<i",0x164880-site-5),stub,0xe8))

            # A scenario load rebuilds the VGA mask without a modal
            # transition. Bind its drawing aperture to the mask bank.
            stub = address + len(code)
            emit("60 e8 00 00 00 00")
            area_pc = address + len(code)
            emit("5d 83 bd")
            disp("vesa_active", area_pc)
            emit("00")
            branch("74", "area_mask_draw", short=True)
            assert (0x13e264, 0x1a9449) in fixups
            emit("8b 85")
            disp(0x13e264, area_pc)
            emit("c6 00 ff")
            emit(f"6a {UI_BANK:02x} 58")
            branch("e8", 0x13e250)
            mark("area_mask_draw")
            emit("61")
            branch("e9", 0x0bc060)
            modal_hooks.append((0x121879, bytes.fromhex("e8 e2 a7 f9 ff"), stub, 0xe8))

            # Replace only the framed 208x135 overlay draw. Return to the
            # game's ordinary software cursor path after composing the frame.
            stub = address+len(code)
            emit("60 e8 00 00 00 00")
            draw_pc=address+len(code)
            emit("5d 8b 85")
            disp(0x1750f5,draw_pc)
            emit("81 38")
            u32(mask_w)
            branch("0f 85","original_frame_draw")
            # The first framed image is composed before the VBE upload.
            # Its source can still be the visible VGA page after a dialog.
            emit("83 bd")
            disp("vesa_active", draw_pc)
            emit("00")
            branch("75", "compose_city_mask", short=True)
            # Keep the VGA cursor hidden through the upload. The software
            # cursor pass between composition and upload has its own buffer.
            branch("e8", "hide_mask_cursor")
            mark("compose_city_mask")
            frame_layout.emit_border(emit,u32,disp,draw_pc,branch,mark)
            emit("8b 85")
            disp(0x1750c7,draw_pc)
            emit("8b 00")
            assert (0x12249d, 0x1c0af0) in fixups
            frame_layout.emit_scene(emit,u32,disp,draw_pc,branch,mark)
            emit("89 c6 8d b8")
            u32((-WIDTH*HEIGHT)&0xffffffff)
            emit("b9")
            u32(WIDTH*HEIGHT//4)
            emit("f3 a5 61 83 c4 08")
            branch("e9",0x122584)
            mark("original_frame_draw")
            emit("61")
            branch("e9",0x0fae30)
            modal_hooks.append((0x1224a1,bytes.fromhex("e8 8a 89 fd ff"),stub,0xe8))
        mark("modal_token")
        u32(0)
        stub = address + len(code)
        emit("9c 60 e8 00 00 00 00")
        enter_pc = address + len(code)
        emit("5d 83 bd")
        disp("vesa_active", enter_pc)
        emit("00")
        branch("0f 84", "modal_enter_done")
        if defer_map_event_mode:
            event_guard = 0x11f87a
            start = code_start + event_guard - base
            assert source[start:start+5] == bytes.fromhex("e8 41 ef fa ff")
        if trace_modes:
            # Record the rendered frame count and the original caller of
            # the modal guard. The high bit marks requests that stay in SVGA.
            emit("50 8b 44 24 2c 29 e8 05")
            u32(enter_pc)
            if defer_map_event_mode:
                emit("3d")
                u32(event_guard + 5)
                branch("75", "append_mode_caller", short=True)
                emit("0d 00 00 00 80")
                mark("append_mode_caller")
            emit("50 ff b5")
            disp("frame", enter_pc)
            emit("8d 95")
            disp("modes_name", enter_pc)
            emit("b8 02 3d 00 00 cd 21")
            branch("0f 83", "append_mode")
            emit("31 c9 b8 00 3c 00 00 cd 21")
            branch("0f 82", "end_mode_trace")
            mark("append_mode")
            emit("89 c3 31 c9 31 d2 b8 02 42 00 00 cd 21")
            emit("89 e2 b9 08 00 00 00 b8 00 40 00 00 cd 21 b8 00 3e 00 00 cd 21")
            mark("end_mode_trace")
            emit("83 c4 08 58")
        if defer_map_event_mode:
            # The map-event guard protects the 3D event dispatcher itself.
            # A dialog opened inside an event still has its own modal guard.
            emit("8d 95")
            disp(event_guard + 5, enter_pc)
            emit("3b 54 24 28")
            branch("0f 84", "modal_enter_done")
        if frame_layout:
            # Ctrl+V uses two original guards. Neither enters a VGA dialog.
            for caller in (0x120d87,0x120dce):
                assert source[code_start+caller-base-5:code_start+caller-base] == b"\xe8"+struct.pack("<i",0x0ce7c0-caller)
                emit("8d 95")
                disp(caller,enter_pc)
                emit("3b 54 24 28")
                branch("0f 84","modal_enter_done")
        emit("89 85")
        disp("modal_token", enter_pc)
        emit("c7 85")
        disp("vesa_active", enter_pc)
        u32(0)
        if svga_ui:
            # Keep the VGA drawing aperture in an off-screen 64 KiB bank.
            # Bank 5 starts beyond the last visible byte of VBE mode 101h.
            for caller in (0x05b88d, 0x0bf83a):
                offset = code_start + caller - base - 5
                assert source[offset:offset+5] == b"\xe8" + struct.pack("<i", 0x0ce7c0 - caller)
            emit("8d 95")
            disp(0x05b88d, enter_pc)
            emit("3b 54 24 28")
            branch("74", "ui_bank", short=True)
            emit("8d 95")
            disp(0x0bf83a, enter_pc)
            emit("3b 54 24 28")
            branch("0f 85", "ui_vga")
            mark("ui_bank")
            # Render the full city once without the old cursor. The original
            # visibility counter is balanced around this single background pass.
            assert (0x0d3994, 0x1bf500) in fixups
            emit("fe 85")
            disp("vesa_active", enter_pc)
            emit("8b b5")
            disp(0x0d3994, enter_pc)
            emit("56 66 ff 0e")
            branch("e8", 0x1223c0)
            emit("5e 66 ff 06 fe 8d")
            disp("vesa_active", enter_pc)
            emit("fe 85")
            disp("ui_active", enter_pc)
            emit(f"6a {UI_BANK:02x} 58")
            branch("e8", 0x13e250)
            # Discard the saved 3D cursor tile before clearing the UI bank.
            branch("e8", 0x0d3150)
            # Riva uses palette index zero for transparent sprite pixels.
            emit("fc 31 c0 bf 00 00 0a 00 b9")
            u32(UI_BYTES // 4)
            emit("f3 ab")
            # Snapshot the physical point before the driver clamps its range.
            assert (0x0d2f73, 0x1bf4f0) in fixups and (0x0d2f7a, 0x1bf4f2) in fixups
            emit("8b b5")
            disp(0x0d2f73, enter_pc)
            emit("8b 06 89 85")
            disp("city_mouse", enter_pc)
            mouse_rectangle(UI_WIDTH, UI_HEIGHT, 0x0d3950)
            if menu_scale:
                # Translate the physical point into the centered logical canvas.
                # Unsigned bounds also catch points above or left of the menu.
                emit("8b 85")
                disp("city_mouse", enter_pc)
                emit("89 c2 c1 ea 10 0f b7 c0")
                if left:
                    emit("2d")
                    u32(left)
                emit("81 ea")
                u32(top)
                if menu_scale == 2:
                    emit("d1 e8 d1 ea")
                emit("3d")
                u32(UI_WIDTH)
                branch("73", "center_menu_mouse", short=True)
                emit("81 fa")
                u32(UI_HEIGHT)
                branch("72", "set_menu_mouse", short=True)
                mark("center_menu_mouse")
                emit("b8")
                u32(UI_WIDTH // 2)
                emit("ba")
                u32(UI_HEIGHT // 2)
                mark("set_menu_mouse")
            else:
                # Logical point = (x // 2, y * 5 // 12). The rounded-up 16.16
                # multiplier is exact over all 480 rows and avoids byte DIV overflow.
                scale_y = ((UI_HEIGHT << 16) + native_height - 1) // native_height
                assert all((y * scale_y) >> 16 == y * UI_HEIGHT // native_height for y in range(native_height))
                emit("8b 85")
                disp("city_mouse", enter_pc)
                emit("89 c3 c1 e8 10 69 d0")
                u32(scale_y)
                emit("c1 ea 10 66 d1 eb 89 d8")
            branch("e8", 0x0d2f40)
            emit("8b 06 89 85")
            disp("menu_mouse", enter_pc)
            branch("e8", 0x0d31c0)
            branch("e9", "modal_enter_done", compact=True)
            mark("ui_vga")
        emit("b8 13 00 00 00")
        branch("e8", 0x13e140)
        if mouse:
            mouse_rectangle(UI_WIDTH, UI_HEIGHT, 0x0d3950)
        if frame_layout:
            emit("8b 85")
            disp(0x121d88,enter_pc)
            emit("80 38 01")
            branch("74","dialog_free",short=True)
            branch("e8",0x121f10)
            branch("eb","dialog_ready",short=True)
            mark("dialog_free")
        resize_viewport(UI_WIDTH, UI_HEIGHT)
        if frame_layout:
            mark("dialog_ready")
        emit("8b 85")
        disp(0x154b61, enter_pc)
        emit("ba 00 01 00 00")
        branch("e8", 0x17684a)
        branch("e8", 0x1223c0)
        mark("modal_enter_done")
        emit("61 9d 5a c3")
        modal_hooks.append((0x0ce7d4, bytes.fromhex("5a c3 8d 80 00"), stub, 0xe9))
        stub = address + len(code)
        emit("9c 60 e8 00 00 00 00")
        exit_pc = address + len(code)
        emit("5d 39 85")
        disp("modal_token", exit_pc)
        branch("75", "modal_exit_done", short=True)
        emit("85 c0")
        branch("74", "modal_exit_done", short=True)
        emit("c7 85")
        disp("modal_token", exit_pc)
        u32(0)
        emit("8b 85")
        disp(0x121d88, exit_pc)
        emit("80 38 01")
        if frame_layout:
            branch("74","exit_to_free",short=True)
            # Restore the dialog cursor tile before repainting the VGA mask.
            # Otherwise a later hide can copy that tile over the new mask.
            branch("e8", "hide_mask_cursor")
            branch("e8",0x121f10)
            branch("eb","modal_exit_done",short=True)
            mark("exit_to_free")
        else:
            branch("75", "modal_exit_done", short=True)
        resize_viewport(WIDTH, HEIGHT)
        if svga_ui:
            emit("80 bd")
            disp("ui_active", exit_pc)
            emit("00")
            branch("75", "ui_restore", short=True)
        mark("modal_exit_done")
        emit("61 9d c3")
        if svga_ui:
            mark("ui_restore")
            emit("fe 8d")
            disp("ui_active", exit_pc)
            emit("fe 85")
            disp("vesa_active", exit_pc)
            mouse_rectangle(WIDTH, HEIGHT, 0x0d3950)
            # Restore the exact city point when the logical mouse hasn't moved.
            emit("8b b5")
            disp(0x0d2f73, exit_pc)
            emit("8b 06 3b 85")
            disp("menu_mouse", exit_pc)
            branch("75", "ui_moved", short=True)
            emit("8b 85")
            disp("city_mouse", exit_pc)
            emit("89 c2 c1 ea 10")
            branch("eb", "ui_warp", short=True)
            mark("ui_moved")
            if menu_scale:
                # Both coordinates fit in their 16-bit halves without carry.
                if menu_scale == 2:
                    emit("01 c0")
                emit("05")
                u32(origin)
                emit("89 c2 c1 ea 10")
            else:
                # Otherwise use (2*x, ceil(12*y/5)), the first physical pixel
                # mapped to this menu point by the row expander.
                emit("89 c3 c1 e8 10 6b c0 0c 83 c0 04 31 d2 6a 05 59 f7 f1 89 c2 8d 04 1b")
            mark("ui_warp")
            branch("e8", 0x0d2f40)
            emit("61 9d c3")
        modal_hooks.append((0x0ce7ea, bytes.fromhex("c3 8d 40 00 8b"), stub, 0xe9))
        if trace_modes:
            mark("modes_name")
            code.extend(b"C:\\MODES.BIN\x00")
    if mouse:
        assert modal and native_height == HEIGHT
        assert (0x11fc1c, 0x1a54c0) in fixups
        assert (0x0d3988, 0x1bf54c) in fixups
        _, data_base, _, first_data_page = struct.unpack_from("<IIII", source, obj + 24)
        data_start = code_start + (first_data_page - 1) * field(0x28)
        table_start = data_start + 0x1a54c0 - data_base
        zones = list(struct.iter_unpack("<5h", source[table_start:table_start + 110]))
        assert len(zones) == 11 and zones[-1] == (-1,) * 5
        mark("svga_mouse_zones")
        for x0, y0, x1, y1, action in zones[:-1]:
            assert 0 <= x0 <= x1 < UI_WIDTH and 0 <= y0 <= y1 < UI_HEIGHT
            code.extend(struct.pack(
                "<5h", x0 * WIDTH // UI_WIDTH, y0 * HEIGHT // UI_HEIGHT,
                (WIDTH - 1) if x1 == (UI_WIDTH - 1) else x1 * WIDTH // UI_WIDTH,
                HEIGHT - 1 if y1 == (UI_HEIGHT - 1) else y1 * HEIGHT // UI_HEIGHT,
                action,
            ))
        code.extend(struct.pack("<5h", *zones[-1]))

        if frame_layout:
            first = data_start+0x1a539c-data_base
            entries = list(struct.iter_unpack("<5h",source[first:first+290]))
            assert entries[-1] == (-1,)*5
            assert (0x121f58,0x1a539c) in fixups
            mark("mask_zones")
            for entry in frame_layout.mouse_zones(entries):
                code.extend(struct.pack("<5h",*entry))
        mark("select_mouse_zones")
        emit("55 e8 00 00 00 00")
        zone_pc = address + len(code)
        emit("5d 83 bd")
        disp("vesa_active", zone_pc)
        emit("00")
        branch("74", "mouse_zones_selected", short=True)
        if frame_layout:
            emit("3b 85")
            disp(0x121f58,zone_pc)
            branch("75","zone_free",short=True)
            emit("8d 85")
            disp("mask_zones",zone_pc)
            branch("eb","mouse_zones_selected",short=True)
            mark("zone_free")
        emit("3b 85")
        disp(0x11fc1c, zone_pc)
        branch("75", "mouse_zones_selected", short=True)
        emit("8d 85")
        disp("svga_mouse_zones", zone_pc)
        mark("mouse_zones_selected")
        emit("5d c3")

        stub = address + len(code)
        branch("e8", "select_mouse_zones")
        branch("e9", 0x0d3530)
        modal_hooks.append((0x0d3761, bytes.fromhex("e8 ca fd ff ff"), stub, 0xe8))

        if click_zones:
            # The input loop looks up the last click in the same fullscreen
            # table as hover does, using a separate position and entry point.
            stub = address + len(code)
            branch("e8", "select_mouse_zones")
            branch("e9", 0x0d34f0)
            modal_hooks.append((0x0693e0, bytes.fromhex("e8 0b a1 06 00"), stub, 0xe8))

        stub = address + len(code)
        emit("55 e8 00 00 00 00")
        clip_pc = address + len(code)
        emit("5d 83 bd")
        disp("vesa_active", clip_pc)
        emit("00")
        branch("74", "clip_mouse_vga", short=True)
        emit("8b 85")
        disp(0x0d3988, clip_pc)
        emit("83 38 01")
        branch("75", "clip_mouse_vga", short=True)
        emit("5d")
        mouse_rectangle(WIDTH, HEIGHT, 0x099f70, "e9")
        mark("clip_mouse_vga")
        emit("5d 31 c0")
        branch("e9", 0x099f70)
        modal_hooks.append((0x0d3278, bytes.fromhex("e8 f3 6c fc ff"), stub, 0xe8))
    if svga_ui:
        if menu_scale:
            # Share the repeated driver calls to fit the original LE code page.
            for width, height in ((UI_WIDTH, UI_HEIGHT), SVGA_SIZE):
                mark(f"mouse_range_{width}")
                mouse_rectangle(width, height, 0x0d3950, "e9")
                mark(f"viewport_{width}")
                resize_viewport(width, height, "e9")
        mark("capture_metadata")
        emit("55 e8 00 00 00 00")
        metadata_pc = address + len(code)
        emit("5d")
        for operand in (0x154b61, 0x1750f5, 0x1750d2, 0x1750ef):
            emit("8b 95")
            disp(operand, metadata_pc)
            emit("b9 00 04 00 00" if operand == 0x154b61 else "6a 04 59")
            emit("b4 40 cd 21")
        emit("5d c3")

        # Present just before the choice and disk menus poll for input.
        mark("ui_active")
        emit("00")
        mark("city_mouse")
        u32(0)
        mark("menu_mouse")
        u32(0)
        stub = address + len(code)
        branch("e8", "ui_present")
        branch("e9", 0x0e4370)
        modal_hooks.append((0x0bebd2, bytes.fromhex("e8 99 57 02 00"), stub, 0xe8))
        stub = address + len(code)
        branch("e8", "ui_present")
        branch("e9", 0x068f40)
        modal_hooks.append((0x05bbcc, bytes.fromhex("e8 6f d3 00 00"), stub, 0xe8))
        if menu_scale:
            # The filename editor waits inside the disk menu. Present each
            # edit before blocking for the next key, including the first one.
            stub = address + len(code)
            branch("e8", "ui_present")
            branch("e9", 0x0e4380)
            modal_hooks.append((0x0a6866, bytes.fromhex("e8 15 db 03 00"), stub, 0xe8))

        # Called from nested input loops too. ui_active restricts composition
        # to the outer SVGA menu. Preserve registers and flags for the poll.
        mark("ui_present")
        emit("9c 60 e8 00 00 00 00")
        ui_pc = address + len(code)
        emit("5d 80 bd")
        disp("ui_active", ui_pc)
        emit("00")
        branch("0f 84", "ui_done")
        # Expand bank 5 into the second page, preserving the first page.
        emit("fc be 00 00 0a 00 8b bd")
        disp(0x1750c7, ui_pc)
        emit("8b 3f 81 c7")
        u32(WIDTH * native_height)
        if menu_scale:
            # Copy the clean city into page two, then paint only opaque pixels.
            emit("57 57 56 8d b7")
            u32((-WIDTH * native_height) & 0xffffffff)
            emit("b9")
            u32(WIDTH * native_height // 4)
            emit("f3 a5 5e 5f 81 c7")
            u32(top * WIDTH + left)
            emit("bb")
            u32(UI_HEIGHT * menu_scale)
            mark("ui_row")
            emit("b9")
            u32(UI_WIDTH)
            mark("ui_pixel")
            emit("ac 84 c0")
            branch("74", "ui_blank", short=True)
            emit("88 07" if menu_scale == 1 else "88 c4 66 89 07")
            mark("ui_blank")
            emit("47" * menu_scale)
            branch("e2", "ui_pixel", short=True)
            if menu_scale == 1:
                emit("81 c7")
                u32(WIDTH - UI_WIDTH)  # skip both margins
            else:
                emit("f6 c3 01")
                branch("75", "ui_next", short=True)
                emit("81 ee")
                u32(UI_WIDTH)  # replay the source row
                mark("ui_next")
        else:
            emit("57 31 d2 bb e0 01 00 00")
            mark("ui_row")
            emit("b9")
            u32(UI_WIDTH)
            mark("ui_pixel")
            emit("ac 88 c4 84 c0")
            branch("75", "ui_opaque", short=True)
            # Transparent pairs retain both distinct high-resolution city pixels.
            emit("66 8b 87")
            u32((-WIDTH * native_height) & 0xffffffff)
            mark("ui_opaque")
            emit("66 ab 49")
            branch("75", "ui_pixel", short=True)
            emit("83 c2 05 83 fa 0c")
            branch("72", "ui_repeat", short=True)
            emit("83 ea 0c")
            branch("eb", "ui_next", short=True)
            mark("ui_repeat")
            emit("81 ee 40 01 00 00")
            mark("ui_next")
        emit("4b")
        branch("75", "ui_row", short=True)
        # Suppress direct cursor writes while visible banks are mapped.
        emit("fe 85")
        disp("vesa_active", ui_pc)
        emit("8b b5")
        disp(0x13e241, ui_pc)
        emit("ff 06 58 31 d2 31 db 31 c9")
        for value in (WIDTH, HEIGHT, WIDTH):
            emit("68")
            u32(value)
        branch("e8", 0x13e690)
        emit(f"6a {UI_BANK:02x} 58")
        branch("e8", 0x13e250)
        emit("8b b5")
        disp(0x13e241, ui_pc)
        emit("ff 0e fe 8d")
        disp("vesa_active", ui_pc)
        mark("ui_done")
        emit("61 9d c3")
    if trace_interaction:
        assert native_height
        stub = address + len(code)
        emit("9c 60")
        write_step(6)
        emit("61 9d")
        branch("e9", 0x0de960)
        modal_hooks.append((0x120d18, bytes.fromhex("e8 43 dc fb ff"), stub, 0xe8))
    if banked_cursor:
        assert mouse
        # A legacy mouse update targets the unbanked A0000 window. While
        # VESA is active, only the cursor drawn into the 3D buffer is valid.
        cursor_calls = (
            (0x0d3196, 0x0d3570, "restore"),
            (0x0d3298, 0x0d35b0, "save"),
            (0x0d32c4, 0x0d3680, "draw"),
        )
        for site, target, operation in cursor_calls:
            stub = address + len(code)
            emit("50 55 e8 00 00 00 00")
            cursor_pc = address + len(code)
            emit("5d 83 bd")
            disp("vesa_active", cursor_pc)
            emit("00")
            branch("0f 84", f"cursor_{operation}_original", compact=True)
            if operation != "restore":
                emit("8b 85")
                disp(0x0d3988, cursor_pc)
                emit("83 38 01")
                branch("0f 84", f"cursor_{operation}_original", compact=True)
            emit("5d 58 c3")
            mark(f"cursor_{operation}_original")
            emit("5d 58")
            branch("e9", target)
            original = b"\xe8" + struct.pack("<i", target - site - 5)
            modal_hooks.append((site, original, stub, 0xe8))
    if frame_layout:
        # Page two is scratch after composition. Neither a BIOS mode set nor
        # the original row saver needs it while the mask is stored there.
        mark("save_city_mask")
        emit("9c 60 e8 00 00 00 00")
        mask_pc = address + len(code)
        emit("5d 8b bd")
        disp(0x1750c7, mask_pc)
        emit("8b 3f 81 c7")
        u32(WIDTH * HEIGHT)
        emit("fc be 00 00 0a 00 b9")
        u32(UI_BYTES // 4)
        emit("f3 a5 61 9d c3")

        # Both the first SVGA upload after VGA and saver wake-up restore the
        # same display state. The saver never has to switch video modes.
        mark("restore_city_output")
        emit("9c 60 e8 00 00 00 00")
        restore_pc = address + len(code)
        emit("5d 8b 85")
        disp(0x154b61, restore_pc)
        emit("ba 00 01 00 00")
        branch("e8", 0x17684a)
        if mouse:
            mouse_rectangle(WIDTH, HEIGHT, 0x0d3950)
        emit(f"6a {UI_BANK:02x} 58")
        branch("e8", 0x13e250)
        emit("8b 85")
        disp(0x1750f5, restore_pc)
        emit("81 38")
        u32(mask_w)
        branch("75", "city_output_ready", short=True)
        emit("8b b5")
        disp(0x1750c7, restore_pc)
        emit("8b 36 81 c6")
        u32(WIDTH * HEIGHT)
        emit("fc bf 00 00 0a 00 b9")
        u32(UI_BYTES // 4)
        emit("f3 a5")
        mark("city_output_ready")
        emit("61 9d c3")

    if screensaver:
        assert vesa
        # Riva already has a bank-aware screensaver that obtains its
        # width and height from the current VESA mode. Enable that path
        # only for this call; city overlays still use the software buffer.
        stub = address + len(code)
        emit("e8 00 00 00 00")
        saver_mode_pc = address + len(code)
        emit("58 8b 80")
        disp("vesa_active", saver_mode_pc)
        emit("85 c0")
        branch("0f 84", 0x13e240)
        emit("c3")
        modal_hooks.append((0x0d4922, bytes.fromhex("e8 19 99 06 00"), stub, 0xe8))

        stub = address + len(code)
        emit("55 e8 00 00 00 00")
        saver_pc = address + len(code)
        emit("5d 83 bd")
        disp("vesa_active", saver_pc)
        emit("00")
        branch("0f 84", "original_vesa_saver", compact=True)
        emit("52 8b 95")
        disp(0x13e241, saver_pc)
        emit("ff 32 52 c7 02 01 00 00 00")
        if frame_layout:
            # Isolate the source mask while the saver uses the video banks.
            emit("60 8b 85")
            disp(0x1750f5, saver_pc)
            emit("81 38")
            u32(mask_w)
            branch("75", "saver_mask_saved", short=True)
            emit(f"6a {UI_BANK:02x} 58")
            branch("e8", 0x13e250)
            branch("e8", "save_city_mask")
            mark("saver_mask_saved")
            emit("61")
        branch("e8", 0x0f01b0)
        if frame_layout:
            branch("e8", "restore_city_output")
        emit("5a 8f 02 5a 5d c3")
        mark("original_vesa_saver")
        emit("5d")
        branch("e9", 0x0f01b0)
        modal_hooks.append((0x0d492d, bytes.fromhex("e8 7e b8 01 00"), stub, 0xe8))
    if frame_layout:
        from city_controls import emit_controls
        emit_controls(address, code, modal_hooks, emit, u32, mark, branch, disp,
                      fixups, frame_layout, UI_BANK)
    if center_compass:
        assert native_height
        assert (0x1568ad, 0x1a9b98) in fixups
        # EBX is the compass x coordinate at this one sprite draw call.
        # Center the original 44-pixel sprite and widen the clip for this
        # draw only. The original sprite call consumes its stack argument.
        stub = address + len(code)
        emit("55 56 e8 00 00 00 00")
        compass_pc = address + len(code)
        emit("5e 8b ae")
        disp(0x1750f5, compass_pc)
        emit("8b 6d 00 81 fd 40 01 00 00")
        branch("0f 86", "draw_vga_compass", compact=True)
        emit("8d 5d d4 d1 eb")
        emit("4d 8b b6")
        disp(0x1568ad, compass_pc)
        emit("ff 36 66 89 2e 6a 01")
        branch("e8", 0x0fae30)
        emit("8f 06 5e 5d c2 04 00")
        mark("draw_vga_compass")
        emit("5e 5d")
        branch("e9", 0x0fae30)
        modal_hooks.append((0x122479, bytes.fromhex("e8 b2 89 fd ff"), stub, 0xe8))
    if ui_test:
        assert modal
        mark("ui_name")
        code.extend(b"C:\\UI.BIN\x00")
        mark("return_name")
        code.extend(b"C:\\BACK.BIN\x00")
        site, target = (0x05bbab, 0x0d3870) if ui_test == "menu" else (0x0be5cc, 0x0be2b0)
        stub = address + len(code)
        branch("e8", target)
        emit("9c 60 e8 00 00 00 00")
        ui_pc = address + len(code)
        emit("5d 8d 95")
        disp("ui_name", ui_pc)
        emit("31 c9 b8 00 3c 00 00 cd 21")
        branch("0f 82", "ui_capture_done")
        emit("89 c3 be 00 00 0a 00")
        write_frame(UI_BYTES, "write_ui_loop")
        emit("81 ec 00 03 00 00 89 e7 ba c7 03 00 00 31 c0 ee ba c9 03 00 00")
        emit("b9 00 03 00 00 fc f3 6c 89 e2 b9 00 03 00 00 b8 00 40 00 00 cd 21")
        emit("81 c4 00 03 00 00 ba 49 04 00 00 b9 01 00 00 00 b8 00 40 00 00 cd 21")
        emit("b8 00 3e 00 00 cd 21")
        # The confirmation menu selects its first response ("Aber doch
        # nicht") by default. It accepts Enter here at the input loop.
        queue_key(0x011b if ui_test == "menu" else 0x1c0d)
        mark("ui_capture_done")
        emit("61 9d c3")
        modal_hooks.append((site, bytes([0xe8]) + struct.pack("<i", target - site - 5), stub, 0xe8))
    if allocation:
        mark("allocate")
        # Preserve the original caller's register and stack convention. Only
        # change the dimensions passed to the pixelmap allocation.
        emit("ba")
        u32(allocation[0])
        emit("bb")
        # A second page in the same DOS pixelmap holds the composited UI.
        u32(allocation[1] * (2 if svga_ui or framed else 1))
        branch("e9", 0x1781c8)

    overlay_hooks = []
    if overlay_fix:
        assert (FRAMEBUFFER_SLOT, 0x1cdb78) in fixups
        assert (PITCH_SLOT, 0x1a9a60) in fixups
        for reading in ((False, True) if overlay_fix == "draw-and-read" else (False,)):
            thunk_address = address + len(code)
            entry, original, thunk = build_overlay_address_code(thunk_address, reading=reading)
            overlay_hooks.append((entry, original, thunk_address))
            code.extend(thunk)
    if long_spans:
        assert (0x181dc8, 0x1b461c) in fixups
        assert (0x181de2, 0x184ff6) in fixups
        if native_height == HEIGHT:
            assert (0x1850dc, 0x1b4680) in fixups
            assert (0x1850eb, 0x18703f) in fixups
        for vertical in ((False, True) if native_height == HEIGHT else (False,)):
            thunk_address = address + len(code)
            entry, original, thunk = build_long_span(thunk_address, vertical=vertical)
            overlay_hooks.append((entry, original, thunk_address))
            code.extend(thunk)

    for position, label, reference, fmt in branches:
        target = labels[label] if isinstance(label, str) else label
        struct.pack_into(fmt, code, position, target - reference)
    for position, label, reference in displacements:
        target = labels[label] if isinstance(label, str) else label
        struct.pack_into("<i", code, position, target - reference)
    assert (0x1750ef, 0x1a9a60) in fixups
    site = 0x1750bc
    start = code_start + site - base
    assert image[start:start+5] == bytes.fromhex("66 60 fc 8b 15")
    image[start:start+5] = b"\xe9" + struct.pack("<i", address - site - 5)
    if allocation:
        site = 0x164aa7
        start = code_start + site - base
        assert image[start:start+5] == bytes.fromhex("e8 1c 37 01 00")
        image[start:start+5] = b"\xe8" + struct.pack("<i", labels["allocate"] - site - 5)
    for entry, original, thunk_address in overlay_hooks:
        start = code_start + entry - base
        assert not any(entry <= site < entry + len(original) for site, _ in fixups)
        assert image[start:start+len(original)] == original
        replacement = b"\xe9" + struct.pack("<i", thunk_address - entry - 5)
        image[start:start+len(original)] = replacement.ljust(len(original), b"\x90")
    for entry, original, thunk_address, opcode in modal_hooks:
        start = code_start + entry - base
        assert not any(entry <= site < entry + len(original) for site, _ in fixups)
        assert image[start:start+len(original)] == original
        image[start:start+5] = bytes([opcode]) + struct.pack("<i", thunk_address - entry - 5)
    if pitch_fix:
        assert allocation
        patch_vertical_pitch(image, code_start, base, allocation[0], sky_only=pitch_fix == "sky")
        if pitch_fix == "transparent":
            _, data_base, _, first_data_page, _, _ = struct.unpack_from("<IIIIII", source, obj + 24)
            data_start = code_start + (first_data_page - 1) * field(0x28)
            patch_transparent_span_pitch(image, code_start, base, data_start, data_base, allocation[0])
    if native_height:
        for site, old, updated in ((0x1648a0, UI_WIDTH, WIDTH), (0x1648ad, UI_HEIGHT, native_height)):
            start = code_start + site - base
            assert struct.unpack_from("<I", image, start)[0] == old
            struct.pack_into("<I", image, start, updated)
    # Finish all patches using the original data file offsets before growing
    # the code object. Small builds retain their original page layout.
    page_size = field(0x28)
    needed = (size + len(code) + page_size - 1) // page_size
    if needed > pages:
        image = extend_code(image, needed - pages)
    start = code_start + size
    if any(image[start:start+len(code)]):
        raise ValueError("Expected empty LE code space")
    image[start:start+len(code)] = code
    struct.pack_into("<I", image, obj, size + len(code))
    return image


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fullscreen", action="store_true")
    parser.add_argument("--allocation", type=int, nargs=2)
    parser.add_argument("--before-blit", action="store_true")
    parser.add_argument("--pitch-fix", choices=("sky", "all", "transparent"))
    parser.add_argument("--overlay-fix", choices=("draw", "draw-and-read"))
    parser.add_argument("--turn", type=int, default=0)
    parser.add_argument("--native-height", type=int, choices=(UI_HEIGHT, HEIGHT))
    parser.add_argument("--long-spans", action="store_true")
    parser.add_argument("--vesa", action="store_true")
    parser.add_argument("--modal", action="store_true")
    parser.add_argument("--mouse", action="store_true")
    parser.add_argument("--banked-cursor", action="store_true")
    parser.add_argument("--screensaver", action="store_true")
    parser.add_argument("--saver-test", action="store_true")
    parser.add_argument("--center-compass", action="store_true")
    parser.add_argument("--trace-modes", action="store_true")
    parser.add_argument("--defer-map-event-mode", action="store_true")
    parser.add_argument("--click-zones", action="store_true")
    parser.add_argument("--trace-interaction", action="store_true")
    parser.add_argument("--ui-test", choices=("menu", "dialog"))
    args = parser.parse_args()
    with args.output.open("xb") as file:
        file.write(build(
            args.source.read_bytes(),
            fullscreen=args.fullscreen,
            allocation=args.allocation,
            before_blit=args.before_blit,
            pitch_fix=args.pitch_fix,
            overlay_fix=args.overlay_fix,
            turn=args.turn,
            native_height=args.native_height,
            long_spans=args.long_spans,
            vesa=args.vesa,
            modal=args.modal,
            mouse=args.mouse,
            banked_cursor=args.banked_cursor,
            screensaver=args.screensaver,
            saver_test=args.saver_test,
            center_compass=args.center_compass,
            trace_modes=args.trace_modes,
            defer_map_event_mode=args.defer_map_event_mode,
            click_zones=args.click_zones,
            trace_interaction=args.trace_interaction,
            ui_test=args.ui_test,
        ))
