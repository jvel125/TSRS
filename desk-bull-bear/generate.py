"""Bull vs bear desk sculpture (realistic / muscular version).

The bull rears over a bear lying on its back, on rocky ground and a tall plinth.
Each animal is a signed-distance field: muscle groups, bones and joints are
ellipsoids and tapered capsules blended with a smooth minimum, so the masses
flow into each other like real anatomy. The field is meshed with marching cubes,
then unioned with the rocks and plinth. Units: mm.

Run: python3 generate.py   (needs numpy trimesh manifold3d scikit-image fast-simplification)
"""
import numpy as np, trimesh, fast_simplification
from skimage.measure import marching_cubes
from trimesh.transformations import rotation_matrix

OUT = "/home/user/TSRS/desk-bull-bear/"
VOX = 0.6                                   # grid resolution, mm
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ field
LO = np.array([-100., -50., -4.]); HI = np.array([145., 50., 128.])
N = np.ceil((HI - LO) / VOX).astype(int) + 1
axes = [LO[i] + VOX * np.arange(N[i]) for i in range(3)]

class Field:
    def __init__(self): self.f = np.full(N, 60., dtype=np.float32)
    def add(self, sdf_fn, bmin, bmax, k):
        i0 = np.clip(((np.array(bmin) - k - 2 - LO) / VOX).astype(int), 0, N - 1)
        i1 = np.clip(((np.array(bmax) + k + 2 - LO) / VOX).astype(int) + 1, 1, N)
        X, Y, Z = np.meshgrid(*[axes[i][i0[i]:i1[i]] for i in range(3)], indexing="ij")
        d = sdf_fn(np.stack([X, Y, Z], -1)).astype(np.float32)
        sub = self.f[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]]
        if k < 0: sub[...] = np.maximum(sub, -d)            # k<0: carve away (nostrils, eyes)
        elif k == 0: sub[...] = np.minimum(sub, d)
        else:                                               # polynomial smooth-min
            h = np.clip(k - np.abs(sub - d), 0, None) / k
            sub[...] = np.minimum(sub, d) - h * h * k * 0.25

def rot(yaw=0, pitch=0, roll=0):
    R = rotation_matrix(np.radians(yaw), (0, 0, 1)) @ rotation_matrix(np.radians(pitch), (0, 1, 0)) \
        @ rotation_matrix(np.radians(roll), (1, 0, 0))
    return R[:3, :3]

def E(F, c, r, k=6, yaw=0, pitch=0, roll=0):
    """Ellipsoid. pitch<0 tilts the +x end upward."""
    c = np.array(c, float); r = np.array(r, float); R = rot(yaw, pitch, roll)
    def sdf(p):
        q = (p - c) @ R                                     # into local frame
        k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    m = r.max(); F.add(sdf, c - m, c + m, k)

def C(F, a, b, ra, rb, k=4):
    """Tapered capsule from a (radius ra) to b (radius rb)."""
    a = np.array(a, float); b = np.array(b, float); ba = b - a; L2 = ba @ ba
    def sdf(p):
        pa = p - a; t = np.clip((pa @ ba) / L2, 0, 1)
        return np.linalg.norm(pa - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t)
    F.add(sdf, np.minimum(a - ra, b - rb), np.maximum(a + ra, b + rb), k)

def chain(F, pts, rads, k=4):
    for a, b, ra, rb in zip(pts, pts[1:], rads, rads[1:]): C(F, a, b, ra, rb, k)

def mirror(fn):
    for s in (1, -1): fn(s)

