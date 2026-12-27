#!/usr/bin/env python3
"""A lone penguin on night shift at a tiny lighthouse. Stdlib only."""
import math, os, struct, zlib

W = H = 1024

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def px(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i:i+3] = bytes(c)

    def blend_px(self, x, y, c, a):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            for k in range(3):
                self.buf[i+k] = int(self.buf[i+k] * (1-a) + c[k] * a)

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0)), min(W, int(x1))
        row = bytes(c) * max(0, x1-x0)
        for y in range(max(0, int(y0)), min(H, int(y1))):
            i = (y * W + x0) * 3
            self.buf[i:i+len(row)] = row

    def vgrad(self, y0, y1, top, bot):
        for y in range(y0, y1):
            self.rect(0, y, W, y+1, lerp(top, bot, (y-y0)/max(1, y1-y0)))

    def ellipse(self, cx, cy, rx, ry, c, alpha=1.0):
        for y in range(int(cy-ry), int(cy+ry)+1):
            if not (0 <= y < H):
                continue
            t = (y-cy)/ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1-t*t)
            x0, x1 = int(cx-dx), int(cx+dx)
            if alpha >= 1.0:
                self.rect(x0, y, x1+1, y+1, c)
            else:
                for x in range(x0, x1+1):
                    self.blend_px(x, y, c, alpha)

    def circle(self, cx, cy, r, c, alpha=1.0):
        self.ellipse(cx, cy, r, r, c, alpha)

    def polygon(self, pts, c, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys))+1):
            if not (0 <= y < H):
                continue
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y-y1) * (x2-x1) / (y2-y1))
            xs.sort()
            for i in range(0, len(xs)-1, 2):
                if alpha >= 1.0:
                    self.rect(int(xs[i]), y, int(xs[i+1])+1, y+1, c)
                else:
                    for x in range(int(xs[i]), int(xs[i+1])+1):
                        self.blend_px(x, y, c, alpha)

    def line(self, x1, y1, x2, y2, w, c, alpha=1.0):
        steps = max(2, int(math.hypot(x2-x1, y2-y1)))
        for s in range(steps+1):
            t = s/steps
            self.circle(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, c, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
        steps = 60
        prev = None
        for s in range(steps+1):
            a = a0 + (a1-a0)*s/steps
            p = (cx+rx*math.cos(a), cy+ry*math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], w, c, alpha)
            prev = p


def boat(cv, cx, cy, s, hull, sail):
    # mast + sail with a sleepy closed eye
    cv.line(cx, cy-95*s, cx, cy+5*s, 7*s, (90, 60, 40))
    cv.polygon([(cx+6*s, cy-92*s), (cx+6*s, cy-8*s), (cx+72*s, cy-8*s)], sail)
    cv.polygon([(cx-6*s, cy-80*s), (cx-6*s, cy-8*s), (cx-52*s, cy-8*s)], lerp(sail, (180,190,210), .45))
    cv.arc(cx+34*s, cy-42*s, 16*s, 10*s, math.radians(15), math.radians(165), 5*s, (70,80,100))
    # hull
    cv.polygon([(cx-78*s, cy), (cx+82*s, cy), (cx+52*s, cy+38*s), (cx-46*s, cy+38*s)], hull)
    cv.rect(cx-78*s, cy-6*s, cx+82*s, cy+4*s, lerp(hull, (255,255,255), .25))
    # wake
    cv.arc(cx, cy+52*s, 70*s, 12*s, math.radians(10), math.radians(170), 5*s, (150,200,220), .55)


