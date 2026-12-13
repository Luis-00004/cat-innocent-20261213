#!/usr/bin/env python3
"""The Cat Is Innocent — one deterministic image, stdlib only.

An orange cat sits facing the camera with both front paws neatly
together and empty. Its large wall shadow, in profile, is holding
a big fish. No text: the joke is the contradiction.

Rendered with a tiny span-based rasterizer into a bytearray and
encoded as PNG with zlib — no third-party packages, so it runs in
a bare python3 image with no network.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
WALL = (246, 220, 171)
LIGHT = (250, 230, 188)
FLOOR = (184, 126, 76)
FLOOR_LINE = (158, 103, 58)
SKIRT = (214, 172, 112)
OUTLINE = (74, 44, 24)
ORANGE = (245, 146, 52)
ORANGE_DARK = (214, 104, 32)
CREAM = (255, 238, 205)
PINK = (240, 128, 140)
WHITE = (255, 255, 255)
PUPIL = (35, 25, 18)
SHADOW = (43, 30, 20)
SHADOW_SOFT = (92, 66, 42)

BUF = bytearray(W * H * 3)


def span(y, x0, x1, color):
    """Fill one horizontal run [x0, x1] on row y, clipped."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    BUF[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def fill_rect(x0, y0, x1, y1, color):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, color)


