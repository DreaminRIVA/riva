"""Build the experimental 640 × 480 DOS executable from German Riva 1.12."""

import argparse
from pathlib import Path

from riva_ab_capture import build, SVGA_SIZE
from raster_workspace import reserve_edges


def main() -> None:
    """Validate the Watcom image, reserve raster data, then emit a separate DOS EXE.

    All variants share the city renderer. Only the integer menu profiles
    enable the filename editor refresh. The legacy --svga-ui selects C.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="byte-identical German Riva 1.12 executable")
    parser.add_argument("destination", type=Path, help="new executable path in a separate test directory")
    parser.add_argument("--svga-ui", action="store_true",
                        help="keep VBE 101h for the experimental save/load and choice menus")
    parser.add_argument("--menu-scale", type=int, choices=(1, 2),
                        help="center 1x or 2x menus in the city (implies --svga-ui)")
    parser.add_argument("--framed", action="store_true", help="experimental native framed city, VGA dialogs")
    args = parser.parse_args()
    try:
        relocated, _ = reserve_edges(args.source.read_bytes(), 768)
        image = build(
            relocated,
            fullscreen=True,
            framed=args.framed,
            allocation=SVGA_SIZE,
            before_blit=True,
            pitch_fix="transparent",
            overlay_fix="draw-and-read",
            native_height=SVGA_SIZE[1],
            long_spans=True,
            vesa=True,
            modal=True,
            mouse=True,
            banked_cursor=True,
            screensaver=True,
            center_compass=True,
            defer_map_event_mode=True,
            click_zones=True,
            restore_location=True,
            svga_ui=args.svga_ui or args.menu_scale is not None,
            menu_scale=args.menu_scale,
        )
        with args.destination.open("xb") as output:
            output.write(image)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
