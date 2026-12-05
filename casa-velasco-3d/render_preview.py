"""Render shaded preview PNGs of the STL (simple numpy z-buffer rasterizer)."""
import sys, numpy as np, trimesh
from PIL import Image

def render(mesh, yaw, pitch, size=1000, out="preview.png", light=(-0.5, -0.8, 0.6), edges=False):
    v = mesh.vertices - mesh.bounds.mean(0)
    cy, sy, cp, sp = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)), np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    # camera looks along +y (at the front face, which is at low y), z up on screen
    p = v @ Rz.T @ Rx.T
    scale = size * 0.85 / max(np.ptp(p[:, 0]), np.ptp(p[:, 2]))
    sx = p[:, 0] * scale + size / 2
    sz = size / 2 - p[:, 2] * scale
    depth = p[:, 1]
    tri = mesh.faces
    n = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = np.array(light, dtype=float); light /= np.linalg.norm(light)
    shade = np.clip(n @ light, 0, 1) * 0.75 + 0.25
    zbuf = np.full((size, size), np.inf); img = np.full((size, size), 245.0)
    for f, s in zip(tri, shade):
        if n[list(tri).index(f) if False else 0] is None: pass
        xs, ys, ds = sx[f], sz[f], depth[f]
        x0, x1 = int(max(xs.min(), 0)), int(min(xs.max() + 1, size))
        y0, y1 = int(max(ys.min(), 0)), int(min(ys.max() + 1, size))
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-12: continue
        a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        c = 1 - a - b
        m = (a >= 0) & (b >= 0) & (c >= 0)
        z = a * ds[0] + b * ds[1] + c * ds[2]
        sub = zbuf[y0:y1, x0:x1]
        upd = m & (z < sub)
        sub[upd] = z[upd]
        img[y0:y1, x0:x1][upd] = 210 * s + 20
    if edges:
        fin = np.isfinite(zbuf)
        z = np.where(fin, zbuf, zbuf[fin].max() + 5)
        # depth tint: nearer surfaces lighter
        zn = (z - z[fin].min()) / (np.ptp(z[fin]) + 1e-9)
        img = np.where(fin, img * (1.08 - 0.35 * zn), img)
        # outline depth discontinuities
        gx = np.abs(np.diff(z, axis=1, append=z[:, -1:])) + np.abs(np.diff(z, axis=1, prepend=z[:, :1]))
        gy = np.abs(np.diff(z, axis=0, append=z[-1:, :])) + np.abs(np.diff(z, axis=0, prepend=z[:1, :]))
        e = (gx + gy) > 0.15
        img = np.where(e, 60, img)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)

mesh = trimesh.load(sys.argv[1] if len(sys.argv) > 1 else "casa_velasco_2044_relief.stl")
render(mesh, 0, 0, size=1400, out="preview_front.png", light=(-0.55, -0.6, 0.6), edges=True)
render(mesh, -55, 15, out="preview_angle.png")
print("done")