def fill_ellipse(cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            span(y, cx - dx, cx + dx, color)


def ellipse_box(box, color):
    x0, y0, x1, y1 = box
    fill_ellipse((x0 + x1) / 2, (y0 + y1) / 2,
                 (x1 - x0) / 2, (y1 - y0) / 2, color)


def ellipse_outlined(box, fill, outline, width):
    ellipse_box(box, outline)
    x0, y0, x1, y1 = box
    ellipse_box([x0 + width, y0 + width, x1 - width, y1 - width], fill)


def fill_polygon(points, color):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def thick_line(p1, p2, width, color):
    """Stamp filled circles along the segment (round caps/joins)."""
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / 2))
    r = width / 2
    for i in range(steps + 1):
        t = i / steps
        fill_ellipse(p1[0] + (p2[0] - p1[0]) * t,
                     p1[1] + (p2[1] - p1[1]) * t, r, r, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        thick_line(points[i], points[i + 1], width, color)


def polygon_outlined(points, fill, outline, width):
    fill_polygon(points, fill)
    for i in range(len(points)):
        thick_line(points[i], points[(i + 1) % len(points)],
                   width, outline)


def arc(box, start_deg, end_deg, width, color):
    """Ellipse arc; angles follow PIL: 0=east, growing clockwise."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
    sweep = (end_deg - start_deg) % 360
    steps = max(8, int(sweep * max(rx, ry) / 180))
    prev = None
    for i in range(steps + 1):
        a = math.radians(start_deg + sweep * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            thick_line(prev, p, width, color)
        prev = p


def rounded_rect(box, radius, color):
    x0, y0, x1, y1 = box
    r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)
    fill_rect(x0 + r, y0, x1 - r, y1, color)
    fill_rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_ellipse(cx, cy, r, r, color)


def rounded_rect_outlined(box, radius, fill, outline, width):
    rounded_rect(box, radius, outline)
    x0, y0, x1, y1 = box
    rounded_rect([x0 + width, y0 + width, x1 - width, y1 - width],
                 max(1, radius - width), fill)


def scaled(points, cx, cy, factor):
    return [(cx + (x - cx) * factor, cy + (y - cy) * factor)
            for x, y in points]


def draw_shadow_silhouette(dx, dy, color):
    """Flat, oversized profile silhouette on the right-hand wall."""
    def pt(x, y):
        return (x + dx, y + dy)

    def box(b):
        return [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy]

    # Tail: a curve rising behind the body, tip curled.
    polyline([pt(862, 705), pt(938, 615), pt(952, 490), pt(918, 400)],
             42, color)
    ellipse_box(box([896, 376, 940, 420]), color)
    # Sitting body in profile (taller and larger than the real cat).
    ellipse_box(box([625, 360, 905, 795]), color)
    ellipse_box(box([650, 600, 920, 800]), color)  # haunch bulge
    # Head in profile, facing left toward the real cat.
    ellipse_box(box([600, 165, 835, 400]), color)
    ellipse_box(box([578, 298, 685, 392]), color)  # short muzzle
    # Ears (two, the far one smaller and offset right).
    fill_polygon([pt(635, 215), pt(650, 95), pt(725, 185)], color)
    fill_polygon([pt(735, 185), pt(790, 80), pt(825, 205)], color)
    # Front legs reaching toward the fish.
    thick_line(pt(675, 480), pt(625, 540), 64, color)
    thick_line(pt(710, 665), pt(655, 625), 58, color)


def draw_shadow():
    # Soft offset halo so it reads as cast shadow, not a second cat.
    draw_shadow_silhouette(12, 8, SHADOW_SOFT)
    draw_shadow_silhouette(0, 0, SHADOW)

    # The fish, held horizontally across the shadow's chest. Drawn
    # with a wall-coloured outline so its silhouette separates from
    # the cat's instead of merging into one blob; the tail fin also
    # pokes past the body's right edge.
    cx, cy, rx, ry = 692, 568, 188, 80
    body = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        # Pinch the ends so the oval reads as a fish, not an egg.
        pinch = 1 - 0.35 * abs(math.cos(t)) ** 3
        body.append((cx + rx * math.cos(t),
                     cy + ry * pinch * math.sin(t)))
    tail = [(852, 568), (978, 468), (978, 668)]
    dorsal = [(672, 502), (738, 432), (798, 508)]
    for shape, scx, scy, f in ((tail, 915, 568, 1.10),
                               (dorsal, 735, 480, 1.16),
                               (body, cx, cy, 1.075)):
        fill_polygon(scaled(shape, scx, scy, f), WALL)
        fill_polygon(shape, SHADOW)

    # Paws gripping the fish, also outlined so the grip is visible.
    ellipse_outlined([592, 478, 668, 548], SHADOW, WALL, 10)
    ellipse_outlined([618, 600, 694, 668], SHADOW, WALL, 10)

    # Fish eye and gill: holes of wall colour in the silhouette.
    # Eye is oversized so "fish" survives a 128px thumbnail.
    ellipse_box([545, 527, 583, 565], WALL)
    arc([585, 498, 685, 638], 300, 60, 10, WALL)


def draw_cat():
    # Tail curled neatly around the right side of the body.
    arc([105, 600, 565, 905], 300, 95, 58, ORANGE_DARK)
    arc([105, 600, 565, 905], 300, 95, 42, ORANGE)

    # Body: big pear shape, cream belly, bold flank stripes.
    ellipse_outlined([130, 420, 515, 875], ORANGE, OUTLINE, 9)
    ellipse_box([215, 560, 435, 860], CREAM)
    for y in (520, 600, 680):
        thick_line((150, y), (215, y + 18), 20, ORANGE_DARK)
        thick_line((500, y), (435, y + 18), 20, ORANGE_DARK)

    # Two front legs, side by side, paws together and empty.
    for x0 in (248, 348):
        rounded_rect_outlined([x0, 640, x0 + 62, 855], 30,
                              ORANGE, OUTLINE, 8)
        ellipse_outlined([x0 - 8, 815, x0 + 70, 880],
                         CREAM, OUTLINE, 8)
        for tx in (x0 + 16, x0 + 38):  # toe lines
            thick_line((tx, 838), (tx, 862), 6, OUTLINE)

    # Ears with pink inners.
    polygon_outlined([(185, 265), (205, 95), (310, 205)],
                     ORANGE, OUTLINE, 9)
    polygon_outlined([(465, 265), (445, 95), (340, 205)],
                     ORANGE, OUTLINE, 9)
    fill_polygon([(212, 240), (222, 145), (282, 205)], PINK)
    fill_polygon([(438, 240), (428, 145), (368, 205)], PINK)

    # Head, forehead stripes, cream muzzle.
    ellipse_outlined([155, 175, 495, 515], ORANGE, OUTLINE, 9)
    for x in (275, 325, 375):
        thick_line((x, 195), (x, 245), 16, ORANGE_DARK)
    ellipse_box([235, 385, 420, 505], CREAM)

    # Big innocent eyes looking straight at the camera.
    for cx in (255, 395):
        ellipse_outlined([cx - 42, 285, cx + 42, 385],
                         WHITE, OUTLINE, 7)
        ellipse_box([cx - 26, 300, cx + 26, 372], PUPIL)
        ellipse_box([cx - 14, 308, cx + 6, 332], WHITE)
        ellipse_box([cx + 8, 345, cx + 20, 359], WHITE)

    # Nose and tiny innocent mouth.
    polygon_outlined([(305, 415), (350, 415), (327, 442)],
                     PINK, OUTLINE, 5)
    arc([292, 432, 328, 468], 15, 165, 7, OUTLINE)
    arc([327, 432, 363, 468], 15, 165, 7, OUTLINE)

    # Whiskers.
    for y, dy in ((420, -14), (448, 4), (476, 22)):
        thick_line((245, y), (130, y + dy), 6, OUTLINE)
        thick_line((410, y), (525, y + dy), 6, OUTLINE)


def render():
    fill_rect(0, 0, W - 1, H - 1, WALL)
    # Warm wall with a soft light pool behind the cat.
    ellipse_box([-180, 40, 700, 820], LIGHT)
    fill_rect(0, 770, W - 1, H - 1, FLOOR)
    for x in range(0, W, 170):
        thick_line((x, 1024), (x + 90, 770), 6, FLOOR_LINE)
    fill_rect(0, 752, W - 1, 776, SKIRT)
    draw_shadow()
    draw_cat()


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path):
    raw = bytearray()
    row = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += BUF[y * row:(y + 1) * row]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    render()
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    write_png(out)
    print(out)


if __name__ == "__main__":
    main()
