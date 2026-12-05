"""3D-printable relief (picture-style) of Casa Velasco, 2044 N Leclaire Ave, Chicago.

Proportions are taken from the straight-on street photo; style from the pencil drawing.
Flat back: print face-up with no supports, then frame it like a picture.

Units: mm. x = across the facade, y = depth (the main facade's face is at y=0 and the
flat back is at y=MAIN_D), z = up.
Usage:  pip install manifold3d trimesh numpy fonttools
        python build_model.py [scale] [plaque_width_mm plaque_height_mm]
        default: scale 1.5, plaque sized with an even margin (about 150 x 175 mm).
        Give plaque_width/height to match your frame opening plus its lip, e.g.
        python build_model.py 1.5 152.4 177.8     (6 x 7 in)
"""
import sys
import numpy as np
import manifold3d
from manifold3d import Manifold, CrossSection, JoinType
import trimesh
import os
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
PLAQUE_MM = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else None
PLAQUE_T = 3.0 / SCALE      # plaque thickness: 3 mm in the printed size
PLAQUE_MARGIN = 9.0 / SCALE # default margin around the building: 9 mm printed

MAIN_W = 52.0      # projecting front block (the 4-window block)
MAIN_D = 6.5       # back plane of the relief
BAY_X0, BAY_X1 = 52.0, 76.0
BAY_Y = 2.5        # entry bay is recessed behind the main block's face
RECESS, FRAME = 1.2, 0.9
G_P, G_H, G_D = 1.3, 0.45, 0.3   # brick coursing pitch / height / depth


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def prism_xz(cs, y0, y1):
    """CrossSection (or point list) in (x, z), extruded from y0 to y1."""
    if not isinstance(cs, CrossSection):
        cs = CrossSection([cs])
    return cs.extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])

def prism_yz(pts, x0, x1):
    """Point list in (y, z), extruded from x0 to x1."""
    m = CrossSection([pts]).extrude(x1 - x0)
    return m.transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])

def union(parts):
    return Manifold.batch_boolean(parts, manifold3d.OpType.Add) if parts else Manifold()

def coping(outline, z_min, y0, y1):
    """Stone coping: a thin shell wrapping the top edges of a wall outline."""
    shell = outline.offset(0.45, JoinType.Miter) - outline.translate([0, -0.8])
    clip = CrossSection.square([400, 200]).translate([-100, z_min])
    return prism_xz(shell ^ clip, y0, y1)

trim, cut, detail = [], [], []

# =============================== WALLS ==========================================
main_outline = CrossSection([[
    (0, 0), (MAIN_W, 0), (52, 91.0), (46.2, 91.0), (46.2, 88.4), (43.8, 88.4), (43.8, 90.4),
    (42.0, 90.4), (42.0, 88.4), (39.8, 88.4), (39.8, 91.8), (31.5, 94.8), (20.5, 94.8),
    (12.2, 91.8), (12.2, 88.4), (10.0, 88.4), (10.0, 90.4), (8.2, 90.4), (8.2, 88.4),
    (5.8, 88.4), (5.8, 91.0), (0, 91.0)]])
main = prism_xz(main_outline, 0, MAIN_D)
mg = []
for z in np.arange(1.6, 88.0, G_P):
    mg += [box(-1, MAIN_W, -1, G_D, z, z + G_H),
           box(-1, G_D, 0, MAIN_D - 1, z, z + G_H),
           box(MAIN_W - G_D, MAIN_W + 1, -1, MAIN_D - 1, z, z + G_H)]
main -= union(mg)

bay_outline = CrossSection([[
    (51.5, 0), (BAY_X1, 0), (BAY_X1, 84.8), (66.6, 84.8), (66.6, 81.8), (63.2, 81.8),
    (63.2, 84.0), (61.8, 84.0), (61.8, 81.8), (58.1, 81.8), (58.1, 84.8), (51.5, 84.8)]])
bay = prism_xz(bay_outline, BAY_Y, MAIN_D)
bg = []
for z in np.arange(1.6, 81.5, G_P):
    bg += [box(MAIN_W, BAY_X1 + 1, BAY_Y - 1, BAY_Y + G_D, z, z + G_H),
           box(BAY_X1 - G_D, BAY_X1 + 1, BAY_Y, MAIN_D - 1, z, z + G_H)]