# ================================================================== BULL (faces +x)
bull = Field()
# torso: ribcage tilted up, deep brisket, heavy shoulder hump, tucked flank
E(bull, (6, 0, 80), (32, 22, 25), k=10, pitch=-22)
E(bull, (24, 0, 68), (19, 17, 22), k=10)                     # brisket
E(bull, (24, 0, 101), (25, 15, 17), k=10, pitch=-18)        # shoulder hump
E(bull, (38, 0, 96), (17, 13, 14), k=9, pitch=-30)          # neck crest
E(bull, (-16, 0, 73), (26, 18, 14), k=10, pitch=-15)        # barrel / tucked flank
E(bull, (-38, 0, 68), (21, 18, 19), k=10)                   # hindquarters
E(bull, (-52, 0, 70), (11, 12, 12), k=8)                    # rump / pins
def bull_side(s):
    E(bull, (22, 17*s, 84), (16, 7.5, 19), k=3, pitch=-35)  # shoulder (deltoid)
    E(bull, (34, 13.5*s, 90), (13, 6, 7), k=3, pitch=-35)     # brachiocephalic (neck-to-shoulder)
    E(bull, (14, 9*s, 100), (14, 6, 6), k=4, pitch=-15)     # trapezius
    E(bull, (28, 16*s, 70), (11, 7.5, 12), k=2.5, pitch=-20)  # triceps
    for i in range(4):                                      # faint rib definition
        E(bull, (-4 + 8*i, 18.5*s, 74 + 3*i), (2.2, 2.6, 13), k=3, pitch=-12)
    E(bull, (-40, 15*s, 66), (18, 8, 18), k=3)            # glutes
    E(bull, (-48, 14*s, 52), (11, 7.5, 16), k=2.5, pitch=10)  # hamstring
    E(bull, (-31, 15*s, 52), (10, 7.5, 14), k=2.5, pitch=-10)  # quadriceps
    E(bull, (-44, 13*s, 38), (8, 6, 7), k=3, pitch=30)      # gaskin (lower thigh)
    E(bull, (-28, 15*s, 76), (5, 4, 4), k=3)                # hip bone (hook)
mirror(bull_side)
# neck, dewlap, head
C(bull, (34, 0, 92), (52, 0, 74), 16, 11.5, k=8)
E(bull, (44, 0, 70), (11, 6, 13), k=6, pitch=-30)           # dewlap
C(bull, (52, 0, 77), (62, 0, 59), 10.5, 7.5, k=5)           # skull -> muzzle
E(bull, (54, 0, 68), (9, 7.5, 8), k=4)                      # jaw
E(bull, (63, 0, 56), (6.5, 7.5, 6), k=4, pitch=-55)         # muzzle
E(bull, (51, 0, 81), (7, 10, 4), k=3, pitch=-60)            # poll (top of head)
def bull_head(s):
    E(bull, (56, 7.5*s, 72), (3.5, 2.5, 3.5), k=2)          # brow ridge
    E(bull, (65.5, 3.2*s, 55), (1.6, 1.4, 2.2), k=-1)       # nostril
    E(bull, (57.5, 8.5*s, 69), (1.6, 1.6, 1.6), k=-1)       # eye socket
    E(bull, (57.5, 7.8*s, 69), (1.5, 1.5, 1.5), k=1)        # eyeball
    E(bull, (47, 13*s, 80), (6, 2.2, 3.4), k=2, yaw=30*s, pitch=10)  # ear
    t = np.linspace(0, 1, 12)                               # smooth horn curve (quadratic Bezier)
    A, B, Cc = np.array([51, 7*s, 82]), np.array([66, 30*s, 86]), np.array([82, 20*s, 104])
    pts = [tuple((1-u)**2*A + 2*(1-u)*u*B + u*u*Cc) for u in t]
    chain(bull, pts, list(5.6 - 4.2*t**1.3), k=0)
    E(bull, (51, 8*s, 82), (5, 5, 5), k=2.5)                # horn boss                 # horns sweeping out & forward
mirror(bull_head)
def leg(F, pts, rads, k=3):
    chain(F, pts, rads, k)
    for p, r in zip(pts[1:-1], rads[1:-1]): E(F, p, (r*1.25, r*1.15, r*1.2), k=2)  # joints
