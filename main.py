"""Cutest Dog Picture Showdown -- one AI-generated picture of a dog.

A golden retriever puppy sitting in a cardboard box, wearing a tiny
red scarf, big shiny eyes and its tongue out, drawn entirely with the
Python standard library at run time. No Pillow, no third-party code,
no network, no file reads: a small rasterizer (filled ellipses,
polygons, rounded rectangles, thick lines and arcs) paints a
1024x1024 RGB canvas, and a hand-written PNG encoder (signature,
IHDR, zlib IDAT, IEND) writes the picture.

Deterministic: fixed coordinates, no clock, no randomness. Two runs
produce byte-identical PNG bytes. Writes
$MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024

# Palette (warm, sunny, cheerful)
SKY_TOP = (198, 228, 252)
SKY_BOT = (255, 242, 208)
SUN_GLOW = (255, 240, 180)
CLOUD = (255, 255, 255)
GRASS = (148, 205, 120)
GRASS_HI = (172, 222, 142)
BOX = (198, 152, 96)          # cardboard
BOX_DARK = (178, 132, 82)
BOX_LIGHT = (216, 172, 116)
TAPE = (226, 190, 132)
FUR = (242, 196, 118)         # golden puppy fur
FUR_DARK = (205, 150, 78)     # floppy ears
FUR_LIGHT = (252, 222, 160)   # forehead / chest
MUZZLE = (255, 240, 205)
EYE = (58, 38, 28)
NOSE = (52, 34, 26)
TONGUE = (244, 130, 150)
TONGUE_DARK = (226, 100, 122)
BLUSH = (248, 168, 158)
SCARF = (220, 70, 70)
SCARF_DARK = (190, 48, 48)
WHITE = (255, 255, 255)
CREAM = (255, 248, 232)
MOUTH = (140, 90, 60)
HEART = (238, 120, 120)
SHADOW = (120, 160, 95)

# The canvas: one bytearray per row, 3 bytes per pixel (RGB).
ROWS = [bytearray(W * 3) for _ in range(H)]


def _c3(color):
    return bytes(color)


def fill_row(y, x0, x1, c3):
    """Fill row y, pixels x0..x1 inclusive, with pre-packed color bytes."""
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    row = ROWS[y]
    row[x0 * 3:(x1 + 1) * 3] = c3 * (x1 + 1 - x0)


def fill_rect(x0, y0, x1, y1, color):
    c3 = _c3(color)
    for y in range(max(0, y0), min(H, y1)):
        fill_row(y, x0, x1 - 1, c3)


def fill_ellipse(cx, cy, rx, ry, color):
    """Fill an ellipse centred on (cx, cy), row by row."""
    c3 = _c3(color)
    y0 = max(0, cy - ry)
    y1 = min(H - 1, cy + ry)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rest = 1.0 - dy * dy
        if rest <= 0.0:
            continue
        dx = rx * math.sqrt(rest)
        fill_row(y, int(cx - dx), int(cx + dx), c3)


def ellipse_box(x0, y0, x1, y1, color):
    fill_ellipse((x0 + x1) // 2, (y0 + y1) // 2,
                 (x1 - x0) // 2, (y1 - y0) // 2, color)


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    fill_rect(x0, y0 + r, x1, y1 - r, color)
    fill_rect(x0 + r, y0, x1 - r, y1, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, color)


def polygon(points, color):
    """Scanline-fill a polygon, row by row."""
    c3 = _c3(color)
    ys = [p[1] for p in points]
    y0 = max(0, min(ys))
    y1 = min(H - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, ya = points[i]
            x1, yb = points[(i + 1) % n]
            if (ya <= y < yb) or (yb <= y < ya):
                xs.append(x0 + (y - ya) * (x1 - x0) / (yb - ya))
        if len(xs) >= 2:
            xs.sort()
            fill_row(y, int(round(xs[0])), int(round(xs[-1])), c3)


def thick_line(x0, y0, x1, y1, width, color):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    r = max(1, width // 2)
    for i in range(steps + 1):
        t = i / steps
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        fill_circle(x, y, r, color)


def arc(cx, cy, rx, ry, a0_deg, a1_deg, width, color):
    """Arc along an ellipse; angles in degrees, 0 = 3 o'clock, clockwise
    on screen (y grows downwards)."""
    if a1_deg < a0_deg:
        a1_deg += 360.0
    r = max(1, width // 2)
    a = a0_deg
    while a <= a1_deg:
        t = math.radians(a)
        x = int(round(cx + rx * math.cos(t)))
        y = int(round(cy + ry * math.sin(t)))
        fill_circle(x, y, r, color)
        a += 3.0


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png():
    raw = bytearray()
    for row in ROWS:
        raw.append(0)  # filter type 0 (None) per row
        raw += row
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    return png


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_background():
    # sky gradient, one whole row at a time
    for y in range(H):
        t = y / (H - 1)
        ROWS[y][:] = _c3(_lerp(SKY_TOP, SKY_BOT, t)) * W
    # warm sun glow, top right
    ellipse_box(640, 20, 1024, 320, SUN_GLOW)
    ellipse_box(700, 60, 980, 280, (255, 248, 205))
    # soft clouds
    ellipse_box(90, 120, 300, 190, CLOUD)
    ellipse_box(180, 100, 380, 170, CLOUD)
    ellipse_box(700, 420, 900, 480, CLOUD)
    ellipse_box(760, 400, 950, 460, CLOUD)
    ellipse_box(60, 480, 220, 540, CLOUD)
    # grass at the bottom
    fill_rect(0, 860, W, H, GRASS)
    ellipse_box(-80, 820, W + 80, 920, GRASS_HI)
    # soft shadow under the box
    ellipse_box(230, 900, 794, 950, SHADOW)


def draw_box():
    # open side flaps
    polygon([(250, 700), (180, 620), (180, 770), (250, 780)], BOX_LIGHT)
    polygon([(774, 700), (844, 620), (844, 770), (774, 780)], BOX_LIGHT)
    # front face
    fill_rect(250, 700, 774, 920, BOX)
    # top rim
    fill_rect(250, 690, 774, 716, BOX_DARK)
    # tape strip down the middle
    fill_rect(498, 700, 526, 920, TAPE)
    # little heart stamped on the front
    hx, hy = 512, 830
    ellipse_box(hx - 24, hy - 18, hx - 2, hy + 6, HEART)
    ellipse_box(hx + 2, hy - 18, hx + 24, hy + 6, HEART)
    polygon([(hx - 24, hy - 2), (hx + 24, hy - 2), (hx, hy + 26)], HEART)


def draw_puppy():
    # --- floppy ears (behind the head) ---
    ellipse_box(288, 360, 392, 600, FUR_DARK)
    ellipse_box(632, 360, 736, 600, FUR_DARK)
    ellipse_box(306, 380, 378, 580, (222, 168, 92))
    ellipse_box(646, 380, 718, 580, (222, 168, 92))
    # --- head ---
    ellipse_box(322, 300, 702, 660, FUR)
    # forehead tuft
    polygon([(470, 318), (492, 268), (512, 312)], FUR_LIGHT)
    polygon([(512, 312), (536, 262), (556, 318)], FUR_LIGHT)
    # --- big shiny eyes ---
    for cx in (438, 586):
        ellipse_box(cx - 36, 420 - 42, cx + 36, 420 + 42, EYE)
        ellipse_box(cx - 15, 420 - 28, cx + 13, 420, WHITE)
        ellipse_box(cx + 14, 420 + 12, cx + 26, 420 + 24, WHITE)
    # happy eyebrow arcs
    arc(438, 386, 44, 22, 200.0, 340.0, 5, FUR_DARK)
    arc(586, 386, 44, 22, 200.0, 340.0, 5, FUR_DARK)
    # --- muzzle ---
    ellipse_box(417, 500, 607, 610, MUZZLE)
    # --- nose ---
    ellipse_box(482, 512, 542, 556, NOSE)
    ellipse_box(492, 518, 512, 534, (110, 80, 66))
    # --- mouth and tongue ---
    arc(500, 566, 13, 14, 10.0, 170.0, 4, MOUTH)
    arc(524, 566, 13, 14, 10.0, 170.0, 4, MOUTH)
    rounded_rect(490, 574, 534, 644, 18, TONGUE)
    thick_line(512, 592, 512, 636, 3, TONGUE_DARK)
    # --- blush cheeks ---
    ellipse_box(352, 520, 402, 552, BLUSH)
    ellipse_box(622, 520, 672, 552, BLUSH)
    # --- red scarf around the neck ---
    polygon([(392, 636), (632, 636), (648, 676), (376, 676)], SCARF)
    polygon([(392, 636), (632, 636), (620, 660), (404, 660)], SCARF_DARK)
    # scarf knot and tails hanging over the box rim
    ellipse_box(496, 648, 528, 676, SCARF_DARK)
    polygon([(500, 668), (524, 668), (532, 730), (508, 738), (496, 716)], SCARF)
    polygon([(512, 668), (530, 668), (546, 724), (528, 734), (514, 712)], SCARF_DARK)
    # --- paws gripping the box rim ---
    for cx in (372, 652):
        rounded_rect(cx - 40, 668, cx + 40, 736, 32, FUR)
        thick_line(cx - 14, 700, cx - 14, 728, 3, FUR_DARK)
        thick_line(cx + 14, 700, cx + 14, 728, 3, FUR_DARK)


def draw_heart(cx, cy, s, color):
    """A small heart centred on (cx, cy), s = half-width."""
    ellipse_box(cx - s, cy - s // 2, cx - 1, cy + s // 3, color)
    ellipse_box(cx + 1, cy - s // 2, cx + s, cy + s // 3, color)
    polygon([(cx - s, cy), (cx + s, cy), (cx, cy + s)], color)


def draw_extras():
    # floating hearts of love around the puppy
    draw_heart(232, 330, 26, HEART)
    draw_heart(800, 300, 20, HEART)
    draw_heart(852, 560, 24, HEART)
    draw_heart(168, 560, 18, HEART)
    # a tennis ball on the grass, right of the box
    fill_circle(868, 940, 46, (200, 225, 90))
    arc(868, 940, 46, 46, 55.0, 125.0, 6, WHITE)
    arc(868, 940, 46, 46, 235.0, 305.0, 6, WHITE)
    # little flowers on the grass
    for cx, cy in [(120, 950), (920, 830), (150, 850), (60, 990)]:
        for dx, dy in [(-10, 0), (10, 0), (0, -10), (0, 10)]:
            fill_circle(cx + dx, cy + dy, 8, WHITE)
        fill_circle(cx, cy, 8, (250, 200, 80))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw_background()
    draw_box()
    draw_puppy()
    draw_extras()
    png = encode_png()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, len(png)))


if __name__ == "__main__":
    main()
