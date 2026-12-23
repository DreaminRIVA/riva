"""First framed DOS city. Present the live VGA mask in the original windowed mode."""
from dataclasses import dataclass

@dataclass(frozen=True)
class CityFrame:
    width: int
    height: int
    left: int = 16
    top: int = 2
    right: int = 96
    bottom: int = 63

    @property
    def view(self):
        return self.width-self.left-self.right, self.height-self.top-self.bottom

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

        spans=set()
        # Stone, status message, and intact party strip.
        def stone(x, y, w, h):
            # Repeat strips of the dark divider below the location line.
            for col in range(x, x+w, 40):
                emit("8d b8")
                u32(y*pitch+col)
                emit("bb")
                u32(h)
                branch("e8","stone_strip")
        stone(0,156+dy,dx//2,44)
        stone(dx//2+320,156+dy,dx//2,44)
        stone(pitch-80,137,80,dy)
        copy(240,0,80,137,240+dx,0)
        copy(0,137,160,19,0,137+dy)
        for x in range(160,160+dx,80):
            copy(96,137,80,19,x,137+dy)
        copy(160,137,160,14,160+dx,137+dy)
        copy(20,151,160,5,160+dx,151+dy)
        copy(0,156,320,44,dx//2,156+dy)
        for x in range(0,pitch-80,80):
            copy(60,0,80,2,x,0)
        for x,sx in [(0,0),(224+dx,224)]:
            copy(sx,0,16,94,x,0)
            copy(sx,92,16,dy,x,94,0)
            copy(sx,94,16,43,x,94+dy)
        # The upper drapes overlap the 3D rectangle. Preserve their contours.
        copy(16,2,40,76,16,2)
        copy(200,2,24,76,200+dx,2)
        emit("61")
        branch("e9","border_ready")
        mark("stone_strip")
        # Five eight-pixel samples from the dark stone near the middle of
        # the original divider. Vary both coordinates, not the palette.
        emit("b9 05 00 00 00")
        mark("stone_sample")
        emit("69 d7 35 79 37 1e c1 ea 1a 89 d6 83 e6 0f c1 ea 04 69 d2")
        u32(320)
        emit("01 d6 81 c6")
        u32(0xa0000+152*320+124)
        emit("a5 a5 49")
        branch("75","stone_sample",short=True)
        emit("81 c7")
        u32(pitch-40)
        emit("4b")
        branch("0f 85","stone_strip")
        emit("c3")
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
        mark("border_ready")

    def emit_scene(self, emit, u32, branch, mark):
        # EAX: source page on entry, composed page for the original VBE uploader on exit.
        w,h=self.view
        assert w%4==0
        emit("fc 89 c6 05")
        u32(self.width*self.height)
        emit("8d b8")
        u32(self.top*self.width+self.left)
        # The two values per row are counts of pixels hidden by the curtains.
        # Store only geometry. All pixel values come from the original mask.
        left = [55,51,46,39,31,30,29,28,28,27,26,25,24,23,22,21,20,19,18,16,16]
        right = [203,203,203,203,204,204,205,205,206,207,207,208,209,210,
                 211,213,214,216,217,218,219,219] + [220]*13 + [221,222,223,224]
        rows = (len(right)-1)*2
        branch("e8", "drape_offsets")
        for y in range(rows):
            i, odd = divmod(y,2)
            a = (left[i]+left[i+odd])//2 if i+1 < len(left) else self.left
            b = (right[i]+right[i+odd]+1)//2
            emit(f"{a-self.left:02x} {224-b:02x}")
        mark("drape_offsets")
        emit("5a bb")
        u32(rows)
        mark("drape_row")
        emit("0f b6 0a 01 ce 01 cf f7 d9 81 c1")
        u32(w)
        emit("53 0f b6 5a 01 29 d9 f3 a4 01 de 01 df 5b 83 c2 02")
        emit("81 c6")
        u32(self.width-w)
        emit("81 c7")
        u32(self.width-w)
        emit("4b")
        branch("75","drape_row",short=True)
        emit("bb")
        u32(h-rows)
        mark("framed_scanline")
        emit("b9")
        u32(w//4)
        emit("f3 a5 81 c6")
        u32(self.width-w)
        emit("81 c7")
        u32(self.width-w)
        emit("4b")
        branch("75","framed_scanline",short=True)

    def mouse_zones(self, zones):
        # Preserve event IDs and order from the original framed control table.
        dx,dy = self.width-320,self.height-200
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
                yield (x*(224+dx)//224,y*(136+dy)//136,
                       r*(224+dx)//224,b*(136+dy)//136,action)
