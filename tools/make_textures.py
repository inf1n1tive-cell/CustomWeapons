"""Erzeugt das Inventar-Icon des Schattenspeers (Java + Bedrock) und die Pack-Icons.

Aufruf:  python3 tools/make_textures.py

Stil nach Vorlage: pflaumenfarbener Schaft, goldener Griff, dunkler Kragen,
graue Kopfplatten, graue Metallkappe. Spitze oben rechts (normale Icon-Richtung).
"""
import os

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

OUT = (24, 12, 20, 255)
PLUM_D = (52, 22, 38, 255)
PLUM_M = (84, 34, 60, 255)
PLUM_L = (110, 48, 82, 255)
PLUM_H = (140, 64, 108, 255)
GOLD_D = (104, 58, 14, 255)
GOLD_M = (176, 108, 18, 255)
GOLD_L = (224, 160, 34, 255)
GOLD_H = (246, 196, 72, 255)
GRAY_DD = (18, 18, 30, 255)
GRAY_D = (40, 40, 50, 255)
GRAY_M = (66, 66, 74, 255)
GRAY_L = (90, 90, 96, 255)
GRAY_H = (128, 128, 134, 255)


def draw_icon() -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()

    def put(x, y, c):
        if 0 <= x < 16 and 0 <= y < 16:
            px[x, y] = c

    # Schaft: zwei Pixel breit entlang x+y=15 (hell) und x+y=16 (dunkel)
    for x in range(2, 10):
        y = 15 - x
        grip = 5 <= x <= 6
        if grip:
            put(x, y, GOLD_H if x % 2 == 0 else GOLD_L)
            put(x, y + 1, GOLD_M if x % 2 == 0 else GOLD_D)
        else:
            put(x, y, PLUM_H if x % 2 == 0 else PLUM_L)
            put(x, y + 1, PLUM_M if x % 2 == 0 else PLUM_D)
    # Goldbaender unter dem Kragen und ueber der Kappe
    put(8, 7, GOLD_L)
    put(8, 8, GOLD_M)

    # Metallkappe unten links
    for x, y in ((1, 13), (2, 13), (1, 14), (2, 14)):
        put(x, y, GRAY_L)
    put(1, 13, GRAY_H)
    put(2, 14, GRAY_M)
    put(0, 15, GRAY_M)

    # Dunkler Kragen (3x3) mit sehr dunklem Kern
    for x in range(8, 11):
        for y in range(4, 7):
            put(x, y, GRAY_D)
    put(8, 4, GRAY_L)
    put(9, 4, GRAY_M)
    put(8, 5, GRAY_M)
    put(9, 5, GRAY_DD)

    # Kopfplatte 1 (3x3), hellgrau mit dunklerem Kern
    for x in range(10, 13):
        for y in range(2, 5):
            put(x, y, GRAY_L)
    put(10, 2, GRAY_H)
    put(11, 2, GRAY_H)
    put(10, 3, GRAY_H)
    put(11, 3, GRAY_D)
    put(12, 4, GRAY_M)

    # Kopfplatte 2 (2x2) und Spitze
    for x in range(12, 14):
        for y in range(1, 3):
            put(x, y, GRAY_L)
    put(12, 1, GRAY_H)
    put(13, 2, GRAY_M)
    put(14, 0, GRAY_H)
    put(14, 1, GRAY_L)
    put(13, 0, GRAY_L)

    # Umrandung
    solid = {(x, y) for y in range(16) for x in range(16) if px[x, y][3] > 0}
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if 0 <= q[0] < 16 and 0 <= q[1] < 16 and q not in solid and px[q][3] == 0:
                px[q] = OUT
    return img


def main():
    icon = draw_icon()

    java_tex = os.path.join(ROOT, "packs/java/assets/customweapons/textures/item")
    os.makedirs(java_tex, exist_ok=True)
    icon.save(os.path.join(java_tex, "netherite_spear.png"))

    bed_tex = os.path.join(ROOT, "packs/bedrock/textures/items")
    os.makedirs(bed_tex, exist_ok=True)
    icon.save(os.path.join(bed_tex, "customweapons_netherite_spear.png"))

    # Pack-Icons
    big = icon.resize((128, 128), Image.NEAREST)
    bg = Image.new("RGBA", (128, 128), (28, 16, 30, 255))
    bg.alpha_composite(big)
    bg.save(os.path.join(ROOT, "packs/java/pack.png"))
    bg.save(os.path.join(ROOT, "packs/bedrock/pack_icon.png"))


if __name__ == "__main__":
    main()
