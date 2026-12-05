#!/usr/bin/env python3
"""Cutest Cat Photo Contest -- make.fun entry.

Draws a fluffy grey-white kitten curled asleep in a warm sunbeam on a
windowsill, a red yarn ball beside it. Pure Python 3.13 standard library:
the PNG is encoded by hand (zlib + struct), every shape is drawn
procedurally onto a bytearray canvas, and the small caption is set in a
tiny bitmap font defined in this file. No image libraries, no network,
no randomness beyond a fixed-seed generator, so two runs produce
byte-identical output.

Usage:
    python3 main.py [output-path]

The output defaults to /output/entry.png (the grader sandbox path).
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- canvas

canvas = bytearray(W * H * 3)


def _idx(x, y):
    return (y * W + x) * 3


def put(x, y, rgb):
    """Set one pixel, silently ignoring out-of-bounds coordinates."""
    if 0 <= x < W and 0 <= y < H:
        i = _idx(x, y)
        canvas[i:i + 3] = bytes(rgb)


def blend_px(x, y, rgb, alpha):
    """Alpha-blend rgb over the pixel at (x, y); alpha is 0..255."""
    if 0 <= x < W and 0 <= y < H and alpha > 0:
        i = _idx(x, y)
        if alpha >= 255:
            canvas[i:i + 3] = bytes(rgb)
        else:
            a = alpha / 255.0
            canvas[i] = int(canvas[i] + (rgb[0] - canvas[i]) * a + 0.5)
            canvas[i + 1] = int(canvas[i + 1] + (rgb[1] - canvas[i + 1]) * a + 0.5)
            canvas[i + 2] = int(canvas[i + 2] + (rgb[2] - canvas[i + 2]) * a + 0.5)


def add_px(x, y, rgb):
    """Additive lighten: adds rgb to the pixel, clamped at 255."""
    if 0 <= x < W and 0 <= y < H:
        i = _idx(x, y)
        canvas[i] = min(255, canvas[i] + rgb[0])
        canvas[i + 1] = min(255, canvas[i + 1] + rgb[1])
        canvas[i + 2] = min(255, canvas[i + 2] + rgb[2])


def span(x0, x1, y, rgb, alpha=255):
    """Fill one horizontal run of pixels on row y."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    if alpha >= 255:
        i = _idx(x0, y)
        canvas[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            blend_px(x, y, rgb, alpha)


def rect(x0, y0, x1, y1, rgb, alpha=255):
    for y in range(max(0, y0), min(H, y1 + 1)):
        span(x0, x1, y, rgb, alpha)


def vgrad_rect(x0, x1, y0, y1, top, bot):
    """Vertical colour gradient inside a rectangle."""
    for y in range(max(0, y0), min(H, y1 + 1)):
        t = (y - y0) / max(1, y1 - y0)
        rgb = tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3))
        span(x0, x1, y, rgb)


# ---------------------------------------------------------------- shapes

def ellipse(cx, cy, rx, ry, rgb, alpha=255):
    """Filled ellipse via one horizontal span per row."""
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        span(cx - dx, cx + dx, y, rgb, alpha)


def circle(cx, cy, r, rgb, alpha=255):
    ellipse(cx, cy, r, r, rgb, alpha)


def annulus(cx, cy, r0, r1, rgb, alpha=255):
    """Filled ring between radii r0 and r1 (used for soft glows)."""
    for y in range(max(0, cy - r1), min(H, cy + r1 + 1)):
        t = (y - cy) / r1
        dx1 = r1 * math.sqrt(max(0.0, 1.0 - t * t))
        if abs(y - cy) <= r0:
            t0 = (y - cy) / r0
            dx0 = r0 * math.sqrt(max(0.0, 1.0 - t0 * t0))
            span(cx - dx1, cx - dx0, y, rgb, alpha)
            span(cx + dx0, cx + dx1, y, rgb, alpha)
        else:
            span(cx - dx1, cx + dx1, y, rgb, alpha)


def triangle(p1, p2, p3, rgb, alpha=255):
    """Filled triangle by scanline edge interpolation."""
    pts = sorted((p1, p2, p3), key=lambda p: p[1])
    (x1, y1), (x2, y2), (x3, y3) = pts
    for y in range(max(0, y1), min(H, y3 + 1)):
        xs = []
        for (ax, ay), (bx, by) in (((x1, y1), (x2, y2)),
                                   ((x2, y2), (x3, y3)),
                                   ((x1, y1), (x3, y3))):
            if ay == by:
                continue
            if min(ay, by) <= y <= max(ay, by):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        if len(xs) >= 2:
            span(min(xs), max(xs), y, rgb, alpha)


