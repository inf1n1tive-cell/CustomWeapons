"""Rendert eine Vorschau des Java-3D-Modells (z-Buffer, Textur, Minecraft-Schattierung).

Aufruf:  python3 tools/preview_3d.py [ausgabe.png]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODEL = os.path.join(ROOT, "packs/java/assets/customweapons/models/item/netherite_spear_in_hand.json")
TEXTURE = os.path.join(ROOT, "packs/java/assets/customweapons/textures/item/netherite_spear_3d.png")

SHADE = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}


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


def rot_matrix(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def render(model, tex, yaw, pitch, size=360, zoom=1.0, focus=(8, 8, 8)):
    tw, th = tex.shape[1], tex.shape[0]
    img = np.zeros((size, size, 4), dtype=np.uint8)
    zbuf = np.full((size, size), -1e9)
    view = rot_matrix("x", pitch) @ rot_matrix("y", yaw)
    scale = size / 26.0 * zoom

    for el in model["elements"]:
        f, t = el["from"], el["to"]
        r = el.get("rotation")
        R = rot_matrix(r["axis"], r["angle"]) if r else np.eye(3)
        o = np.array(r["origin"]) if r else np.zeros(3)
        for face, fd in el["faces"].items():
            pts = np.array(face_corners(f, t, face), dtype=float)
            pts = (pts - o) @ R.T + o
            pts = (pts - np.array(focus, dtype=float)) @ view.T
            n = np.cross(pts[1] - pts[0], pts[3] - pts[0])
            if n[2] >= 0:  # Rueckseite (Eckpunkte im Uhrzeigersinn von aussen)
                continue
            u1, v1, u2, v2 = fd["uv"]
            uvs = np.array([(u1, v1), (u2, v1), (u2, v2), (u1, v2)]) / 16.0
            sx = pts[:, 0] * scale + size / 2
            sy = -pts[:, 1] * scale + size / 2
            for tri in ((0, 1, 2), (0, 2, 3)):
                P = np.stack([sx[list(tri)], sy[list(tri)]], 1)
                Z = pts[list(tri), 2]
                UV = uvs[list(tri)]
                xmin, xmax = int(max(0, P[:, 0].min())), int(min(size - 1, P[:, 0].max()) + 1)
                ymin, ymax = int(max(0, P[:, 1].min())), int(min(size - 1, P[:, 1].max()) + 1)
                if xmax <= xmin or ymax <= ymin:
                    continue
                gx, gy = np.meshgrid(np.arange(xmin, xmax) + 0.5, np.arange(ymin, ymax) + 0.5)
                (x0, y0), (x1_, y1_), (x2_, y2_) = P
                d = (y1_ - y2_) * (x0 - x2_) + (x2_ - x1_) * (y0 - y2_)
                if abs(d) < 1e-9:
                    continue
                w0 = ((y1_ - y2_) * (gx - x2_) + (x2_ - x1_) * (gy - y2_)) / d
                w1 = ((y2_ - y0) * (gx - x2_) + (x0 - x2_) * (gy - y2_)) / d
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
                sub_z = zbuf[ys, xs]
                m &= (z > sub_z) & (col[..., 3] > 0)
                shade = SHADE[face]
                if el.get("light_emission"):
                    shade = max(shade, 0.95)
                rgb = np.clip(col[..., :3] * shade, 0, 255)
                img[ys[m], xs[m], :3] = rgb[m].astype(np.uint8)
                img[ys[m], xs[m], 3] = 255
                zbuf[ys[m], xs[m]] = z[m]
    return Image.fromarray(img, "RGBA")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/spear_3d_preview.png"
    model = json.load(open(MODEL))
    tex = np.array(Image.open(TEXTURE).convert("RGBA"))
    views = [
        ("Vorne", 0, 0, 1.0, (8, 8, 8)),
        ("Schraeg", -35, 20, 1.0, (8, 8, 8)),
        ("Seite", -90, 0, 1.0, (8, 8, 8)),
        ("Klinge nah", -30, 15, 2.6, (13.2, 13.2, 8)),
    ]
    tiles = [render(model, tex, yaw, pitch, zoom=zoom, focus=fc) for _, yaw, pitch, zoom, fc in views]
    W = 360
    canvas = Image.new("RGBA", (W * len(tiles), W), (110, 120, 130, 255))
    for i, t in enumerate(tiles):
        canvas.alpha_composite(t, (i * W, 0))
    canvas.save(out)
    print(out)


if __name__ == "__main__":
    main()
