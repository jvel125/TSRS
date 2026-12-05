"""3D-printable relief (picture-style) of Casa Velasco (2044), built from the front-elevation drawing.
Flat back: print face-up, no supports. Frame it like a picture.

Units: millimetres. x = across the facade, y = depth (front face at y=0, building runs +y),
z = up.  Usage:  pip install manifold3d trimesh numpy
                 python build_model.py [scale]     (scale 1.0 -> about 100 mm tall)
"""
import sys
import numpy as np
from manifold3d import Manifold, CrossSection
import trimesh

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def prism_xz(pts, y0, y1):
    """Polygon given in (x, z), extruded from y0 to y1."""
    return CrossSection([pts]).extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])

def prism_yz(pts, x0, x1):
    """Polygon given in (y, z), extruded from x0 to x1."""
    m = CrossSection([pts]).extrude(x1 - x0)
    return m.transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])  # (u,v,w)->(w,u,v)

def union(parts):
    return Manifold.batch_boolean(parts, manifold3d.OpType.Add) if parts else Manifold()

import manifold3d

MAIN_W, MAIN_D, ROOF_Z = 52.0, 5.0, 90.5   # MAIN_D = relief depth of the wall
BAY_X0, BAY_X1, BAY_D, BAY_TOP = 52.0, 70.5, MAIN_D, 77.5
RECESS, FRAME = 1.2, 0.9
GROOVE_P, GROOVE_H, GROOVE_D = 1.3, 0.45, 0.3   # brick coursing

# =============================== MAIN BLOCK =======================================
main = box(0, MAIN_W, 0, MAIN_D, 0, ROOF_Z)
cuts = []
for z in np.arange(1.6, 82.5, GROOVE_P):
    cuts.append(box(-1, MAIN_W + 1, -1, GROOVE_D, z, z + GROOVE_H))
    cuts.append(box(-1, GROOVE_D, 0, MAIN_D - 1, z, z + GROOVE_H))
    cuts.append(box(MAIN_W - GROOVE_D, MAIN_W + 1, 0, MAIN_D - 1, z, z + GROOVE_H))
main -= union(cuts)

add, cut, detail = [main], [], []   # detail is unioned after the cuts

# parapet: corner merlons, small merlons, stepped centre, coping
add += [box(0, 9, 0, MAIN_D, ROOF_Z, ROOF_Z + 3.0),
        box(MAIN_W - 9, MAIN_W, 0, MAIN_D, ROOF_Z, ROOF_Z + 3.0),
        box(-0.4, 9.4, -0.6, MAIN_D, ROOF_Z + 3.0, ROOF_Z + 3.5),
        box(MAIN_W - 9.4, MAIN_W + 0.4, -0.6, MAIN_D, ROOF_Z + 3.0, ROOF_Z + 3.5),
        box(11, 13, 0, 3, ROOF_Z, ROOF_Z + 1.8),
        box(MAIN_W - 13, MAIN_W - 11, 0, 3, ROOF_Z, ROOF_Z + 1.8),
        prism_xz([(14.5, ROOF_Z), (37.5, ROOF_Z), (37.5, ROOF_Z + 3.0), (31, ROOF_Z + 4.8),
                  (21, ROOF_Z + 4.8), (14.5, ROOF_Z + 3.0)], 0, MAIN_D),
        prism_xz([(14.1, ROOF_Z + 3.0), (14.5, ROOF_Z + 3.0), (21, ROOF_Z + 4.8), (31, ROOF_Z + 4.8),
                  (37.5, ROOF_Z + 3.0), (37.9, ROOF_Z + 3.0), (37.9, ROOF_Z + 3.5), (31.1, ROOF_Z + 5.3),
                  (20.9, ROOF_Z + 5.3), (14.1, ROOF_Z + 3.5)], -0.6, MAIN_D)]

# cornice band + dentils + parapet tiles
add.append(box(-0.5, MAIN_W + 0.5, -0.8, MAIN_D, 83.0, 85.0))
add += [box(x, x + 1.1, -0.8, 0, 81.8, 83.0) for x in np.arange(1.2, MAIN_W - 1, 2.2)]
add += [box(x, x + 2.2, -0.6, 0, 86.2, 88.4) for x in (4.5, 17, 32.8, 45.3)]
add.append(box(24.5, 27.5, -0.6, 0, 85.8, 89.4))

