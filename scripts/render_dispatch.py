"""Render THE SATURDAY DISPATCH front page: 2048x2048 -> LANCZOS 1024x1024, plus QA audit."""
from __future__ import annotations

import hashlib
import io
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news_data as nd  # noqa: E402
from illustrations import EMBLEMS, ILLUSTRATIONS  # noqa: E402
from world_map import draw_world_map, font  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = nd.SCALE
MIN_CONTRAST = 4.5


def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Page:
    def __init__(self):
        self.img = Image.new("RGB", (nd.W * S, nd.H * S), nd.BG)
        self.d = ImageDraw.Draw(self.img)
        self.texts = []      # (bbox logical, container, label)
        self.boxes = []

    # -------------------------------------------------------------- primitives
    def rect(self, box, fill, outline=None, width=1.0, r=0):
        b = [v * S for v in box]
        if r:
            self.d.rounded_rectangle(b, radius=r * S, fill=fill, outline=outline,
                                     width=round(width * S) if outline else 0)
        else:
            self.d.rectangle(b, fill=fill, outline=outline, width=round(width * S) if outline else 0)

    def line(self, pts, fill, width=1.0):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, round(width * S)))

    def circle(self, cx, cy, r, fill, outline=None, width=1.0):
        self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=fill,
                       outline=outline, width=round(width * S) if outline else 0)

    def card(self, box, accent=None):
        x0, y0, x1, y1 = box
        self.rect((x0 + 1.5, y0 + 2, x1 + 1.5, y1 + 2), (230, 222, 210))
        self.rect(box, nd.CARD, outline=nd.RULE, width=1)
        if accent:
            self.rect((x0, y0, x1, y0 + 3), accent)
        self.boxes.append(box)

    def paste(self, im, xy):
        self.img.paste(im, (round(xy[0] * S), round(xy[1] * S)))

    # -------------------------------------------------------------- text
    def measure(self, txt, key, size):
        f = font(key, size * S)
        bb = self.d.textbbox((0, 0), txt, font=f, anchor="ls")
        return bb[2] / S, f

    def text(self, xy, txt, key, size, fill, bg, container, anchor="ls", label=None, track=True):
        f = font(key, size * S)
        pos = (xy[0] * S, xy[1] * S)
        bb = [v / S for v in self.d.textbbox(pos, txt, font=f, anchor=anchor)]
        cx0, cy0, cx1, cy1 = container
        assert bb[0] >= cx0 - 0.01 and bb[2] <= cx1 + 0.01 and bb[1] >= cy0 - 0.01 and bb[3] <= cy1 + 0.01, \
            f"text overflows container: {txt!r} {bb} not in {container}"
        cr = contrast(fill, bg)
        assert cr >= MIN_CONTRAST, f"low contrast {cr:.2f} for {txt!r}"
        self.d.text(pos, txt, font=f, fill=fill, anchor=anchor)
        if track:
            self.texts.append((bb, label or txt))
        return bb

    def wrap(self, txt, key, size, maxw):
        words, lines, cur = txt.split(), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.measure(trial, key, size)[0] <= maxw:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = wd
                if self.measure(cur, key, size)[0] > maxw:
                    return None
        if cur:
            lines.append(cur)
        return lines

    def fit(self, txt, key, sizes, maxw, max_lines):
        for size in sizes:
            lines = self.wrap(txt, key, size, maxw)
            if lines and len(lines) <= max_lines:
                return size, lines
        raise AssertionError(f"cannot fit {txt!r} in {max_lines} lines of {maxw}px")

    def block(self, x, y, txt, key, sizes, maxw, max_lines, fill, bg, container, lead=1.22):
        """Draws a wrapped block with top at y; returns bottom y."""
        size, lines = self.fit(txt, key, sizes, maxw, max_lines)
        f = font(key, size * S)
        asc, desc = f.getmetrics()
        asc /= S
        step = size * lead
        base = y + asc * 0.92
        for ln in lines:
            self.text((x, base), ln, key, size, fill, bg, container)
            base += step
        return base - step + desc / S

    def pin(self, cx, cy, n, r, color):
        self.circle(cx, cy, r, color, outline=nd.WHITE, width=1.2)
        size = r * 1.15 if n < 10 else r * 0.98
        self.text((cx, cy + 0.3), str(n), "sans_b", size, nd.WHITE, color,
                  (cx - r, cy - r, cx + r, cy + r), anchor="mm", label=f"pin{n}", track=False)

    def eyebrow(self, x, y, n, region, beat, color, container, size=9.6):
        r = 8.5
        self.pin(x + r, y, n, r, color)
        tx = x + 2 * r + 6
        label = f"{region} \u00b7 {beat}" if beat else region
        self.text((tx, y), label, "sans_b", size, color, nd.CARD, container, anchor="lm")
        return y + r

    # -------------------------------------------------------------- audit
    def check_overlaps(self):
        t = self.texts
        for i in range(len(t)):
            for j in range(i + 1, len(t)):
                a, b = t[i][0], t[j][0]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    raise AssertionError(f"text overlap: {t[i][1]!r} x {t[j][1]!r}")
        for i in range(len(self.boxes)):
            for j in range(i + 1, len(self.boxes)):
                a, b = self.boxes[i], self.boxes[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    raise AssertionError(f"card overlap: {a} x {b}")


def story(n):
    return nd.STORIES[n - 1]


# ------------------------------------------------------------------ sections
def masthead(p: Page):
    x0, y0, x1, y1 = nd.MAST_BOX
    p.rect((x0, y0, x1, y1), nd.MAST)
    p.rect((x0, 89, x1, 96), nd.CRIMSON)
    inner = (12, 0, 1012, 89)
    gold = (232, 190, 110)
    p.text((512, 20), nd.EYEBROW, "sans_b", 11.5, gold, nd.MAST, inner, anchor="mm")
    p.line([(330, 33), (694, 33)], (70, 82, 108), 1)
    date_bb = p.text((512, 62), nd.DATE_LINE, "serif_b", 39, nd.WHITE, nd.MAST, inner, anchor="mm")
    ls = p.text((nd.X0, 52), nd.STAMP_LEFT, "mono_b", 10, (220, 226, 236), nd.MAST, inner, anchor="lm")
    p.text((nd.X0, 69), "WEEKEND EDITION", "sans_b", 9, gold, nd.MAST, inner, anchor="lm")
    rs = p.text((nd.X1, 52), nd.STAMP_RIGHT, "mono_b", 10, (220, 226, 236), nd.MAST, inner, anchor="rm")
    p.text((nd.X1, 69), "ALL TIMES UTC", "sans_b", 9, gold, nd.MAST, inner, anchor="rm")
    assert ls[2] + 14 < date_bb[0] and date_bb[2] + 14 < rs[0], "masthead stamps crowd the date"


def hero(p: Page):
    st = story(1)
    box = nd.HERO_BOX
    p.card(box, nd.CRIMSON)
    x0, y0, x1, y1 = box
    ill = ILLUSTRATIONS[1]()
    p.paste(ill, (x0 + 10, y0 + 10))
    chip_txt = f"{st['region']} \u00b7 {st['beat']}"
    tw, _ = p.measure(chip_txt, "sans_b", 9.6)
    chip = (x0 + 18, y0 + 18, x0 + 18 + tw + 38, y0 + 38)
    p.rect(chip, nd.MAST, r=3)
    p.pin(chip[0] + 10, (chip[1] + chip[3]) / 2, 1, 7.5, nd.CRIMSON)
    p.text((chip[0] + 24, (chip[1] + chip[3]) / 2), chip_txt, "sans_b", 9.6, nd.WHITE, nd.MAST, chip,
           anchor="lm")

    cont = (x0 + 12, y0 + 204, x1 - 12, y1 - 6)
    tx, maxw = x0 + 14, x1 - x0 - 28
    yb = p.block(tx, y0 + 208, st["head"], "serif_b", [26, 25.5, 25, 24.5, 24, 23, 22, 21], maxw, 1, nd.INK,
                 nd.CARD, cont)
    tag_w, _ = p.measure(st["tags"], "sans_b", 9.6)
    yb = p.block(tx, yb + 7, st["deck"], "serif", [13.5, 13, 12.5, 12], maxw, 2, nd.INK_SOFT, nd.CARD, cont,
                 lead=1.3)
    p.line([(tx, y1 - 22), (x1 - 14, y1 - 22)], nd.RULE, 1)
    assert yb < y1 - 24, "hero deck runs into rule"
    p.text((tx, y1 - 10), "SOURCES  " + st["tags"], "sans_b", 9.6, nd.CERULEAN, nd.CARD, cont, anchor="ls")
    p.text((x1 - 14, y1 - 10), "HAMBURG \u00b7 SAT 28 NOV", "mono_b", 9.6, nd.INK_SOFT, nd.CARD, cont,
           anchor="rs")


def side_card(p: Page, n, box):
    st = story(n)
    p.card(box, st["accent"])
    x0, y0, x1, y1 = box
    p.paste(ILLUSTRATIONS[n](), (x0 + 10, y0 + 10))
    tx0, tx1 = x0 + 162, x1 - 10
    cont = (tx0, y0 + 4, tx1, y1 - 4)
    yb = p.eyebrow(tx0, y0 + 20, n, st["region"], st["beat"], st["accent"], cont, size=9.2)
    yb = p.block(tx0, yb + 6, st["head"], "serif_b", [19, 18.5, 18, 17.5, 17], tx1 - tx0, 2, nd.INK, nd.CARD,
                 cont, lead=1.14)
    yb = p.block(tx0, yb + 6, st["deck"], "sans", [12, 11.5, 11], tx1 - tx0, 3, nd.INK_SOFT, nd.CARD, cont,
                 lead=1.26)
    assert yb < y1 - 22, f"story {n} deck collides with tag"
    p.text((tx0, y1 - 10), st["tags"], "sans_b", 9.4, nd.CERULEAN, nd.CARD, cont, anchor="ls")


def mid_card(p: Page, n, box):
    st = story(n)
    p.card(box, st["accent"])
    x0, y0, x1, y1 = box
    p.paste(ILLUSTRATIONS[n](), (x0 + 9, y0 + 9))
    tx0, tx1 = x0 + 11, x1 - 11
    cont = (tx0, y0 + 122, tx1, y1 - 4)
    yb = p.eyebrow(tx0, y0 + 136, n, st["region"], st["beat"], st["accent"], cont, size=9.2)
    yb = p.block(tx0, yb + 5, st["head"], "serif_b", [18.5, 18, 17.5, 17, 16.5], tx1 - tx0, 1, nd.INK,
                 nd.CARD, cont)
    yb = p.block(tx0, yb + 4, st["deck"], "sans", [12, 11.5, 11], tx1 - tx0, 2, nd.INK_SOFT, nd.CARD, cont,
                 lead=1.24)
    assert yb < y1 - 21, f"story {n} deck collides with tag"
    p.text((tx0, y1 - 9), st["tags"], "sans_b", 9.4, nd.CERULEAN, nd.CARD, cont, anchor="ls")


def brief_card(p: Page, n, box, keys):
    st = story(n)
    p.card(box, st["accent"])
    x0, y0, x1, y1 = box
    head = (x0, y0 + 3, x1, y0 + 25)
    p.rect(head, (244, 238, 228))
    p.line([(x0, head[3]), (x1, head[3])], nd.RULE, 1)
    p.eyebrow(x0 + 8, (head[1] + head[3]) / 2, n, st["region"], st["beat"], st["accent"],
              (x0 + 4, head[1], x1 - 4, head[3]), size=9.2)
    item_h = (y1 - head[3]) / 2
    for i, (it, key) in enumerate(zip(st["items"], keys)):
        iy0 = head[3] + i * item_h
        if i:
            p.line([(x0 + 8, iy0), (x1 - 8, iy0)], nd.RULE, 1)
        p.paste(EMBLEMS[key](), (x0 + 8, iy0 + (item_h - 44) / 2))
        tx0, tx1 = x0 + 60, x1 - 8
        cont = (tx0, iy0 + 2, tx1, iy0 + item_h - 2)
        yb = p.block(tx0, iy0 + 6, it["head"], "sans_b", [13, 12.5, 12], tx1 - tx0, 1, nd.INK, nd.CARD, cont)
        yb = p.block(tx0, yb + 2, it["deck"], "sans", [11, 10.8, 10.5], tx1 - tx0, 2, nd.INK_SOFT, nd.CARD,
                     cont, lead=1.18)
        p.text((tx0, iy0 + item_h - 5), it["tags"], "sans_b", 9, nd.CERULEAN, nd.CARD, cont, anchor="ls")
        assert yb < iy0 + item_h - 15, f"brief {n}{key} collides with tag"


def wire(p: Page):
    x0, x1 = nd.X0, nd.X1
    band = (x0, nd.WIRE_Y[0] - 6, x1, nd.WIRE_Y[1])
    for st, box in zip(nd.STORIES[8:], nd.WIRE_BOXES):
        p.card(box, None)
        bx0, by0, bx1, by1 = box
        p.rect((bx0, by0, bx0 + 3, by1), st["accent"])
        p.pin(bx0 + 17, by0 + 15, st["n"], 9.5, st["accent"])
        tx0, tx1 = bx0 + 32, bx1 - 7
        cont = (tx0, by0 + 1, tx1, by1 - 1)
        p.text((tx0, by0 + 15), st["region"], "sans_b", 11.5, nd.INK, nd.CARD, cont, anchor="lm")
        p.block(tx0, by0 + 23, st["body"], "sans", [11, 10.8, 10.6, 10.4, 10.2], tx1 - tx0, 2, nd.INK_SOFT,
                nd.CARD, cont, lead=1.17)
    del band


def footer(p: Page):
    box = nd.FOOT_BOX
    p.rect(box, nd.MAST)
    p.rect((box[0], box[1], box[2], box[1] + 2), nd.CRIMSON)
    p.text((512, 1011), nd.FOOTER, "sans_b", 9.2, (226, 230, 238), nd.MAST, (10, 998, 1014, 1024), anchor="mm")


def render() -> Image.Image:
    p = Page()
    masthead(p)
    hero(p)
    for n, box in zip((2, 3), nd.RIGHT_BOXES):
        side_card(p, n, box)
    for n, box in zip((4, 5, 6), nd.MID_BOXES):
        mid_card(p, n, box)
    p.card(nd.MAP_BOX, None)
    mb = nd.MAP_BOX
    draw_world_map(p.img, (mb[0] + 1, mb[1] + 1, mb[2] - 1, mb[3] - 1))
    brief_card(p, 7, nd.LOW_BOXES[0], ("7a", "7b"))
    brief_card(p, 8, nd.LOW_BOXES[1], ("8a", "8b"))
    wire(p)
    footer(p)
    p.check_overlaps()
    print(f"texts checked: {len(p.texts)}  cards: {len(p.boxes)}")
    return p.img


# ------------------------------------------------------------------ audit
def audit_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    pos, chunks = 8, []
    while pos < len(data):
        ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + ln]
        crc = struct.unpack(">I", data[pos + 8 + ln:pos + 12 + ln])[0]
        assert zlib.crc32(typ + body) & 0xFFFFFFFF == crc, f"CRC mismatch in {typ}"
        chunks.append(typ)
        pos += 12 + ln
        if typ == b"IEND":
            break
    assert chunks[0] == b"IHDR" and chunks[-1] == b"IEND" and pos == len(data), "bad chunk layout"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (1024, 1024), f"bad size {w}x{h}"
    assert len(data) < 1_048_576, f"too big: {len(data)}"
    arr = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    assert np.isfinite(arr).all()
    regions = [nd.HERO_BOX, *nd.RIGHT_BOXES, *nd.MID_BOXES, nd.MAP_BOX, *nd.LOW_BOXES, *nd.WIRE_BOXES,
               nd.MAST_BOX, nd.FOOT_BOX]
    for r in regions:
        tile = arr[r[1]:r[3], r[0]:r[2]]
        assert tile.std() > 8, f"region {r} looks blank (std {tile.std():.1f})"
    edge = np.concatenate([arr[100:994, :8].reshape(-1, 3), arr[100:994, -8:].reshape(-1, 3)])
    assert np.abs(edge - np.array(nd.BG)).max() < 40, "content touches the page edge"
    return len(data), hashlib.sha256(data).hexdigest(), [c.decode() for c in chunks]


def main():
    big = render()
    out = big.resize((1024, 1024), Image.Resampling.LANCZOS)
    os.makedirs(os.path.join(ROOT, "qa"), exist_ok=True)
    big.save(os.path.join(ROOT, "qa", "render_2048.png"), optimize=True)
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    raw = buf.getvalue()
    if len(raw) > 650_000:
        q = out.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
        buf = io.BytesIO()
        q.save(buf, "PNG", optimize=True)
        print(f"truecolor {len(raw)} B > 650 KB -> palette {len(buf.getvalue())} B")
        raw = buf.getvalue()
    entry = os.path.join(ROOT, "entry.png")
    with open(entry, "wb") as fh:
        fh.write(raw)
    out.resize((300, 300), Image.Resampling.LANCZOS).save(os.path.join(ROOT, "qa", "preview_300.png"))
    size, sha, chunks = audit_png(entry)
    print(f"AUDIT OK  entry.png  1024x1024  {size} bytes  chunks={chunks}  sha256={sha}")


if __name__ == "__main__":
    main()