# front legs: one folded and pawing, one planted on the bear's chest
E(bull, (31, 13, 63), (10, 7.5, 12), k=3.5, pitch=-60)         # forearm muscle
leg(bull, [(26, 13, 70), (44, 14, 60), (41, 15, 47), (44, 15, 41)], [9.5, 5.6, 4.3, 4.1])
E(bull, (45.5, 15, 39), (4.6, 4.2, 3.6), k=1.5, pitch=-25)  # hoof
E(bull, (33, -13, 60), (10, 7.5, 12), k=3.5, pitch=-45)
leg(bull, [(26, -13, 68), (44, -13, 52), (58, -12, 43), (62, -12, 40)], [9.5, 5.6, 4.3, 4.1])
E(bull, (64, -12, 38.5), (5, 4.4, 3.8), k=1.5, pitch=-15)
# hind legs: one on a rock, one driving off the ground
leg(bull, [(-40, 12, 60), (-33, 13, 42), (-54, 13, 31), (-52, 13, 22)], [12, 7.5, 4.8, 4.3])
E(bull, (-51.5, 13, 19), (5.2, 4.6, 3.8), k=1.5)
leg(bull, [(-40, -12, 60), (-34, -13, 40), (-56, -13, 23), (-56, -13, 9)], [12, 7.5, 4.8, 4.3])
E(bull, (-55.5, -13, 5.5), (5.4, 4.8, 4), k=1.5)
# tail swinging out, with a tuft
chain(bull, [(-56, 0, 74), (-66, 2, 72), (-76, 5, 64), (-79, 7, 53), (-78, 8, 46)], [3.6, 2.8, 2.3, 2.0, 2.0], k=0)
E(bull, (-56, 0, 74), (5, 4.5, 4.5), k=3)               # tail head
E(bull, (-77.5, 8, 41), (3.6, 3.6, 6.5), k=2.5)

# ================================================================== BEAR on its back, head up
bear = Field()
E(bear, (84, 4, 23), (35, 28, 19), k=12)                    # belly / torso
E(bear, (103, 2, 30), (22, 25, 18), k=12)                   # chest & shoulders
E(bear, (62, 3, 22), (16, 22, 15), k=10)                    # haunches
E(bear, (116, 0, 37), (15, 14, 13), k=8, pitch=-25)         # skull
C(bear, (113, -1, 45), (106, -2, 54), 7.5, 5, k=5)          # muzzle pointing at the bull
E(bear, (104.5, -2.5, 56.5), (3.8, 4.2, 3.2), k=2)          # nose
E(bear, (109, -2, 47), (6, 7, 4), k=3, pitch=-50)           # lower jaw
def bear_side(s):
    E(bear, (120, 11*s, 48), (5.5, 3, 5.5), k=3)            # rounded ears
    E(bear, (110, 6*s, 49), (1.6, 1.6, 1.6), k=-1)          # eye socket hint
    E(bear, (100, 15*s, 38), (13, 9, 11), k=7, pitch=30)    # shoulder muscle
    leg(bear, [(102, 14*s, 33), (93, 18*s, 46), (81, 15*s, 56)], [10, 8, 6.5], k=5)
    E(bear, (79, 15*s, 58), (7.5, 6.5, 5), k=3, pitch=40)   # front paw
    for j in (-1, 0, 1):                                    # claws reaching for the bull
        C(bear, (75, 15*s + 3*j, 61), (71, 15*s + 3.5*j, 63), 1.3, 0.5, k=1)
    E(bear, (64, 15*s, 30), (13, 9, 11), k=7)               # thigh
    leg(bear, [(62, 13*s, 27), (54, 17*s, 40)], [11, 8.5], k=5)
    E(bear, (47, 17*s, 47), (6, 7, 9), k=3, pitch=30)       # hind paw
mirror(bear_side)

# shaggy fur: band-limited noise displacement on the bear only
from scipy.ndimage import gaussian_filter
near = np.abs(bear.f) < 4
fine = gaussian_filter(rng.normal(size=N).astype(np.float32), 1.6)
clump = gaussian_filter(rng.normal(size=N).astype(np.float32), 4.0)
fur = fine / fine.std() * 0.30 + clump / clump.std() * 0.45
bear.f -= fur * np.clip(1 - np.abs(bear.f) / 4, 0, 1)
del fine, clump, fur, near

