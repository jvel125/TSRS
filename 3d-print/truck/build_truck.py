"""1:16 scale three-piece freight car truck (side frames, bolster, springs, wheelsets).

Generates print-ready STLs (each in its print orientation, flat on the bed) plus an
assembled preview model. All dimensions in mm. Real-world proportions are based on a
generic 100-ton AAR truck: 36" wheels, 70" wheelbase, standard gauge, 6.5x12 bearings.

Usage: python3 build_truck.py
"""
import os
import numpy as np
import trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity
from badge import badge_geometry

OUT = os.path.dirname(os.path.abspath(__file__))
SCALE = 25.4 / 16          # 1:16, inches -> mm

# ---------------- key dimensions ----------------
WHEEL_R = 18 * SCALE                    # 36" wheel -> 28.6
BACK_TO_BACK = 53 * SCALE               # 84.1
WHEELBASE = 70 * SCALE                  # 111.1
AX = WHEELBASE / 2                      # axle x position
SF_W = 14.0                             # side frame depth (y)
SF_IN = 55.7                            # side frame inboard face |y|
SF_C = SF_IN + SF_W / 2                 # side frame / journal centre plane |y| = 62.7
AXLE_D = 11.0
JOURNAL_D = 10.0
FIT_PRESS = 0.10                        # wheel bore oversize (press fit)
FIT_RUN = 0.60                          # adapter bore oversize (axle spins)
CLR = 0.2                               # sliding clearance per side

def ext(poly, h):
    if poly.geom_type == "Polygon":
        return trimesh.creation.extrude_polygon(poly, h)
    return trimesh.util.concatenate([trimesh.creation.extrude_polygon(p, h) for p in poly.geoms])

def union(*ms):
    return trimesh.boolean.union(list(ms), engine="manifold")

def diff(a, *bs):
    return trimesh.boolean.difference([a, *bs], engine="manifold")

def inter(a, b):
    return trimesh.boolean.intersection([a, b], engine="manifold")

def mirror_y(m):
    m = m.copy()
    m.apply_transform(np.diag([1, -1, 1, 1]))
    return m

def mirror_x_poly(pts):
    return [(-x, z) for x, z in reversed(pts)]

def fillet(p, r_in=1.2, r_out=0.8):
    return p.buffer(r_in, join_style=1).buffer(-r_in - r_out, join_style=1).buffer(r_out, join_style=1)

# =================================================================
# SIDE FRAME  (local: profile in x/z, depth y in [0, SF_W], y=0 inboard face)
# =================================================================
JAW_HALF = 6.5 + CLR                    # adapter half-width + clearance
JAW_ROOF = 10.0 + CLR
right = [(0, 21), (42, 21), (52, 16.5), (70, 16.5), (74, 14), (75.5, 10), (75.5, -9), (73, -12),
         (AX + JAW_HALF, -12), (AX + JAW_HALF, JAW_ROOF), (AX - JAW_HALF, JAW_ROOF),
         (AX - JAW_HALF, -12), (44, -12), (22, -19), (0, -19)]
outline = Polygon(mirror_x_poly(right)[:-1] + right[1:])
WIN_X, WIN_BOT, WIN_TOP = 17.0, -14.0, 15.0
window = box(-WIN_X, WIN_BOT, WIN_X, WIN_TOP)
def tension_inner(x):                   # inner edge of the sloping tension member
    return -14 + (x - 22) * 0.4
light_r = Polygon([(24, 14.5), (40, 14.5), (40, tension_inner(40) + 1.2), (24, tension_inner(24) + 1.2)])
light_l = affinity.scale(light_r, -1, 1, origin=(0, 0))
sf_profile = fillet(outline.difference(unary_union([window, light_r, light_l])))
# keep the pedestal jaw crisp so the adapter seats properly
jaw_cut = unary_union([box(s * AX - JAW_HALF, -13, s * AX + JAW_HALF, JAW_ROOF) for s in (-1, 1)])
sf_profile = sf_profile.difference(jaw_cut)

RIM = 2.5
WEB_T = 5.0
rim = sf_profile.difference(sf_profile.buffer(-RIM, join_style=2))
def profile_to_frame(m):                # polygon(x, y=z) extruded along +Z  ->  x, depth along +y, z up
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]) @ np.diag([1, 1, 1, 1]))
    # above maps (X,Y,Z)->(X,Z,Y): det -1, trimesh fixes winding
    return m
web = profile_to_frame(ext(sf_profile, WEB_T))
rimm = profile_to_frame(ext(rim, SF_W))

