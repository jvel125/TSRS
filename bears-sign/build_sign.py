import sys, json, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, trimesh
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

SRC = sys.argv[1]; OUT = sys.argv[2]
im = cv2.imread(SRC)
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
H, S, V = [hsv[..., i].astype(int) for i in range(3)]

# ---- pixel -> mm mapping (plaque spans px 2..1021 => 200 mm) ----
PX0, PX1 = 2.0, 1021.0
SIZE = 200.0
k = SIZE / (PX1 - PX0)
def to_mm(g):
    g = affinity.translate(g, -(PX0 + PX1) / 2, -(PX0 + PX1) / 2)
    return affinity.scale(g, k, -k, origin=(0, 0))

def clean(g, tol=0.04):
    g = g.buffer(0).simplify(tol).buffer(0)
    if isinstance(g, Polygon): g = MultiPolygon([g])
    return MultiPolygon([p for p in g.geoms if p.area > 0.3]) if not g.is_empty else g

def mask_to_poly(mask):
    mask = mask.astype(np.uint8) * 255
    cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = []
    if hier is None: return Polygon()
    hier = hier[0]
    for i, c in enumerate(cs):
        if hier[i][3] != -1 or len(c) < 3: continue
        shell = c[:, 0, :].astype(float) + 0.5
        holes = []
        j = hier[i][2]
        while j != -1:
            if len(cs[j]) >= 3: holes.append(cs[j][:, 0, :].astype(float) + 0.5)
            j = hier[j][0]
        p = Polygon(shell, holes).buffer(0)
        if p.area > 20: polys.append(p)
    return unary_union(polys)

def smooth(mask, r=2):
    m = mask.astype(np.uint8) * 255
    m = cv2.GaussianBlur(m, (0, 0), r)
    return m > 127

# ---------------- plaque / background ----------------
R_OUT = 6.0
plate = box(-SIZE/2 + R_OUT, -SIZE/2 + R_OUT, SIZE/2 - R_OUT, SIZE/2 - R_OUT).buffer(R_OUT, resolution=16)
RIM = 6.5
inner = box(-SIZE/2 + RIM + 2, -SIZE/2 + RIM + 2, SIZE/2 - RIM - 2, SIZE/2 - RIM - 2).buffer(2, resolution=16)
rim = plate.difference(inner)

# Background = Leopardo mark, traced from the reference logo (490 x 490 px icon).
# All four panels are black (the base shows through); the lines between them are a white inlay.
ICON = 489.0
panel_upper = [(174, 0), (485, 0), (369, 335), (217, 335), (288, 130), (129, 129)]
panel_lower = [(123, 148), (261, 148), (190, 354), (362, 355), (316, 489), (4, 489)]
HALF = SIZE / 2 - RIM
def icon_mm(pts):
    return Polygon([(-HALF + x / ICON * 2 * HALF, HALF - y / ICON * 2 * HALF) for x, y in pts])
panel_left = [(0, -20), (153 + 0.346 * 20, -20), (0, 442)]          # extended past the edge, clipped below
panel_right = [(489 + 20, 48 - 20 * 2.9), (509, 509), (337 - 7, 509)]
panels = unary_union([icon_mm(p) for p in (panel_upper, panel_lower, panel_left, panel_right)])
# black panels, white lines (like the logo): the white inlay is everything between the panels
band = clean(inner.difference(panels))

# ---------------- text ----------------
font = FontProperties(fname='/usr/share/fonts/opentype/inter/Inter-Black.otf')
lines = ["GOOD, BETTER, BEST", "NEVER LET IT REST",
         "UNTIL YOUR GOOD GETS BETTER", "AND YOUR BETTER GETS BEST"]
# outer (orange) extents per line in photo px: x0, x1, ytop, ybot
ext = [(213, 807, 350, 425), (243, 777, 443, 520), (68, 962, 538, 618), (88, 937, 630, 712)]
NAVY_W, ORANGE_W = 0.55, 1.25   # outline widths in mm

