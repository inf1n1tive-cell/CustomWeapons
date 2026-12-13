"""Erzeugt das 3D-Modell des Schattenspeers fuer Java und Bedrock aus EINER Quader-Liste.

Aufruf:  python3 tools/make_3d_model.py

Ausgabe:
  Java:    packs/java/assets/customweapons/models/item/netherite_spear_in_hand.json
           packs/java/assets/customweapons/textures/item/netherite_spear_3d.png
  Bedrock: packs/bedrock/models/entity/customweapons_netherite_spear.geo.json
           packs/bedrock/attachables/customweapons_netherite_spear.json
           packs/bedrock/animations/customweapons_netherite_spear.animation.json
           packs/bedrock/textures/attachables/customweapons_netherite_spear.png

Aufbau: Der Speer wird senkrecht entlang x=8/z=8 gebaut und dann um +45 Grad um die
Z-Achse (Mittelpunkt 8,8,8) gedreht. Dadurch zeigt die Spitze nach OBEN LINKS - genau wie
die Vanilla-Textur minecraft:item/netherite_spear_in_hand. Die Hand haelt den Speer in der
Modellmitte (8,8,8), also im goldenen Griff.
"""
import json
import os
import random

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TEX = 32      # Texturgroesse in Pixeln
TEXEL = 0.5   # Kantenlaenge eines Texturpixels auf Schaft/Griff (Modell-Einheiten)

# ---------------------------------------------------------------- Palette (nach Vorlage)
PLUM_D = (52, 22, 38, 255)
PLUM_M = (84, 34, 60, 255)
PLUM_L = (110, 48, 82, 255)
PLUM_H = (140, 64, 108, 255)
GOLD_DD = (58, 30, 10, 255)
GOLD_D = (104, 58, 14, 255)
GOLD_M = (176, 108, 18, 255)
GOLD_L = (224, 160, 34, 255)
GOLD_H = (246, 196, 72, 255)
GRAY_DD = (18, 18, 30, 255)
GRAY_D = (40, 40, 50, 255)
GRAY_M = (66, 66, 74, 255)
GRAY_L = (90, 90, 96, 255)
GRAY_H = (116, 116, 122, 255)
GRAY_P = (84, 62, 86, 255)   # leichter Netherit-Violettstich

# ---------------------------------------------------------------- Texturbereiche (Pixel x0,y0,x1,y1)
R_SHAFT = (0, 0, 2, 32)
R_GRIP = (2, 0, 4, 32)
R_BAND = (4, 0, 6, 8)
R_PLATE = (8, 0, 16, 8)
R_COLLAR = (8, 8, 16, 16)
R_BUTT = (8, 16, 16, 24)
R_SIDE = (16, 0, 20, 8)
R_SIDE_L = (16, 8, 20, 16)
R_SIDE_D = (16, 16, 20, 24)


# ---------------------------------------------------------------- Quader
def box(name, mat, y0, y1, w, d=None, dx=0.0):
    """Quader auf der Speerachse: Breite w (x), Tiefe d (z), seitlich um dx verschoben."""
    d = w if d is None else d
    return (name, mat, (8 + dx - w / 2, y0, 8 - d / 2), (8 + dx + w / 2, y1, 8 + d / 2))


CUBES = [
    # Metallkappe am Ende (gestufte Spitze)
    box("kappe_spitze", "metal_small", -2.6, -2.0, 0.7),
    box("kappe_stufe", "metal_small", -2.0, -1.3, 1.3),
    box("kappe", "butt", -1.3, 0.6, 2.0),
    box("band_unten", "band", 0.6, 1.0, 1.15),
    # Schaft und goldener Griff (Hand haelt bei y = 8)
    box("schaft_unten", "shaft", 1.0, 5.6, 1.0),
    box("griff", "grip", 5.6, 10.6, 1.1),
    box("schaft_oben", "shaft", 10.6, 12.6, 1.0),
    box("band_oben", "band", 12.6, 13.0, 1.15),
    # Kopf: dunkler Kragen + zwei versetzte Platten + Spitze
    box("kragen", "collar", 13.0, 15.2, 2.4),
    box("platte_1", "plate", 14.9, 17.1, 2.6, 1.8, dx=-0.6),
    box("platte_2", "plate", 16.7, 18.9, 2.6, 1.9, dx=0.6),
    box("spitze", "metal_small", 18.9, 19.8, 1.2, 1.1, dx=0.5),
]

