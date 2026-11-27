#!/usr/bin/env python3
"""news-image-20261127 -- "TWO FIRES, ONE MAP".

One-image world-news poster for 27 November 2026.
Python 3.13 stdlib only. No network, no external files, no random/time.
Deterministic: running twice produces byte-identical PNG output.

Writes a single PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- palette ---
NAVY = (0x0B, 0x12, 0x20)
STEEL = (0x3A, 0x4A, 0x63)
ORANGE = (0xFF, 0x6B, 0x1A)
BONE = (0xF5, 0xF1, 0xE8)
GREY = (0x9A, 0xA7, 0xBD)
STRIP_BG = (0x16, 0x23, 0x3A)
WHITE = (0xFF, 0xFF, 0xFF)

W, H = 1024, 1024
MARGIN = 64

# ------------------------------------------------------------- 5x7 bitmap font
# Each glyph: 7 rows of 5 pixels, '#' = on, '.' = off.
_FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '\u00b7': ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    '\u2014': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (no trailing advance)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


# ------------------------------------------------------------------- canvas --
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def draw_line(self, x0, y0, x1, y1, color):
        """Bresenham line, 1 px thick."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set_px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def draw_thick_line(self, x0, y0, x1, y1, color, thick=2):
        """Line drawn thick by stamping small filled squares along it."""
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        half = thick // 2
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s // steps
            y = y0 + (y1 - y0) * s // steps
            self.fill_rect(x - half, y - half, thick, thick, color)

    def fill_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5) if r * r - dy * dy >= 0 else 0
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def draw_ring(self, cx, cy, r, color, thick=2):
        """Circle outline of radius r, line thickness `thick`."""
        half = thick // 2
        for deg in range(360):
            import math
            a = math.radians(deg)
            for dr in range(-half, half + 1):
                rr = r + dr
                x = cx + int(round(rr * math.cos(a)))
                y = cy + int(round(rr * math.sin(a)))
                self.set_px(x, y, color)

    def fill_polygon(self, points, color):
        """Even-odd scanline fill of a polygon given as [(x, y), ...]."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y_min = max(0, min(ys))
        y_max = min(self.h - 1, max(ys))
        n = len(points)
        for y in range(y_min, y_max + 1):
            xs = []
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = int(round(xs[k]))
                xb = int(round(xs[k + 1]))
                if xb >= xa:
                    self.fill_rect(xa, y, xb - xa + 1, 1, color)

    def draw_text(self, x, y, text, color, scale):
        """Draw bitmap text; returns pixel width drawn."""
        cx = x
        for ch in text:
            glyph = _FONT.get(ch)
            if glyph is None:
                cx += 6 * scale
                continue
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '1':
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale
        return cx - x - scale if text else 0

    def draw_text_centered(self, y, text, color, scale):
        w = text_width(text, scale)
        x = (self.w - w) // 2
        self.draw_text(x, y, text, color, scale)
        return x


# -------------------------------------------------------------- projection ---
def project(lon, lat):
    x = 64 + (lon + 180) / 360 * 896
    y = 230 + (75 - lat) / 130 * 570
    return int(round(x)), int(round(y))


CONTINENTS = {
    "north_america": [
        (-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 70),
        (-80, 73), (-65, 60), (-55, 52), (-60, 47), (-70, 42), (-75, 35),
        (-80, 32), (-85, 30), (-90, 21), (-95, 19), (-100, 17), (-105, 20),
        (-110, 23), (-115, 30), (-125, 40), (-125, 49), (-140, 60),
        (-155, 58), (-165, 60),
    ],
    "south_america": [
        (-80, 10), (-75, 7), (-70, 11), (-62, 10), (-55, 6), (-50, 0),
        (-45, -5), (-38, -8), (-40, -20), (-48, -28), (-55, -35), (-65, -40),
        (-70, -50), (-73, -53), (-70, -40), (-75, -30), (-78, -15),
        (-80, -5), (-80, 5),
    ],
    "africa": [
        (-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31),
        (35, 28), (43, 12), (51, 11), (48, 0), (40, -10), (35, -18),
        (32, -26), (28, -33), (20, -35), (15, -30), (12, -18), (9, 4),
        (4, 6), (-8, 5), (-15, 10),
    ],
    "europe": [
        (-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
        (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (32, 70),
        (40, 68), (45, 66), (40, 60), (35, 55), (30, 50), (28, 45),
        (23, 40), (19, 42), (12, 44), (8, 44), (3, 42), (0, 39), (-2, 37),
    ],
    "asia": [
        (40, 68), (50, 70), (60, 70), (70, 73), (80, 74), (95, 76),
        (110, 77), (130, 72), (150, 70), (162, 66), (170, 66), (178, 65),
        (170, 60), (162, 58), (158, 52), (150, 45), (142, 42), (135, 35),
        (130, 33), (127, 35), (122, 38), (120, 32), (115, 23), (110, 20),
        (105, 10), (100, 8), (95, 15), (90, 22), (85, 20), (80, 8),
        (75, 12), (70, 20), (65, 25), (60, 25), (55, 26), (50, 28),
        (48, 30), (45, 28), (42, 20), (40, 15), (38, 20), (35, 28),
    ],
    "australia": [
        (113, -22), (114, -30), (115, -35), (120, -34), (125, -32),
        (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
        (153, -32), (150, -27), (146, -19), (142, -15), (142, -11),
        (137, -12), (135, -15), (132, -12), (130, -13), (126, -14),
        (122, -17), (118, -20), (113, -22),
    ],
}

NODES = [
    # (lon, lat, label, label position: "right" / "bottom-right" / "left")
    (47.5, 29.4, "KUWAIT", "right"),
    (42.5, 17.0, "JAZAN", "bottom-right"),
    (-77.0, 38.9, "WASHINGTON", "left"),
    (116.4, 39.9, "BEIJING", "right"),
]

STRIPS = [
    ("GULF", "2 ITALIANS KILLED IN KUWAIT DRONE STRIKE",
     "KUWAIT BLAMES IRAN \u2014 TEHRAN DENIES, OFFERS JOINT PROBE"),
    ("RED SEA", "1 KILLED AT JAZAN REFINERY",
     "COALITION SAYS IT HIT 50 HOUTHI TARGETS IN YEMEN"),
    ("TRADE", "U.S. PROPOSES TARIFFS ON 14 PARTNERS",
     "CHINA 20%, UP TO 40% \u2014 TRUCE RUNS TO 10 JAN 2027"),
]


# ------------------------------------------------------------------ drawing --
def bezier_points(p0, p1, p2, steps=60):
    """Sample a quadratic Bezier curve; returns list of (x, y)."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) * (1 - t) * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) * (1 - t) * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((int(round(x)), int(round(y))))
    return pts


