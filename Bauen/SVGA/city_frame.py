"""First framed DOS city. Present the live VGA mask in the original windowed mode."""
from dataclasses import dataclass

@dataclass(frozen=True)
class CityFrame:
    width: int
    height: int
    left: int = 32
    top: int = 2
    right: int = 112
    bottom: int = 63

    @property
    def view(self):
        return self.width-self.left-self.right, self.height-self.top-self.bottom

    @staticmethod
    def pixel_runs(source, target):
        return [(i + 1) * target // source - i * target // source
                for i in range(source)]

    @property
    def rows(self):
        return self.pixel_runs(135, self.view[1])

    @property
    def columns(self):
        width, _ = self.view
        # Keep the original edge pixels doubled. Spread the extra columns
        # across the middle so the flanking art meets the outside mask.
        columns = [2] * 52 + self.pixel_runs(104, width - 208) + [2] * 52
        assert sum(columns) == width and all(count in (2, 3) for count in columns)
        return columns

    def emit_border(self, emit, u32, disp, pc, branch, mark):
        """Recompose the original UI from the bank reserved for VGA drawing."""
        pitch, height = self.width, self.height
        dx, dy = pitch-320, height-200
        emit("60 fc 8b 85")
        disp(0x1750c7, pc)
        emit("8b 00 05")
        u32(pitch*height)
        def copy(sx, sy, w, h, x, y, step=320):
            assert 0 <= sx <= 320-w and 0 <= sy <= 199 and sy*320+sx+(h-1)*step+w <= 64000
            assert 0 <= x <= pitch-w and 0 <= y <= height-h
            emit("be")
            u32(0xa0000+sy*320+sx)
            emit("8d b8")
            u32(y*pitch+x)
            emit("bb")
            u32(h)
            branch("e8", f"border_row_{w}_{step}")
            spans.add((w,step))

        spans = set()
        # These extensions have no counterpart in the VGA mask. Fill them
        # with its darkest stone gray and retain the original trim.
        for x, y, w, h in (
            (0, 156+dy, dx//2, 44),
            (dx//2+320, 156+dy, dx//2, 44),
            (pitch-80, 141, 80, dy-4),
        ):
            emit("8d b8")
            u32(y*pitch+x)
            emit("bb")
            u32(h)
            emit("ba")
            u32(w)
            branch("e8", "fill_frame_background")
        # Keep the original lip below the buttons before the side extension.
        copy(240,0,80,141,240+dx,0)
        # The party candle begins above row 156. Place the lower divider
        # and party strip together so its flame stays on the candle.
        copy(0,150,320,50,dx//2,150+dy)
        # Continue the narrow divider beside the portraits at native scale.
        # The right extension skips the source flame at x 266–269.
        copy(0,150,dx//2,6,0,150+dy)
        copy(100,150,dx//2-8,6,dx//2+320,150+dy)
        copy(312,150,8,6,pitch-8,150+dy)

        # Only the rails above the city and the location text span the
        # entire frame independently of the centered party.
        for sy, y, rows in ((0, 0, 2), (137, 137+dy, 5)):
            emit("be")
            u32(0xa0000+sy*320)
            emit("8d b8")
            u32(y*pitch)
            emit("bb")
            u32(rows)
            branch("e8", "wide_frame_strip")

        # Keep the live location text and its original placement. Extend its
        # solid gray background using a known blank pixel on the source row.
        copy(0,142,316,8,0,142+dy)
        copy(312,142,8,8,pitch-8,142+dy)
        emit("8d b8")
        u32((142+dy)*pitch+316)
        branch("e8", "extend_location_background")

        for x, sx in ((0, 0), (pitch-self.right, 224)):
            emit("be")
            u32(0xa0000+2*320+sx)
            emit("8d b8")
            u32(self.top*pitch+x)
            branch("e8", "double_side")

        emit("61")
        branch("e9","border_ready")
        mark("fill_frame_background")
        emit("50 b0 cf")
        mark("frame_background_row")
        emit("89 d1 f3 aa 81 c7")
        u32(pitch)
        emit("29 d7 4b")
        branch("75", "frame_background_row", short=True)
        emit("58 c3")

        mark("extend_location_background")
        emit("50 a0")
        u32(0xa0000+142*320+319)
        emit("bb 08 00 00 00")
        mark("extend_location_row")
        emit("b9")
        u32(pitch-8-316)
        emit("f3 aa 81 c7")
        u32(8+316)
        emit("4b")
        branch("75", "extend_location_row", short=True)
        emit("58 c3")

        for w,step in sorted(spans):
            mark(f"border_row_{w}_{step}")
            emit("b9")
            u32(w//4)
            emit("f3 a5 81 c6")
            u32((step-w)&0xffffffff)
            emit("81 c7")
            u32(pitch-w)
            emit("4b")
            branch("75",f"border_row_{w}_{step}",short=True)
            emit("c3")
        mark("double_side")
        emit("50 55")
        branch("e8", "side_row_map")
        for count in self.rows:
            emit(f"{count:02x}")
        mark("side_row_map")
        emit("5a bb 87 00 00 00")
        mark("double_side_row")
        emit("0f b6 2a 42")
        mark("repeat_side_row")
        branch("e8", "double_side_scanline")
        emit("4d")
        branch("75", "repeat_side_row", short=True)
        emit("81 c6")
        u32(320)
        emit("4b")
        branch("75", "double_side_row", short=True)
        emit("5d 58 c3")
        mark("double_side_scanline")
        emit("56 b9 10 00 00 00")
        branch("e8", "double_pixels")
        emit("5e 81 c7")
        u32(pitch-32)
        emit("c3")

        mark("double_pixels")
        emit("ac 88 c4 66 ab 49")
        branch("75", "double_pixels", short=True)
        emit("c3")

        mark("wide_frame_strip")
        emit("50 55")
        branch("e8", "frame_strip_map_ready")
        for count in [2] * 16 + self.columns + [2] * 16 + [1] * 80:
            emit(f"{count:02x}")
        mark("frame_strip_map_ready")
        emit("5d")
        mark("frame_strip_row")
        emit("31 d2")
        mark("frame_strip_pixel")
        emit("ac 0f b6 4c 15 00 f3 aa 42 81 fa 40 01 00 00")
        branch("72", "frame_strip_pixel", short=True)
        emit("4b")
        branch("75", "frame_strip_row", short=True)
        emit("5d 58 c3")
        mark("border_ready")

    def emit_scene(self, emit, u32, disp, pc, branch, mark):
        w, h = self.view
        assert w % 4 == 0
        # Write the rectangular city first. EAX becomes the composed page.
        emit("fc 89 c6 05")
        u32(self.width*self.height)
        emit("8d b8")
        u32(self.top*self.width+self.left)
        emit("bb")
        u32(h)
        mark("framed_scanline")
        emit("b9")
        u32(w//4)
        emit("f3 a5 81 c6")
        u32(self.width-w)
        emit("81 c7")
        u32(self.width-w)
        emit("4b")
        branch("75","framed_scanline",short=True)

        # The original call uses d_1c0af0, the 208x135 raster for 0x40005.
        # Draw its actual foreground pixels, including overhangs at the feet.
        # The tables hold output row counts, column offsets and pixel widths.
        emit("60 8d b8")
        u32(self.top*self.width+self.left)
        emit("8b b5")
        disp(0x12249d,pc)
        emit("8b 36 8b 76 05 8b 36")
        branch("e8", "foreground_maps_ready")
        for count in self.rows:
            emit(f"{count:02x}")
        x = 0
        for count in self.columns:
            emit(int(x).to_bytes(2, "little").hex())
            x += count
        for count in self.columns:
            emit(f"{count:02x}")
        mark("foreground_maps_ready")
        emit("5a 8d aa 87 00 00 00 bb 87 00 00 00")
        mark("foreground_row")
        emit("31 c9")
        mark("foreground_pixel")
        emit("ac 84 c0")
        branch("74", "next_foreground_pixel", short=True)
        emit("51 53 57 0f b6 9c 0d")
        u32(208*2)
        emit("0f b7 4c 4d 00 01 cf 0f b6 0a")
        mark("foreground_vertical")
        emit("88 07 88 47 01 80 fb 02")
        branch("74", "foreground_pair", short=True)
        emit("88 47 02")
        mark("foreground_pair")
        emit("81 c7")
        u32(self.width)
        emit("49")
        branch("75", "foreground_vertical", short=True)
        emit("5f 5b 59")
        mark("next_foreground_pixel")
        emit("41 81 f9 d0 00 00 00")
        branch("72", "foreground_pixel", short=True)
        emit("0f b6 0a 42 69 c9")
        u32(self.width)
        emit("01 cf 4b")
        branch("75", "foreground_row", short=True)
        emit("61")

    def mouse_zones(self, zones):
        # Preserve event IDs and order from the original framed control table.
        dx,dy = self.width-320,self.height-200
        view_right = self.width - self.right
        for x,y,r,b,action in zones:
            if action in (-1,0xe0):
                yield x,y,r,b,action
            elif action==0xfe:
                yield 0,0,self.width-1,self.height-1,action
            elif 0xf1<=action<=0xf7:
                yield x+dx//2,y+dy,r+dx//2,b+dy,action
            elif x>=240:
                yield x+dx,y,min(r+dx,self.width-1),b,action
            else:
                yield (x*view_right//224,y*(136+dy)//136,
                       r*view_right//224,b*(136+dy)//136,action)