# coil springs in the bolster window
def helix_tube(R, r, pitch, z0, z1, seg=24, per_turn=48):
    turns = (z1 - z0) / pitch
    n = int(turns * per_turn) + 1
    t = np.linspace(0, turns * 2 * np.pi, n)
    c = np.c_[R * np.cos(t), R * np.sin(t), z0 + (t / (2 * np.pi)) * pitch]
    tang = np.c_[-R * np.sin(t), R * np.cos(t), np.full(n, pitch / (2 * np.pi))]
    tang /= np.linalg.norm(tang, axis=1)[:, None]
    nrm = np.c_[np.cos(t), np.sin(t), np.zeros(n)]
    bin_ = np.cross(tang, nrm)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = (c[:, None, :] + r * (np.cos(a)[None, :, None] * nrm[:, None, :] + np.sin(a)[None, :, None] * bin_[:, None, :])).reshape(-1, 3)
    F = []
    for i in range(n - 1):
        for j in range(seg):
            a0, a1 = i * seg + j, i * seg + (j + 1) % seg
            b0, b1 = a0 + seg, a1 + seg
            F += [[a0, b0, b1], [a0, b1, a1]]
    V = np.vstack([V, c[0], c[-1]])
    s0, s1 = len(V) - 2, len(V) - 1
    for j in range(seg):
        F.append([s0, (j + 1) % seg, j])
        k = (n - 1) * seg
        F.append([s1, k + j, k + (j + 1) % seg])
    m = trimesh.Trimesh(V, np.array(F), process=True)
    trimesh.repair.fix_normals(m)
    return m

SPRING_OR = 4.7
springs = []
for sx in (-11.3, 0, 11.3):
    coil = helix_tube(3.6, 1.1, 2.6, WIN_BOT - 2, 0 + 2)
    core = trimesh.creation.cylinder(radius=2.6, height=16, sections=32)
    core.apply_translation([0, 0, -7])
    sp = inter(union(coil, core), trimesh.creation.box(bounds=[[-6, -6, WIN_BOT - 0.5], [6, 6, 0]]))
    sp.apply_translation([sx, SPRING_OR, 0])
    springs.append(sp)

side_frame = union(web, rimm, *springs)

# =================================================================
# BOLSTER  (assembly frame; profile in y/z, extruded along x)
# =================================================================
BOL_HALF_X = WIN_X - CLR * 2 - 0.3      # 16.3
BOL_END_TOP = WIN_TOP - 1.0
bol_r = [(0, 17), (30, 17), (46, BOL_END_TOP), (SF_IN + SF_W + 3.3, BOL_END_TOP),
         (SF_IN + SF_W + 3.3, 0), (54, 0), (34, -8), (0, -8)]
bol_poly = fillet(Polygon(mirror_x_poly(bol_r)[:-1] + bol_r[1:]), 1.5, 1.0)
bol = ext(bol_poly, 2 * BOL_HALF_X)
bol.apply_translation([0, 0, -BOL_HALF_X])
bol.apply_transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]))  # (X,Y,Z)->(y,z,x)
parts = [bol]
for s in (-1, 1):                       # gibs bearing on the inboard face of the side frame columns
    g = trimesh.creation.box(bounds=[[-WIN_X - 3, 0, 0], [WIN_X + 3, 2.3, BOL_END_TOP]])
    g.apply_translation([0, SF_IN - 2.3 - CLR, 0])
    parts.append(g if s > 0 else mirror_y(g))
ring = diff(trimesh.creation.cylinder(radius=9.5, height=2.5, sections=64),
            trimesh.creation.cylinder(radius=6.5, height=3, sections=64))
ring.apply_translation([0, 0, 17 + 1.25 - 0.01])
parts.append(ring)
for s in (-1, 1):                       # side bearings
    sb = trimesh.creation.box(bounds=[[-4, -3, 16.99], [4, 3, 19]])
    sb.apply_translation([0, s * 26, 0])
    parts.append(sb)
bolster = union(*parts)
pin = trimesh.creation.cylinder(radius=1.6, height=40, sections=32)
pin.apply_translation([0, 0, 10])
bolster = diff(bolster, pin)            # king-pin hole (fits a 3 mm rod / M3 bolt)

# TSRS badge on both side faces of the bolster: raised on +x (prints facing up),
# recessed on -x (that face is on the bed, so it can't carry raised detail)
BADGE_W, BADGE_ZC = 35.0, 4.5
YZX = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]])   # (X,Y,Z)->(y,z,x)
bg = affinity.translate(badge_geometry(BADGE_W), 0, BADGE_ZC)
raised = ext(bg, 0.8 + 0.01)
raised.apply_transform(YZX)
raised.apply_translation([BOL_HALF_X - 0.01, 0, 0])
sunk = ext(affinity.scale(bg, -1, 1, origin=(0, 0)), 0.6 + 0.01)   # mirrored so it reads from -x
sunk.apply_transform(YZX)
sunk.apply_translation([-BOL_HALF_X - 0.01, 0, 0])
bolster = diff(union(bolster, raised), sunk)