def draw_arc(cv, p0, p2, lift, color, dashed=False):
    """Arc from p0 to p2 bowed upward by `lift` px at the control point."""
    mx = (p0[0] + p2[0]) // 2
    my = (p0[1] + p2[1]) // 2 - lift
    pts = bezier_points(p0, (mx, my), p2)
    if not dashed:
        for a, b in zip(pts, pts[1:]):
            cv.draw_thick_line(a[0], a[1], b[0], b[1], color, 2)
    else:
        # Dash pattern along the sampled polyline: 9 px on, 7 px off.
        on_len, off_len = 9, 7
        dist = 0
        drawing = True
        prev = pts[0]
        for pt in pts[1:]:
            seg = max(abs(pt[0] - prev[0]), abs(pt[1] - prev[1]), 1)
            # Walk the segment in 1-px steps so dashes stay even.
            steps = max(abs(pt[0] - prev[0]), abs(pt[1] - prev[1]))
            for s in range(1, steps + 1):
                x = prev[0] + (pt[0] - prev[0]) * s // steps
                y = prev[1] + (pt[1] - prev[1]) * s // steps
                if drawing:
                    cv.fill_rect(x - 1, y - 1, 2, 2, color)
                dist += 1
                if drawing and dist >= on_len:
                    drawing = False
                    dist = 0
                elif not drawing and dist >= off_len:
                    drawing = True
                    dist = 0
            prev = pt


