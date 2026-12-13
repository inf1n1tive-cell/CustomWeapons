"""Erzeugt das 3D-Modell des Schattenspeers fuer Java und Bedrock aus EINER Quader-Liste.

Aufruf:  python3 tools/make_3d_model.py

Ausgabe:
  Java:    packs/java/assets/customweapons/models/item/netherite_spear_in_hand.json
           packs/java/assets/customweapons/textures/item/netherite_spear_3d.png
  Bedrock: packs/bedrock/models/entity/customweapons_netherite_spear.geo.json
           packs/bedrock/attachables/customweapons_netherite_spear.json
           packs/bedrock/animations/customweapons_netherite_spear.animation.json
           packs/bedrock/textures/attachables/customweapons_netherite_spear.png

Koordinaten: Java-Modellraum (0..16 = ein Block). Der Speer wird senkrecht entlang
x=8/z=8 gebaut und dann um -45 Grad um die Z-Achse (Mittelpunkt 8,8,8) gedreht.
So liegt er diagonal wie die Vanilla-Speer-Textur in der Hand (Spitze oben rechts).
"""
import json
import os
import random

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TEX = 32  # Texturgroesse in Pixeln

# ---------------------------------------------------------------- Palette
OUTLINE = (14, 10, 16, 255)
SHAFT_D = (38, 28, 30, 255)
SHAFT_M = (58, 44, 44, 255)
SHAFT_L = (82, 64, 62, 255)
WRAP_DD = (28, 16, 36, 255)
WRAP_D = (60, 30, 86, 255)
WRAP_L = (104, 58, 148, 255)
NETH_D = (34, 30, 36, 255)
NETH_M = (60, 52, 60, 255)
NETH_L = (98, 88, 98, 255)
NETH_H = (140, 128, 140, 255)
GLOW_D = (120, 66, 180, 255)
GLOW = (170, 110, 225, 255)
GLOW_L = (222, 182, 255, 255)

# ---------------------------------------------------------------- Quader
# (name, material, from, to)  -- senkrecht, vor der -45-Grad-Drehung
BLADE_X0, BLADE_X1 = 6.25, 9.75
BLADE_Y0, BLADE_Y1 = 12.8, 19.7
RIB_Y0, RIB_Y1 = 12.8, 18.9


def blade_layer(name, y0, y1, width, depth=0.9):
    return (name, "blade", (8 - width / 2, y0, 8 - depth / 2), (8 + width / 2, y1, 8 + depth / 2))


CUBES = [
    ("knauf",        "metal", (7.0, -1.6, 7.0),  (9.0, -0.4, 9.0)),
    ("schaft_unten", "shaft", (7.4, -0.4, 7.4),  (8.6, 5.8, 8.6)),
    ("griff",        "wrap",  (7.25, 5.8, 7.25), (8.75, 9.8, 8.75)),
    ("schaft_oben",  "shaft", (7.4, 9.8, 7.4),   (8.6, 11.6, 8.6)),
    ("tuelle",       "metal", (7.1, 11.6, 7.1),  (8.9, 12.6, 8.9)),
    ("parier",       "metal", (5.8, 12.0, 7.5),  (10.2, 12.8, 8.5)),
    blade_layer("klinge_1", 12.8, 13.6, 2.0),
    blade_layer("klinge_2", 13.6, 14.4, 2.9),
    blade_layer("klinge_3", 14.4, 15.4, 3.5),
    blade_layer("klinge_4", 15.4, 16.4, 3.3),
    blade_layer("klinge_5", 16.4, 17.3, 2.7),
    blade_layer("klinge_6", 17.3, 18.1, 1.9),
    blade_layer("klinge_7", 18.1, 18.8, 1.2, 0.8),
    blade_layer("klinge_8", 18.8, 19.3, 0.6, 0.7),
    blade_layer("spitze",   19.3, 19.7, 0.25, 0.5),
    ("mittelrippe",  "glow",  (7.7, 12.8, 7.35), (8.3, 18.9, 8.65)),
]

