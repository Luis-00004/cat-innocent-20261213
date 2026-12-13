#!/usr/bin/env python3
"""The Cat Is Innocent — one deterministic image.

An orange cat sits facing the camera with both front paws neatly
together and empty. Its large wall shadow, in profile, is holding
a big fish. No text: the joke is the contradiction.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

W = H = 1024
WALL = (246, 220, 171)
WALL_SHADE = (238, 205, 147)
FLOOR = (184, 126, 76)
FLOOR_LINE = (158, 103, 58)
OUTLINE = (74, 44, 24)
ORANGE = (245, 146, 52)
ORANGE_DARK = (214, 104, 32)
CREAM = (255, 238, 205)
PINK = (240, 128, 140)
SHADOW = (43, 30, 20)
SHADOW_SOFT = (92, 66, 42)


def ellipse(d, box, **kw):
    d.ellipse(box, **kw)


def draw_shadow(img):
    """Flat, oversized profile silhouette on the right-hand wall."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = SHADOW + (255,)

    # Tail: a curve rising behind the body, tip curled.
    d.line([(862, 705), (938, 615), (952, 490), (918, 400)],
           fill=c, width=42, joint="curve")
    d.ellipse([896, 376, 940, 420], fill=c)

    # Sitting body in profile (taller and larger than the real cat).
    d.ellipse([625, 360, 905, 795], fill=c)
    # Haunch bulge at the base.
    d.ellipse([650, 600, 920, 800], fill=c)

    # Head in profile, facing left toward the real cat, slightly
    # tilted: muzzle pushed left and down.
    d.ellipse([600, 165, 835, 400], fill=c)
    # Small rounded muzzle (kept short so it stays feline).
    d.ellipse([578, 298, 685, 392], fill=c)
    # Ears (two, the far one smaller and offset right).
    d.polygon([(635, 215), (650, 95), (725, 185)], fill=c)
    d.polygon([(735, 185), (790, 80), (825, 205)], fill=c)

    # Front leg reaching down-left toward the fish.
    d.line([(675, 480), (625, 540)], fill=c, width=64, joint="curve")
    # Second leg reaching under the fish.
    d.line([(710, 665), (655, 625)], fill=c, width=58, joint="curve")

    # The fish, held horizontally across the shadow's chest. It is
    # drawn after the body with a wall-coloured outline so its
    # silhouette separates from the cat's instead of merging into
    # one blob; the tail fin also pokes past the body's right edge.
    import math
    cx, cy, rx, ry = 692, 568, 188, 80
    body = []
    for i in range(49):
        t = 2 * math.pi * i / 48
        # Pinch the ends so the oval reads as a fish, not an egg.
        pinch = 1 - 0.35 * abs(math.cos(t)) ** 3
        body.append((cx + rx * math.cos(t), cy + ry * pinch * math.sin(t)))
    wall = WALL + (255,)
    d.polygon([(852, 568), (978, 468), (978, 668)], fill=c,
              outline=wall, width=14)
    d.polygon([(672, 502), (738, 432), (798, 508)], fill=c,
              outline=wall, width=12)
    d.polygon(body, fill=c, outline=wall, width=14)

    # Paws gripping the fish, also outlined so the grip is visible.
    d.ellipse([592, 478, 668, 548], fill=c, outline=wall, width=10)
    d.ellipse([618, 600, 694, 668], fill=c, outline=wall, width=10)

    # Soft halo so it reads as cast shadow, not a second cat:
    # blurred, lighter copy behind the crisp silhouette.
    soft = layer.filter(ImageFilter.GaussianBlur(14))
    tinted = Image.new("RGBA", (W, H), SHADOW_SOFT + (0,))
    tinted.putalpha(soft.split()[3].point(lambda a: int(a * 0.55)))
    img.paste(Image.alpha_composite(
        Image.new("RGBA", (W, H), (0, 0, 0, 0)), tinted), (10, 6), tinted)
    img.paste(layer, (0, 0), layer)

    # Fish eye: a hole of wall colour in the silhouette.
    d2 = ImageDraw.Draw(img)
    d2.ellipse([548, 530, 580, 562], fill=WALL)
    # Gill curve, also wall colour, to sell "fish" at thumbnail size.
    d2.arc([585, 498, 685, 638], start=300, end=60, fill=WALL, width=10)