bay -= union(bg)

walls = [main, bay,
         coping(main_outline, 87.5, -0.5, MAIN_D),
         coping(bay_outline, 81.0, BAY_Y - 0.5, MAIN_D)]

# =============================== MAIN FACADE TRIM ===============================
F = 0.0
def scored_band(x0, x1, z0, z1, proud=0.6, pitch=1.0):
    trim.append(box(x0, x1, F - proud, F + 0.5, z0, z1))
    for x in np.arange(x0 + 0.4, x1 - 0.2, pitch):
        cut.append(box(x, x + 0.25, F - proud - 1, F - proud + 0.3, z0, z1))

scored_band(-0.2, MAIN_W + 0.2, 80.2, 82.6)                   # parapet soldier band
for x in (16.0, 31.0):                                        # stone squares in the band
    trim.append(box(x, x + 1.8, F - 1.0, F + 0.5, 80.5, 82.3))
shield = CrossSection.circle(1.0, 48).scale([1.7, 3.6]).translate([26.0, 83.6])
trim.append(prism_xz(shield, F - 1.1, F + 0.5))               # centre cartouche
trim.append(prism_xz(CrossSection.circle(1.0, 48).scale([1.0, 2.6]).translate([26.0, 83.6]),
                     F - 1.4, F + 0.5))

def window_group(x0, x1, z0, z1, n, face):
    w = (x1 - x0) / n
    zm = z0 + (z1 - z0) * 0.52
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        cut.append(box(a + FRAME, b - FRAME, face - 2, face + RECESS, zm + FRAME / 2, z1 - FRAME))
        cut.append(box(a + FRAME, b - FRAME, face - 2, face + RECESS, z0 + FRAME, zm - FRAME / 2))
    trim.append(box(x0 - 0.5, x1 + 0.5, face - 0.45, face + 0.5, z0 - 0.2, z1 + 0.2)
                - box(x0, x1, face - 1, face + 1, z0, z1))     # white frame
    cut.append(box(x0, x1, face - 1, face + G_D + 0.05, z0, z1))  # smooth inside the frame

# upper flat
window_group(8.6, 40.4, 54.5, 73.1, 4, F)
trim.append(box(-0.3, MAIN_W + 0.3, F - 0.7, F + 0.5, 73.3, 74.3))      # stone course
trim.append(box(7.6, 41.4, F - 1.3, F + 0.5, 53.6, 54.5))               # stone sill
# lower flat
window_group(8.6, 40.4, 24.0, 40.0, 4, F)
scored_band(8.1, 40.9, 40.4, 42.8)                                      # soldier lintel
trim.append(box(-0.4, MAIN_W + 0.4, F - 1.1, F + 0.5, 22.4, 23.9))      # stone belt course
# stone accents beside the windows
for x in (3.3, 43.9):
    trim.append(box(x, x + 1.6, F - 0.8, F + 0.5, 66.4, 70.2))
    trim.append(box(x, x + 1.6, F - 0.8, F + 0.5, 25.8, 29.2))

# garden-level window, brick segmental arch, stone keystone and corner blocks
window_group(12.9, 35.5, 3.1, 10.4, 2, F)
trim.append(box(12.3, 36.1, F - 1.2, F + 0.5, 2.3, 3.1))
outer = [(24.2 + 12.4 * np.cos(t), 10.45 + 3.75 * np.sin(t)) for t in np.linspace(0, np.pi, 40)]
inner = [(24.2 + 11.3 * np.cos(t), 10.45 + 1.55 * np.sin(t)) for t in np.linspace(np.pi, 0, 40)]
trim.append(prism_xz(outer + inner, F - 0.7, F + 0.5))
trim += [box(10.4, 12.6, F - 0.9, F + 0.5, 9.8, 12.6),
         box(35.8, 38.0, F - 0.9, F + 0.5, 9.8, 12.6),
         box(23.1, 25.3, F - 1.1, F + 0.5, 12.4, 15.0)]
trim.append(box(-0.4, MAIN_W + 0.4, F - 0.4, F + 0.5, 0, 1.0))          # water table

# =============================== ENTRY BAY TRIM =================================
B = BAY_Y
window_group(58.1, 67.9, 42.4, 56.8, 1, B)
trim.append(box(57.4, 68.6, B - 1.2, B + 0.5, 41.3, 42.4))              # sill
trim += [box(57.4, 59.0, B - 0.8, B + 0.5, 57.0, 58.8),                 # stone corner blocks
         box(67.0, 68.6, B - 0.8, B + 0.5, 57.0, 58.8)]