ROTATION = {"origin": [8, 8, 8], "axis": "z", "angle": 45}
Y_MIN = min(c[2][1] for c in CUBES)


# ---------------------------------------------------------------- Textur
def draw_texture() -> Image.Image:
    rnd = random.Random(1337)
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    px = img.load()

    def fill(region, fn):
        x0, y0, x1, y1 = region
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[x, y] = fn(x - x0, y - y0, x1 - x0, y1 - y0)

    def shaft(x, y, w, h):
        k = (y + x * 2) % 5
        if k == 0:
            c = PLUM_H
        elif k in (1, 3):
            c = PLUM_M
        elif k == 2:
            c = PLUM_L
        else:
            c = PLUM_D
        if rnd.random() < 0.12:
            c = PLUM_D
        return c

    grip_seq = [GOLD_L, GOLD_H, GOLD_M, GOLD_D, GOLD_DD, GOLD_D]

    def grip(x, y, w, h):
        return grip_seq[(y + x * 3) % len(grip_seq)]

    def band(x, y, w, h):
        return GOLD_L if (x + y) % 2 == 0 else GOLD_M

    def framed(rim_hi, rim_lo, inner, core, core2=None, accent=None):
        """Flaeche mit hellem Rand, dunklerem Inneren und dunklem Kern (wie in der Vorlage)."""
        def fn(x, y, w, h):
            if x == 0 or y == 0:
                return rim_hi
            if x == w - 1 or y == h - 1:
                return rim_lo
            if 2 <= x <= w - 3 and 2 <= y <= h - 3:
                if core2 and 3 <= x <= w - 4 and 3 <= y <= h - 4:
                    return core2
                return core
            if accent and rnd.random() < 0.25:
                return accent
            return inner
        return fn

    def side(x, y, w, h):
        return GRAY_L if rnd.random() < 0.2 else GRAY_M

    def side_l(x, y, w, h):
        return GRAY_H if rnd.random() < 0.3 else GRAY_L

    def side_d(x, y, w, h):
        return GRAY_M if rnd.random() < 0.2 else GRAY_D

    fill(R_SHAFT, shaft)
    fill(R_GRIP, grip)
    fill(R_BAND, band)
    fill(R_PLATE, framed(GRAY_H, GRAY_M, GRAY_L, GRAY_M, GRAY_D, accent=GRAY_P))
    fill(R_COLLAR, framed(GRAY_L, GRAY_D, GRAY_M, GRAY_D, GRAY_DD))
    fill(R_BUTT, framed(GRAY_H, GRAY_M, GRAY_L, GRAY_M, GRAY_D))
    fill(R_SIDE, side)
    fill(R_SIDE_L, side_l)
    fill(R_SIDE_D, side_d)
    return img


# ---------------------------------------------------------------- UVs (Java-Einheiten 0..16)
def uvr(region):
    s = 16 / TEX
    return [region[0] * s, region[1] * s, region[2] * s, region[3] * s]


def strip_uv(region, y0, y1, width):
    """Langer Streifen mit quadratischen Texturpixeln (Schaft/Griff)."""
    x0, ry0, x1, ry1 = region
    hpx = (y1 - y0) / TEXEL
    wpx = min(x1 - x0, max(1.0, width / TEXEL))
    max_start = max(0.0, (ry1 - ry0) - hpx)
    start = ((y0 - Y_MIN) / TEXEL) % (max_start + 1e-9) if max_start > 0 else 0.0
    s = 16 / TEX
    return [x0 * s, (ry0 + start) * s, (x0 + wpx) * s, (ry0 + start + hpx) * s]


def small(region, fx=0.5, fy=0.5):
    x0, y0, x1, y1 = uvr(region)
    return [x0, y0, x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy]


