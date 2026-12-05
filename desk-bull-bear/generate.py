import numpy as np, trimesh
from trimesh.transformations import rotation_matrix
OUT="/home/user/TSRS/desk-bull-bear/"
BASE_H=8.0
def ell(c,r,sub=1,rot=None):
    m=trimesh.creation.icosphere(subdivisions=sub); m.apply_scale(r)
    if rot is not None:
        for ax,a in rot: m.apply_transform(rotation_matrix(np.radians(a),ax))
    m.apply_translation(c); return m
def hull(*ms): return trimesh.util.concatenate(ms).convex_hull
def limb(pts,rads,sub=1):
    parts=[]
    for (a,ra),(b,rb) in zip(zip(pts,rads),zip(pts[1:],rads[1:])):
        parts.append(hull(ell(a,[ra]*3,sub),ell(b,[rb]*3,sub)))
    return parts
def mir(p): return [(x,-y,z) for x,y,z in p]
def plinth(L,W):
    # chamfered low-poly plinth
    lo=trimesh.creation.box([L,W,1]); lo.apply_translation([0,0,0.5])
    hi=trimesh.creation.box([L-6,W-6,1]); hi.apply_translation([0,0,BASE_H-0.5])
    mid=trimesh.creation.box([L,W,1]); mid.apply_translation([0,0,BASE_H-3.5])
    return hull(lo,mid,hi)
def finish(parts,L,W,name,xoff=0):
    a=trimesh.boolean.union(parts,engine="manifold")
    a.apply_translation([xoff,0,BASE_H-2.5])   # sink feet 2.5mm into base
    m=trimesh.boolean.union([a,plinth(L,W)],engine="manifold")
    m.export(OUT+name); print(name,m.is_watertight,m.extents.round(1),len(m.faces)); return m

# ---------------- BULL: head down, charging, tail whipped up
B=[]
B.append(hull(ell((20,0,48),(34,27,34)),ell((30,0,68),(24,20,16)),ell((-40,0,52),(22,18,19)),ell((-10,0,40),(20,17,14))))
B.append(hull(ell((44,0,54),(20,17,18)),ell((62,0,34),(13,11,13))))           # thick neck, head dropped
B.append(hull(ell((63,0,32),(13,11,13)),ell((73,0,15),(9,9,9))))              # head+muzzle
for s in (1,-1):
    B+=limb([(63,9*s,40),(68,24*s,44),(80,30*s,52),(92,26*s,60)],[5.5,4.2,3,1.4])  # horns
    B.append(ell((56,15*s,40),(5,3,3),rot=[((0,0,1),30*s)]))                       # ears
    B+=limb([(36,12*s,36),(46,13*s,18),(58,13*s,3)],[9,5.5,4.5])                   # front legs braced forward
    B+=limb([(-38,11*s,40),(-30,12*s,24),(-50,12*s,14),(-58,12*s,3)],[11,7,5,4.5]) # hind legs driving
    B.append(ell((-36,13*s,36),(16,6,16)))                                          # thigh mass
B+=limb([(-58,0,56),(-70,0,64),(-74,0,80),(-66,0,92),(-58,0,94)],[3.5,3,2.6,2.2,3])  # tail
bull=trimesh.boolean.union(B,engine="manifold")

# ---------------- BEAR: low head, heavy shoulder hump, mid-stride
R=[]
R.append(hull(ell((14,0,52),(32,28,32)),ell((-30,0,48),(31,28,28)),ell((22,0,64),(18,16,14))))
R.append(hull(ell((42,0,48),(20,18,18)),ell((58,0,40),(17,15,15))))          # neck->head
R.append(hull(ell((58,0,40),(17,15,15)),ell((73,0,34),(9,8,7)),ell((78,0,35),(4,4,4))))  # short snout
for s in (1,-1):
    R.append(ell((54,11*s,54),(5,3,5)))                                        # ears
    R.append(ell((-34,14*s,40),(18,10,18)))                                    # hind thigh
    R+=limb([(-36,15*s,30),(-40,16*s,6)],[11,8])
    R.append(ell((-38,16*s,4),(12,8,4.5)))
R+=limb([(32,15,36),(48,17,16),(54,17,6)],[11,9,8]); R.append(ell((57,17,4),(12,8,4.5)))   # front leg stepping
R+=limb([(30,-15,36),(26,-16,16),(24,-16,6)],[11,9,8]); R.append(ell((27,-16,4),(12,8,4.5)))
R.append(ell((-58,0,52),(6,5,6)))                                              # stubby tail
bear=trimesh.boolean.union(R,engine="manifold")
# face-off: bear turned around, muzzles ~4mm apart, bull's horns flanking the bear's head
bear.apply_transform(rotation_matrix(np.pi,(0,0,1)))
GAP=4.0
bull.apply_translation([-(bull.bounds[1][0]-10)/1,0,0])   # placeholder, fixed below

# recompute placement precisely: bull muzzle front vs bear nose front (both near y=0)
def front_x_near_center(m,sign):
    v=m.vertices[np.abs(m.vertices[:,1])<10]
    return v[:,0].max() if sign>0 else v[:,0].min()
bull.apply_translation([-front_x_near_center(bull,1)-GAP/2,0,0])
bear.apply_translation([-front_x_near_center(bear,-1)+GAP/2,0,0])
duo=trimesh.boolean.union([bull,bear],engine="manifold")
cx=duo.bounds[:,0].mean(); duo.apply_translation([-cx,0,BASE_H-2.5])
L=duo.extents[0]+16; W=duo.extents[1]+14
full=trimesh.boolean.union([duo,plinth(L,W)],engine="manifold")
full.apply_translation(-np.r_[full.bounds.mean(0)[:2],full.bounds[0][2]])
full.export(OUT+"bull-vs-bear_full-size.stl"); print("full",full.is_watertight,full.extents.round(1))
k=240/full.extents[0]; fit=full.copy(); fit.apply_scale(k)
fit.export(OUT+"bull-vs-bear_240mm.stl"); print("fit",fit.is_watertight,fit.extents.round(1),round(k,3),round(fit.volume/1000,1),"cm3")