trim.append(prism_xz([(63.6, 67.6), (64.9, 70.0), (63.6, 72.4), (62.3, 70.0)], B - 0.8, B + 0.5))

# "2044" house number: raised digits on the backing plaque, under the building
def digit(ch, x, z, h=3.8, w=2.3, s=0.6, y=B + 0.4, t=1.2):
    seg = {'T': (x, x + w, z + h - s, z + h), 'M': (x, x + w, z + (h - s) / 2, z + (h + s) / 2),
           'B': (x, x + w, z, z + s), 'UL': (x, x + s, z + h / 2, z + h), 'UR': (x + w - s, x + w, z + h / 2, z + h),
           'LL': (x, x + s, z, z + h / 2), 'LR': (x + w - s, x + w, z, z + h / 2)}
    use = {'2': 'T UR M LL B', '0': 'T UL UR LL LR B', '4': 'UL UR M LR'}[ch].split()
    return [box(a, b, y - t, y + 0.1, c, d) for a, b, c, d in (seg[k] for k in use)]
NUM_H, NUM_W, NUM_S, NUM_GAP = 8.0, 4.8, 1.1, 1.8
NUM_Z = -13.0                      # baseline of the digits (sidewalk bottom is z=-3)
num_x0 = 38.0 - (4 * NUM_W + 3 * NUM_GAP) / 2   # centred under the building
for i, ch in enumerate("2044"):
    detail += digit(ch, num_x0 + i * (NUM_W + NUM_GAP), NUM_Z, h=NUM_H, w=NUM_W, s=NUM_S, y=MAIN_D, t=1.2)

# door: recessed slab with oval light and lower panel, frame, stone quoins both sides
cut.append(box(58.8, 67.0, B - 2, B + 1.6, 8.0, 27.2))
door = box(58.8, 67.0, B + 0.5, B + 2.0, 8.0, 27.2)
door -= prism_xz(CrossSection.circle(1.0, 48).scale([1.8, 3.4]).translate([62.9, 22.0]), B, B + 1.0)
door -= box(60.3, 65.5, B, B + 0.8, 10.0, 15.6) - box(60.9, 64.9, B - 1, B + 2, 10.6, 15.0)
detail.append(door)
detail.append(box(58.2, 67.6, B - 0.4, B + 0.6, 8.0, 27.8) - box(58.8, 67.0, B - 1, B + 1, 8.0, 27.2))
for k, z in enumerate(np.arange(8.4, 26.0, 2.4)):
    ext = 1.6 if k % 2 == 0 else 0.9
    trim.append(box(58.2 - ext, 58.2, B - 0.7, B + 0.5, z, z + 2.0))
    trim.append(box(67.6, 67.6 + ext, B - 0.7, B + 0.5, z, z + 2.0))

# awning: solid wedge (prints fine face-up), standing-seam ribs, scalloped valance
trim.append(prism_yz([(B + 0.7, 27.4), (B + 0.7, 33.0), (B - 4.6, 29.4),
                      (B - 4.6, 28.2), (B - 4.0, 28.2)], 54.8, 70.6))
for x in np.arange(55.6, 70.2, 1.6):
    detail.append(prism_yz([(B + 0.7, 32.7), (B + 0.7, 33.4), (B - 4.6, 29.8), (B - 4.6, 29.1)], x, x + 0.4))
for x in np.arange(55.4, 70.2, 1.3):
    detail.append(Manifold.cylinder(0.6, 0.55, 0.55, 16).rotate([90, 0, 0])
                  .translate([x + 0.3, B - 4.0, 28.45]))

# stoop: three steps in the recess, low brick wall with stone cap on the right
for zt, yf in ((2.2, B - 4.6), (4.4, B - 3.0), (6.6, B - 1.4)):
    trim.append(box(MAIN_W - 0.2, 71.0, yf, B + 0.5, 0, zt))
trim.append(box(71.0, BAY_X1, -3.5, MAIN_D, 0, 12.0) -
            union([box(70, 77, -4.5, -3.5 + G_D, z, z + G_H) for z in np.arange(1.6, 11.5, G_P)] +
                  [box(BAY_X1 - G_D, 77, -3.5, B, z, z + G_H) for z in np.arange(1.6, 11.5, G_P)]))