def grow_triangle(p1, p2, p3, amount):
    """Push each vertex away from the centroid (for outlines)."""
    cx = (p1[0] + p2[0] + p3[0]) / 3.0
    cy = (p1[1] + p2[1] + p3[1]) / 3.0
    out = []
    for (x, y) in (p1, p2, p3):
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1.0
        out.append((int(x + dx / d * amount), int(y + dy / d * amount)))
    return out


def dot_line(x0, y0, x1, y1, rgb, width=2, alpha=255):
    """A line drawn as a chain of small filled circles (round caps)."""
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
    r = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        circle(int(round(x0 + (x1 - x0) * t)),
               int(round(y0 + (y1 - y0) * t)), r, rgb, alpha)


def quad_curve(x0, y0, cx, cy, x1, y1, rgb, width=2, alpha=255, steps=48):
    """Quadratic Bezier curve drawn as a chain of dots."""
    r = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        u = 1.0 - t
        x = u * u * x0 + 2 * u * t * cx + t * t * x1
        y = u * u * y0 + 2 * u * t * cy + t * t * y1
        circle(int(round(x)), int(round(y)), r, rgb, alpha)


# ------------------------------------------------------- deterministic rng

_seed = 20261205


def _rand():
    """Fixed-seed linear congruential generator; deterministic by design."""
    global _seed
    _seed = (_seed * 1103515245 + 12345) & 0x7FFFFFFF
    return _seed / 0x7FFFFFFF


# ------------------------------------------------------------- bitmap font

# My own 5x7 block capitals, one row per string, '#' = ink.
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "E": [".####", "#....", "#....", "####.", "#....", "#....", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def draw_text(text, cx, y, scale, rgb, alpha=255):
    """Draw text centred on x=cx, top edge at y, at the given pixel scale."""
    adv = 5 * scale + scale
    total = len(text) * adv - scale
    x = cx - total // 2
    for ch in text:
        glyph = GLYPHS.get(ch.upper(), GLYPHS[" "])
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, y + row * scale,
                         x + col * scale + scale - 1,
                         y + row * scale + scale - 1, rgb, alpha)
        x += adv


# ------------------------------------------------------------------ palette

SKY_TOP = (253, 232, 178)
SKY_BOT = (246, 198, 122)
WALL_TOP = (242, 213, 164)
WALL_BOT = (233, 190, 138)
FRAME = (253, 246, 231)
FRAME_SHADOW = (214, 190, 158)
WOOD = (192, 138, 78)
WOOD_DARK = (166, 112, 58)
WOOD_LIGHT = (218, 168, 104)
FUR = (251, 247, 240)
FUR_SHADE = (232, 222, 206)
GREY = (178, 184, 194)
GREY_DARK = (150, 157, 168)
OUTLINE = (216, 203, 182)
PINK_EAR = (242, 169, 184)
NOSE = (232, 122, 138)
BLUSH = (243, 183, 168)
BROWN_LINE = (107, 74, 58)
WHISKER = (207, 196, 178)
YARN = (214, 69, 69)
YARN_DARK = (169, 46, 46)
YARN_LIGHT = (232, 112, 112)
SHADOW = (96, 62, 34)
CAPTION = (138, 106, 69)
ZZZ = (169, 155, 176)


# ------------------------------------------------------------------- scene

def draw_window():
    # soft drop shadow of the frame on the wall
    rect(72, 56, 968, 636, FRAME_SHADOW, 46)
    # frame (outer slab, then the sky hole is painted over it)
    rect(64, 48, 960, 628, FRAME)
    # sky seen through the window
    vgrad_rect(90, 934, 74, 602, SKY_TOP, SKY_BOT)
    # a couple of sleepy clouds
    ellipse(210, 150, 90, 22, (255, 250, 235), 110)
    ellipse(280, 168, 70, 18, (255, 250, 235), 100)
    ellipse(640, 118, 70, 16, (255, 250, 235), 90)
    # the sun: soft glow rings, then the disc
    for r, a in ((150, 12), (128, 16), (106, 22), (86, 30), (70, 40)):
        annulus(825, 165, r - 18, r, (255, 222, 140), a)
    circle(825, 165, 55, (255, 233, 168))
    circle(825, 165, 44, (255, 240, 190))
    # mullion bars (frame colour over the sky)
    rect(500, 74, 524, 602, FRAME)
    rect(90, 330, 934, 354, FRAME)
    # thin inner shadow where the bars meet the glass
    rect(500, 74, 506, 602, FRAME_SHADOW, 70)
    rect(90, 330, 934, 336, FRAME_SHADOW, 70)