ROTATION = {"origin": [8, 8, 8], "axis": "z", "angle": -45}

# Bereiche in der Textur (Pixel: x0, y0, x1, y1)
R_SHAFT = (0, 0, 4, 32)
R_WRAP = (4, 0, 8, 32)
R_METAL = (8, 0, 12, 16)
R_METAL_TOP = (8, 16, 12, 32)
R_BLADE = (12, 0, 24, 32)
R_EDGE = (24, 0, 28, 32)
R_GLOW = (28, 0, 32, 32)


# ---------------------------------------------------------------- Textur
def draw_texture() -> Image.Image:
    rnd = random.Random(42)
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    px = img.load()

    def fill(region, fn):
        x0, y0, x1, y1 = region
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[x, y] = fn(x - x0, y - y0, x1 - x0, y1 - y0)

    def shaft(x, y, w, h):
        r = rnd.random()
        if r < 0.15:
            return SHAFT_D
        if r < 0.3 or x == 0:
            return SHAFT_L
        return SHAFT_M

    def wrap(x, y, w, h):
        k = y % 6
        if k >= 4:
            return WRAP_DD
        return WRAP_L if k == 0 else WRAP_D

    def metal(x, y, w, h):
        return NETH_D if rnd.random() < 0.2 else NETH_M

    def metal_top(x, y, w, h):
        return NETH_H if rnd.random() < 0.3 else NETH_L

    def blade(x, y, w, h):
        # links hell (Lichtseite), rechts dunkel, leichtes Rauschen
        t = x / (w - 1)
        if t < 0.15:
            c = NETH_H
        elif t < 0.5:
            c = NETH_L
        elif t < 0.88:
            c = NETH_M
        else:
            c = NETH_D
        if rnd.random() < 0.08:
            c = NETH_L if c in (NETH_M, NETH_D) else NETH_M
        return c

    def edge(x, y, w, h):
        return NETH_L if rnd.random() < 0.25 else NETH_H

    def glow(x, y, w, h):
        if x in (0, w - 1):
            return GLOW_D
        return GLOW_L if y < h * 0.45 or rnd.random() < 0.2 else GLOW

    fill(R_SHAFT, shaft)
    fill(R_WRAP, wrap)
    fill(R_METAL, metal)
    fill(R_METAL_TOP, metal_top)
    fill(R_BLADE, blade)
    fill(R_EDGE, edge)
    fill(R_GLOW, glow)
    return img


# ---------------------------------------------------------------- UVs (Java-Einheiten 0..16)
def uvr(region):
    """Pixel-Bereich -> Java-UV."""
    s = 16 / TEX
    return [region[0] * s, region[1] * s, region[2] * s, region[3] * s]


def sub(region, fx0, fy0, fx1, fy1):
    """Teilbereich eines Pixel-Bereichs (Anteile 0..1) als Java-UV."""
    x0, y0, x1, y1 = uvr(region)
    return [x0 + (x1 - x0) * fx0, y0 + (y1 - y0) * fy0, x0 + (x1 - x0) * fx1, y0 + (y1 - y0) * fy1]


