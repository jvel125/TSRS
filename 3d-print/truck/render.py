"""Tiny z-buffer renderer for previews: python3 render.py model.3mf out.png [azimuth] [elevation]"""
import sys
import numpy as np
import trimesh
from PIL import Image

def render(scene_path, out, az=35, el=25, W=1400, H=1000, ss=2):
    sc = trimesh.load(scene_path)
    meshes = list(sc.dump()) if isinstance(sc, trimesh.Scene) else [sc]
    a, e = np.radians(az), np.radians(el)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
    # camera looks along +y after rotation; screen x = x, screen y = z, depth = y
    R = Rx @ Rz
    allv = np.vstack([m.vertices @ R.T for m in meshes])
    mn, mx = allv.min(0), allv.max(0)
    w, h = W * ss, H * ss
    s = 0.9 * min(w / (mx[0] - mn[0]), h / (mx[2] - mn[2]))
    off = np.array([w / 2 - s * (mn[0] + mx[0]) / 2, h / 2 + s * (mn[2] + mx[2]) / 2])
    zb = np.full((h, w), np.inf)
    img = np.full((h, w, 3), 238.0)
    light = np.array([-0.4, -0.8, 0.6]); light /= np.linalg.norm(light)
    for m in meshes:
        v = m.vertices @ R.T
        n = m.face_normals @ R.T
        col = m.visual.face_colors[:, :3].astype(float) if hasattr(m.visual, "face_colors") else np.full((len(m.faces), 3), 180.0)
        shade = 0.30 + 0.55 * np.clip(n @ light, 0, 1) + 0.15 * np.clip(-n[:, 1], 0, 1)
        P = np.c_[off[0] + s * v[:, 0], off[1] - s * v[:, 2]]
        D = v[:, 1]
        for fi, f in enumerate(m.faces):
            if n[fi, 1] > 0.05:
                continue  # back-face cull
            p = P[f]; d = D[f]
            x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w - 1), min(y1, h - 1)
            if x1 < x0 or y1 < y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = p
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-12:
                continue
            l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
            l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
            l3 = 1 - l1 - l2
            inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            if not inside.any():
                continue
            z = l1 * d[0] + l2 * d[1] + l3 * d[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            upd = inside & (z < sub)
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = col[fi] * shade[fi]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    im.save(out)

if __name__ == "__main__":
    args = sys.argv[1:]
    render(args[0], args[1], *(float(x) for x in args[2:4]))