def draw():
    cv = Canvas()
    # sky + sea
    cv.vgrad(0, 660, (8, 22, 52), (32, 66, 102))
    cv.vgrad(660, H, (20, 72, 92), (10, 38, 60))

    # stars (deterministic)
    seed = 12345
    for _ in range(170):
        seed = (seed * 1103515245 + 12345) % (2**31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2**31)
        y = seed % 600
        r = 2 if seed % 5 else 4
        cv.circle(x, y, r, (255, 244, 200), .9)

    # crescent moon, top right
    cv.circle(885, 125, 62, (255, 238, 175))
    cv.circle(915, 105, 54, (13, 32, 66))

    # sea waves
    for i, y in enumerate(range(700, 1010, 46)):
        for x in range(-40 + (i % 2)*70, W, 170):
            cv.arc(x+60, y, 58, 15, math.radians(195), math.radians(345), 6, (140, 195, 220), .45)

    # rocky island
    cv.ellipse(500, 790, 470, 120, (43, 52, 68))
    cv.ellipse(500, 760, 430, 105, (58, 68, 86))
    for (x, y, rx, ry) in [(150,790,90,42),(330,815,110,46),(560,820,120,48),(790,800,105,44),(930,785,80,38)]:
        cv.ellipse(x, y, rx, ry, (38, 46, 62))
    cv.ellipse(500, 735, 400, 78, (74, 86, 104))

    # ---- lighthouse (left) ----
    # beam first (behind tower top, over sea to the left)
    cv.polygon([(272, 238), (0, 560), (0, 910)], (255, 220, 130), .24)
    cv.polygon([(272, 238), (0, 660), (0, 840)], (255, 232, 160), .26)
    # tower: tapered, red/white stripes via stacked trapezoids
    stripes = [(255, 246, 232), (214, 64, 62)]
    top_y, bot_y, bands = 300, 740, 6
    for i in range(bands):
        y0 = top_y + (bot_y-top_y)*i//bands
        y1 = top_y + (bot_y-top_y)*(i+1)//bands
        def half(y): return 52 + (y-top_y)*(34/(bot_y-top_y))
        cv.polygon([(272-half(y0), y0), (272+half(y0), y0),
                    (272+half(y1), y1), (272-half(y1), y1)], stripes[i % 2])
    # door + window
    cv.ellipse(272, 690, 26, 40, (70, 42, 34))
    cv.rect(246, 650, 298, 735, (70, 42, 34))
    cv.circle(272, 470, 17, (255, 214, 110))
    cv.arc(272, 470, 17, 17, 0, math.tau, 5, (90, 60, 40))
    # gallery + lamp room + roof
    cv.rect(198, 282, 346, 306, (52, 58, 74))
    cv.rect(222, 206, 322, 284, (255, 205, 92))
    cv.rect(222, 206, 238, 284, (52, 58, 74))
    cv.rect(306, 206, 322, 284, (52, 58, 74))
    cv.rect(264, 206, 280, 284, (52, 58, 74))
    cv.circle(272, 245, 30, (255, 240, 180))
    cv.polygon([(205, 208), (339, 208), (272, 128)], (190, 48, 52))
    cv.circle(272, 124, 11, (255, 205, 92))

    # ---- big penguin (right foreground) ----
    # feet
    cv.ellipse(610, 905, 62, 24, (242, 140, 48))
    cv.ellipse(782, 905, 62, 24, (242, 140, 48))
    # far flipper (right, waving-ish / holding mug side)
    cv.ellipse(872, 640, 42, 130, (30, 42, 60))
    # body
    cv.ellipse(696, 640, 196, 268, (34, 48, 68))
    cv.ellipse(696, 675, 138, 198, (255, 250, 240))
    # near flipper reaching toward lantern (left)
    cv.line(560, 600, 462, 690, 74, (30, 42, 60))
    cv.circle(462, 690, 38, (30, 42, 60))
    # face patch
    cv.ellipse(696, 452, 128, 112, (255, 250, 240))
    # sleepy-but-determined eyes: heavy lids + pupils looking left to lamp
    for ex in (646, 746):
        cv.circle(ex, 448, 27, (255, 255, 255))
        cv.circle(ex-8, 454, 13, (22, 26, 36))
        cv.circle(ex-12, 449, 4, (255, 255, 255))
        cv.arc(ex, 440, 30, 22, math.radians(180), math.radians(360), 13, (34, 48, 68))
        cv.line(ex-30, 442, ex+30, 442, 7, (22, 26, 36))
    # determined brows angled in
    cv.line(612, 408, 668, 424, 11, (22, 26, 36))
    cv.line(780, 408, 724, 424, 11, (22, 26, 36))
    # beak + rosy cheeks
    cv.polygon([(664, 486), (728, 486), (696, 528)], (245, 150, 50))
    cv.ellipse(592, 505, 34, 22, (248, 150, 150), .85)
    cv.ellipse(800, 505, 34, 22, (248, 150, 150), .85)
    # nightcap: droopy teal cap + pompom
    cv.arc(696, 392, 140, 92, math.radians(180), math.radians(360), 58, (38, 150, 152))
    cv.polygon([(792, 330), (905, 300), (862, 408), (790, 392)], (38, 150, 152))
    cv.circle(902, 302, 34, (255, 214, 110))
    cv.ellipse(696, 388, 148, 26, (28, 118, 122))
    # scarf: wrap + hanging tail with stripes
    cv.ellipse(696, 556, 150, 42, (214, 64, 62))
    cv.polygon([(790, 575), (852, 575), (838, 745), (778, 730)], (214, 64, 62))
    for yy in (625, 665, 705):
        cv.line(786, yy, 846, yy-8, 13, (255, 214, 110))
    for fx in range(782, 840, 14):
        cv.line(fx, 738, fx-3, 772, 7, (214, 64, 62))

    # lantern in near flipper: warm glow, the gag of keeping light lit
    cv.circle(438, 742, 92, (255, 205, 110), .30)
    cv.circle(438, 742, 58, (255, 220, 140), .35)
    cv.line(462, 692, 438, 700, 9, (70, 50, 36))
    cv.rect(404, 700, 472, 716, (70, 50, 36))
    cv.rect(410, 716, 466, 786, (255, 214, 110))
    cv.circle(438, 751, 22, (255, 246, 200))
    cv.rect(404, 786, 472, 800, (70, 50, 36))
    cv.rect(410, 716, 420, 786, (70, 50, 36))
    cv.rect(456, 716, 466, 786, (70, 50, 36))

    # mug of something warm at feet + steam curls
    cv.rect(838, 852, 902, 908, (214, 64, 62))
    cv.arc(912, 880, 22, 24, math.radians(-80), math.radians(80), 10, (214, 64, 62))
    for sx in (856, 884):
        cv.line(sx, 845, sx-8, 825, 7, (230, 240, 250), .85)
        cv.line(sx-8, 825, sx+6, 805, 7, (230, 240, 250), .85)

    # beam reflection shimmering on the water under the lamp side
    for i, yy in enumerate(range(845, 985, 28)):
        wdt = 130 - i * 14
        cv.line(120 - wdt // 2, yy, 120 + wdt // 2, yy, 9, (255, 220, 140), .35)
    # a gull asleep on a rock, head tucked — everyone sleeps but the penguin
    cv.ellipse(118, 718, 42, 25, (240, 244, 250))
    cv.circle(150, 704, 18, (240, 244, 250))
    cv.polygon([(165, 704), (188, 710), (165, 716)], (245, 150, 50))
    cv.arc(150, 702, 10, 7, math.radians(15), math.radians(165), 5, (70, 80, 100))
    cv.arc(114, 716, 27, 14, math.radians(200), math.radians(340), 6, (180, 195, 215))

    # sleepy boats in the beam / foreground sea
    boat(cv, 128, 880, 0.92, (150, 84, 52), (255, 248, 232))
    boat(cv, 392, 935, 0.78, (64, 110, 140), (240, 246, 255))
    boat(cv, 925, 945, 0.66, (120, 70, 110), (255, 240, 220))

    # warm pool of light on island between lamp and penguin
    cv.ellipse(470, 760, 210, 44, (255, 214, 130), .18)
    # golden rim light down the penguin's lamp side + extra lamp halo
    cv.arc(696, 640, 192, 264, math.radians(150), math.radians(215), 9, (255, 205, 110), .45)
    # sparkles where the beam meets the boats
    for (sx, sy) in [(215, 815), (330, 855)]:
        cv.line(sx-11, sy, sx+11, sy, 5, (255, 240, 190), .9)
        cv.line(sx, sy-11, sx, sy+11, 5, (255, 240, 190), .9)
    return cv


def encode_png(cv):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += cv.buf[y*stride:(y+1)*stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def render_png_bytes():
    return encode_png(draw())


def main():
    data = render_png_bytes()
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as f:
            f.write(data)
    except OSError:
        pass
    try:
        with open("entry.png", "wb") as f:
            f.write(data)
    except OSError:
        pass


if __name__ == "__main__":
    main()
