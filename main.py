#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, zero remorse.

Pure-stdlib editorial cartoon renderer (no image libraries in the sandbox).
Draws with scanline primitives at 2x, box-downsamples, and writes a
1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).

The gag, in one frame: the centre seat cushion has burst along its seam --
torn fabric flaps peel back either side of the dog, springs pop out of the
cavity, stuffing drifts over the arms, the rug and the dog himself -- and
the golden retriever sits proudly in the middle of the wreckage, one paw
raised in a talk-to-the-paw gesture, half-lidded eyes sliding sideways,
insisting he has never seen this sofa before.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW = W * SS

INK = (43, 32, 28)
WALL = (246, 223, 174)
WALL_D = (238, 206, 146)
FLOOR = (205, 142, 82)
FLOOR_D = (182, 120, 64)
RUG = (172, 66, 58)
RUG_L = (196, 92, 76)
TEAL = (20, 102, 107)
TEAL_D = (13, 74, 80)
TEAL_L = (38, 134, 138)
CAVITY = (46, 36, 38)
GOLD = (238, 166, 52)
GOLD_D = (203, 124, 32)
GOLD_DD = (170, 96, 24)
GOLD_L = (252, 205, 116)
CREAM_FUR = (253, 234, 192)
FLUFF = (255, 253, 246)
FLUFF_S = (205, 214, 220)
PINK = (242, 140, 132)
PAD = (146, 84, 70)
STEEL = (150, 158, 166)
WHITE = (255, 255, 255)

canvas = bytearray(bytes(WALL) * (CW * CW))


def span(y, x0, x1, color):
    y = int(round(y * SS))
    if y < 0 or y >= CW:
        return
    a = max(0, int(round(x0 * SS)))
    b = min(CW, int(round(x1 * SS)))
    if b <= a:
        return
    row = bytes(color) * (b - a)
    for yy in range(y, min(CW, y + SS)):
        i = (yy * CW + a) * 3
        canvas[i:i + (b - a) * 3] = row


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0), int(y1)):
        span(y, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i], nodes[i + 1], color)


def thick_line(x1, y1, x2, y2, w, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, color)


def polyline(points, w, color, close=False):
    pts = list(points) + ([points[0]] if close else [])
    for a, b in zip(pts, pts[1:]):
        thick_line(a[0], a[1], b[0], b[1], w, color)


def arc(cx, cy, rx, ry, a0, a1, w, color):
    steps = 64
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], w, color)
        prev = p


def outlined_ellipse(cx, cy, rx, ry, fill, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, fill)


def outlined_rrect(x0, y0, x1, y1, r, fill, ow=5):
    rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
    rrect(x0, y0, x1, y1, r, fill)


class Rng:
    """Tiny deterministic LCG so every run paints the identical picture."""

    def __init__(self, seed):
        self.state = seed & 0x7FFFFFFF

    def next(self):
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return self.state / 0x7FFFFFFF

    def between(self, lo, hi):
        return lo + (hi - lo) * self.next()


def tuft(cx, cy, scale, rng):
    """One irregular puff of cushion stuffing, shaded underneath."""
    blobs = []
    for _ in range(7):
        blobs.append((rng.between(-42, 42), rng.between(-16, 16), rng.between(17, 36)))
    blobs.append((0, 0, 34))
    for dx, dy, r in blobs:
        circle(cx + dx * scale, cy + (dy + 5) * scale, r * scale, FLUFF_S)
    for dx, dy, r in blobs:
        circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)
    arc(cx - 8 * scale, cy + 2 * scale, 17 * scale, 11 * scale, 200, 330, max(2.5, 3.5 * scale), FLUFF_S)


FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def text(cx, cy, s, px, color):
    """Chunky hand-cut lettering, drawn twice offset for a bold weight."""
    for ox, oy in ((0, 0), (px * 0.45, 0), (0, px * 0.45)):
        w = len(s) * 6 * px - px
        x = cx - w / 2 + ox
        for ch in s:
            glyph = FONT[ch]
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == "#":
                        rect(x + col * px, cy + oy + row * px,
                             x + (col + 1) * px, cy + oy + (row + 1) * px, color)
            x += 6 * px


def spring(x, y, height, lean):
    """A coil spring that has escaped the cushion."""
    pts = []
    coils = 5
    for i in range(coils * 2 + 1):
        t = i / (coils * 2)
        pts.append((x + lean * t + (26 if i % 2 else -26) * (1 - t * 0.4), y - height * t))
    polyline(pts, 9, INK)
    polyline(pts, 5, STEEL)


