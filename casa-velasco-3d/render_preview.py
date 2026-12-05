"""Render shaded preview PNGs (simple numpy z-buffer rasterizer).

Uses the per-color parts in color_parts/ when present, otherwise the single STL.
"""
import glob, os
import numpy as np, trimesh
from PIL import Image

RGB = {"red": (150, 58, 46), "cream": (226, 214, 186), "white": (246, 246, 242), "charcoal": (52, 54, 58)}

def load():
    parts = sorted(glob.glob("color_parts/casa_velasco_*.stl"))
    if not parts:
        m = trimesh.load("casa_velasco_2044_relief.stl")
        return m.vertices, m.faces, np.tile([200, 200, 200], (len(m.faces), 1))
    V, Fc, C, off = [], [], [], 0
    for p in parts:
        m = trimesh.load(p)
        name = os.path.basename(p)[len("casa_velasco_"):-4]
        V.append(m.vertices); Fc.append(m.faces + off); off += len(m.vertices)
        C.append(np.tile(RGB.get(name, (200, 200, 200)), (len(m.faces), 1)))
    return np.vstack(V), np.vstack(Fc), np.vstack(C)

def render(V, Fc, C, yaw, pitch, size=1000, out="preview.png", light=(-0.5, -0.8, 0.6), edges=False):
    v = V - (V.min(0) + V.max(0)) / 2
    cy, sy, cp, sp = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)), np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    p = v @ Rz.T @ Rx.T                      # camera looks along +y, z up
    scale = size * 0.85 / max(np.ptp(p[:, 0]), np.ptp(p[:, 2]))
    sx, sz, depth = p[:, 0] * scale + size / 2, size / 2 - p[:, 2] * scale, p[:, 1]
    n = np.cross(p[Fc[:, 1]] - p[Fc[:, 0]], p[Fc[:, 2]] - p[Fc[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    L = np.array(light, float); L /= np.linalg.norm(L)
    shade = np.clip(n @ L, 0, 1) * 0.6 + 0.4
    zbuf = np.full((size, size), np.inf)
    img = np.full((size, size, 3), 245.0)
    for f, s, col in zip(Fc, shade, C):
        xs, ys, ds = sx[f], sz[f], depth[f]
        x0, x1 = int(max(xs.min(), 0)), int(min(xs.max() + 1, size))
        y0, y1 = int(max(ys.min(), 0)), int(min(ys.max() + 1, size))
        if x1 <= x0 or y1 <= y0:
            continue
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        c = 1 - a - b
        z = a * ds[0] + b * ds[1] + c * ds[2]
        sub = zbuf[y0:y1, x0:x1]
        upd = (a >= 0) & (b >= 0) & (c >= 0) & (z < sub)
        sub[upd] = z[upd]
        img[y0:y1, x0:x1][upd] = np.array(col) * s
    if edges:   # darken depth discontinuities so the relief reads in a straight-on view
        fin = np.isfinite(zbuf)
        z = np.where(fin, zbuf, zbuf[fin].max() + 5)
        g = sum(np.abs(np.diff(z, axis=ax, append=np.take(z, [-1], axis=ax))) +
                np.abs(np.diff(z, axis=ax, prepend=np.take(z, [0], axis=ax))) for ax in (0, 1))
        img[g > 0.15] *= 0.45
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)

V, Fc, C = load()
render(V, Fc, C, 0, 0, size=1400, out="preview_front.png", light=(-0.55, -0.6, 0.6), edges=True)
render(V, Fc, C, -55, 15, out="preview_angle.png")
print("done")
