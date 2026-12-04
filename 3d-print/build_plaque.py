"""Build a 3D-printable TSRS logo plaque from the logo image.

Output (next to this script):
  tsrs_logo_plaque.3mf      - multi-color: navy base, gold and white raised parts
  tsrs_plaque_base.stl      - navy base plate
  tsrs_plaque_gold.stl      - gold raised artwork (badge, tracks, tagline)
  tsrs_plaque_white.stl     - white raised text (TRUCK SYSTEMS / RAIL SERVICES)
  tsrs_plaque_single.stl    - everything merged, for single-color printing

Usage: python3 build_plaque.py path/to/logo.jpg
"""
import sys, os
import numpy as np
import cv2
import trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

SRC = sys.argv[1]
OUT = os.path.dirname(os.path.abspath(__file__))

# --- dimensions (mm) ---
ART_WIDTH = 140.0     # width of the artwork
MARGIN = 7.0          # border around artwork
CORNER_R = 6.0        # plaque corner radius
BASE_T = 3.0          # base thickness
RAISE_T = 1.2         # height of raised artwork
UPSCALE = 4

img = cv2.imread(SRC)
# crop to badge + wordmark + tagline (drops the small AAR sticker bottom-right)
crop = img[160:845, 140:885]
crop = cv2.resize(crop, None, fx=UPSCALE, fy=UPSCALE, interpolation=cv2.INTER_CUBIC)
crop = cv2.GaussianBlur(crop, (0, 0), UPSCALE * 0.8)
hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]

gold = ((H >= 8) & (H <= 35) & (S > 70) & (V > 110)).astype(np.uint8) * 255
white = ((S < 70) & (V > 140)).astype(np.uint8) * 255

k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (UPSCALE * 2 + 1,) * 2)
def clean(m):
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
gold, white = clean(gold), clean(white)

px_h, px_w = gold.shape
mm_per_px = ART_WIDTH / px_w

def mask_to_geom(mask, min_area_mm2=0.8):
    cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return Polygon()
    hier = hier[0]
    polys = []
    def to_mm(c):
        c = c[:, 0, :].astype(float)
        return [(x * mm_per_px, (px_h - y) * mm_per_px) for x, y in c]
    for i, c in enumerate(cs):
        if hier[i][3] != -1 or len(c) < 3:
            continue  # holes handled with their parent
        holes = []
        j = hier[i][2]
        while j != -1:
            if len(cs[j]) >= 3:
                holes.append(to_mm(cs[j]))
            j = hier[j][0]
        p = Polygon(to_mm(c), holes).buffer(0)
        if p.area >= min_area_mm2:
            polys.append(p)
    g = unary_union(polys).simplify(0.04)
    return g.buffer(0)

g_gold = mask_to_geom(gold)
g_white = mask_to_geom(white).difference(g_gold)

minx, miny, maxx, maxy = unary_union([g_gold, g_white]).bounds
base = box(minx - MARGIN + CORNER_R, miny - MARGIN + CORNER_R,
           maxx + MARGIN - CORNER_R, maxy + MARGIN - CORNER_R).buffer(CORNER_R, resolution=24)

# centre everything on the origin
cx, cy = base.centroid.x, base.centroid.y
from shapely import affinity
base, g_gold, g_white = (affinity.translate(g, -cx, -cy) for g in (base, g_gold, g_white))

def extrude(geom, h, z0):
    m = trimesh.creation.extrude_polygon(geom, h) if geom.geom_type == "Polygon" else \
        trimesh.util.concatenate([trimesh.creation.extrude_polygon(p, h) for p in geom.geoms])
    m.apply_translation([0, 0, z0])
    return m

m_base = extrude(base, BASE_T, 0)
m_gold = extrude(g_gold, RAISE_T, BASE_T)
m_white = extrude(g_white, RAISE_T, BASE_T)

colors = {"base": [13, 34, 64, 255], "gold": [200, 151, 42, 255], "white": [245, 245, 240, 255]}
for m, c in ((m_base, "base"), (m_gold, "gold"), (m_white, "white")):
    m.visual.face_colors = colors[c]

m_base.export(os.path.join(OUT, "tsrs_plaque_base.stl"))
m_gold.export(os.path.join(OUT, "tsrs_plaque_gold.stl"))
m_white.export(os.path.join(OUT, "tsrs_plaque_white.stl"))
trimesh.util.concatenate([m_base, m_gold, m_white]).export(os.path.join(OUT, "tsrs_plaque_single.stl"))

scene = trimesh.Scene()
scene.add_geometry(m_base, node_name="Base (navy)", geom_name="base_navy")
scene.add_geometry(m_gold, node_name="Logo (gold)", geom_name="logo_gold")
scene.add_geometry(m_white, node_name="Text (white)", geom_name="text_white")
scene.export(os.path.join(OUT, "tsrs_logo_plaque.3mf"))

bw = base.bounds
print(f"Plaque: {bw[2]-bw[0]:.1f} x {bw[3]-bw[1]:.1f} x {BASE_T+RAISE_T:.1f} mm")
for n, m in (("base", m_base), ("gold", m_gold), ("white", m_white)):
    print(n, "watertight" if m.is_watertight else "NOT watertight", f"{m.volume/1000:.1f} cm3")