def draw_node(cv, lon, lat, label, pos):
    x, y = project(lon, lat)
    cv.draw_ring(x, y, 16, ORANGE, 2)
    cv.fill_circle(x, y, 10, ORANGE)
    cv.fill_circle(x, y, 3, WHITE)
    ly = y - 7  # vertically centred on the node (scale 2 => 14 px tall)
    if pos == "right":
        cv.draw_text(x + 22, ly, label, BONE, 2)
    elif pos == "left":
        w = text_width(label, 2)
        cv.draw_text(x - 22 - w, ly, label, BONE, 2)
    elif pos == "bottom-right":
        # Clear of the r=16 ring (bottom edge y+17) and of the arc end.
        cv.draw_text(x + 20, y + 20, label, BONE, 2)


def draw_strip(cv, y, label, headline, sub):
    cv.fill_rect(MARGIN, y, 896, 62, STRIP_BG)
    cv.fill_rect(MARGIN, y, 6, 62, ORANGE)
    tx = MARGIN + 20
    # Row 1: orange label (scale 2) + bone headline (scale 3), same baseline.
    lab_w = text_width(label, 2)
    cv.draw_text(tx, y + 12, label, ORANGE, 2)
    hx = tx + lab_w + 18
    # Shrink the headline one scale step if it would overflow the strip.
    hs = 3
    while hs > 1 and hx + text_width(headline, hs) > MARGIN + 896 - 16:
        hs -= 1
    cv.draw_text(hx, y + 9, headline, BONE, hs)
    # Row 2: grey sub-detail (scale 2).
    ss = 2
    while ss > 1 and tx + text_width(sub, ss) > MARGIN + 896 - 16:
        ss -= 1
    cv.draw_text(tx, y + 38, sub, GREY, ss)


def render():
    cv = Canvas(W, H, NAVY)

    # --- header ---
    cv.draw_text(MARGIN, 56, "THE WORLD ON FRIDAY", ORANGE, 2)
    cv.draw_text_centered(92, "TWO FIRES, ONE MAP", BONE, 7)
    cv.draw_text_centered(168, "FRIDAY \u00b7 27 NOVEMBER 2026", BONE, 3)
    cv.fill_rect(MARGIN, 196, 896, 2, ORANGE)

    # --- map ---
    for poly in CONTINENTS.values():
        pts = [project(lon, lat) for lon, lat in poly]
        cv.fill_polygon(pts, STEEL)

    # --- arcs ---
    kuwait = project(47.5, 29.4)
    jazan = project(42.5, 17.0)
    wash = project(-77.0, 38.9)
    beijing = project(116.4, 39.9)
    draw_arc(cv, kuwait, jazan, 40, ORANGE, dashed=False)
    draw_arc(cv, wash, beijing, 120, ORANGE, dashed=True)

    # --- nodes + labels ---
    for lon, lat, label, pos in NODES:
        draw_node(cv, lon, lat, label, pos)

    # --- storm caption ---
    cv.fill_rect(MARGIN, 770, 10, 10, ORANGE)
    cv.draw_text(MARGIN + 18, 769, "U.S. STORM: NEARLY 1M WITHOUT POWER",
                 GREY, 2)

    # --- fact strips ---
    for i, (label, headline, sub) in enumerate(STRIPS):
        draw_strip(cv, 820 + i * 70, label, headline, sub)

    return cv


# -------------------------------------------------------------- PNG encoding --
def chunk(ctype, data):
    out = struct.pack(">I", len(data)) + ctype + data
    out += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter 0 (none) per scanline
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = render()
    write_png(cv, os.path.join(out_dir, "entry.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