def face_uvs(material, f, t):
    w = t[0] - f[0]
    y0, y1 = f[1], t[1]
    sides = ("north", "south", "east", "west")
    faces = {}
    if material in ("shaft", "grip"):
        reg = R_SHAFT if material == "shaft" else R_GRIP
        uv = strip_uv(reg, y0, y1, w)
        for n in sides:
            faces[n] = uv
        faces["up"] = faces["down"] = small(reg, 1.0, 2 / 32)
    elif material == "band":
        for n in sides:
            faces[n] = small(R_BAND, 1.0, 0.25)
        faces["up"] = faces["down"] = small(R_BAND, 1.0, 0.25)
    elif material == "plate":
        faces["north"] = faces["south"] = uvr(R_PLATE)
        faces["east"] = faces["west"] = uvr(R_SIDE)
        faces["up"] = uvr(R_SIDE_L)
        faces["down"] = uvr(R_SIDE_D)
    elif material == "collar":
        for n in sides:
            faces[n] = uvr(R_COLLAR)
        faces["up"] = faces["down"] = uvr(R_SIDE_D)
    elif material == "butt":
        for n in sides:
            faces[n] = uvr(R_BUTT)
        faces["up"] = uvr(R_SIDE_D)
        faces["down"] = uvr(R_SIDE)
    elif material == "metal_small":
        for n in sides:
            faces[n] = uvr(R_SIDE_L)
        faces["up"] = uvr(R_SIDE_L)
        faces["down"] = uvr(R_SIDE)
    return faces


def r4(v):
    return [round(x, 4) for x in v]


# ---------------------------------------------------------------- Java
# Gleiche Haltung wie minecraft:item/spear_in_hand (Vanilla 26.3), aber gleichmaessig
# skaliert, damit das 3D-Modell nicht flachgedrueckt wird.
DISPLAY = {
    "thirdperson_righthand": {"rotation": [5, 270, -40], "translation": [0, 2, 2], "scale": [1.7, 1.7, 1.7]},
    "thirdperson_lefthand": {"rotation": [5, -270, 40], "translation": [0, 2, 2], "scale": [1.7, 1.7, 1.7]},
    "firstperson_righthand": {"rotation": [-20, 90, -35], "translation": [3.13, 2.0, 0.13], "scale": [1.36, 1.36, 1.36]},
    "firstperson_lefthand": {"rotation": [-20, -90, 35], "translation": [3.13, 2.0, 0.13], "scale": [1.36, 1.36, 1.36]},
}


def java_model():
    elements = []
    for name, mat, f, t in CUBES:
        elements.append({
            "name": name,
            "from": r4(f),
            "to": r4(t),
            "rotation": dict(ROTATION),
            "faces": {n: {"uv": r4(uv), "texture": "#spear"} for n, uv in face_uvs(mat, f, t).items()},
        })
    return {
        "credit": "CustomWeapons - Schattenspeer 3D",
        "texture_size": [TEX, TEX],
        "textures": {"spear": "customweapons:item/netherite_spear_3d",
                     "particle": "customweapons:item/netherite_spear_3d"},
        "elements": elements,
        "display": DISPLAY,
    }


# ---------------------------------------------------------------- Bedrock
BEDROCK_ID = "customweapons:netherite_spear"
GEO_ID = "geometry.customweapons_netherite_spear"
ANIM = "animation.customweapons_netherite_spear"
TEX_PATH = "textures/attachables/customweapons_netherite_spear"


def bedrock_uv(uv):
    s = TEX / 16
    u1, v1, u2, v2 = uv
    return {"uv": [round(u1 * s, 4), round(v1 * s, 4)], "uv_size": [round((u2 - u1) * s, 4), round((v2 - v1) * s, 4)]}


