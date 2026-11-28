"""Bespoke editorial illustrations (vector-drawn with Pillow, 4x internal supersampling)."""
from __future__ import annotations

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import news_data as nd
from world_map import font


class Art:
    """Logical-coordinate drawing surface; rendered at s*ss px per unit, returned at s."""

    def __init__(self, w: float, h: float, s: int = nd.SCALE, ss: int = 2, bg=(0, 0, 0)):
        self.w, self.h, self.s = w, h, s
        self.k = s * ss
        self.img = Image.new("RGBA", (round(w * self.k), round(h * self.k)), bg + (255,))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def P(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def B(self, box):
        return [v * self.k for v in box]

    def poly(self, pts, fill, outline=None, width=1.0):
        self.d.polygon(self.P(pts), fill=fill, outline=outline,
                       width=max(1, round(width * self.k)) if outline else 0)

    def rect(self, box, fill, outline=None, width=1.0, r=0.0):
        if r:
            self.d.rounded_rectangle(self.B(box), radius=r * self.k, fill=fill, outline=outline,
                                     width=round(width * self.k) if outline else 0)
        else:
            self.d.rectangle(self.B(box), fill=fill, outline=outline,
                             width=round(width * self.k) if outline else 0)

    def ellipse(self, box, fill=None, outline=None, width=1.0):
        self.d.ellipse(self.B(box), fill=fill, outline=outline,
                       width=round(width * self.k) if outline else 0)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1.0):
        self.ellipse((cx - r, cy - r, cx + r, cy + r), fill, outline, width)

    def line(self, pts, fill, width=1.0):
        self.d.line(self.P(pts), fill=fill, width=max(1, round(width * self.k)), joint="curve")

    def arc(self, box, start, end, fill, width=1.0):
        self.d.arc(self.B(box), start, end, fill=fill, width=max(1, round(width * self.k)))

    def text(self, xy, txt, key, size, fill, anchor="mm"):
        f = font(key, size * self.k)
        bb = self.d.textbbox(self.P([xy])[0], txt, font=f, anchor=anchor)
        assert bb[0] >= 0 and bb[1] >= 0 and bb[2] <= self.img.width and bb[3] <= self.img.height, \
            f"art text clipped: {txt!r}"
        self.d.text(self.P([xy])[0], txt, font=f, fill=fill, anchor=anchor)

    def caption(self, box, lines, fill, r=2.0):
        self.rect(box, fill, r=r)
        for xy, txt, key, size, col, anchor in lines:
            self.text(xy, txt, key, size, col, anchor)

    def text_w(self, txt, key, size):
        f = font(key, size * self.k)
        return self.d.textlength(txt, font=f) / self.k

    def vgrad(self, box, stops):
        """stops: list of (t in 0..1, rgb)."""
        x0, y0, x1, y1 = [round(v) for v in self.B(box)]
        hgt = max(1, y1 - y0)
        t = np.linspace(0, 1, hgt)
        ts = [p for p, _ in stops]
        cols = np.stack([np.interp(t, ts, [c[i] for _, c in stops]) for i in range(3)], axis=1)
        arr = np.repeat(cols[:, None, :], x1 - x0, axis=1).astype(np.uint8)
        self.img.paste(Image.fromarray(arr, "RGB"), (x0, y0))

    def glow(self, cx, cy, r, color, alpha=200, blur=None):
        layer = Image.new("RGBA", self.img.size, color + (0,))
        ImageDraw.Draw(layer).ellipse(self.B((cx - r, cy - r, cx + r, cy + r)), fill=color + (alpha,))
        layer = layer.filter(ImageFilter.GaussianBlur((blur or r * 0.6) * self.k))
        self.img.alpha_composite(layer)

    def blur_shape(self, draw_fn, blur):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        saved = self.d
        self.d = ImageDraw.Draw(layer, "RGBA")
        draw_fn()
        self.d = saved
        self.img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * self.k)))

    def done(self) -> Image.Image:
        out = self.img.resize((round(self.w * self.s), round(self.h * self.s)), Image.Resampling.LANCZOS)
        return out.convert("RGB")