# combine (small blend where the hoof and paws meet)
h = np.clip(3 - np.abs(bull.f - bear.f), 0, None) / 3
field = np.minimum(bull.f, bear.f) - h * h * 0.75
field[..., :1] = 60; field[0] = field[-1] = 60; field[:, 0] = field[:, -1] = 60

from scipy.ndimage import gaussian_filter
field = gaussian_filter(field, 0.75)
v, f, _, _ = marching_cubes(field, 1e-3, spacing=(VOX,)*3, method="lorensen")
animals = trimesh.Trimesh(v + LO, f, process=True)
# (field is pre-smoothed; mesh-level smoothing dragged pinch vertices into spikes)
print("animals", len(animals.faces), animals.is_watertight, animals.is_winding_consistent, animals.volume)

# ------------------------------------------------------------------ rocks, ground, plinth
def rock(c, r):
    p = rng.normal(size=(18, 3)); p /= np.linalg.norm(p, axis=1)[:, None]
    p *= np.array(r) * rng.uniform(0.75, 1.1, (18, 1)); return trimesh.convex.convex_hull(p + np.array(c))
ground = [rock((-52, 14, 6), (17, 15, 19)), rock((-40, 22, 3), (11, 9, 9)),
          rock((-56, -13, 0), (10, 9, 5))]
for _ in range(26):
    ground.append(rock((rng.uniform(-85, 135), rng.uniform(-32, 32), 0),
                       (rng.uniform(8, 18), rng.uniform(7, 14), rng.uniform(3, 7))))
slab = trimesh.creation.icosphere(subdivisions=3); slab.apply_scale((112, 40, 2.5)); slab.apply_translation((25, 0, 0))
ground.append(slab)
fig = trimesh.boolean.union([animals] + ground, engine="manifold", check_volume=False)
clip = trimesh.creation.box([1000, 1000, 500]); clip.apply_translation([0, 0, 250])
fig = trimesh.boolean.intersection([fig, clip], engine="manifold")    # flat bottom

H = 22; cx, cy = fig.bounds.mean(0)[:2]; L, W = fig.extents[0] + 10, max(fig.extents[1], 70) + 12; R = 14
corners = [(cx + sx*(L/2 - R), cy + sy*(W/2 - R)) for sx in (1, -1) for sy in (1, -1)]
cyl = lambda x, y, r, z0, z1: trimesh.creation.cylinder(radius=r, segments=48, segment=[[x, y, z0], [x, y, z1]])
plinth = trimesh.util.concatenate([cyl(x, y, R, 0, H - 4) for x, y in corners] +
                                  [cyl(x, y, R - 2.5, H - 4, H) for x, y in corners]).convex_hull
fig.apply_translation([0, 0, H - 0.5])
full = trimesh.boolean.union([fig, plinth], engine="manifold")

# keep the STL a sensible size
if len(full.faces) > 450_000:
    vs, fs = fast_simplification.simplify(full.vertices, full.faces, target_count=450_000)
    full = trimesh.Trimesh(vs, fs, process=True)
full = max(full.split(only_watertight=False), key=lambda m: len(m.faces))  # drop zero-size slivers
full = max(full.split(only_watertight=False), key=lambda m: len(m.faces))
full.apply_translation(-np.r_[full.bounds.mean(0)[:2], full.bounds[0][2]])
print("full", full.is_watertight, len(full.split(only_watertight=False)), "parts", full.extents.round(1), len(full.faces), "faces")
full.export(OUT + "bull-vs-bear_full-size.stl")
fit = full.copy(); fit.apply_scale(200 / full.extents[0])
fit.export(OUT + "bull-vs-bear_200mm.stl"); print("200mm", fit.extents.round(1), round(fit.volume/1000), "cm3")
