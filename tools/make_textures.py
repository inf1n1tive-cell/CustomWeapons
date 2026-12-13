"""Erzeugt die Pixel-Art-Texturen fuer den Schattenspeer (Java + Bedrock).

Aufruf:  python3 tools/make_textures.py
"""
import math
import os
import random

from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), "..")

# Palette (Netherit + Schatten-Violett)
OUTLINE = (14, 10, 16, 255)
SHAFT_D = (38, 28, 30, 255)
SHAFT_M = (58, 44, 44, 255)
SHAFT_L = (82, 64, 62, 255)
WRAP_D = (52, 26, 74, 255)
WRAP_L = (96, 52, 138, 255)
NETH_D = (34, 30, 36, 255)
NETH_M = (60, 52, 60, 255)
NETH_L = (98, 88, 98, 255)
NETH_H = (140, 128, 140, 255)
GLOW = (170, 110, 225, 255)
GLOW_L = (214, 170, 250, 255)


def draw_spear(size: int, seed: int = 7) -> Image.Image:
    rnd = random.Random(seed)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    s = size / 16.0

    # Achse: von unten links (Griffende) nach oben rechts (Spitze)
    ax0, ay0 = 1.2 * s, size - 1.2 * s
    ax1, ay1 = size - 0.9 * s, 0.9 * s
    L = math.hypot(ax1 - ax0, ay1 - ay0)
    ux, uy = (ax1 - ax0) / L, (ay1 - ay0) / L
    nx, ny = -uy, ux  # Normale

    shaft_w = 0.72 * s
    blade_start, guard_t = 0.60, 0.585

    def classify(x, y):
        dx, dy = x - ax0, y - ay0
        t = (dx * ux + dy * uy) / L
        d = dx * nx + dy * ny
        if t < 0 or t > 1:
            return None
        # Griffende (Netherit-Kappe)
        if t < 0.07:
            if abs(d) < shaft_w * 1.15:
                return ("cap", t, d)
            return None
        # Parierstueck
        if guard_t - 0.035 < t < guard_t + 0.02 and abs(d) < shaft_w * 2.6:
            return ("guard", t, d)
        # Klinge (Blattform)
        if t >= blade_start:
            k = (t - blade_start) / (1 - blade_start)
            half = 2.4 * s * (math.sin(math.pi * min(1, k * 1.15)) ** 0.75) * (1 - k) ** 0.35 + 0.35 * s * (1 - k)
            if abs(d) < half:
                return ("blade", k, d / max(half, 1e-6))
            return None
        # Schaft
        if abs(d) < shaft_w:
            wrap = 0.18 < t < 0.34
            return ("wrap" if wrap else "shaft", t, d)
        return None

    cells = {}
    for y in range(size):
        for x in range(size):
            c = classify(x + 0.5, y + 0.5)
            if c:
                cells[(x, y)] = c

    for (x, y), (kind, t, d) in cells.items():
        light = d < 0  # Lichtseite oben links
        if kind == "shaft":
            col = SHAFT_L if light else SHAFT_M
            if rnd.random() < 0.15:
                col = SHAFT_D
        elif kind == "wrap":
            band = int(t * size * 1.4) % 2 == 0
            col = WRAP_L if (band and light) else WRAP_D
        elif kind == "cap":
            col = NETH_L if light else NETH_M
        elif kind == "guard":
            col = NETH_H if light else NETH_M
        else:  # blade, d ist hier relativ -1..1
            if abs(d) < 0.22:
                col = GLOW_L if t > 0.55 else GLOW  # leuchtende Mittelrippe
            elif d < 0:
                col = NETH_H if d < -0.7 else NETH_L
            else:
                col = NETH_D if d > 0.7 else NETH_M
        px[x, y] = col

    # Umrandung
    for (x, y) in list(cells):
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + ox, y + oy)
            if 0 <= q[0] < size and 0 <= q[1] < size and q not in cells and px[q][3] == 0:
                px[q] = OUTLINE

    # Rauchwolken-Akzente an der Klinge (halbtransparent)
    if size >= 32:
        for _ in range(int(6 * s)):
            t = rnd.uniform(0.62, 0.95)
            off = rnd.choice((-1, 1)) * rnd.uniform(2.6, 3.6) * s
            x = int(ax0 + ux * L * t + nx * off)
            y = int(ay0 + uy * L * t + ny * off)
            if 0 <= x < size and 0 <= y < size and px[x, y][3] == 0:
                px[x, y] = (150, 120, 175, rnd.choice((70, 100, 130)))
    return img


def main():
    icon = draw_spear(16)
    hand = draw_spear(32)

    java_tex = os.path.join(ROOT, "packs/java/assets/customweapons/textures/item")
    os.makedirs(java_tex, exist_ok=True)
    icon.save(os.path.join(java_tex, "netherite_spear.png"))
    hand.save(os.path.join(java_tex, "netherite_spear_in_hand.png"))

    bed_tex = os.path.join(ROOT, "packs/bedrock/textures/items")
    os.makedirs(bed_tex, exist_ok=True)
    hand.save(os.path.join(bed_tex, "customweapons_netherite_spear.png"))

    # Pack-Icons
    big = hand.resize((128, 128), Image.NEAREST)
    bg = Image.new("RGBA", (128, 128), (24, 16, 32, 255))
    bg.alpha_composite(big)
    bg.save(os.path.join(ROOT, "packs/java/pack.png"))
    bg.save(os.path.join(ROOT, "packs/bedrock/pack_icon.png"))


if __name__ == "__main__":
    main()