def _wave_rows(a: Art, x0, x1, y0, y1, color, seed=0, phase_step=0.9):
    y, i = y0, 0
    while y < y1:
        gap = 2.2 + (y - y0) * 0.09
        amp = 0.5 + (y - y0) * 0.035
        pts = [(x, y + amp * math.sin(x * (0.11 - (y - y0) * 0.0007) + i * phase_step + seed))
               for x in np.arange(x0, x1 + 2, 2)]
        alpha = 70 + int(min(90, (y - y0) * 1.6))
        a.line(pts, color + (alpha,), width=0.55 + (y - y0) * 0.012)
        y += gap
        i += 1


# ------------------------------------------------------------------ 1 Falklands hero
def hero_falklands(w=556, h=190, s=nd.SCALE):
    a = Art(w, h, s)
    hz = 120
    a.vgrad((0, 0, w, hz), [(0, (16, 26, 54)), (0.45, (52, 58, 104)), (0.8, (178, 104, 92)),
                            (1, (238, 166, 98))])
    for sx, sy in [(30, 14), (80, 30), (125, 10), (300, 22), (360, 12), (395, 34), (250, 8), (540, 20)]:
        a.circle(sx, sy, 0.7, (255, 248, 230, 200))
    a.glow(214, hz, 70, (255, 176, 96), alpha=170)
    a.glow(214, hz - 2, 16, (255, 226, 170), alpha=255, blur=6)
    a.vgrad((0, hz, w, h), [(0, (34, 94, 142)), (0.35, (18, 66, 112)), (1, (8, 36, 70))])
    hills = [(318, hz), (336, hz - 6), (356, hz - 10), (380, hz - 8), (404, hz - 15), (430, hz - 11),
             (452, hz - 14), (478, hz - 9), (506, hz - 12), (530, hz - 7), (556, hz - 9), (556, hz + 1),
             (318, hz + 1)]
    a.poly(hills, (24, 30, 48))
    a.poly([(250, hz), (262, hz - 4), (276, hz - 5), (290, hz - 2), (300, hz), (300, hz + 1), (250, hz + 1)],
           (30, 36, 56))
    a.blur_shape(lambda: a.poly([(170, hz + 3), (258, hz + 3), (240, h), (190, h)], (255, 196, 120, 70)), 4)
    for i, y in enumerate(range(hz + 4, h - 4, 5)):
        span = 14 + (y - hz) * 0.5
        for j in range(3):
            x = 214 + math.sin(i * 1.7 + j * 2.3) * span
            a.line([(x - 3 - j, y), (x + 3 + j, y)], (255, 214, 160, 150), width=0.9)
    _wave_rows(a, 0, w, hz + 3, h, (150, 196, 228))
    for fx, fy in [(40, 170), (96, 182), (300, 176), (380, 164), (470, 184), (520, 160), (330, 150)]:
        a.line([(fx, fy), (fx + 8, fy - 1.2), (fx + 14, fy)], (236, 246, 252, 180), width=1)

    steel, edge = (28, 34, 48), (96, 106, 126)
    legs = [(150, 160), (172, 166), (256, 166), (278, 160)]
    for top_x, bx in zip([152, 174, 254, 276], [148, 170, 258, 280]):
        a.poly([(top_x - 3, 104), (top_x + 3, 104), (bx + 4, 162), (bx - 4, 162)], steel)
        a.line([(bx, 162), (bx + 1, 176)], (8, 22, 44, 160), width=6)
    for y0_, y1_ in [(112, 132), (132, 152)]:
        a.line([(152, y0_), (174, y1_)], steel, width=1.6)
        a.line([(174, y0_), (152, y1_)], steel, width=1.6)
        a.line([(254, y0_), (276, y1_)], steel, width=1.6)
        a.line([(276, y0_), (254, y1_)], steel, width=1.6)
    a.rect((168, 120, 260, 124), steel)
    for x in (148, 170, 258, 280):
        a.line([(x - 6, 158), (x + 6, 158)], (230, 242, 250, 200), width=1.2)
    a.rect((136, 94, 292, 105), steel)
    a.line([(136, 94), (292, 94)], edge, width=1)
    a.rect((142, 80, 182, 94), (36, 44, 62))
    a.rect((246, 76, 284, 94), (36, 44, 62))
    a.rect((260, 66, 280, 76), (42, 50, 70))
    for wx in range(146, 180, 7):
        a.rect((wx, 85, wx + 3, 88), (255, 214, 140))
    for wx in range(250, 282, 7):
        a.rect((wx, 82, wx + 3, 85), (255, 214, 140))
    a.poly([(205, 94), (213, 28), (215, 28), (223, 94)], None, outline=steel, width=2)
    for y in range(34, 94, 8):
        f = (y - 28) / 66
        a.line([(213 - 8 * f, y), (215 + 8 * f, y + 7)], steel, width=1)
        a.line([(215 + 8 * f, y), (213 - 8 * f, y + 7)], steel, width=1)
    a.line([(282, 66), (330, 44)], steel, width=2.2)
    a.line([(330, 44), (330, 64)], steel, width=0.8)
    a.rect((326, 64, 334, 68), steel)
    a.line([(140, 96), (100, 70)], steel, width=2.2)
    a.glow(98, 66, 18, (255, 150, 60), alpha=200)
    a.poly([(94, 70), (98, 52), (101, 61), (104, 56), (103, 70)], (255, 196, 90))
    a.poly([(97, 69), (99, 59), (102, 69)], (255, 244, 200))
    a.glow(214, 26, 7, (255, 60, 50), alpha=255, blur=3)
    a.circle(214, 26, 1.6, (255, 220, 210))
    a.rect((182, 107, 246, 121), (255, 253, 249), outline=(184, 116, 20), width=1, r=1.5)
    a.text((214, 114.2), "SEA LION", "sans_b", 8.4, (23, 29, 38))
    a.caption((358, 123, 516, 156), [
        ((437, 133), "FALKLAND ISLANDS (MALVINAS)", "sans_b", 10, (238, 244, 250), "mm"),
        ((437, 147), "SOUTH ATLANTIC \u00b7 NORTH OF THE ISLANDS", "cond", 8.6, (196, 218, 236), "mm"),
    ], (8, 20, 40, 196), r=4)

    cx, cy, r = 466, 54, 42
    a.glow(cx, cy, r + 6, (255, 210, 120), alpha=70, blur=8)
    a.circle(cx, cy, r, (14, 22, 40, 245), outline=(214, 160, 52), width=2.6)
    a.circle(cx, cy, r - 5, None, outline=(214, 160, 52, 170), width=0.8)
    a.line([(cx, cy - 31), (cx, cy - 20)], (232, 190, 96), width=1.2)
    a.line([(cx - 12, cy - 27), (cx + 12, cy - 27)], (232, 190, 96), width=1.2)
    for sx in (cx - 12, cx + 12):
        a.arc((sx - 5, cy - 27, sx + 5, cy - 19), 0, 180, (232, 190, 96), width=1.1)
    a.text((cx, cy - 11), "ITLOS", "sans_b", 9.5, (240, 200, 110))
    a.text((cx, cy + 7), "18\u20133", "serif_b", 22, (255, 255, 255))
    bw = 92
    a.poly([(cx - bw / 2 - 7, cy + 24), (cx - bw / 2, cy + 31), (cx - bw / 2 - 7, cy + 38),
            (cx + bw / 2 + 7, cy + 38), (cx + bw / 2, cy + 31), (cx + bw / 2 + 7, cy + 24)], (185, 28, 28))
    a.text((cx, cy + 31), "REJECTED", "sans_b", 9.5, (255, 255, 255))
    return a.done()