trim.append(box(70.6, BAY_X1 + 0.4, -3.9, MAIN_D, 12.0, 12.8))

# =============================== SIDEWALK STRIP =================================
base = box(-3, 79, -4.5, MAIN_D, -3.0, 0.0)
for x in (10, 30, 50):
    base -= box(x, x + 0.6, -5.5, -1.5, -0.5, 0.1)
trim.append(base)

# =============================== BACKING PLAQUE =================================
# "Casa Velasco" in script under the number (Dancing Script Bold, SIL OFL - see fonts/OFL.txt)
class _FlatPen(BasePen):
    def __init__(self, glyphset, steps=10):
        super().__init__(glyphset); self.contours, self.cur, self.steps = [], [], steps
    def _moveTo(self, p): self.cur = [p]
    def _lineTo(self, p): self.cur.append(p)
    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, self.steps + 1)[1:]:
            u = 1 - t
            self.cur.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                             u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    def _qCurveToOne(self, p1, p2):
        p0 = self.cur[-1]
        for t in np.linspace(0, 1, self.steps + 1)[1:]:
            u = 1 - t
            self.cur.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                             u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    def _closePath(self):
        if len(self.cur) > 2: self.contours.append(self.cur)
        self.cur = []
    _endPath = _closePath

def script_text(text, width):
    font = TTFont(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DancingScript-Bold.ttf"))
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    parts, x = [], 0
    for ch in text:
        g = cmap[ord(ch)]
        pen = _FlatPen(gs); gs[g].draw(pen)
        if pen.contours:
            parts.append(CrossSection([[(px + x, py) for px, py in c] for c in pen.contours],
                                      manifold3d.FillRule.NonZero))
        x += hmtx[g][0]
    cs = parts[0]
    for c in parts[1:]:
        cs = cs + c
    x0, y0, x1, y1 = cs.bounds()
    k = width / (x1 - x0)
    return cs.translate([-x0, -y0]).scale([k, k]), (y1 - y0) * k

SCRIPT_W = 54.0                                   # width of "Casa Velasco"
script, script_h = script_text("Casa Velasco", SCRIPT_W)
SCRIPT_TOP = NUM_Z - 2.6
script_z0 = SCRIPT_TOP - script_h
detail.append(prism_xz(script.translate([38.0 - SCRIPT_W / 2, script_z0]), MAIN_D - 1.0, MAIN_D + 0.1))

# Footprint on the facade plane: x -3..79, z from below the script to the parapet.
bx0, bx1, bz0, bz1 = -3.0, 79.0, script_z0 - 2.0, 95.6
if PLAQUE_MM:
    pw, ph = PLAQUE_MM[0] / SCALE, PLAQUE_MM[1] / SCALE
    if pw < bx1 - bx0 or ph < bz1 - bz0:
        sys.exit(f"Plaque too small: building needs at least {(bx1-bx0)*SCALE:.0f} x {(bz1-bz0)*SCALE:.0f} mm")
    cx = (bx0 + bx1) / 2
    px0, px1 = cx - pw / 2, cx + pw / 2
    pz0 = bz0 - (ph - (bz1 - bz0)) * 0.45   # a little more room above than below
    pz1 = pz0 + ph
else:
    m = PLAQUE_MARGIN
    px0, px1, pz0, pz1 = bx0 - m, bx1 + m, bz0 - m, bz1 + m
plaque = box(px0, px1, MAIN_D - 0.01, MAIN_D + PLAQUE_T, pz0, pz1)
trim.append(plaque)

model = ((union(walls) + union(trim)) - union(cut)) + union(detail)
if SCALE != 1.0:
    model = model.scale([SCALE] * 3)

mesh = model.to_mesh()
tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                     faces=np.asarray(mesh.tri_verts), process=False)
tm.merge_vertices(digits_vertex=6)
tm.apply_translation(-tm.bounds[0])
out = "casa_velasco_2044_relief.stl"
tm.export(out)
print(out, "watertight:", tm.is_watertight, "bodies:", len(tm.split(only_watertight=False)),
      "triangles:", len(tm.faces), "size mm (W, D, H):", np.round(tm.extents, 1))