def text_poly(s):
    tp = TextPath((0, 0), s, size=10, prop=font)
    polys = []
    for verts in tp.to_polygons():
        if len(verts) >= 3: polys.append(Polygon(verts).buffer(0))
    # even-odd assembly: sort by area, subtract contained
    polys.sort(key=lambda p: -p.area)
    out = []
    for p in polys:
        placed = False
        for i, q in enumerate(out):
            if q.contains(p.representative_point()):
                out[i] = q.difference(p); placed = True; break
        if not placed: out.append(p)
    return unary_union(out)

text_white, text_navy, text_orange = [], [], []
for s, (x0, x1, yt, yb) in zip(lines, ext):
    g = text_poly(s)
    gx0, gy0, gx1, gy1 = g.bounds
    # target bounds in mm for the *letter* body (outer outline minus outline width)
    a = to_mm(box(x0, yt, x1, yb)).bounds
    tx0, ty0, tx1, ty1 = a[0] + ORANGE_W, a[1] + ORANGE_W, a[2] - ORANGE_W, a[3] - ORANGE_W
    g = affinity.scale(g, (tx1 - tx0) / (gx1 - gx0), (ty1 - ty0) / (gy1 - gy0), origin=(gx0, gy0))
    g = affinity.translate(g, tx0 - gx0, ty0 - gy0)
    text_white.append(g)
    text_navy.append(g.buffer(NAVY_W, join_style=1))
    text_orange.append(g.buffer(ORANGE_W, join_style=1))
text_white = unary_union(text_white)
text_navy = unary_union(text_navy)
text_orange = unary_union(text_orange)

# ---------------- logos from photo ----------------
orange_m = (H >= 4) & (H <= 22) & (S > 110) & (V > 110)
dark_m = V < 95
white_m = (V > 170) & (S < 60)

def fill(mask):
    m = mask.astype(np.uint8) * 255
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(m)
    cv2.drawContours(out, [c for c in cs if cv2.contourArea(c) > 400], -1, 255, -1)
    return out > 0

def roi(mask, x0, y0, x1, y1):
    m = np.zeros_like(mask); m[y0:y1, x0:x1] = mask[y0:y1, x0:x1]; return m