# ------------------------------------------------------------------ 2 Taiwan
def taiwan_vote(w=142, h=135, s=nd.SCALE):
    a = Art(w, h, s)
    a.vgrad((0, 0, w, 112), [(0, (18, 32, 64)), (0.6, (60, 70, 120)), (1, (204, 126, 104))])
    a.glow(100, 112, 30, (255, 170, 120), alpha=120)
    cx = 44
    a.poly([(cx - 0.6, 6), (cx + 0.6, 6), (cx + 1.6, 22), (cx - 1.6, 22)], (22, 30, 50))
    a.rect((cx - 4, 22, cx + 4, 28), (22, 30, 50))
    y = 28
    for _ in range(8):
        a.poly([(cx - 7, y), (cx + 7, y), (cx + 9.5, y + 7), (cx - 9.5, y + 7)], (24, 32, 54))
        a.line([(cx - 9.5, y + 7), (cx + 9.5, y + 7)], (110, 130, 170), width=0.6)
        a.rect((cx - 1.2, y + 2, cx + 1.2, y + 5), (255, 214, 150, 200))
        y += 7
    a.poly([(cx - 9, y), (cx + 9, y), (cx + 12, 112), (cx - 12, 112)], (24, 32, 54))
    a.glow(cx, 6, 3, (255, 90, 80), alpha=255, blur=1.5)
    blds = [(0, 92, 14), (14, 100, 10), (60, 96, 12), (72, 88, 10), (82, 98, 14), (96, 90, 9),
            (105, 94, 16), (121, 86, 10), (131, 96, 11)]
    for x0, top, bw in blds:
        a.rect((x0, top, x0 + bw, 113), (30, 38, 62))
        for wy in range(top + 4, 110, 6):
            for wx in range(x0 + 2, x0 + bw - 2, 4):
                if (wx * 7 + wy * 3) % 5 < 2:
                    a.rect((wx, wy, wx + 1.4, wy + 2), (255, 210, 140, 220))
    a.rect((0, 112, w, h), (255, 253, 249))
    bx0, by0, bx1, by1 = 80, 64, 132, 106
    a.poly([(bx0, by0), (bx1, by0), (bx1 - 4, by0 - 6), (bx0 + 4, by0 - 6)], (226, 222, 214))
    a.rect((bx0, by0, bx1, by1), (250, 248, 242), outline=(60, 70, 90), width=0.8)
    a.rect((bx0, by0 + 14, bx1, by0 + 26), nd.TEAL)
    a.text(((bx0 + bx1) / 2, by0 + 20.3), "VOTE", "sans_b", 8, (255, 255, 255))
    a.rect((97, by0 - 4.5, 115, by0 - 2.5), (40, 46, 60))
    a.poly([(99, by0 - 3.5), (113, by0 - 3.5), (116, by0 - 26), (101, by0 - 27)], (255, 255, 255),
           outline=(120, 120, 130), width=0.5)
    a.line([(104, by0 - 15), (107, by0 - 11), (113, by0 - 21)], nd.CRIMSON, width=1.6)
    a.text((8, 10), "TAIPEI", "sans_b", 8.5, (255, 255, 255), anchor="lm")
    kmt = 0.54
    x0, x1 = 4, w - 4
    xs = x0 + (x1 - x0) * kmt
    a.rect((x0, 116, xs, 131), (24, 70, 160))
    a.rect((xs, 116, x1, 131), (28, 128, 66))
    a.line([(xs, 114), (xs, 133)], (255, 255, 255), width=1.2)
    a.text((x0 + 4, 123.6), "KMT WINS", "sans_b", 8, (255, 255, 255), anchor="lm")
    a.text((x1 - 4, 123.6), "DPP", "sans_b", 8, (255, 255, 255), anchor="rm")
    return a.done()