def face_uvs(material, f, t):
    x1, y1, z1 = f
    x2, y2, z2 = t
    faces = {}
    if material in ("shaft", "wrap", "metal"):
        reg = {"shaft": R_SHAFT, "wrap": R_WRAP, "metal": R_METAL}[material]
        side = uvr(reg)
        if material == "wrap":
            # Streifendichte an Hoehe koppeln
            side = sub(reg, 0, 0, 1, min(1.0, (y2 - y1) / 4.0))
        top = uvr(R_METAL_TOP) if material == "metal" else sub(reg, 0, 0, 0.5, 0.06)
        for n in ("north", "south", "east", "west"):
            faces[n] = side
        faces["up"] = top
        faces["down"] = top
    elif material == "blade":
        def u(x):
            return sub(R_BLADE, (x - BLADE_X0) / (BLADE_X1 - BLADE_X0), 0, 0, 0)[0]

        def v(y):
            return sub(R_BLADE, 0, (BLADE_Y1 - y) / (BLADE_Y1 - BLADE_Y0), 0, 0)[1]

        faces["south"] = [u(x1), v(y2), u(x2), v(y1)]
        faces["north"] = [u(x2), v(y2), u(x1), v(y1)]
        fy0 = (BLADE_Y1 - y2) / (BLADE_Y1 - BLADE_Y0)
        fy1 = (BLADE_Y1 - y1) / (BLADE_Y1 - BLADE_Y0)
        faces["east"] = sub(R_EDGE, 0, fy0, 0.5, fy1)
        faces["west"] = sub(R_EDGE, 0.5, fy0, 1, fy1)
        faces["up"] = sub(R_EDGE, 0, 0, 1, 0.1)
        faces["down"] = sub(R_EDGE, 0, 0.5, 1, 0.6)
    elif material == "glow":
        fy0 = (RIB_Y1 - y2) / (RIB_Y1 - RIB_Y0)
        fy1 = (RIB_Y1 - y1) / (RIB_Y1 - RIB_Y0)
        for n in ("north", "south", "east", "west"):
            faces[n] = sub(R_GLOW, 0, fy0, 1, fy1)
        faces["up"] = sub(R_GLOW, 0.25, 0, 0.75, 0.1)
        faces["down"] = faces["up"]
    return faces


def r4(v):
    return [round(x, 4) for x in v]


# ---------------------------------------------------------------- Java
def java_model():
    elements = []
    for name, mat, f, t in CUBES:
        el = {
            "name": name,
            "from": r4(f),
            "to": r4(t),
            "rotation": dict(ROTATION),
            "faces": {n: {"uv": r4(uv), "texture": "#spear"} for n, uv in face_uvs(mat, f, t).items()},
        }
        if mat == "glow":
            el["light_emission"] = 10
        elements.append(el)
    return {
        "credit": "CustomWeapons - Schattenspeer 3D",
        "texture_size": [TEX, TEX],
        "textures": {"spear": "customweapons:item/netherite_spear_3d",
                     "particle": "customweapons:item/netherite_spear_3d"},
        "elements": elements,
        # Gleiche Haltung wie der Vanilla-Speer (minecraft:item/spear_in_hand),
        # nur mit gleichmaessiger Skalierung, damit das 3D-Modell nicht flachgedrueckt wird.
        "display": DISPLAY,
    }


DISPLAY = {
    "thirdperson_righthand": {"rotation": [5, 270, -40], "translation": [0, 2, 2], "scale": [1.7, 1.7, 1.7]},
    "thirdperson_lefthand": {"rotation": [5, -270, 40], "translation": [0, 2, 2], "scale": [1.7, 1.7, 1.7]},
    "firstperson_righthand": {"rotation": [-20, 90, -35], "translation": [3.13, 2.0, 0.13], "scale": [1.36, 1.36, 1.36]},
    "firstperson_lefthand": {"rotation": [-20, -90, 35], "translation": [3.13, 2.0, 0.13], "scale": [1.36, 1.36, 1.36]},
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
    for name, mat, f, t in CUBES:
        uvs = face_uvs(mat, f, t)
        # x ist in Bedrock gespiegelt -> Ost/West tauschen
        swap = {"east": "west", "west": "east"}
        cubes.append({
            "origin": r4([8 - t[0], f[1], f[2] - 8]),
            "size": r4([t[0] - f[0], t[1] - f[1], t[2] - f[2]]),
            "pivot": [0, 8, 0],
            "rotation": [0, 0, ROTATION["angle"]],
            "uv": {swap.get(n, n): bedrock_uv(uv) for n, uv in uvs.items()},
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
        s = display["scale"]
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
                "spear_x": {"rotation": [-r[0], 0, 0], "position": pos, "scale": s},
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