# =================================================================
# WHEEL (local: axis z, back face z=0, flange at back)
# =================================================================
R = WHEEL_R
bore = (AXLE_D + FIT_PRESS) / 2
prof = [(bore, 0), (R + 2.0, 0), (R + 2.0, 1.0), (R + 1.2, 2.2), (R, 3.0), (R - 0.35, 8.7),
        (R - 4.0, 8.7), (R - 4.6, 3.2), (10.0, 3.2), (9.5, 10.0), (bore, 10.0), (bore, 0)]
wheel = trimesh.creation.revolve(np.array(prof), sections=128)
if wheel.volume < 0:
    wheel.invert()
WHEEL_HUB = 10.0

# =================================================================
# AXLE (local: axis z, centred)
# =================================================================
J_IN = BACK_TO_BACK / 2 + WHEEL_HUB     # 52.05: end of wheel seat
J_END = SF_C + 8.5
a_mid = trimesh.creation.cylinder(radius=AXLE_D / 2, height=2 * J_IN, sections=64)
a_j = trimesh.creation.cylinder(radius=JOURNAL_D / 2, height=2 * J_END, sections=64)
axle = union(a_mid, a_j)
FLAT = 0.6                              # D-flat so it prints lying down

# =================================================================
# BEARING ADAPTER + bearing end cap (local: journal along y, centre at origin)
# =================================================================
CEN = SF_W / 2 + CLR                    # 7.2: centre section half-length fits pedestal depth
adapter = union(
    trimesh.creation.box(bounds=[[-6.5, -CEN, -8], [6.5, CEN, 10]]),
    trimesh.creation.box(bounds=[[-8.2, -CEN - 1.2, -8], [8.2, -CEN, 10]]),
    trimesh.creation.box(bounds=[[-8.2, CEN, -8], [8.2, CEN + 1.2, 10]]),
)
cap = trimesh.creation.cylinder(radius=7.2, height=4, sections=64)
cap.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
cap.apply_translation([0, CEN + 1.2 + 2 - 0.01, 0])
bolts = []
for k in range(3):
    b = trimesh.creation.cylinder(radius=1.1, height=1.2, sections=6)
    b.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    ang = np.pi / 2 + k * 2 * np.pi / 3
    b.apply_translation([4.2 * np.cos(ang), CEN + 1.2 + 4 + 0.5, 4.2 * np.sin(ang)])
    bolts.append(b)
adapter = union(adapter, cap, *bolts)
hole = trimesh.creation.cylinder(radius=(JOURNAL_D + FIT_RUN) / 2, height=40, sections=64)
hole.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
hole.apply_translation([0, -20 + (CEN + 1.2 + 1.5), 0])   # blind: stops 1.5 mm into the cap
adapter = diff(adapter, hole)

# =================================================================
# DISPLAY TRACK (rails on ties)
# =================================================================
RAIL_TOP = -WHEEL_R
HEAD_IN = 45.1
rail_prof = unary_union([box(0, 8.1, 4.8, 9.6 + 1.3), box(1.6, 1.3, 3.2, 8.2), box(-1.35, 0, 6.15, 1.3)])
rail_prof = rail_prof.buffer(0.3, join_style=1).buffer(-0.3, join_style=1)
TRACK_L = 190.0
tie_h, base_t = 4.0, 2.0
APRON = 100.0                           # front nameplate apron carrying the badge
track_parts = [trimesh.creation.box(bounds=[[-TRACK_L / 2, -60, 0], [TRACK_L / 2, 60, base_t]]),
               trimesh.creation.box(bounds=[[-TRACK_L / 2, -APRON, 0], [TRACK_L / 2, -59, base_t]])]
plate_badge = ext(affinity.translate(badge_geometry(46.0), 0, -(66 + APRON) / 2), 1.2 + 0.01)
plate_badge.apply_translation([0, 0, base_t - 0.01])
track_parts.append(plate_badge)
for tx in np.arange(-TRACK_L / 2 + 7, TRACK_L / 2 - 6, 14.0):
    track_parts.append(trimesh.creation.box(bounds=[[tx - 4, -66, base_t - 0.01], [tx + 4, 66, base_t + tie_h]]))