# ------------------------------------------------------------------ 3 Myanmar
def myanmar_strikes(w=142, h=135, s=nd.SCALE):
    a = Art(w, h, s)
    a.vgrad((0, 0, w, h), [(0, (40, 36, 62)), (0.55, (120, 78, 86)), (0.78, (206, 128, 86)),
                           (1, (206, 128, 86))])
    a.blur_shape(lambda: [a.circle(96 + i * 2, 66 - i * 9, 7 + i * 2.6, (70, 64, 72, 150)) for i in range(6)], 3)
    a.glow(96, 82, 12, (255, 140, 60), alpha=170, blur=6)
    a.poly([(0, 84), (20, 76), (44, 80), (70, 72), (96, 78), (122, 70), (142, 76), (142, h), (0, h)],
           (78, 58, 84))
    a.poly([(0, 98), (30, 92), (60, 96), (90, 90), (120, 95), (142, 92), (142, h), (0, h)], (46, 36, 58))
    sc = (24, 20, 34)
    a.rect((24, 78, 84, 104), sc)
    a.poly([(20, 80), (54, 62), (88, 80)], sc)
    a.line([(54, 62), (54, 48)], sc, width=1)
    a.poly([(54, 48), (64, 51), (54, 54)], sc)
    for wx in range(30, 80, 10):
        a.rect((wx, 86, wx + 5, 92), (230, 160, 100, 150))
    a.rect((50, 94, 58, 104), (60, 44, 60))
    a.poly([(0, 104), (142, 104), (142, h), (0, h)], (24, 20, 34))
    jx, jy = 34, 24
    a.poly([(jx - 14, jy + 1), (jx + 10, jy - 1), (jx + 14, jy), (jx + 10, jy + 1.5)], (20, 18, 30))
    a.poly([(jx - 2, jy), (jx - 10, jy + 8), (jx - 6, jy + 8), (jx + 4, jy + 0.5)], (20, 18, 30))
    a.poly([(jx - 2, jy), (jx - 9, jy - 6), (jx - 6, jy - 6), (jx + 3, jy - 0.5)], (20, 18, 30))
    tx, ty = 116, 26
    a.glow(tx, ty, 14, (255, 70, 50), alpha=150, blur=6)
    a.poly([(tx, ty - 12), (tx + 12, ty + 9), (tx - 12, ty + 9)], (185, 28, 28),
           outline=(255, 255, 255), width=1.2)
    a.text((tx, ty + 2), "!", "sans_b", 13, (255, 255, 255))
    a.text((w / 2, 120), "MAGWAY \u00b7 MOE BYE", "sans_b", 9, (250, 236, 224))
    return a.done()