def window_group(x0, x1, z0, z1, n):
    w = (x1 - x0) / n
    zm = (z0 + z1) / 2 + 0.6
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        cut.append(box(a + FRAME, b - FRAME, -2, RECESS, zm + FRAME / 2, z1 - FRAME))
        cut.append(box(a + FRAME, b - FRAME, -2, RECESS, z0 + FRAME, zm - FRAME / 2))
    add.append(box(x0 - 1.0, x1 + 1.0, -1.4, 0.5, z0 - 1.0, z0))               # sill
    add.append(box(x0 - 0.8, x1 + 0.8, -0.7, 0.5, z1 + 0.3, z1 + 2.2))         # lintel
    for x in np.arange(x0, x1 + 0.01, 1.0):                                   # soldier bricks
        cut.append(box(x, x + 0.25, -1, -0.3, z1 + 0.3, z1 + 2.2))
    add.append(box(x0 - 0.5, x1 + 0.5, -0.4, 0.5, z0, z1 + 0.3) - box(x0, x1, -1, 1, z0, z1))
    cut.append(box(x0, x1, -1, 0.3, z0, z1))   # clear coursing grooves from frames

window_group(9.0, 43.0, 59.0, 74.0, 4)   # 3rd floor
window_group(9.0, 43.0, 25.0, 42.5, 4)   # 2nd floor
add += [box(x, x + 2.0, -0.5, 0.5, z, z + 2.5) for x in (4, 46) for z in (68.0, 26.0)]

# garden-level window with segmental arch
cut += [box(13.5, 24.4, -2, RECESS, 2.6, 9.8), box(25.6, 36.5, -2, RECESS, 2.6, 9.8)]
add.append(box(12.5, 37.5, -0.4, 0.5, 1.9, 10.4) - box(13.0, 37.0, -1, 1, 2.4, 10.4))
add.append(box(12.0, 38.0, -1.2, 0.5, 1.6, 2.4))
outer = [(25 + 13.5 * np.cos(t), 10.4 + 3.4 * np.sin(t)) for t in np.linspace(0, np.pi, 30)]
inner = [(25 + 12.0 * np.cos(t), 10.4 + 1.2 * np.sin(t)) for t in np.linspace(np.pi, 0, 30)]
add.append(prism_xz(outer + inner, -0.8, 0.5))
add += [box(9.5, 12.0, -0.8, 0.5, 9.6, 12.4), box(38.0, 40.5, -0.8, 0.5, 9.6, 12.4),
        box(23.8, 26.2, -1.0, 0.5, 12.4, 14.6)]
add.append(box(-0.5, MAIN_W + 0.5, -0.6, MAIN_D, 0, 1.0))   # water table

# ================================ ENTRY BAY =======================================
bay = box(BAY_X0 - 0.5, BAY_X1, 0.6, BAY_D, 0, BAY_TOP)
bc = []
for z in np.arange(1.6, BAY_TOP - 1, GROOVE_P):
    bc.append(box(BAY_X0 - 1, BAY_X1 + 1, -1, 0.6 + GROOVE_D, z, z + GROOVE_H))
    bc.append(box(BAY_X1 - GROOVE_D, BAY_X1 + 1, 1, BAY_D - 1, z, z + GROOVE_H))
bay -= union(bc)
add.append(bay)
add += [box(BAY_X0 - 0.5, BAY_X0 + 4.5, 0.6, BAY_D, BAY_TOP, BAY_TOP + 2.2),
        box(BAY_X1 - 5.5, BAY_X1, 0.6, BAY_D, BAY_TOP, BAY_TOP + 2.2),
        box(BAY_X0 + 6.5, BAY_X0 + 8.5, 0.6, 3.6, BAY_TOP, BAY_TOP + 1.6),
        box(BAY_X0 - 0.5, BAY_X0 + 4.9, 0.0, BAY_D, BAY_TOP + 2.2, BAY_TOP + 2.7),
        box(BAY_X1 - 5.9, BAY_X1 + 0.4, 0.0, BAY_D, BAY_TOP + 2.2, BAY_TOP + 2.7),
        box(BAY_X0 - 0.5, BAY_X1 + 0.4, 0.0, BAY_D, BAY_TOP - 2.2, BAY_TOP - 1.2)]
add.append(prism_xz([(61.5, 63.0), (63.0, 65.2), (61.5, 67.4), (60.0, 65.2)], -0.2, 0.7))  # diamond

# bay window
cut += [box(57.5, 64.8, -2, 0.6 + RECESS, 46.5, 52.4), box(57.5, 64.8, -2, 0.6 + RECESS, 39.6, 45.6),
        box(56.6, 65.7, -1, 0.9, 39.2, 52.8)]
