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
        python build_model.py ornament             (small hanging ornament, about 2.5 x 4 in)
"""
import sys
import numpy as np
import manifold3d
from manifold3d import Manifold, CrossSection, JoinType
import trimesh
import os
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ORNAMENT = "ornament" in sys.argv[1:]
_args = [a for a in sys.argv[1:] if a != "ornament"]
SCALE = float(_args[0]) if _args else (0.66 if ORNAMENT else 1.5)
PLAQUE_MM = (float(_args[1]), float(_args[2])) if len(_args) > 2 else None
PLAQUE_T = (2.4 if ORNAMENT else 3.0) / SCALE      # plaque thickness in the printed size
PLAQUE_MARGIN = (4.0 if ORNAMENT else 9.0) / SCALE # margin around the building, printed mm
OUT = "ornament" if ORNAMENT else "."               # output folder

MAIN_W = 52.0      # projecting front block (the 4-window block)
MAIN_D = 6.5       # back plane of the relief
BAY_X0, BAY_X1 = 52.0, 76.0
BAY_Y = 2.5        # entry bay is recessed behind the main block's face
RECESS, FRAME = 1.2, 0.9
G_P, G_H, G_D = 1.3, 0.45, 0.3   # brick coursing pitch / height / depth
# Ornament: details are coarsened so nothing is finer than a 0.4 mm nozzle can draw
SCORE_W, SCORE_P = 0.25, 1.0     # soldier-band score lines: width / pitch
FRAME_OUT = 0.5                  # white window frame: width outside the opening
STRIPE_W, STRIPE_P = 0.4, 1.6    # awning stripes: width / pitch
TEXT_GROW = 0.0                  # outward offset that thickens thin letter strokes
if ORNAMENT:
    G_P, G_H, G_D = 2.0, 0.9, 0.6
    SCORE_W, SCORE_P = 0.65, 1.7
    FRAME_OUT = 0.75
    STRIPE_W, STRIPE_P = 0.7, 2.1
    TEXT_GROW = 0.2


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
paint = {}   # material -> list of volumes; used to split the solid into one body per color
def tag(material, m):
    paint.setdefault(material, []).append(m)
    return m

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
         tag("stone", coping(main_outline, 87.5, -0.5, MAIN_D)),
         tag("stone", coping(bay_outline, 81.0, BAY_Y - 0.5, MAIN_D))]

# =============================== MAIN FACADE TRIM ===============================
F = 0.0
def scored_band(x0, x1, z0, z1, proud=0.6):
    trim.append(tag("soldier", box(x0, x1, F - proud, F + 0.5, z0, z1)))
    for x in np.arange(x0 + 0.4, x1 - 0.2, SCORE_P):
        cut.append(box(x, x + SCORE_W, F - proud - 1, F - proud + 0.3, z0, z1))

scored_band(-0.2, MAIN_W + 0.2, 76.6, 79.0)                   # parapet soldier band (below the cartouche)
for x in (16.0, 31.0):                                        # stone squares in the band
    trim.append(tag("stone", box(x, x + 1.8, F - 1.0, F + 0.5, 76.9, 78.7)))
shield = CrossSection.circle(1.0, 48).scale([1.7, 3.6]).translate([26.0, 83.6])
trim.append(tag("stone", prism_xz(shield, F - 1.1, F + 0.5)))               # centre cartouche
trim.append(tag("stone", prism_xz(CrossSection.circle(1.0, 48).scale([1.0, 2.6]).translate([26.0, 83.6]),
                     F - 1.4, F + 0.5)))

def window_group(x0, x1, z0, z1, n, face):
    w = (x1 - x0) / n
    zm = z0 + (z1 - z0) * 0.52
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        cut.append(box(a + FRAME, b - FRAME, face - 2, face + RECESS, zm + FRAME / 2, z1 - FRAME))
        cut.append(box(a + FRAME, b - FRAME, face - 2, face + RECESS, z0 + FRAME, zm - FRAME / 2))
    tag("glass", box(x0 + 0.3, x1 - 0.3, face + RECESS - 0.01, face + RECESS + 0.6, z0 + 0.3, z1 - 0.3))  # one slab under the panes
    fo = FRAME_OUT
    tag("white", box(x0 - fo, x1 + fo, face - 1, face + RECESS, z0 - fo + 0.3, z1 + fo - 0.3))
    trim.append(box(x0 - fo, x1 + fo, face - 0.45, face + 0.5, z0 - fo + 0.3, z1 + fo - 0.3)
                - box(x0, x1, face - 1, face + 1, z0, z1))     # white frame
    cut.append(box(x0, x1, face - 1, face + G_D + 0.05, z0, z1))  # smooth inside the frame

# upper flat
window_group(8.6, 40.4, 54.5, 73.1, 4, F)
trim.append(tag("stone", box(-0.3, MAIN_W + 0.3, F - 0.7, F + 0.5, 73.3, 74.3)))      # stone course
trim.append(tag("stone", box(7.6, 41.4, F - 1.3, F + 0.5, 53.6, 54.5)))               # stone sill
# lower flat
window_group(8.6, 40.4, 24.0, 40.0, 4, F)
scored_band(8.1, 40.9, 40.4, 42.8)                                      # soldier lintel
trim.append(tag("stone", box(-0.4, MAIN_W + 0.4, F - 1.1, F + 0.5, 22.4, 23.9)))      # stone belt course
# stone accents beside the windows
for x in (3.3, 43.9):
    trim.append(tag("stone", box(x, x + 1.6, F - 0.8, F + 0.5, 66.4, 70.2)))
    trim.append(tag("stone", box(x, x + 1.6, F - 0.8, F + 0.5, 25.8, 29.2)))

# garden-level window, brick segmental arch, stone keystone and corner blocks
window_group(12.9, 35.5, 3.1, 10.4, 2, F)
trim.append(tag("stone", box(12.3, 36.1, F - 1.2, F + 0.5, 2.3, 3.1)))
outer = [(24.2 + 12.4 * np.cos(t), 10.55 + 3.65 * np.sin(t)) for t in np.linspace(0, np.pi, 40)]
inner = [(24.2 + 11.3 * np.cos(t), 10.55 + 1.45 * np.sin(t)) for t in np.linspace(np.pi, 0, 40)]
trim.append(tag("soldier", prism_xz(outer + inner, F - 0.7, F + 0.4)))
trim += [tag("stone", box(10.4, 12.6, F - 0.9, F + 0.5, 9.8, 12.6)),
         tag("stone", box(35.8, 38.0, F - 0.9, F + 0.5, 9.8, 12.6)),
         tag("stone", box(23.1, 25.3, F - 1.1, F + 0.5, 12.4, 15.0))]
trim.append(tag("stone", box(-0.4, MAIN_W + 0.4, F - 0.4, F + 0.5, 0, 1.0)))          # water table

# =============================== ENTRY BAY TRIM =================================
B = BAY_Y
window_group(58.1, 67.9, 42.4, 56.8, 1, B)
trim.append(tag("stone", box(57.4, 68.6, B - 1.2, B + 0.5, 41.3, 42.4)))              # sill
trim += [tag("stone", box(57.4, 59.0, B - 0.8, B + 0.5, 57.0, 58.8)),   # stone corner blocks
         tag("stone", box(67.0, 68.6, B - 0.8, B + 0.5, 57.0, 58.8))]
trim.append(tag("stone", prism_xz([(63.6, 67.6), (64.9, 70.0), (63.6, 72.4), (62.3, 70.0)], B - 0.8, B + 0.5)))

# "2044" house number: raised digits on the backing plaque, above the building
NUM_H = 10.0 if ORNAMENT else 8.0  # height of the house-number digits
NUM_Z = 98.8                       # bottom of the digits (parapet top is z=95.6)

# door: recessed slab with oval light and lower panel, frame, stone quoins both sides
cut.append(box(58.8, 67.0, B - 2, B + 1.6, 8.0, 27.2))
door = box(58.8, 67.0, B + 0.5, B + 2.0, 8.0, 27.2)
door -= prism_xz(CrossSection.circle(1.0, 48).scale([1.8, 3.4]).translate([62.9, 22.0]), B, B + 1.0)
door -= box(60.3, 65.5, B, B + 0.8, 10.0, 15.6) - box(60.9, 64.9, B - 1, B + 2, 10.6, 15.0)
detail.append(door)
tag("glass", prism_xz(CrossSection.circle(1.0, 48).scale([1.8, 3.4]).translate([62.9, 22.0]), B + 0.95, B + 1.6))
tag("door", box(58.8, 67.0, B - 1, B + 2.0, 8.0, 27.2))
detail.append(tag("white", box(58.2, 67.6, B - 0.4, B + 0.6, 8.0, 27.8) - box(58.8, 67.0, B - 1, B + 1, 8.0, 27.2)))
for k, z in enumerate(np.arange(8.4, 26.0, 2.4)):
    ext = 1.6 if k % 2 == 0 else 0.9
    trim.append(tag("stone", box(58.2 - ext, 58.2, B - 0.7, B + 0.5, z, z + 2.0)))
    trim.append(tag("stone", box(67.6, 67.6 + ext, B - 0.7, B + 0.5, z, z + 2.0)))

# awning: solid wedge (prints fine face-up), standing-seam ribs, scalloped valance
trim.append(tag("awning", prism_yz([(B + 0.7, 28.0), (B + 0.7, 33.3), (B - 4.6, 29.7),
                      (B - 4.6, 28.5), (B - 3.8, 28.5)], 54.8, 70.6)))
for x in np.arange(55.7, 70.6 - STRIPE_W, STRIPE_P):
    detail.append(tag("white", prism_yz([(B + 0.7, 33.0), (B + 0.7, 33.7), (B - 4.6, 30.1), (B - 4.6, 29.4)], x, x + STRIPE_W)))
SC_R = 0.75 if ORNAMENT else 0.55
for x in np.arange(55.45, 70.0, 1.3 / 0.55 * SC_R):   # scalloped valance under the front edge
    disc = CrossSection.circle(SC_R, 24).translate([x + SC_R, 28.95 - SC_R])
    detail.append(tag("white", prism_xz(disc, B - 4.45, B - 4.0)))

# stoop: three steps in the recess, low brick wall with stone cap on the right
for zt, yf in ((2.2, B - 4.6), (4.4, B - 3.0), (6.6, B - 1.4)):
    trim.append(tag("concrete", box(MAIN_W - 0.2, 71.0, yf, B + 0.5, 0, zt)))
trim.append(box(71.0, BAY_X1, -3.5, MAIN_D, 0, 12.0) -
            union([box(70, 77, -4.5, -3.5 + G_D, z, z + G_H) for z in np.arange(1.6, 11.5, G_P)] +
                  [box(BAY_X1 - G_D, 77, -3.5, B, z, z + G_H) for z in np.arange(1.6, 11.5, G_P)]))
trim.append(tag("stone", box(70.6, BAY_X1 + 0.4, -3.9, MAIN_D, 12.0, 12.8)))

# =============================== SIDEWALK STRIP =================================
base = box(-3, 79, -4.5, MAIN_D, -3.0, 0.0)
for x in (10, 30, 50):
    base -= box(x, x + 0.6, -5.5, -1.5, -0.5, 0.1)
trim.append(tag("concrete", base))

# =============================== BACKING PLAQUE =================================
# "Casa Velasco" in script under the number (Dancing Script Bold, SIL OFL - see fonts/OFL-DancingScript.txt)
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

def script_text(text, width=None, height=None, font_file="DancingScript-Bold.ttf"):
    """Text outline as a CrossSection at the origin, scaled to the given width or height."""
    font = TTFont(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", font_file))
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
    k = width / (x1 - x0) if width else height / (y1 - y0)
    cs = cs.translate([-x0, -y0]).scale([k, k])
    if TEXT_GROW:
        cs = cs.offset(TEXT_GROW, JoinType.Round).translate([TEXT_GROW, TEXT_GROW])
    return cs, cs.bounds()[3]

SCRIPT_W = 64.0 if ORNAMENT else 54.0                                  # width of "Casa Velasco"
script, script_h = script_text("Casa Velasco", SCRIPT_W)
# house number in Libre Baskerville Bold (SIL OFL - see fonts/OFL-LibreBaskerville.txt)
number, _ = script_text("2044", height=NUM_H, font_file="LibreBaskerville-Bold.ttf")
nx0, _, nx1, _ = number.bounds()
detail.append(tag("lettering", prism_xz(number.translate([38.0 - (nx1 - nx0) / 2, NUM_Z]), MAIN_D - 1.2, MAIN_D + 0.1)))

SCRIPT_TOP = -3.0 - 2.6            # just under the sidewalk strip
script_z0 = SCRIPT_TOP - script_h
detail.append(tag("lettering", prism_xz(script.translate([38.0 - SCRIPT_W / 2, script_z0]), MAIN_D - 1.0, MAIN_D + 0.1)))

# "Est. 1983" in small serif under the script
EST_H = 5.6 if ORNAMENT else 3.6  # height of the line (capital E / figures)
est, _ = script_text("Est. 1983", height=EST_H, font_file="LibreBaskerville-Bold.ttf")
ex0, _, ex1, _ = est.bounds()
est_z0 = script_z0 - 2.4 - EST_H
detail.append(tag("lettering", prism_xz(est.translate([38.0 - (ex1 - ex0) / 2, est_z0]), MAIN_D - 1.0, MAIN_D + 0.1)))

# Footprint on the facade plane: x -3..79, z from below "Est. 1983" to above the number.
bx0, bx1, bz0, bz1 = -3.0, 79.0, est_z0 - 2.0, NUM_Z + NUM_H + 2.0
if PLAQUE_MM:
    pw, ph = PLAQUE_MM[0] / SCALE, PLAQUE_MM[1] / SCALE
    if pw < bx1 - bx0 or ph < bz1 - bz0:
        sys.exit(f"Plaque too small: building needs at least {(bx1-bx0)*SCALE:.0f} x {(bz1-bz0)*SCALE:.0f} mm")
    cx = (bx0 + bx1) / 2
    px0, px1 = cx - pw / 2, cx + pw / 2
    pz0 = bz0 - (ph - (bz1 - bz0)) * 0.5    # even margins top and bottom
    pz1 = pz0 + ph
else:
    m = PLAQUE_MARGIN
    px0, px1, pz0, pz1 = bx0 - m, bx1 + m, bz0 - m, bz1 + m
if ORNAMENT:
    # rounded corners and a hanging loop at the top centre (5 mm hole for a hook or ribbon)
    rc = 3.0 / SCALE
    shape = CrossSection.square([px1 - px0 - 2 * rc, pz1 - pz0 - 2 * rc]).translate([px0 + rc, pz0 + rc]) \
        .offset(rc, JoinType.Round, circular_segments=48)
    lr, hr, cx = 5.0 / SCALE, 2.5 / SCALE, (px0 + px1) / 2
    lz = pz1 + lr - 1.5 / SCALE
    shape = (shape + CrossSection.circle(lr, 64).translate([cx, lz])
             + CrossSection.square([2 * lr, lz - pz1 + 0.01]).translate([cx - lr, pz1 - 0.01])
             ) - CrossSection.circle(hr, 64).translate([cx, lz])
    plaque = prism_xz(shape, MAIN_D - 0.01, MAIN_D + PLAQUE_T)
else:
    plaque = box(px0, px1, MAIN_D - 0.01, MAIN_D + PLAQUE_T, pz0, pz1)
trim.append(tag("plaque", plaque))

model = ((union(walls) + union(trim)) - union(cut)) + union(detail)

# =============================== COLOR SPLIT ====================================
# Each material maps to a filament. Edit FILAMENT to use more or fewer colors.
# Earlier materials win where volumes overlap; whatever is left is red brick.
PRIORITY = ["glass", "lettering", "stone", "white", "door", "awning", "concrete", "soldier", "plaque"]
FILAMENT = {"brick": "red", "soldier": "red", "awning": "red",
            "stone": "cream", "concrete": "cream", "door": "cream", "lettering": "cream",
            "white": "white",
            "glass": "charcoal", "plaque": "charcoal"}
RGB = {"red": (150, 58, 46), "cream": (226, 214, 186), "white": (246, 246, 242), "charcoal": (52, 54, 58)}

remaining, groups = model, {}
for mat in PRIORITY:
    region = union(paint.get(mat, []))
    part = remaining ^ region
    remaining = remaining - region
    groups.setdefault(FILAMENT[mat], []).append(part)
groups.setdefault(FILAMENT["brick"], []).append(remaining)

def to_trimesh(m):
    # drop zero-volume slivers that boolean splitting can leave behind
    m = Manifold.compose([c for c in m.decompose() if c.volume() > 1e-6])
    if SCALE != 1.0:
        m = m.scale([SCALE] * 3)
    mm = m.to_mesh()
    t = trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:, :3],
                        faces=np.asarray(mm.tri_verts), process=False)
    t.merge_vertices(digits_vertex=6)
    bodies = t.split(only_watertight=False)
    if len(bodies) > 1:   # drop flat 2-triangle slivers left after vertex merging
        t = trimesh.util.concatenate([b for b in bodies if abs(b.volume) > 1e-3])
    return t

tm = to_trimesh(model)
shift = -tm.bounds[0]            # one shared offset so the color parts line up
tm.apply_translation(shift)
tag_ = "ornament" if ORNAMENT else "2044"
os.makedirs(OUT, exist_ok=True)
out = os.path.join(OUT, f"casa_velasco_{tag_}_relief.stl")
tm.export(out)
print(out, "watertight:", tm.is_watertight, "bodies:", len(tm.split(only_watertight=False)),
      "triangles:", len(tm.faces), "size mm (W, D, H):", np.round(tm.extents, 1))

os.makedirs(os.path.join(OUT, "color_parts"), exist_ok=True)
color_meshes = []
for color, parts in groups.items():
    t = to_trimesh(union(parts))
    t.apply_translation(shift)
    path = os.path.join(OUT, "color_parts", f"casa_velasco_{color}.stl")
    t.export(path)
    color_meshes.append((color, t))
    print(f"  {path}: {len(t.faces)} triangles, {t.volume / 1000:.1f} cm3")


def export_3mf(path, named_meshes):
    """One object built from colored parts (3MF core basematerials), for multi-color slicers."""
    import zipfile
    mats = "".join(f'<base name="{n}" displaycolor="#{RGB[n][0]:02X}{RGB[n][1]:02X}{RGB[n][2]:02X}FF"/>'
                   for n, _ in named_meshes)
    objs, comps = [], []
    for i, (n, t) in enumerate(named_meshes):
        oid = i + 2
        v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in t.vertices)
        f = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        objs.append(f'<object id="{oid}" name="{n}" type="model" pid="1" pindex="{i}">'
                    f'<mesh><vertices>{v}</vertices><triangles>{f}</triangles></mesh></object>')
        comps.append(f'<component objectid="{oid}"/>')
    asm = len(named_meshes) + 2
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources><basematerials id="1">{mats}</basematerials>{"".join(objs)}'
             f'<object id="{asm}" name="Casa Velasco" type="model"><components>{"".join(comps)}</components></object>'
             f'</resources><build><item objectid="{asm}"/></build></model>')
    types = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)

export_3mf(os.path.join(OUT, f"casa_velasco_{tag_}_color.3mf"), color_meshes)
print(" ", os.path.join(OUT, f"casa_velasco_{tag_}_color.3mf"))