# C logo (sits on white band): footprint = filled dark outline
cx = (335, 62, 690, 300)
c_orange = smooth(roi(orange_m, *cx), 1.5)
c_foot = fill(smooth(roi(dark_m | orange_m, *cx), 1.5))
c_foot = cv2.morphologyEx(c_foot.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
c_foot = fill(c_foot)
# inner white ring = orange dilated by the white stripe width
c_inner = cv2.dilate(c_orange.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
c_inner &= c_foot

# Bear head: white outline -> navy -> orange
bx = (365, 720, 665, 1000)
from bear import trace_bear
b_core_px, b_orange_px = trace_bear(im, bx)
P = lambda m: clean(to_mm(mask_to_poly(m)), 0.06)
C_SHIFT_Y = 4.0   # mm, moves the C logo up
c_orange_p = affinity.translate(P(c_orange), 0, C_SHIFT_Y)
c_inner_p = clean(c_orange_p.buffer(0.9, join_style=1))
c_foot_p = clean(c_orange_p.buffer(1.9, join_style=1))
def sm(g, r): return g.buffer(r, join_style=1).buffer(-2*r, join_style=1).buffer(r, join_style=1)
b_navy_p = clean(sm(to_mm(b_core_px), 0.15), 0.03)
b_orange_p = clean(sm(to_mm(b_orange_px), 0.12), 0.03)
b_foot_p = clean(sm(b_navy_p.buffer(1.6, join_style=1), 0.8), 0.03)
c_inner_p = c_inner_p.intersection(c_foot_p); c_orange_p = c_orange_p.intersection(c_inner_p)
b_navy_p = b_navy_p.intersection(b_foot_p); b_orange_p = b_orange_p.intersection(b_navy_p)

# ---------------- heights (mm) ----------------
Z_BASE, Z_BAND, Z_RIM = 3.0, 3.6, 4.6
Z1, Z2, Z3 = 4.2, 4.8, 5.6      # raised element steps
raised_foot = unary_union([text_orange, c_foot_p, b_foot_p])
band = clean(band.difference(raised_foot.buffer(0.05)))

import manifold3d as mf
def ext(g, z0, z1):
    g = clean(g, 0.02)
    if g.is_empty: return None
    rings = []
    for p in g.geoms:
        e = np.array(p.exterior.coords)[:-1]
        if Polygon(e).exterior.is_ccw is False: e = e[::-1]
        rings.append(e)
        for h in p.interiors:
            hh = np.array(h.coords)[:-1]
            if Polygon(hh).exterior.is_ccw: hh = hh[::-1]
            rings.append(hh)
    cs = mf.CrossSection(rings, mf.FillRule.Positive)
    return cs.extrude(z1 - z0).translate((0, 0, z0))
bodies = {
    'black':  [ext(plate, 0, Z_BASE), ext(rim, Z_BASE, Z_RIM)],
    'white':  [ext(band, Z_BASE, Z_BAND), ext(b_foot_p, Z_BASE, Z1),
               ext(c_foot_p, Z_BASE, Z1), ext(text_white, Z2, Z3)],
    'orange': [ext(text_orange, Z_BASE, Z1), ext(c_orange_p, Z2, Z3), ext(b_orange_p, Z2, Z3)],
    'navy':   [ext(text_navy, Z1, Z2), ext(c_inner_p, Z1, Z2), ext(b_navy_p, Z1, Z2)],
}
colors = {'black': [20, 20, 20, 255], 'white': [240, 240, 235, 255],
          'orange': [235, 90, 20, 255], 'navy': [15, 28, 60, 255]}
solids = {}
for name, ms in bodies.items():
    ms = [x for x in ms if x is not None]
    u = ms[0]
    for x in ms[1:]: u = u + x
    solids[name] = u
# resolve tiny overlaps from polygon simplification: priority black > orange > navy > white
solids['white'] = solids['white'] - solids['black'] - solids['orange'] - solids['navy']
solids['orange'] = solids['orange'] - solids['black']
scene = trimesh.Scene()
for name, u in solids.items():
    mm = u.to_mesh()
    m = trimesh.Trimesh(np.array(mm.vert_properties)[:, :3], np.array(mm.tri_verts))
    m.visual.face_colors = colors[name]
    m.export(f'{OUT}/sign_{name}.stl')
    scene.add_geometry(m, node_name=name, geom_name=name)
    print(name, 'faces', len(m.faces), 'watertight', m.is_watertight, 'bounds', m.bounds.round(2).tolist())
scene.export(f'{OUT}/bears_sign_4color.3mf')

# ---------------- flat 2D preview (top view) ----------------
R = 6  # px per mm
W = int(SIZE * R)
img = np.full((W, W, 3), 255, np.uint8)
def draw(g, col):
    g = clean(g, 0.02)
    for p in g.geoms:
        def pts(c): return (np.array(c.coords) * [R, -R] + W / 2).astype(np.int32)
        cv2.fillPoly(img, [pts(p.exterior)], col[::-1], lineType=cv2.LINE_AA)
        for h in p.interiors: cv2.fillPoly(img, [pts(h)], (0, 0, 0), lineType=cv2.LINE_AA)
order = [(plate, 'black'), (band, 'white'), (text_orange, 'orange'), (c_foot_p, 'white'), (b_foot_p, 'white'),
         (text_navy, 'navy'), (c_inner_p, 'navy'), (b_navy_p, 'navy'), (text_white, 'white'),
         (c_orange_p, 'orange'), (b_orange_p, 'orange')]
for g, c in order:
    # holes in later layers reveal what's below, so draw holes by re-drawing layer below: simple approach
    lay = np.zeros((W, W), np.uint8)
    gg = clean(g, 0.02)
    for p in gg.geoms:
        pts = lambda cc: (np.array(cc.coords) * [R, -R] + W / 2).astype(np.int32)
        cv2.fillPoly(lay, [pts(p.exterior)], 255, lineType=cv2.LINE_8)
        for h in p.interiors: cv2.fillPoly(lay, [pts(h)], 0, lineType=cv2.LINE_8)
    img[lay > 0] = colors[c][:3][::-1]
cv2.imwrite(f'{OUT}/preview_top.png', img)