add += [box(56.0, 66.3, 0.2, 0.7, 38.6, 53.4) - box(56.6, 65.7, -1, 1, 39.2, 52.8),
        box(55.6, 66.7, -0.8, 0.7, 37.8, 38.6),
        box(55.8, 66.5, -0.1, 0.7, 53.9, 55.6)]

# "2044" - raised stroke digits
def digit(ch, x, z, h=3.8, w=2.3, s=0.6, y=1.0, t=1.1):
    seg = {'T': (x, x + w, z + h - s, z + h), 'M': (x, x + w, z + (h - s) / 2, z + (h + s) / 2),
           'B': (x, x + w, z, z + s), 'UL': (x, x + s, z + h / 2, z + h), 'UR': (x + w - s, x + w, z + h / 2, z + h),
           'LL': (x, x + s, z, z + h / 2), 'LR': (x + w - s, x + w, z, z + h / 2)}
    use = {'2': 'T UR M LL B', '0': 'T UL UR LL LR B', '4': 'UL UR M LR'}[ch].split()
    return [box(a, b, y - t, y + 0.1, c, d) for a, b, c, d in (seg[k] for k in use)]
cut.append(box(55.8, 66.8, -1, 0.9, 31.6, 36.6))       # smooth plaque for the numbers
for i, ch in enumerate("2044"):
    detail += digit(ch, 56.3 + i * 2.65, 32.2)

# door: recessed, raised panel, oval light, frame
cut.append(box(57.0, 65.6, -2, 2.2, 6.6, 24.4))
door = box(57.0, 65.6, 1.2, 2.6, 6.6, 24.4)
door -= CrossSection.circle(1.0, 48).scale([1.9, 3.2]).extrude(3).rotate([90, 0, 0]).translate([61.3, 1.8, 19.2])
door -= box(58.4, 64.2, 0.5, 1.6, 8.2, 14.4) - box(59.0, 63.6, 0, 2, 8.8, 13.8)
detail.append(door)
detail.append(box(56.0, 66.6, -0.5, 0.7, 6.6, 25.4) - box(57.0, 65.6, -1, 1, 6.6, 24.4))

# awning: solid wedge, 45-degree underside so it prints without supports
add.append(prism_yz([(1.3, 25.4), (1.3, 30.98), (-4.0, 27.6), (-4.0, 26.8), (-3.6, 26.8)], 54.6, 68.0))
for x in np.arange(55.6, 68.0, 1.6):   # standing-seam ribs
    detail.append(prism_yz([(1.3, 30.7), (1.3, 31.38), (-4.0, 28.0), (-4.0, 27.3)], x, x + 0.4))

# stoop: three steps + low side wall
for i, (zt, yf) in enumerate([(2.2, -3.6), (4.4, -2.4), (6.6, -1.2)]):
    add.append(box(55.0, 68.0, yf, 0.7, 0, zt))
add.append(box(68.0, 80.0, -4.0, MAIN_D, 0, 11.0))
add.append(box(67.6, 80.4, -4.4, MAIN_D, 11.0, 11.8))
sw = []
for z in np.arange(1.6, 10.5, GROOVE_P):
    sw.append(box(67, 81, -5, -4 + GROOVE_D, z, z + GROOVE_H))
    sw.append(box(80 - GROOVE_D, 81, -4, MAIN_D - 1, z, z + GROOVE_H))
cut += sw

# ================================ BASE / SIDEWALK ==================================
base = box(-4, 84, -6, MAIN_D, -3.0, 0.0)   # sidewalk strip
for x in (12, 32, 52, 72):                       # sidewalk joints
    base -= box(x, x + 0.6, -7, -4.5, -0.5, 0.1)
add.append(base)

model = (union(add) - union(cut)) + union(detail)
if SCALE != 1.0:
    model = model.scale([SCALE] * 3)

mesh = model.to_mesh()
tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                     faces=np.asarray(mesh.tri_verts), process=False)
tm.merge_vertices(digits_vertex=6)
tm.apply_translation([-tm.bounds[0][0], -tm.bounds[0][1], -tm.bounds[0][2]])
out = "casa_velasco_2044_relief.stl"
tm.export(out)
print(out, "watertight:", tm.is_watertight, "triangles:", len(tm.faces),
      "size mm:", np.round(tm.extents, 1), "volume cm3:", round(tm.volume / 1000, 1))