def draw_sill():
    rect(40, 628, 984, 706, WOOD)
    vgrad_rect(40, 984, 628, 706, WOOD_LIGHT, WOOD)
    # grain lines, gently wavy
    for gy, amp in ((648, 3), (668, 4), (688, 3)):
        for x in range(48, 977, 6):
            y = gy + int(amp * math.sin(x / 90.0))
            put(x, y, WOOD_DARK)
    # bright top edge where the sun hits, dark lip underneath
    rect(40, 628, 984, 632, (232, 188, 128))
    rect(40, 700, 984, 706, WOOD_DARK)


def draw_yarn():
    # loose thread first so the ball and the paw cover its ends
    quad_curve(748, 648, 700, 690, 600, 668, YARN_DARK, width=4)
    quad_curve(748, 648, 700, 690, 600, 668, YARN, width=2)
    # soft shadow, then the ball with a dark rim
    ellipse(800, 698, 72, 11, SHADOW, 70)
    circle(800, 640, 61, YARN_DARK)
    circle(800, 640, 58, YARN)
    # curved thread wraps across the ball
    for (cx, cy, rx, ry, ang) in ((800, 640, 58, 20, 0),
                                  (800, 640, 58, 26, 55),
                                  (800, 640, 58, 30, 115)):
        rad = math.radians(ang)
        for s in range(61):
            t = s / 60.0 * math.pi * 2
            x = 800 + rx * math.cos(t) * math.cos(rad) - ry * math.sin(t) * math.sin(rad)
            y = 640 + rx * math.cos(t) * math.sin(rad) + ry * math.sin(t) * math.cos(rad)
            if (x - 800) ** 2 + (y - 640) ** 2 <= 58 * 58:
                circle(int(round(x)), int(round(y)), 2, YARN_DARK, 200)
    # a few light threads catching the sun
    for (cx, cy, rx, ry, ang) in ((800, 640, 58, 14, 25),
                                  (800, 640, 58, 18, 80)):
        rad = math.radians(ang)
        for s in range(61):
            t = s / 60.0 * math.pi * 2
            x = 800 + rx * math.cos(t) * math.cos(rad) - ry * math.sin(t) * math.sin(rad)
            y = 640 + rx * math.cos(t) * math.sin(rad) + ry * math.sin(t) * math.cos(rad)
            if (x - 800) ** 2 + (y - 640) ** 2 <= 58 * 58:
                circle(int(round(x)), int(round(y)), 1, YARN_LIGHT, 170)
    # highlight where the sun hits the top of the ball
    ellipse(782, 612, 22, 12, (255, 170, 150), 120)


