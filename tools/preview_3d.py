"""Vorschau des Java-3D-Modells + Kontrolle der Haltung in der Hand.

Aufruf:  python3 tools/preview_3d.py [modell.png] [hand.png] [vanilla_in_hand.png]

modell.png: Modell aus mehreren Winkeln.
hand.png:   Ich-Perspektive und Seitenansicht (F5) mit denselben Formeln wie Minecraft
            (Display-Transform: Translation, Rotation XYZ, Skalierung). Optional daneben
            die Vanilla-Textur netherite_spear_in_hand.png mit der Vanilla-Haltung zum Vergleich.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.path.join(ROOT, "packs/java/assets/customweapons/models/item/netherite_spear_in_hand.json")
TEXTURE = os.path.join(ROOT, "packs/java/assets/customweapons/textures/item/netherite_spear_3d.png")

SHADE = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}

VANILLA_DISPLAY = {
    "firstperson_righthand": {"rotation": [-20, 90, -35], "translation": [3.13, 2.0, 0.13], "scale": [1.36, 1.36, 0.68]},
    "thirdperson_righthand": {"rotation": [5, 270, -40], "translation": [0, 2, 2], "scale": [1.7, 1.7, 0.85]},
}


def face_corners(f, t, face):
    x1, y1, z1 = f
    x2, y2, z2 = t
    return {
        "south": [(x1, y2, z2), (x2, y2, z2), (x2, y1, z2), (x1, y1, z2)],
        "north": [(x2, y2, z1), (x1, y2, z1), (x1, y1, z1), (x2, y1, z1)],
        "east": [(x2, y2, z2), (x2, y2, z1), (x2, y1, z1), (x2, y1, z2)],
        "west": [(x1, y2, z1), (x1, y2, z2), (x1, y1, z2), (x1, y1, z1)],
        "up": [(x1, y2, z1), (x2, y2, z1), (x2, y2, z2), (x1, y2, z2)],
        "down": [(x1, y1, z2), (x2, y1, z2), (x2, y1, z1), (x1, y1, z1)],
    }[face]


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def display_fn(d):
    """Minecraft ItemTransform: T + Rx*Ry*Rz * (S * (v/16 - 0.5))  (Bloecke)."""
    R = rot("x", d["rotation"][0]) @ rot("y", d["rotation"][1]) @ rot("z", d["rotation"][2])
    T = np.array(d["translation"]) / 16.0
    S = np.array(d["scale"])
    return lambda P: (((P / 16.0 - 0.5) * S) @ R.T) + T


def faces_of(elements):
    """Liefert (Punkte im Modellraum 0..16, UV, Schattierung) fuer alle Flaechen."""
    out = []
    for el in elements:
        f, t = el["from"], el["to"]
        r = el.get("rotation")
        R = rot(r["axis"], r["angle"]) if r else np.eye(3)
        o = np.array(r["origin"]) if r else np.zeros(3)
        for face, fd in el["faces"].items():
            pts = np.array(face_corners(f, t, face), dtype=float)
            pts = (pts - o) @ R.T + o
            u1, v1, u2, v2 = fd["uv"]
            uvs = np.array([(u1, v1), (u2, v1), (u2, v2), (u1, v2)]) / 16.0
            out.append((pts, uvs, SHADE[face]))
    return out


def raster(faces, tex, size, to_screen, bg=None):
    """to_screen: Nx3 Punkte -> (sx, sy, tiefe); groessere Tiefe = naeher. Gibt RGBA-Bild."""
    tw, th = tex.shape[1], tex.shape[0]
    img = np.zeros((size, size, 4), dtype=np.uint8)
    zbuf = np.full((size, size), -1e9)
    for pts, uvs, shade in faces:
        scr = to_screen(pts)
        if scr is None:
            continue
        sx, sy, sz = scr
        for tri in ((0, 1, 2), (0, 2, 3)):
            tri = list(tri)
            P = np.stack([sx[tri], sy[tri]], 1)
            Z = sz[tri]
            UV = uvs[tri]
            xmin, xmax = int(max(0, P[:, 0].min())), int(min(size - 1, P[:, 0].max()) + 1)
            ymin, ymax = int(max(0, P[:, 1].min())), int(min(size - 1, P[:, 1].max()) + 1)
            if xmax <= xmin or ymax <= ymin:
                continue
            gx, gy = np.meshgrid(np.arange(xmin, xmax) + 0.5, np.arange(ymin, ymax) + 0.5)
            (x0, y0), (x1, y1), (x2, y2) = P
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(d) < 1e-9:
                continue
            w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / d
            w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / d
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any():
                continue
            z = w0 * Z[0] + w1 * Z[1] + w2 * Z[2]
            u = w0 * UV[0, 0] + w1 * UV[1, 0] + w2 * UV[2, 0]
            v = w0 * UV[0, 1] + w1 * UV[1, 1] + w2 * UV[2, 1]
            tx = np.clip((u * tw).astype(int), 0, tw - 1)
            ty = np.clip((v * th).astype(int), 0, th - 1)
            col = tex[ty, tx].astype(float)
            ys, xs = gy.astype(int), gx.astype(int)
            m &= (z > zbuf[ys, xs]) & (col[..., 3] > 0)
            rgb = np.clip(col[..., :3] * shade, 0, 255)
            img[ys[m], xs[m], :3] = rgb[m].astype(np.uint8)
            img[ys[m], xs[m], 3] = 255
            zbuf[ys[m], xs[m]] = z[m]
    im = Image.fromarray(img, "RGBA")
    if bg:
        base = Image.new("RGBA", im.size, bg)
        base.alpha_composite(im)
        return base
    return im


def ortho_view(yaw, pitch, size, zoom=1.0, focus=(8, 8, 8)):
    V = rot("x", pitch) @ rot("y", yaw)
    k = size / 26.0 * zoom

    def fn(pts):
        q = (pts - np.array(focus, dtype=float)) @ V.T
        return q[:, 0] * k + size / 2, -q[:, 1] * k + size / 2, q[:, 2]
    return fn


def first_person_view(disp, size):
    """Blick aus der Kamera (nach -z), orthografisch: rechts = rechts, oben = oben.
    Die Bildmitte ist die Kamera-Blickrichtung; der Gegenstand sitzt rechts unten."""
    tf = display_fn(disp)
    hand = np.array([0.56, -0.52, -0.72])
    k = size / 2.6

    def fn(pts):
        q = tf(pts) + hand
        return q[:, 0] * k + size / 2, -q[:, 1] * k + size / 2, q[:, 2]
    return fn


def third_person_side_view(disp, size):
    """Seitenansicht der rechten Hand: nach rechts = vorne (+y), nach oben = Richtung Schulter (+z).
    Arm haengt senkrecht, Schulter oben in der Bildmitte."""
    tf = display_fn(disp)
    hand_offset = np.array([1 / 16, 0.125, -0.625])
    k = size / 3.2

    def fn(pts):
        q = tf(pts) + hand_offset
        return q[:, 1] * k + size / 2, -q[:, 2] * k + size * 0.25, q[:, 0]
    return fn


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 18), fill=(0, 0, 0, 160))
    d.text((6, 3), text, fill=(255, 255, 255, 255))
    return im


def draw_arm(im):
    d = ImageDraw.Draw(im)
    s = im.width
    k = s / 3.2
    x0, y0 = s / 2, s * 0.25
    d.rectangle((x0 - 0.125 * k, y0, x0 + 0.125 * k, y0 + 0.75 * k), outline=(230, 200, 160, 255), width=2)
    d.text((x0 + 0.15 * k, y0 + 2), "Arm", fill=(230, 200, 160, 255))
    d.text((s - 60, s - 16), "vorne ->", fill=(255, 255, 255, 255))
    return im


def vanilla_faces(path):
    el = {"from": [0, 0, 7.5], "to": [16, 16, 8.5],
          "faces": {"south": {"uv": [0, 0, 16, 16]}, "north": {"uv": [16, 0, 0, 16]}}}
    return faces_of([el]), np.array(Image.open(path).convert("RGBA"))


def main():
    out_model = sys.argv[1] if len(sys.argv) > 1 else "/tmp/spear_model.png"
    out_hand = sys.argv[2] if len(sys.argv) > 2 else "/tmp/spear_hand.png"
    vanilla_png = sys.argv[3] if len(sys.argv) > 3 else None

    model = json.load(open(MODEL))
    tex = np.array(Image.open(TEXTURE).convert("RGBA"))
    faces = faces_of(model["elements"])
    bg = (120, 130, 140, 255)
    S = 360

    # --- Modellansichten
    views = [("Vorne", 0, 0, 1.0, (8, 8, 8)), ("Schraeg", 35, 20, 1.0, (8, 8, 8)),
             ("Seite", 90, 0, 1.0, (8, 8, 8)), ("Kopf nah", 30, 15, 2.6, (2.6, 13.4, 8))]
    tiles = [label(raster(faces, tex, S, ortho_view(y, p, S, z, fc), bg), n) for n, y, p, z, fc in views]
    canvas = Image.new("RGBA", (S * len(tiles), S), bg)
    for i, t in enumerate(tiles):
        canvas.alpha_composite(t, (i * S, 0))
    canvas.save(out_model)

    # --- Haltung in der Hand
    disp = model["display"]
    hand_tiles = [
        label(raster(faces, tex, S, first_person_view(disp["firstperson_righthand"], S), bg), "Neu: Ich-Perspektive"),
        label(draw_arm(raster(faces, tex, S, third_person_side_view(disp["thirdperson_righthand"], S), bg)), "Neu: F5 seitlich"),
    ]
    if vanilla_png:
        vf, vt = vanilla_faces(vanilla_png)
        hand_tiles += [
            label(raster(vf, vt, S, first_person_view(VANILLA_DISPLAY["firstperson_righthand"], S), bg), "Vanilla: Ich-Perspektive"),
            label(draw_arm(raster(vf, vt, S, third_person_side_view(VANILLA_DISPLAY["thirdperson_righthand"], S), bg)), "Vanilla: F5 seitlich"),
        ]
    canvas = Image.new("RGBA", (S * len(hand_tiles), S), bg)
    for i, t in enumerate(hand_tiles):
        canvas.alpha_composite(t, (i * S, 0))
    canvas.save(out_hand)
    print(out_model, out_hand)


if __name__ == "__main__":
    main()
