#!/usr/bin/env python3
"""A cat working the night shift at a convenience store.

Pure-standard-library raster drawing: a supersampled RGB canvas is painted
with hand-written shape primitives and encoded as a PNG with zlib/struct.
No Pillow, no network, fully deterministic.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for smooth edges
W = H = 1024 * SS           # internal canvas; downsampled to 1024x1024
buf = bytearray(W * H * 3)


def C(hexstr):
    return bytes((int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16)))


_tables = {}


def _table(src, a):
    key = (src, a)
    tab = _tables.get(key)
    if tab is None:
        tab = bytes(i + (src - i) * a // 255 for i in range(256))
        _tables[key] = tab
    return tab


def span(y, x0, x1, col, a=255):
    """Fill one horizontal run (in final-image coordinates)."""
    y = int(y * SS)
    x0 = max(0, int(x0 * SS)); x1 = min(W, int(x1 * SS))
    if x1 <= x0 or y < 0 or y >= H:
        return
    base = (y * W + x0) * 3
    end = base + (x1 - x0) * 3
    if a >= 255:
        buf[base:end] = col * (x1 - x0)
    else:
        for ch in range(3):
            seg = slice(base + ch, end, 3)
            buf[seg] = bytes(buf[seg]).translate(_table(col[ch], a))


def rect(x, y, w, h, col, a=255):
    x0 = max(0, int(x * SS)); x1 = min(W, int((x + w) * SS))
    if x1 <= x0:
        return
    row = col * (x1 - x0)
    for yy in range(max(0, int(y * SS)), min(H, int((y + h) * SS))):
        base = (yy * W + x0) * 3
        if a >= 255:
            buf[base:base + len(row)] = row
        else:
            span(yy / SS, x, x + w, col, a)


def rrect(x, y, w, h, r, col, a=255):
    for yy in range(int(y), int(y + h) + 1):
        dy = min(yy - y, y + h - yy)
        inset = 0 if dy >= r else r - math.sqrt(max(0, r * r - (r - dy) ** 2))
        span(yy, x + inset, x + w - inset, col, a)
        span(yy + 0.5, x + inset, x + w - inset, col, a)


def ellipse(cx, cy, rx, ry, col, a=255):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        if yy < 0 or yy >= H:
            continue
        t = (yy / SS - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0 = max(0, int((cx - dx) * SS)); x1 = min(W, int((cx + dx) * SS))
        if x1 <= x0:
            continue
        base = (yy * W + x0) * 3
        if a >= 255:
            buf[base:base + (x1 - x0) * 3] = col * (x1 - x0)
        else:
            span(yy / SS, cx - dx, cx + dx, col, a)


def circle(cx, cy, r, col, a=255):
    ellipse(cx, cy, r, r, col, a)


def poly(pts, col, a=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col, a)


def line(x1, y1, x2, y2, wdt, col, a=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(1.5, wdt * 0.32)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, wdt / 2, col, a)


def arc(cx, cy, rx, ry, a0, a1, wdt, col, a=255):
    steps = max(8, int(abs(a1 - a0) * 60))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), wdt / 2, col, a)


def vgrad(x, y, w, h, top, bot):
    for yy in range(int(y), int(y + h)):
        t = (yy - y) / max(1, h)
        col = bytes((int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
        span(yy, x, x + w, col); span(yy + 0.5, x, x + w, col)


# Tiny 5x7 bitmap font, only the glyphs this picture needs.
FONT = {
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': ".###./..#../..#../..#../..#../..#../.###.",
    'M': "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    'N': "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    '2': ".###./#...#/....#/...#./..#../.#.../#####",
    '3': "####./....#/....#/.###./....#/....#/####.",
    '4': "...#./..##./.#.#./#..#./#####/...#./...#.",
    ' ': "...../...../...../...../...../...../.....",
    '!': "..#../..#../..#../..#../..#../...../..#..",
}


def text(s, cx, y, scale, col, a=255):
    """Draw centred text; scale = pixels per font cell."""
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch].split('/')
        for row in range(7):
            for cc in range(5):
                if glyph[row][cc] == '#':
                    rect(x + cc * scale, y + row * scale, scale, scale, col, a)
        x += 6 * scale
    return width


INK = C("#33231a")
ORANGE = C("#f29a3c")
ORANGE_D = C("#d97726")
CREAM = C("#fff3df")
PINK = C("#f6a8b8")


def shelf(x, y, w):
    """One stocked shelf of snack packets and cans."""
    rect(x - 8, y + 78, w + 16, 14, C("#7a4a2b"))
    rect(x - 8, y + 78, w + 16, 5, C("#9c6539"))
    cols = ["#e8546d", "#f6c453", "#4fb286", "#5b8def", "#9b6dd6", "#ef8354"]
    for i in range(6):
        px = x + i * (w / 6) + 4
        pw = w / 6 - 9
        col = C(cols[i % len(cols)])
        if i % 2 == 0:  # packet
            rrect(px, y + 6, pw, 72, 7, col)
            rect(px + 5, y + 26, pw - 10, 20, C("#ffffff"), 190)
            circle(px + pw / 2, y + 60, 8, C("#ffffff"), 170)
        else:           # can
            rrect(px + 3, y + 16, pw - 6, 62, 6, col)
            rect(px + 3, y + 16, pw - 6, 9, C("#d9dee6"))
            rect(px + 8, y + 38, pw - 16, 16, C("#ffffff"), 190)


def draw():
    # ---- room: deep teal wall under fluorescent light ----
    vgrad(0, 0, 1024, 1024, C("#256273"), C("#12333f"))
    rect(0, 0, 1024, 26, C("#0e2a33"))
    for lx in (150, 512, 874):                      # ceiling light bars + glow
        ellipse(lx, 66, 190, 46, C("#fff6c9"), 46)
        rrect(lx - 130, 34, 260, 22, 11, C("#fffbe8"))
        rrect(lx - 130, 34, 260, 9, 5, C("#ffffff"))

    # ---- shelves of snacks, left ----
    rrect(34, 108, 306, 500, 14, C("#173f4c"))
    rrect(46, 120, 282, 476, 10, C("#2b6a7a"))
    for sy in (150, 300, 450):
        shelf(58, sy, 258)
    text("24H", 187, 68, 4, C("#ffd166"))

    # ---- night window, right: moon, stars, neon OPEN ----
    rrect(716, 96, 282, 330, 18, C("#0c2b36"))
    vgrad(730, 110, 254, 302, C("#0a1f42"), C("#1d3a63"))
    for sx, sy, sr in ((770, 150, 4), (820, 128, 3), (905, 165, 4), (945, 130, 3),
                       (760, 230, 3), (950, 250, 3), (860, 205, 3)):
        circle(sx, sy, sr, C("#ffeeb0"))
    circle(918, 168, 34, C("#f7e8b0"))
    circle(900, 156, 30, C("#12294e"))              # crescent bite
    poly([(730, 412), (730, 340), (790, 340), (790, 372), (850, 372),
          (850, 322), (920, 322), (920, 412)], C("#0a1830"))
    for wx, wy in ((752, 362), (812, 388), (878, 344), (895, 378)):
        rect(wx, wy, 13, 17, C("#ffd166"))
    rect(716, 252, 282, 12, C("#0c2b36"))           # window mullions
    rect(851, 96, 12, 330, C("#0c2b36"))
    line(857, 110, 800, 176, 4, C("#0c2b36"))
    line(857, 110, 914, 176, 4, C("#0c2b36"))
    rrect(772, 172, 170, 62, 14, C("#2a1030"))
    rrect(778, 178, 158, 50, 11, C("#ff5d8f"), 70)
    text("OPEN", 857, 190, 5, C("#ff8fb3"))

    # ---- drinks fridge, right below window ----
    rrect(740, 452, 240, 252, 14, C("#dfe9ee"))
    rrect(756, 468, 208, 186, 8, C("#9fd4e8"))
    for row in range(3):
        fy = 486 + row * 58
        rect(756, fy + 42, 208, 7, C("#eef7fa"))
        for i in range(5):
            bx = 772 + i * 40
            bcol = C(["#e8546d", "#f6c453", "#4fb286", "#5b8def", "#ef8354"][(i + row) % 5])
            rrect(bx, fy + 8, 24, 34, 5, bcol)
            rect(bx + 7, fy, 10, 10, bcol)
    poly([(756, 654), (850, 468), (905, 468), (810, 654)], C("#ffffff"), 52)
    rect(756, 664, 208, 26, C("#b9cbd4"))

    # ---- wall clock: 3 a.m. ----
    circle(512, 128, 56, INK)
    circle(512, 128, 50, C("#fffaf0"))
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        circle(512 + 40 * math.sin(a), 128 - 40 * math.cos(a), 3.4, C("#8a97a3"))
    line(512, 128, 512, 94, 7, INK)                 # minute hand up
    line(512, 128, 540, 128, 9, INK)                # hour hand on 3
    circle(512, 128, 6, C("#e8546d"))
    text("3 AM", 512, 196, 4, C("#cfe8dd"))

    # ---- the cat, in a tiny teal uniform vest ----
    ellipse(505, 745, 215, 190, INK)
    ellipse(505, 740, 207, 183, C("#1f7a6d"))
    poly([(505, 600), (420, 760), (590, 760)], CREAM)          # shirt V
    poly([(505, 600), (455, 690), (420, 760), (468, 760)], C("#176355"))
    poly([(505, 600), (555, 690), (590, 760), (542, 760)], C("#176355"))
    circle(505, 700, 9, C("#ffd166"))                            # button
    pass  # name tag sits on the cap, drawn with it below

    # ears
    poly([(352, 392), (330, 218), (472, 300)], INK)
    poly([(658, 392), (682, 218), (538, 300)], INK)
    poly([(360, 378), (344, 240), (458, 306)], ORANGE)
    poly([(650, 378), (668, 240), (552, 306)], ORANGE)
    poly([(366, 352), (358, 268), (428, 312)], PINK)
    poly([(644, 352), (654, 268), (582, 312)], PINK)

    # head
    ellipse(505, 448, 196, 172, INK)
    ellipse(505, 442, 188, 164, ORANGE)
    ellipse(505, 520, 118, 82, CREAM)                            # muzzle
    for sx, sy, ln in ((452, 300, 44), (505, 288, 52), (558, 300, 44)):
        line(sx, sy, sx, sy + ln, 15, ORANGE_D)                  # forehead stripes
    for sx, sgn in ((338, 1), (672, -1)):
        line(sx, 452, sx + 44 * sgn, 462, 13, ORANGE_D)
        line(sx, 492, sx + 40 * sgn, 496, 13, ORANGE_D)

    # tiny tilted work cap between the ears
    poly([(428, 306), (452, 238), (566, 226), (592, 292)], C("#176355"))
    ellipse(512, 300, 104, 26, C("#1f7a6d"))
    ellipse(512, 306, 118, 22, C("#14532d"))
    rrect(458, 240, 108, 42, 9, C("#fffaf0"))                    # cap name tag
    text("MISO", 512, 251, 3, C("#176355"))

    # sleepy half-lidded eyes, glancing at the scanner
    for ex in (432, 578):
        ellipse(ex, 448, 40, 34, C("#ffffff"))
        circle(ex + 13, 456, 17, C("#5a3a1a"))
        circle(ex + 13, 456, 9, INK)
        circle(ex + 18, 450, 4.5, C("#ffffff"))
        poly([(ex - 42, 414), (ex + 42, 414), (ex + 42, 446),
              (ex, 432), (ex - 42, 446)], ORANGE)                # heavy lid
        arc(ex, 448, 42, 36, math.pi * 1.08, math.pi * 1.92, 7, INK)
        arc(ex, 470, 30, 20, math.pi * 0.15, math.pi * 0.85, 5, C("#c97b3f"))
    line(398, 398, 462, 390, 10, ORANGE_D)                       # tired brows
    line(548, 390, 612, 398, 10, ORANGE_D)

    # nose, flat professional mouth, whiskers
    poly([(488, 508), (522, 508), (505, 528)], C("#e56b8c"))
    arc(488, 528, 18, 13, 0, math.pi * 0.9, 6, INK)
    arc(522, 528, 18, 13, math.pi * 0.1, math.pi, 6, INK)
    for sgn in (-1, 1):
        for wy, tilt in ((498, -16), (520, 0), (542, 16)):
            line(505 + 86 * sgn, wy, 505 + 196 * sgn, wy + tilt, 5, C("#fffaf0"), 220)
    ellipse(392, 512, 30, 17, PINK, 130)                         # cheeks
    ellipse(618, 512, 30, 17, PINK, 130)
    # sleepy Z drifting up
    for zx, zy, zs in ((716, 300, 15), (752, 252, 21)):
        line(zx - zs, zy - zs, zx + zs, zy - zs, 7, C("#bfe3ff"))
        line(zx + zs, zy - zs, zx - zs, zy + zs, 7, C("#bfe3ff"))
        line(zx - zs, zy + zs, zx + zs, zy + zs, 7, C("#bfe3ff"))

    # ---- counter ----
    poly([(0, 1024), (0, 762), (1024, 762), (1024, 1024)], C("#8a5a36"))
    for px in range(0, 1024, 128):
        rect(px, 762, 6, 262, C("#74482a"))
    rect(0, 880, 1024, 16, C("#74482a"))
    poly([(0, 762), (70, 694), (954, 694), (1024, 762)], C("#e8dcc8"))
    rect(0, 754, 1024, 12, C("#c9b896"))
    # candy display built into the counter front
    rrect(96, 812, 832, 168, 16, C("#5d3a20"))
    rrect(112, 828, 800, 136, 10, C("#f3e3c2"))
    for row in range(2):
        cy = 842 + row * 62
        rect(112, cy + 48, 800, 8, C("#c9b896"))
        for i in range(10):
            px = 132 + i * 78
            pcol = C(["#e8546d", "#f6c453", "#4fb286", "#5b8def",
                      "#9b6dd6", "#ef8354"][(i + row * 3) % 6])
            rrect(px, cy, 56, 48, 7, pcol)
            rect(px + 9, cy + 14, 38, 15, C("#ffffff"), 200)
            circle(px + 28, cy + 39, 6, C("#ffffff"), 180)

    # till with a curling receipt, left
    poly([(128, 700), (150, 612), (292, 612), (314, 700)], C("#33424e"))
    rrect(158, 478, 150, 122, 12, INK)
    rrect(168, 488, 130, 102, 8, C("#bfe8d8"))
    ellipse(233, 532, 34, 20, C("#2b6a7a"))                       # fish on screen
    poly([(264, 532), (292, 514), (292, 550)], C("#2b6a7a"))
    circle(216, 526, 5, C("#ffffff"))
    rect(196, 566, 74, 10, C("#2b6a7a"))
    rect(220, 600, 26, 22, C("#33424e"))
    for r in range(3):
        for ccx in range(5):
            rrect(158 + ccx * 27, 640 + r * 19, 20, 13, 3, C("#e8eef2"))
    poly([(292, 612), (330, 560), (356, 566), (330, 640), (300, 652)], C("#fffaf0"))
    for ry in (588, 606, 624):
        line(312, ry, 340, ry - 6, 4, C("#b9cbd4"))

    # groceries waiting: milk carton and onigiri
    poly([(528, 700), (528, 616), (554, 592), (580, 616), (580, 700)], C("#ffffff"))
    poly([(528, 616), (554, 592), (580, 616)], C("#5b8def"))
    rect(528, 640, 52, 34, C("#5b8def"))
    circle(554, 657, 11, C("#ffffff"))
    poly([(428, 702), (472, 622), (516, 702)], C("#fffaf0"))
    rrect(450, 664, 44, 38, 6, C("#23402f"))

    # scanner with red glow, right of centre
    poly([(688, 716), (714, 650), (852, 650), (880, 716)], C("#33424e"))
    poly([(722, 702), (738, 662), (830, 662), (848, 702)], C("#ff4d5e"))
    poly([(742, 694), (754, 670), (816, 670), (830, 694)], C("#ffb3ba"))
    for bx in range(788, 838, 9):                                # barcode lines
        rect(bx, 674, 4, 16, INK)
    ellipse(784, 720, 130, 18, C("#ff4d5e"), 70)

    # fish can beside the scanner
    rrect(894, 648, 68, 56, 9, C("#5b8def"))
    rect(894, 648, 68, 12, C("#d9dee6"))
    ellipse(928, 682, 20, 11, C("#ffffff"))
    poly([(945, 682), (959, 673), (959, 691)], C("#ffffff"))
    circle(918, 678, 3.5, INK)

    # ---- arms over the counter: one paw parked on the scanner ----
    line(628, 642, 716, 680, 56, ORANGE)
    ellipse(730, 684, 46, 30, ORANGE)
    for tx in (748, 764):
        line(tx, 668, tx + 6, 686, 6, ORANGE_D)
    line(384, 648, 332, 700, 56, ORANGE)                         # other arm
    ellipse(326, 708, 44, 30, ORANGE)
    # coffee cup in the resting paw
    poly([(282, 640), (346, 640), (336, 716), (292, 716)], C("#fffaf0"))
    rect(278, 628, 72, 16, C("#8a5a36"))
    rect(288, 668, 52, 26, C("#e8546d"))
    arc(314, 606, 12, 16, math.pi, math.pi * 2, 5, C("#ffffff"), 170)
    arc(330, 588, 10, 14, math.pi, math.pi * 2, 5, C("#ffffff"), 140)

    # warm light pool on the counter
    ellipse(512, 726, 470, 34, C("#ffe9b0"), 42)


def encode_png():
    """Downsample 2x and write a deterministic RGB PNG."""
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) // 4)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) // 4)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(encode_png())


if __name__ == "__main__":
    main()