def draw_cat(img):
    d = ImageDraw.Draw(img)

    # Tail curled neatly around the right side of the body.
    d.arc([105, 600, 565, 905], start=300, end=95,
          fill=ORANGE_DARK, width=58)
    d.arc([105, 600, 565, 905], start=300, end=95,
          fill=ORANGE, width=42)

    # Body: big pear shape.
    ellipse(d, [130, 420, 515, 875], fill=ORANGE,
            outline=OUTLINE, width=9)
    # Cream belly.
    ellipse(d, [215, 560, 435, 860], fill=CREAM)
    # A few bold stripes on the flanks.
    for y in (520, 600, 680):
        d.line([(150, y), (215, y + 18)], fill=ORANGE_DARK, width=20)
        d.line([(500, y), (435, y + 18)], fill=ORANGE_DARK, width=20)

    # Two front legs, side by side, paws together and empty.
    for x0 in (248, 348):
        d.rounded_rectangle([x0, 640, x0 + 62, 855], radius=30,
                            fill=ORANGE, outline=OUTLINE, width=8)
        ellipse(d, [x0 - 8, 815, x0 + 70, 880], fill=CREAM,
                outline=OUTLINE, width=8)
        # Toe lines.
        for tx in (x0 + 16, x0 + 38):
            d.line([(tx, 838), (tx, 862)], fill=OUTLINE, width=6)

    # Ears.
    d.polygon([(185, 265), (205, 95), (310, 205)], fill=ORANGE,
              outline=OUTLINE, width=9)
    d.polygon([(465, 265), (445, 95), (340, 205)], fill=ORANGE,
              outline=OUTLINE, width=9)
    d.polygon([(212, 240), (222, 145), (282, 205)], fill=PINK)
    d.polygon([(438, 240), (428, 145), (368, 205)], fill=PINK)

    # Head.
    ellipse(d, [155, 175, 495, 515], fill=ORANGE,
            outline=OUTLINE, width=9)
    # Forehead stripes.
    for x in (275, 325, 375):
        d.line([(x, 195), (x, 245)], fill=ORANGE_DARK, width=16)
    # Cream muzzle.
    ellipse(d, [235, 385, 420, 505], fill=CREAM)

    # Big innocent eyes looking straight at the camera.
    for cx in (255, 395):
        ellipse(d, [cx - 42, 285, cx + 42, 385], fill=(255, 255, 255),
                outline=OUTLINE, width=7)
        ellipse(d, [cx - 26, 300, cx + 26, 372], fill=(35, 25, 18))
        ellipse(d, [cx - 14, 308, cx + 6, 332], fill=(255, 255, 255))
        ellipse(d, [cx + 8, 345, cx + 20, 359], fill=(255, 255, 255))

    # Nose and tiny innocent mouth.
    d.polygon([(305, 415), (350, 415), (327, 442)], fill=PINK,
              outline=OUTLINE, width=5)
    d.arc([292, 432, 328, 468], start=15, end=165,
          fill=OUTLINE, width=7)
    d.arc([327, 432, 363, 468], start=15, end=165,
          fill=OUTLINE, width=7)

    # Whiskers.
    for y, dy in ((420, -14), (448, 4), (476, 22)):
        d.line([(245, y), (130, y + dy)], fill=OUTLINE, width=6)
        d.line([(410, y), (525, y + dy)], fill=OUTLINE, width=6)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    img = Image.new("RGB", (W, H), WALL)
    d = ImageDraw.Draw(img)
    # Warm wall with a soft light pool behind the cat.
    d.ellipse([-180, 40, 700, 820], fill=(250, 230, 188))
    d.rectangle([0, 770, W, H], fill=FLOOR)
    for x in range(0, W, 170):
        d.line([(x, 1024), (x + 90, 770)], fill=FLOOR_LINE, width=6)
    d.rectangle([0, 752, W, 776], fill=(214, 172, 112))

    draw_shadow(img)
    draw_cat(img)

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    print(out)


if __name__ == "__main__":
    main()
