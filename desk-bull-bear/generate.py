"""Bull vs bear desk sculpture: bull rearing over a bear on its back, rocky ground, tall plinth.
Low-poly style, built from convex hulls; union with manifold3d. Units: mm. Run: python3 generate.py"""
import numpy as np, trimesh
from trimesh.transformations import rotation_matrix
OUT="/home/user/TSRS/desk-bull-bear/"
rng=np.random.default_rng(7)
def ell(c,r,sub=1,rot=()):
    m=trimesh.creation.icosphere(subdivisions=sub); m.apply_scale(r)
    for ax,a in rot: m.apply_transform(rotation_matrix(np.radians(a),ax))
    m.apply_translation(c); return m
def hull(*ms): return trimesh.util.concatenate(ms).convex_hull
def limb(pts,rads):
    return [hull(ell(a,[ra]*3),ell(b,[rb]*3)) for a,ra,b,rb in zip(pts,rads,pts[1:],rads[1:])]
def rock(c,r):
    pts=rng.normal(size=(14,3)); pts/=np.linalg.norm(pts,axis=1)[:,None]
    pts*=np.array(r)*rng.uniform(0.75,1.1,(14,1)); return trimesh.convex.convex_hull(pts+np.array(c))

P=[]
# ---------------- BULL (faces +x), reared up, head down at the bear
P.append(hull(ell((12,0,84),(30,26,30)),ell((24,0,102),(22,18,14)),         # chest + hump
              ell((-40,0,64),(22,19,20)),ell((-12,0,68),(22,19,16))))      # hips + belly
P.append(ell((16,0,74),(24,22,26)))                                         # deep chest
for s in (1,-1): P.append(ell((20,14*s,86),(16,9,16),rot=[((0,1,0),-30)])) # shoulder muscle
P.append(hull(ell((36,0,94),(18,16,18)),ell((52,0,76),(13,11,13))))         # neck
P.append(hull(ell((53,0,74),(13,11,13)),ell((63,0,57),(9,9,9))))            # head + muzzle
for s in (1,-1):
    P+=limb([(52,9*s,82),(58,22*s,86),(70,27*s,92),(80,22*s,100)],[5,4,3,1.3])   # horns
    P.append(ell((46,15*s,80),(5,3,3),rot=[((0,0,1),25*s)]))                     # ears
    P.append(ell((-38,13*s,58),(18,8,20)))                                        # thighs
P+=limb([(26,12,72),(46,14,62),(40,15,46),(44,15,40)],[8,5.5,4.5,4.5])          # front leg, pawing (folded)
P+=limb([(24,-12,70),(44,-13,54),(64,-12,40)],[8,5.5,4.5])                      # front leg, pinning the bear
P+=limb([(-42,12,58),(-34,13,40),(-54,13,32),(-52,13,22)],[12,8.5,6,5.5])         # hind leg on the rock
P+=limb([(-42,-12,58),(-34,-13,38),(-56,-13,22),(-56,-13,6)],[12,8.5,6,5.5])      # hind leg on the ground
P+=limb([(-58,0,70),(-70,3,66),(-78,6,56),(-78,8,46)],[3.5,3,2.6,2.4]); P.append(ell((-78,8,43),(4,4,6)))  # tail
# ---------------- BEAR on its back, clawing up at the bull
P.append(hull(ell((82,4,22),(34,29,19)),ell((102,2,30),(22,25,18))))        # body lying down
P.append(hull(ell((116,0,36),(17,16,15)),ell((108,-2,52),(8,8,7)),ell((105,-3,57),(4,4,4))))  # head, snout up
for s in (1,-1):
    P.append(ell((122,11*s,47),(5,3.5,6)))                                         # ears
    P+=limb([(102,13*s,32),(92,16*s,48),(80,15*s,56)],[9,7,6])                   # forelegs reaching up
    P.append(ell((78,15*s,58),(7,6,5)))                                          # front paws
    P+=limb([(60,12*s,26),(54,16*s,40),(48,16*s,46)],[10,8,7])                   # hind legs kicking
    P.append(ell((46,16*s,48),(6,7,8)))                                          # hind paws
# ---------------- rocky ground
P.append(rock((-52,14,10),(19,16,24))); P.append(rock((-40,22,4),(12,10,12)))                                          # rock under raised hoof
P.append(rock((-30,22,3),(14,10,8))); P.append(rock((-70,-14,3),(12,10,7)))
P.append(rock((40,-22,3),(12,9,6)));  P.append(rock((10,24,3),(16,10,6)))
P.append(rock((125,-18,3),(12,10,7))); P.append(rock((70,28,2),(14,8,5)))
for _ in range(26):                                                             # scattered rocky ground
    x,y=rng.uniform(-85,135),rng.uniform(-32,32)
    P.append(rock((x,y,0),(rng.uniform(8,18),rng.uniform(7,14),rng.uniform(3,7))))
P.append(ell((25,0,0),(110,40,2.5),sub=2))                                     # ground slab tying it together
fig=trimesh.boolean.union(P,engine="manifold")
clip=trimesh.creation.box([1000,1000,500]); clip.apply_translation([0,0,250])
fig=trimesh.boolean.intersection([fig,clip],engine="manifold")       # flat bottom
# ---------------- tall rounded plinth
H=20; ext=fig.extents; cx,cy=fig.bounds.mean(0)[:2]
L,W=ext[0]+10,max(ext[1],70)+12; R=14
corners=[(cx+sx*(L/2-R),cy+sy*(W/2-R)) for sx in(1,-1) for sy in(1,-1)]
cyl=lambda x,y,r,z0,z1:trimesh.creation.cylinder(radius=r,segments=24,segment=[[x,y,z0],[x,y,z1]])
plinth=hull(*[cyl(x,y,R,0,H-3) for x,y in corners],*[cyl(x,y,R-3,H-3,H) for x,y in corners])
fig.apply_translation([0,0,H-0.5])
full=trimesh.boolean.union([fig,plinth],engine="manifold")
full.apply_translation(-np.r_[full.bounds.mean(0)[:2],full.bounds[0][2]])
print("full",full.is_watertight,full.extents.round(1))
full.export(OUT+"bull-vs-bear_full-size.stl")
fit=full.copy(); fit.apply_scale(200/full.extents[0])
fit.export(OUT+"bull-vs-bear_200mm.stl"); print("200mm",fit.extents.round(1),round(fit.volume/1000),"cm3")