def draw_kitten():
    # soft shadow the kitten throws on the sill
    ellipse(480, 682, 272, 18, SHADOW, 60)

    # --- tail resting on the sill, curving from behind the body toward
    #     the yarn ball; drawn after the body so it lies visibly on the
    #     sill, with a pale tip
    quad_curve(612, 652, 690, 706, 748, 684, GREY, width=20)
    circle(748, 684, 15, FUR)

    # --- body: outline slab, then fur, then the grey saddle patch
    ellipse(480, 530, 248, 148, OUTLINE)
    ellipse(480, 530, 245, 145, FUR)
    ellipse(480, 600, 200, 70, FUR_SHADE, 90)  # warm shading low on the body
    ellipse(632, 448, 60, 44, GREY)
    # haunch of the curled hind leg
    ellipse(340, 612, 78, 52, OUTLINE)
    ellipse(340, 612, 75, 49, FUR)

    # --- ears (grey left ear, white right ear, pink insides)
    for (apex, b1, b2, fur_col) in (
            ((335, 222), (288, 316), (392, 308), GREY),
            ((538, 226), (478, 312), (586, 320), FUR)):
        o1, o2, o3 = grow_triangle(apex, b1, b2, 4)
        triangle(o1, o2, o3, OUTLINE)
        triangle(apex, b1, b2, fur_col)
        ix = (apex[0] + b1[0] + b2[0]) // 3
        iy = (apex[1] + b1[1] + b2[1]) // 3
        triangle((apex[0], apex[1] + 14),
                 (b1[0] + 16, b1[1] - 8),
                 (b2[0] - 16, b2[1] - 8), PINK_EAR)
        _ = (ix, iy)

    # --- head: outline slab, fur, grey patch over one eye-side
    circle(430, 375, 143, OUTLINE)
    circle(430, 375, 140, FUR)
    ellipse(540, 296, 46, 34, GREY)
    # forehead stripes
    for sx in (398, 426, 454):
        quad_curve(sx - 8, 268, sx, 260, sx + 8, 268, GREY_DARK, width=3, alpha=110)

    # --- closed sleepy eyes (happy downward curves) with tiny lashes
    for ex in (378, 496):
        quad_curve(ex - 26, 414, ex, 436, ex + 26, 414, BROWN_LINE, width=5)
        dot_line(ex - 26, 414, ex - 34, 404, BROWN_LINE, width=3)
        dot_line(ex + 26, 414, ex + 34, 404, BROWN_LINE, width=3)

    # --- blush, nose, mouth
    ellipse(356, 464, 25, 14, BLUSH, 110)
    ellipse(518, 464, 25, 14, BLUSH, 110)
    triangle((424, 452), (450, 452), (437, 470), NOSE)
    quad_curve(437, 472, 428, 484, 416, 476, BROWN_LINE, width=3)
    quad_curve(437, 472, 446, 484, 458, 476, BROWN_LINE, width=3)

    # --- whiskers, fanning out from the cheeks
    for (sx, sy, ex, ey) in ((338, 448, 246, 428), (338, 462, 242, 462),
                             (340, 476, 252, 494), (536, 448, 628, 428),
                             (536, 462, 632, 462), (534, 476, 622, 494)):
        dot_line(sx, sy, ex, ey, WHISKER, width=2, alpha=220)

    # --- front paws tucked under the chin, with toe lines
    for px in (396, 544):
        ellipse(px, 650, 55, 31, OUTLINE)
        ellipse(px, 650, 52, 28, FUR)
        for tx in (px - 18, px + 2, px + 20):
            dot_line(tx, 632, tx, 654, FUR_SHADE, width=3)

    # --- fur speckle: tiny pale flecks over the body and head edges
    for _ in range(260):
        a = _rand() * math.pi * 2
        r = 0.55 + _rand() * 0.45
        x = int(480 + 245 * r * math.cos(a) * 1.0)
        y = int(530 + 145 * r * math.sin(a))
        if 0 <= x < W and 0 <= y < H:
            circle(x, y, 1, FUR_SHADE, 70)
    for _ in range(90):
        a = _rand() * math.pi * 2
        r = 0.75 + _rand() * 0.25
        x = int(430 + 140 * r * math.cos(a))
        y = int(375 + 140 * r * math.sin(a))
        if 0 <= x < W and 0 <= y < H:
            circle(x, y, 1, FUR_SHADE, 60)


def draw_sunbeam():
    """A diagonal band of warm light, slanting down from the top right."""
    # centre line runs from (980, 30) to (480, 730); unit normal (0.814, 0.581)
    half = 120.0
    for y in range(30, 731):
        cx = 980.0 - 0.7142857 * (y - 30)
        x0 = int(cx - half / 0.814)
        x1 = int(cx + half / 0.814)
        for x in range(max(0, x0), min(W - 1, x1 + 1)):
            d = abs((x - cx) * 0.814)
            if d < half:
                f = 1.0 - d / half
                add_px(x, y, (int(34 * f), int(24 * f), int(8 * f)))


def draw_motes():
    """Dust motes drifting in the sunbeam."""
    for _ in range(28):
        y = 90 + int(_rand() * 560)
        cx = 980.0 - 0.7142857 * (y - 30)
        x = int(cx + (_rand() - 0.5) * 200)
        r = 1 if _rand() < 0.6 else 2
        circle(x, y, r, (255, 240, 200), 90 + int(_rand() * 110))


def draw_scene():
    # warm wall behind everything
    vgrad_rect(0, W - 1, 0, H - 1, WALL_TOP, WALL_BOT)
    draw_window()
    draw_sill()
    draw_yarn()
    draw_kitten()
    draw_sunbeam()
    draw_motes()
    # sleepy "z z z" floating up from the kitten's head
    draw_text("Z", 588, 238, 2, ZZZ, 200)
    draw_text("Z", 628, 206, 3, ZZZ, 210)
    draw_text("Z", 676, 168, 4, ZZZ, 220)
    # small caption on the bare wall below the sill
    draw_text("NAP TIME IN THE SUN", 512, 876, 4, CAPTION)


# ---------------------------------------------------------------------- png

def write_png(path, w, h, pixels):
    """Encode an RGB bytearray as a PNG (filter 0 scanlines, zlib)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    draw_scene()
    size = write_png(out, W, H, canvas)
    print("wrote %s (%dx%d, %d bytes)" % (out, W, H, size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