for s in (-1, 1):
    r = ext(rail_prof, TRACK_L)
    r.apply_translation([0, 0, -TRACK_L / 2])
    r.apply_transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]]))  # (X,Y,Z)->(y,z,x)
    r.apply_translation([0, HEAD_IN, base_t + tie_h - 0.01])
    track_parts.append(r if s > 0 else mirror_y(r))
track = union(*track_parts)
TRACK_TOP = base_t + tie_h + 10.9       # rail head top in track-local z

# =================================================================
# Exports: print orientation
# =================================================================
def to_bed(m):
    m = m.copy()
    b = m.bounds
    m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    return m

def rot(m, M):
    m = m.copy()
    T = np.eye(4); T[:3, :3] = M
    m.apply_transform(T)
    return m

prints = {
    # inboard face down (y -> z)
    "side_frame_x2": rot(side_frame, [[1, 0, 0], [0, 0, -1], [0, 1, 0]]),
    # on its side, profile flat (x -> z)
    "bolster": rot(bolster, [[0, 1, 0], [0, 0, 1], [1, 0, 0]]),
    "wheel_x4": wheel,
    "bearing_adapter_x4": adapter,      # flat bottom down already
    "display_track": track,
}
ax_print = axle.copy()
ax_print.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))   # lying along x
flat_cut = trimesh.creation.box(bounds=[[-100, -10, -10], [100, 10, -AXLE_D / 2 + FLAT]])
prints["axle_x2"] = diff(ax_print, flat_cut)

for name, m in prints.items():
    m = to_bed(m)
    m.export(os.path.join(OUT, f"{name}.stl"))
    e = m.extents
    print(f"{name:20s} {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:5.1f} mm  "
          f"{'watertight' if m.is_watertight else 'NOT WATERTIGHT'}  {m.volume / 1000:5.1f} cm3")

# =================================================================
# Assembled model (for preview / display as one print-in-place reference)
# =================================================================
def place(m, M=None, t=(0, 0, 0), mirror=False):
    m = m.copy()
    if M is not None:
        T = np.eye(4); T[:3, :3] = M
        m.apply_transform(T)
    m.apply_translation(t)
    return mirror_y(m) if mirror else m

asm = {}
asm["side_frame_R"] = place(side_frame, t=(0, SF_IN, 0))
asm["side_frame_L"] = place(side_frame, t=(0, SF_IN, 0), mirror=True)
asm["bolster"] = bolster.copy()
Ry = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]   # local z -> +y
for i, sx in enumerate((-AX, AX)):
    asm[f"axle_{i}"] = place(axle, Ry, (sx, 0, 0))
    asm[f"wheel_{i}R"] = place(wheel, [[1, 0, 0], [0, 0, 1], [0, 1, 0]], (sx, BACK_TO_BACK / 2, 0))
    asm[f"wheel_{i}L"] = place(wheel, [[1, 0, 0], [0, 0, 1], [0, 1, 0]], (sx, BACK_TO_BACK / 2, 0), mirror=True)
    asm[f"adapter_{i}R"] = place(adapter, t=(sx, SF_C, 0))
    asm[f"adapter_{i}L"] = place(adapter, t=(sx, SF_C, 0), mirror=True)
asm["track"] = place(track, t=(0, 0, RAIL_TOP - TRACK_TOP))
# gold-coloured copies of the badges, preview only (shows them painted / colour-printed)
asm["adapter_badge_bolster"] = place(raised, t=(0.02, 0, 0))
asm["adapter_badge_track"] = place(plate_badge, t=(0, 0, RAIL_TOP - TRACK_TOP + 0.02))

COL = {"side": [60, 62, 66], "bolster": [70, 72, 78], "axle": [150, 150, 150], "wheel": [110, 110, 112],
       "adapter": [200, 151, 42], "track": [120, 85, 60]}
scene = trimesh.Scene()
for k, m in asm.items():
    key = next(c for c in COL if k.startswith(c))
    m.visual.face_colors = COL[key] + [255]
    scene.add_geometry(m, node_name=k, geom_name=k)
scene.export(os.path.join(OUT, "truck_assembly_preview.3mf"))
scene.export(os.path.join(OUT, "truck_assembly_preview.glb"))

# interference check between parts that touch
names = [k for k in asm if k != "track" and "badge" not in k]
import itertools
for a, b in itertools.combinations(names, 2):
    A, B = asm[a], asm[b]
    if (A.bounds[0] > B.bounds[1]).any() or (B.bounds[0] > A.bounds[1]).any():
        continue
    v = inter(A, B).volume if True else 0
    if v > 1.0:
        print(f"  overlap {a} / {b}: {v:.1f} mm3")