# ------------------------------------------------------------------ 4 OpenAI v Apple
def openai_apple(w=304, h=112, s=nd.SCALE):
    a = Art(w, h, s)
    a.vgrad((0, 0, w, h), [(0, (244, 240, 234)), (1, (222, 214, 204))])
    stone, shade = (196, 186, 172), (160, 148, 132)
    a.poly([(4, 22), (152, 4), (300, 22)], stone, outline=shade, width=0.8)
    a.rect((4, 22, 300, 29), stone)
    a.line([(4, 29), (300, 29)], shade, width=0.8)
    for px in (14, 36, 268, 290):
        a.rect((px - 6, 29, px + 6, 31.5), shade)
        a.rect((px - 4.5, 31.5, px + 4.5, 92), (214, 206, 192))
        for fx in (-2.5, 0, 2.5):
            a.line([(px + fx, 33), (px + fx, 90)], (182, 170, 154), width=0.5)
        a.rect((px - 6, 90, px + 6, 93), shade)
    a.rect((0, 93, w, 97), (186, 176, 160))
    a.rect((0, 97, w, 101), (172, 160, 144))
    ncx, ncy = 106, 54
    a.glow(ncx, ncy, 30, (60, 200, 200), alpha=120, blur=10)
    a.circle(ncx, ncy, 24, (16, 40, 52), outline=(60, 190, 190), width=1.2)
    nodes = [(ncx + 15 * math.cos(t), ncy + 15 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
    for i, p in enumerate(nodes):
        a.line([p, (ncx, ncy)], (120, 230, 230, 200), width=0.7)
        a.line([p, nodes[(i + 2) % 6]], (120, 230, 230, 120), width=0.5)
        a.line([p, nodes[(i + 1) % 6]], (120, 230, 230, 220), width=0.7)
    for p in nodes:
        a.circle(*p, 2.4, (190, 255, 250))
    a.circle(ncx, ncy, 3.2, (255, 255, 255))
    a.text((ncx, 84), "OPENAI", "sans_b", 8.6, nd.INK)
    a.text((152, 54), "VS", "serif_b", 15, nd.CRIMSON)
    a.rect((172, 40, 226, 72), (196, 200, 208), outline=(120, 126, 138), width=0.8, r=2.5)
    a.rect((175, 43, 223, 69), (226, 230, 236), r=1.5)
    a.poly([(166, 72), (232, 72), (236, 77), (162, 77)], (176, 180, 190))
    a.rect((206, 34, 224, 66), (210, 214, 222), outline=(110, 116, 128), width=0.9, r=3)
    a.rect((208, 37, 222, 63), (238, 241, 246), r=1.5)
    a.line([(209, 40), (215, 37)], (255, 255, 255, 220), width=0.8)
    a.text((199, 84), "APPLE", "sans_b", 8.6, nd.INK)
    rw = 112
    a.poly([(152 - rw / 2 - 8, 92), (152 - rw / 2, 99), (152 - rw / 2 - 8, 106), (152 + rw / 2 + 8, 106),
            (152 + rw / 2, 99), (152 + rw / 2 + 8, 92)], nd.CRIMSON)
    a.text((152, 99), "COUNTERSUIT", "sans_b", 9, (255, 255, 255))
    return a.done()


def _rot_arrows(a: Art, cx, cy, half, col):
    a.line([(cx - half, cy - 3), (cx + half - 2, cy - 3)], col, width=1.4)
    a.poly([(cx + half, cy - 3), (cx + half - 4, cy - 5.8), (cx + half - 4, cy - 0.2)], col)
    a.line([(cx + half, cy + 3), (cx - half + 2, cy + 3)], col, width=1.4)
    a.poly([(cx - half, cy + 3), (cx - half + 4, cy + 0.2), (cx - half + 4, cy + 5.8)], col)


# ------------------------------------------------------------------ 5 Gaza / Israel
def gaza_israel(w=304, h=112, s=nd.SCALE):
    a = Art(w, h, s)
    a.vgrad((0, 0, 152, h), [(0, (238, 228, 216)), (1, (226, 210, 190))])
    for r_, al in ((34, 90), (26, 140), (18, 200)):
        a.arc((76 - r_, 54 - r_, 76 + r_, 54 + r_), 220, 320, nd.CRIMSON + (al,), width=1.6)
    a.poly([(0, 94), (152, 90), (152, h), (0, h)], (210, 190, 162))
    a.rect((30, 52, 122, 96), (252, 252, 250), outline=(150, 150, 150), width=0.6)
    a.rect((28, 49, 124, 53), (224, 224, 222))
    for wx in (38, 52, 92, 106):
        a.rect((wx, 62, wx + 8, 70), (150, 184, 210))
    a.rect((70, 80, 82, 96), (110, 120, 132))
    a.circle(76, 66, 9, (255, 255, 255), outline=nd.CRIMSON, width=1.2)
    a.rect((73, 60, 79, 72), nd.CRIMSON)
    a.rect((70, 63, 82, 69), nd.CRIMSON)
    a.rect((112, 34, 113, 49), (90, 90, 90))
    a.rect((113, 34, 122, 40), (30, 140, 80))
    a.caption((0, 97, 152, h), [((10, 104.5), "GAZA \u00b7 2 MSF STAFF KILLED", "sans_b", 8,
                                 (255, 255, 255), "lm")], (34, 42, 54, 220), r=0)
    a.vgrad((152, 0, w, h), [(0, (20, 38, 76)), (1, (44, 70, 116))])
    a.rect((166, 74, 290, 96), (214, 208, 196))
    a.rect((162, 70, 294, 75), (232, 226, 214))
    for px in range(170, 290, 7):
        a.rect((px, 76, px + 2.6, 95), (176, 168, 152))
    a.rect((160, 96, 296, 99), (190, 184, 170))
    a.poly([(220, 84), (236, 84), (233, 104), (223, 104)], (90, 60, 40))
    a.rect((217, 81, 239, 85), (120, 84, 56))
    a.poly([(152, 99), (w, 99), (w, h), (152, h)], (30, 44, 70))
    cy = 30
    ew, nw = a.text_w("EISENKOT", "sans_b", 8.2), a.text_w("NETANYAHU", "sans_b", 8.2)
    total = ew + 6 + 22 + 6 + nw
    x = 228 - total / 2
    a.text((x, cy), "EISENKOT", "sans_b", 8.2, (255, 255, 255), anchor="lm")
    _rot_arrows(a, x + ew + 6 + 11, cy, 11, (240, 196, 100))
    a.text((x + ew + 6 + 22 + 6, cy), "NETANYAHU", "sans_b", 8.2, (255, 255, 255), anchor="lm")
    a.text((228, 46), "ROTATION OFFER \u00b7 PM FIRST", "cond", 7.4, (240, 196, 100))
    a.text((228, 61), "KNESSET", "sans_b", 6.8, (190, 204, 226))
    a.line([(152, 0), (152, h)], (255, 255, 255), width=1.5)
    return a.done()


# ------------------------------------------------------------------ 6 Ukraine / Russia
def ukraine_russia(w=304, h=112, s=nd.SCALE):
    a = Art(w, h, s)
    a.vgrad((0, 0, w, h), [(0, (186, 198, 214)), (1, (230, 234, 240))])
    a.poly([(0, 86), (40, 82), (90, 88), (140, 83), (170, 86), (170, h), (0, h)], (246, 248, 252))
    a.poly([(0, 96), (60, 92), (120, 98), (170, 94), (170, h), (0, h)], (236, 240, 247))
    tx, steel = 62, (52, 58, 70)
    a.line([(tx - 14, 92), (tx - 3, 12)], steel, width=1.4)
    a.line([(tx + 14, 92), (tx + 3, 12)], steel, width=1.4)
    for y in range(18, 92, 9):
        f = (y - 12) / 80
        lx, rx = tx - 3 - 11 * f, tx + 3 + 11 * f
        f2 = (y + 9 - 12) / 80
        a.line([(lx, y), (tx + 3 + 11 * f2, y + 9)], steel, width=0.7)
        a.line([(rx, y), (tx - 3 - 11 * f2, y + 9)], steel, width=0.7)
    for y, span in ((24, 26), (40, 20)):
        a.line([(tx - span, y), (tx + span, y)], steel, width=1.6)
        for ex in (tx - span, tx + span):
            a.line([(ex, y), (ex, y + 4)], steel, width=0.8)
    a.line([(tx - 26, 28), (20, 34), (0, 36)], (60, 64, 76), width=0.7)
    a.line([(tx - 20, 44), (20, 50), (0, 52)], (60, 64, 76), width=0.7)
    a.line([(tx + 20, 44), (110, 52), (150, 50)], (60, 64, 76), width=0.7)
    a.line([(tx + 26, 28), (96, 46), (100, 70)], (60, 64, 76), width=0.7)
    a.glow(tx + 26, 28, 16, (255, 160, 40), alpha=220, blur=6)
    a.line([(tx + 26, 28), (tx + 30, 22), (tx + 27, 19), (tx + 33, 12)], (255, 236, 170), width=1.2)
    a.line([(tx + 26, 28), (tx + 34, 30), (tx + 38, 26)], (255, 220, 140), width=0.9)
    a.caption((0, 97, 146, h), [((8, 104.5), "UKRAINE\u2013RUSSIA GRID", "sans_b", 8,
                                 (255, 255, 255), "lm")], (24, 32, 46, 220), r=0)
    sea = Art(w, h, s)
    sea.vgrad((0, 0, w, 62), [(0, (12, 20, 38)), (1, (44, 64, 92))])
    sea.vgrad((0, 62, w, h), [(0, (22, 46, 72)), (1, (6, 16, 30))])
    for ix, iy, iw in ((170, 62, 16), (282, 62, 18), (240, 62, 8)):
        sea.poly([(ix, iy), (ix + 3, iy - 5), (ix + iw - 4, iy - 7), (ix + iw, iy)], (214, 228, 240))
    _wave_rows(sea, 150, w, 66, h, (120, 160, 200), seed=2)
    hull = (20, 22, 28)
    sea.ellipse((172, 63, 298, 77), hull)
    sea.rect((214, 50, 234, 66), hull, r=2)
    sea.line([(219, 50), (219, 45)], hull, width=1)
    sea.line([(226, 50), (226, 42)], hull, width=0.8)
    sea.poly([(288, 66), (298, 58), (300, 66)], hull)
    sea.line([(180, 66), (290, 66)], (90, 100, 120), width=0.6)
    sea.line([(168, 74), (302, 74)], (210, 230, 244, 200), width=1.4)
    sea.text((262, 70), "PERM", "sans_b", 7.6, (255, 255, 255))
    sea.caption((146, 97, w, h), [((294, 104.5), "YASEN-M \u00b7 ZIRCON", "sans_b", 8,
                                   (255, 255, 255), "rm")], (24, 32, 46, 220), r=0)
    sea.text((294, 12), "ARCTIC", "cond", 7.2, (170, 190, 214), anchor="rm")
    mask = Image.new("L", a.img.size, 0)
    ImageDraw.Draw(mask).polygon(a.P([(164, 0), (w, 0), (w, h), (146, h)]), fill=255)
    a.img.paste(sea.img, (0, 0), mask)
    a.line([(164, 0), (146, h)], (255, 255, 255), width=1.5)
    return a.done()


# ------------------------------------------------------------------ mini emblems (7, 8)
def _tile(size, s, tint):
    a = Art(size, size, s, bg=nd.CARD)
    a.rect((0, 0, size, size), tint, r=6)
    return a


def emblem_school(size=44, s=nd.SCALE):
    a = _tile(size, s, (246, 230, 206))
    a.glow(30, 16, 10, (255, 150, 50), alpha=200, blur=4)
    a.poly([(30, 6), (33, 13), (40, 12), (35, 17), (39, 23), (31, 20), (27, 26), (26, 19), (20, 18), (26, 14)],
           (232, 120, 30))
    a.rect((8, 24, 34, 38), (60, 52, 46))
    a.poly([(6, 25), (21, 16), (36, 25)], (60, 52, 46))
    for wx in (11, 18, 26):
        a.rect((wx, 28, wx + 4, 32), (246, 220, 170))
    return a.done()


def emblem_cyber(size=44, s=nd.SCALE):
    a = _tile(size, s, (220, 232, 242))
    a.poly([(22, 5), (36, 10), (35, 25), (22, 39), (9, 25), (8, 10)], nd.CERULEAN)
    a.arc((16, 12, 28, 26), 180, 360, (255, 255, 255), width=2)
    a.rect((14, 19, 30, 31), (255, 255, 255), r=1.5)
    a.circle(22, 24, 1.8, nd.CERULEAN)
    a.rect((21.3, 24, 22.7, 28), nd.CERULEAN)
    a.line([(30, 34), (36, 30), (34, 36), (40, 33)], nd.CRIMSON, width=1.6)
    return a.done()


def emblem_rugby(size=44, s=nd.SCALE):
    a = _tile(size, s, (214, 236, 222))
    ball = Image.new("RGBA", a.img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(ball)
    k = a.k
    bd.ellipse([8 * k, 14 * k, 36 * k, 30 * k], fill=(150, 92, 40, 255), outline=(90, 52, 20, 255),
               width=round(0.8 * k))
    bd.line([(14 * k, 22 * k), (30 * k, 22 * k)], fill=(255, 255, 255, 255), width=round(1 * k))
    for x in range(17, 29, 3):
        bd.line([(x * k, 20 * k), (x * k, 24 * k)], fill=(255, 255, 255, 255), width=round(0.9 * k))
    ball = ball.rotate(30, resample=Image.Resampling.BICUBIC, center=(22 * k, 22 * k))
    a.img.alpha_composite(ball)
    a.rect((4, 34, 40, 41), (20, 24, 30), r=1.5)
    a.text((22, 37.6), "NZ 26\u20138", "sans_b", 5.6, (255, 255, 255))
    return a.done()


def emblem_tennis(size=44, s=nd.SCALE):
    a = _tile(size, s, (226, 238, 206))
    a.circle(16, 18, 11, (206, 222, 60), outline=(150, 166, 40), width=0.6)
    a.arc((-1, 7, 13, 29), -60, 60, (255, 255, 255), width=1.3)
    a.arc((19, 7, 33, 29), 120, 240, (255, 255, 255), width=1.3)
    a.circle(31, 29, 10, (255, 255, 255), outline=(30, 30, 30), width=0.8)
    pent = [(31 + 4 * math.cos(t), 29 + 4 * math.sin(t)) for t in np.linspace(-math.pi / 2, 1.5 * math.pi, 6)[:-1]]
    a.poly(pent, (30, 30, 30))
    for px, py in pent:
        a.line([(px, py), (31 + (px - 31) * 2.3, 29 + (py - 29) * 2.3)], (30, 30, 30), width=0.7)
    return a.done()


ILLUSTRATIONS = {1: hero_falklands, 2: taiwan_vote, 3: myanmar_strikes, 4: openai_apple,
                 5: gaza_israel, 6: ukraine_russia}
EMBLEMS = {"7a": emblem_school, "7b": emblem_cyber, "8a": emblem_rugby, "8b": emblem_tennis}


if __name__ == "__main__":
    os.makedirs("qa", exist_ok=True)
    sheet = Image.new("RGB", (1180, 900), nd.BG)
    y = 10
    sheet.paste(hero_falklands(), (10, y))
    sheet.paste(taiwan_vote(), (10, 400))
    sheet.paste(myanmar_strikes(), (310, 400))
    sheet.paste(openai_apple(), (10, 680))
    sheet.paste(gaza_israel(), (10 + 616, 400))
    sheet.paste(ukraine_russia(), (10 + 616, 640))
    for i, fn in enumerate(EMBLEMS.values()):
        sheet.paste(fn(), (620 + i * 100, 880 - 88 - 10))
    sheet.save("qa/illustrations_sheet.png")
    print("ok")