def draw():
    rng = Rng(20261215)

    # ---- room ----
    rect(0, 0, 1024, 806, WALL)
    for x in range(64, 1024, 128):  # faint wallpaper stripes
        rect(x, 0, x + 26, 806, WALL_D)
    rect(0, 806, 1024, 1024, FLOOR)
    thick_line(0, 806, 1024, 806, 6, FLOOR_D)
    for x in range(-40, 1100, 150):
        thick_line(x, 806, x - 70, 1024, 4, FLOOR_D)
    ellipse(512, 918, 452, 96, INK)
    ellipse(512, 914, 446, 92, RUG)
    ellipse(512, 914, 392, 74, RUG_L)
    ellipse(512, 914, 330, 56, RUG)

    # ---- sofa ----
    outlined_rrect(104, 348, 920, 648, 44, TEAL, 6)          # back
    for x0, x1 in ((128, 382), (390, 634), (642, 896)):      # back cushions
        outlined_rrect(x0, 372, x1, 566, 30, TEAL_L, 4)
        for bx in (x0 + 64, (x0 + x1) // 2, x1 - 64):        # tufting buttons
            circle(bx, 470, 7, TEAL_D)
    outlined_rrect(104, 606, 920, 798, 32, TEAL_D, 6)        # seat base
    outlined_rrect(146, 592, 378, 702, 24, TEAL_L, 5)        # intact left cushion
    outlined_rrect(646, 592, 878, 702, 24, TEAL_L, 5)        # intact right cushion
    # piping on the survivors
    polyline([(166, 612), (358, 612), (358, 682), (166, 682)], 4, TEAL_D, close=True)
    polyline([(666, 612), (858, 612), (858, 682), (666, 682)], 4, TEAL_D, close=True)
    # arms with scrolls
    outlined_rrect(58, 478, 198, 802, 46, TEAL, 6)
    outlined_rrect(826, 478, 966, 802, 46, TEAL, 6)
    circle(128, 540, 40, TEAL_L)
    arc(128, 540, 40, 40, 0, 360, 5, TEAL_D)
    circle(896, 540, 40, TEAL_L)
    arc(896, 540, 40, 40, 0, 360, 5, TEAL_D)
    rect(146, 796, 180, 856, INK)                            # legs
    rect(844, 796, 878, 856, INK)

    # ---- the exploded centre cushion ----
    # dark cavity where the seat used to be
    polygon([(372, 606), (452, 578), (572, 578), (652, 606), (664, 706),
             (584, 742), (440, 742), (360, 706)], INK)
    polygon([(384, 614), (456, 590), (568, 590), (640, 614), (650, 698),
             (580, 730), (444, 730), (374, 698)], CAVITY)
    # torn fabric flaps peeling back either side, jagged edges + stitching
    left_flap = [(390, 596), (272, 516), (312, 584), (238, 562), (292, 646),
                 (230, 668), (326, 724), (394, 704)]
    right_flap = [(634, 596), (752, 516), (712, 584), (786, 562), (732, 646),
                  (794, 668), (698, 724), (630, 704)]
    polygon(left_flap, INK)
    polygon([(x + 7, y + 4) for x, y in left_flap], (222, 201, 164))
    polygon(right_flap, INK)
    polygon([(x - 7, y + 4) for x, y in right_flap], (222, 201, 164))
    for i in range(6):  # loose seam threads
        thick_line(320 + i * 8, 560 + i * 22, 292 + i * 6, 586 + i * 22, 3, CREAM_FUR)
        thick_line(704 - i * 8, 560 + i * 22, 732 - i * 6, 586 + i * 22, 3, CREAM_FUR)
    # springs popping out of the wreck
    spring(352, 640, 118, -34)
    spring(672, 640, 132, 40)
    # short burst ticks radiating from the cushion, clear of the dog
    for ang in (200, 228, 312, 340):
        a = math.radians(ang)
        x1, y1 = 512 + 268 * math.cos(a), 648 + 204 * math.sin(a)
        x2, y2 = 512 + 306 * math.cos(a), 648 + 234 * math.sin(a)
        thick_line(x1, y1, x2, y2, 10, INK)

    # stuffing everywhere: drifts on the seat, arms and rug, tufts mid-air
    for cx, cy, s in ((318, 626, 1.0), (706, 626, 1.0), (248, 692, 0.9),
                      (776, 692, 0.9), (512, 728, 1.55), (512, 796, 1.05),
                      (128, 470, 0.8), (896, 470, 0.8), (206, 772, 0.95),
                      (818, 772, 0.95), (150, 896, 1.05), (874, 896, 1.05),
                      (512, 946, 1.2), (330, 884, 0.8), (694, 884, 0.8)):
        tuft(cx, cy, s, rng)
    for cx, cy, s in ((168, 292, 0.55), (856, 272, 0.6), (262, 176, 0.42),
                      (772, 150, 0.46), (96, 420, 0.45), (932, 412, 0.45),
                      (420, 128, 0.36), (618, 116, 0.36)):
        tuft(cx, cy, s, rng)
    # a cushion button, launched
    circle(806, 356, 13, INK)
    circle(806, 356, 9, TEAL_D)
    arc(742, 392, 66, 40, 300, 20, 4, GOLD_DD)

    # ---- the dog, enthroned in the wreckage ----
    # tail sweeping out to the right, feathers of fluff along it
    arc(648, 700, 132, 66, -36, 148, 52, INK)
    arc(648, 700, 132, 66, -36, 148, 40, GOLD)
    arc(648, 700, 132, 66, -36, 60, 18, GOLD_L)
    # haunches
    outlined_ellipse(394, 676, 92, 96, GOLD, 6)
    outlined_ellipse(630, 676, 92, 96, GOLD, 6)
    arc(394, 676, 62, 66, 40, 300, 5, GOLD_D)
    arc(630, 676, 62, 66, 240, 140, 5, GOLD_D)
    # chest held high
    polygon([(424, 462), (600, 462), (652, 726), (372, 726)], GOLD)
    polyline([(424, 462), (372, 726)], 8, INK)
    polyline([(600, 462), (652, 726)], 8, INK)
    ellipse(512, 596, 96, 142, CREAM_FUR)
    for yy in (540, 610, 680):  # soft chest-fur scallops
        arc(512, yy, 58, 26, 25, 155, 5, GOLD_L)
    # planted front leg (viewer left)
    outlined_rrect(420, 592, 480, 758, 26, GOLD, 6)
    outlined_ellipse(450, 768, 48, 26, GOLD_L, 5)
    for px in (432, 450, 468):
        thick_line(px, 752, px, 774, 5, GOLD_DD)
    # raised front leg (viewer right): talk to the paw
    thick_line(618, 604, 712, 508, 64, INK)
    thick_line(618, 604, 712, 508, 50, GOLD)
    outlined_ellipse(736, 464, 54, 62, GOLD_L, 6)
    ellipse(736, 486, 27, 21, PAD)                            # main pad
    for tx, ty in ((700, 436), (728, 422), (756, 422), (780, 440)):
        ellipse(tx, ty, 12, 15, PAD)                          # toe beans

    # ears: long, floppy, darker gold, feathered tips
    for mirror in (1, -1):
        cx = 512 + mirror * 118
        pts = [(512 + mirror * 66, 292), (cx + mirror * 44, 330),
               (cx + mirror * 40, 492), (cx - mirror * 6, 552),
               (512 + mirror * 58, 496), (512 + mirror * 70, 378)]
        polygon(pts, GOLD_D)
        polyline(pts[:5], 8, INK)
        thick_line(cx + mirror * 18, 360, cx + mirror * 12, 500, 6, GOLD_DD)

    # head, chin up, utterly unbothered
    outlined_ellipse(512, 388, 134, 122, GOLD, 6)
    ellipse(512, 322, 108, 60, GOLD_L)
    for sx in (-1, 1):  # cheek feathering
        polygon([(512 + sx * 118, 420), (512 + sx * 152, 470), (512 + sx * 104, 492)], GOLD)
    # muzzle
    outlined_ellipse(512, 454, 76, 54, CREAM_FUR, 5)
    outlined_ellipse(512, 424, 32, 22, INK, 2)
    ellipse(499, 415, 11, 6, (128, 118, 124))
    thick_line(512, 446, 512, 462, 5, INK)
    # smirk: one corner lifted higher than the other
    arc(500, 458, 40, 26, 24, 148, 8, INK)
    thick_line(538, 472, 552, 460, 8, INK)
    # half-lidded eyes sliding away from the evidence
    for ex in (450, 574):
        outlined_ellipse(ex, 384, 30, 24, WHITE, 4)
        circle(ex - 13, 388, 11, INK)                         # pupils look left
        circle(ex - 17, 383, 4, WHITE)
        polygon([(ex - 34, 356), (ex + 34, 356), (ex + 34, 376), (ex - 34, 382)], GOLD)
        thick_line(ex - 32, 380, ex + 32, 374, 8, INK)        # heavy lids
    thick_line(418, 332, 480, 320, 9, GOLD_DD)                # one brow raised
    thick_line(544, 344, 606, 340, 9, GOLD_DD)
    ellipse(408, 448, 25, 14, PINK)                           # innocent blush
    ellipse(616, 448, 25, 14, PINK)
    # the evidence, worn: fluff hat, fluff on the nose, fluff at the mouth
    tuft(500, 252, 0.9, rng)
    tuft(548, 414, 0.34, rng)
    tuft(566, 486, 0.42, rng)
    tuft(646, 712, 0.66, rng)

    # ---- speech bubble: the denial itself ----
    polygon([(648, 192), (574, 296), (712, 224)], WHITE)
    polyline([(648, 192), (574, 296)], 7, INK)
    polyline([(712, 224), (574, 296)], 7, INK)
    outlined_rrect(164, 48, 860, 210, 42, WHITE, 6)
    text(512, 82, "I HAVE NEVER SEEN", 6.1, INK)
    text(512, 138, "THIS SOFA BEFORE.", 6.1, INK)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = row0 + 2 * x * 3
            i1 = row1 + 2 * x * 3
            for c in range(3):
                raw.append((canvas[i0 + c] + canvas[i0 + 3 + c] +
                            canvas[i1 + c] + canvas[i1 + 3 + c] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