def bedrock_geo():
    cubes = []
    swap = {"east": "west", "west": "east"}  # x ist in Bedrock gespiegelt
    for name, mat, f, t in CUBES:
        cubes.append({
            "origin": r4([8 - t[0], f[1], f[2] - 8]),
            "size": r4([t[0] - f[0], t[1] - f[1], t[2] - f[2]]),
            "pivot": [0, 8, 0],
            "rotation": [0, 0, ROTATION["angle"]],
            "uv": {swap.get(n, n): bedrock_uv(uv) for n, uv in face_uvs(mat, f, t).items()},
        })
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": GEO_ID,
                "texture_width": TEX,
                "texture_height": TEX,
                "visible_bounds_width": 6,
                "visible_bounds_height": 6,
                "visible_bounds_offset": [0, 1, 0],
            },
            "bones": [
                {"name": "spear", "pivot": [0, 8, 0],
                 "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)"},
                {"name": "spear_x", "parent": "spear", "pivot": [0, 8, 0]},
                {"name": "spear_y", "parent": "spear_x", "pivot": [0, 8, 0]},
                {"name": "spear_z", "parent": "spear_y", "pivot": [0, 8, 0], "cubes": cubes},
            ],
        }],
    }


def bedrock_anims():
    def hand(display, first_person, left):
        r = display["rotation"]
        tr = display["translation"]
        if first_person:
            pos = [tr[0] if left else -tr[0], tr[1], -tr[2]]
            root = {"rotation": [90, 60, -40], "position": [4, 10, 4], "scale": 1.5}
        else:
            pos = [tr[0] if left else -tr[0], tr[1], tr[2]]
            root = {"rotation": [90, 0, 0], "position": [0, 13, -3]}
        return {
            "loop": True,
            "bones": {
                "spear": root,
                "spear_x": {"rotation": [-r[0], 0, 0], "position": pos, "scale": display["scale"]},
                "spear_y": {"rotation": [0, -r[1], 0]},
                "spear_z": {"rotation": [0, 0, r[2]]},
            },
        }

    return {
        "format_version": "1.8.0",
        "animations": {
            f"{ANIM}.thirdperson_main_hand": hand(DISPLAY["thirdperson_righthand"], False, False),
            f"{ANIM}.thirdperson_off_hand": hand(DISPLAY["thirdperson_lefthand"], False, True),
            f"{ANIM}.firstperson_main_hand": hand(DISPLAY["firstperson_righthand"], True, False),
            f"{ANIM}.firstperson_off_hand": hand(DISPLAY["firstperson_lefthand"], True, True),
        },
    }


def bedrock_attachable():
    return {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": BEDROCK_ID,
                "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
                "textures": {"default": TEX_PATH, "enchanted": "textures/misc/enchanted_item_glint"},
                "geometry": {"default": GEO_ID},
                "scripts": {
                    "pre_animation": [
                        "v.main_hand = c.item_slot == 'main_hand';",
                        "v.off_hand = c.item_slot == 'off_hand';",
                    ],
                    "animate": [
                        {"thirdperson_main_hand": "v.main_hand && !c.is_first_person"},
                        {"thirdperson_off_hand": "v.off_hand && !c.is_first_person"},
                        {"firstperson_main_hand": "v.main_hand && c.is_first_person"},
                        {"firstperson_off_hand": "v.off_hand && c.is_first_person"},
                    ],
                },
                "animations": {
                    "thirdperson_main_hand": f"{ANIM}.thirdperson_main_hand",
                    "thirdperson_off_hand": f"{ANIM}.thirdperson_off_hand",
                    "firstperson_main_hand": f"{ANIM}.firstperson_main_hand",
                    "firstperson_off_hand": f"{ANIM}.firstperson_off_hand",
                },
                "render_controllers": ["controller.render.item_default"],
            }
        },
    }


# ---------------------------------------------------------------- Schreiben
def write_json(rel, obj):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main():
    tex = draw_texture()
    for rel in ("packs/java/assets/customweapons/textures/item/netherite_spear_3d.png",
                "packs/bedrock/textures/attachables/customweapons_netherite_spear.png"):
        p = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tex.save(p)

    write_json("packs/java/assets/customweapons/models/item/netherite_spear_in_hand.json", java_model())
    write_json("packs/bedrock/models/entity/customweapons_netherite_spear.geo.json", bedrock_geo())
    write_json("packs/bedrock/animations/customweapons_netherite_spear.animation.json", bedrock_anims())
    write_json("packs/bedrock/attachables/customweapons_netherite_spear.json", bedrock_attachable())
    print("3D-Modell erzeugt:", len(CUBES), "Quader")


if __name__ == "__main__":
    main()
