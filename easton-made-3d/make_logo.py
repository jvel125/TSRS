import sys, os, numpy as np, trimesh
from PIL import Image
from scipy import ndimage
from skimage import measure
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)

WIDTH_MM = 120.0   # overall plaque width
BASE_H = 3.0       # green plate thickness
RELIEF_H = 1.0     # raised white/gold detail height
HOLE_D = 3.6       # screw clearance hole (fits #6 or M3 screws)
CSINK_D = 7.0      # countersink top diameter (90 deg, flat-head screw); 0 = plain hole

im = np.array(Image.open(src).convert('RGB')).astype(float)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
green = (g > r + 25) & (g > b + 10) & (r < 120)
gold = (r > 170) & (b < 120) & (r - b > 90)
cream = (r > 200) & (g > 200) & (b > 190)

# plate silhouette = green region with holes filled
green = ndimage.binary_opening(green, iterations=1)
lab, n = ndimage.label(green)
sizes = ndimage.sum(green, lab, range(1, n + 1))
green = np.isin(lab, 1 + np.nonzero(sizes > 5000)[0])
plate = ndimage.binary_fill_holes(green)
white = plate & cream & ~green
gold = plate & gold

ys, xs = np.nonzero(plate)
px_w = xs.max() - xs.min() + 1
s = WIDTH_MM / px_w
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
print('plate px', px_w, ys.max() - ys.min() + 1, 'mm/px', s)


def mask_to_geom(mask, min_area_px=20):
    m = ndimage.gaussian_filter(np.pad(mask, 2).astype(float), 0.8)
    polys = []
    for c in measure.find_contours(m, 0.5):
        if len(c) < 4:
            continue
        p = Polygon([((x - 2 - cx) * s, -(y - 2 - cy) * s) for y, x in c]).buffer(0)
        if p.area > min_area_px * s * s:
            polys.append(p)
    # even-odd assembly: sort by area, nested contours become holes
    polys.sort(key=lambda p: -p.area)
    geom = None
    for p in polys:
        if geom is None:
            geom = p
        elif geom.contains(p.representative_point()) and geom.contains(p.buffer(-0.01)):
            geom = geom.difference(p)
        else:
            geom = geom.union(p)
    return geom.simplify(0.04)


def extrude(geom, h, z0):
    parts = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    meshes = []
    for p in parts:
        m = trimesh.creation.extrude_polygon(p, h)
        m.apply_translation([0, 0, z0])
        meshes.append(m)
    return trimesh.util.concatenate(meshes)


plate_g = mask_to_geom(plate)
white_g = mask_to_geom(white).intersection(plate_g)
gold_g = mask_to_geom(gold).intersection(plate_g).difference(white_g)

# the two small gold dots become screw holes; the gold line stays
gold_parts = list(gold_g.geoms) if isinstance(gold_g, MultiPolygon) else [gold_g]
dots = [p for p in gold_parts if p.area < 10]
gold_g = unary_union([p for p in gold_parts if p.area >= 10])
hole_xy = [(p.centroid.x, p.centroid.y) for p in dots]
print('screw holes at', [(round(x, 2), round(y, 2)) for x, y in hole_xy])

base = extrude(plate_g, BASE_H, 0)
cutters = []
for x, y in hole_xy:
    c = trimesh.creation.cylinder(radius=HOLE_D / 2, height=BASE_H + 2, sections=64)
    c.apply_translation([x, y, BASE_H / 2])
    cutters.append(c)
    if CSINK_D > HOLE_D:
        r = CSINK_D / 2 + 0.5  # extends 0.5 mm above the top face so the cut is clean
        cone = trimesh.creation.cone(radius=r, height=r, sections=64)
        cone.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        cone.apply_translation([x, y, BASE_H + 0.5])
        cutters.append(cone)
if cutters:
    base = trimesh.boolean.difference([base] + cutters, engine='manifold')
whit = extrude(white_g, RELIEF_H, BASE_H)
gld = extrude(gold_g, RELIEF_H, BASE_H)

for m, name in [(base, 'base_green'), (whit, 'relief_white'), (gld, 'relief_gold')]:
    print(name, 'watertight', m.is_watertight, 'faces', len(m.faces), 'bounds', m.bounds.round(2).tolist())
    m.export(f'{out}/easton_made_{name}.stl')

combo = trimesh.util.concatenate([base, whit, gld])
combo.export(f'{out}/easton_made_single_color.stl')
scene = trimesh.Scene()
scene.add_geometry(base, node_name='green', geom_name='green')
scene.add_geometry(whit, node_name='white', geom_name='white')
scene.add_geometry(gld, node_name='gold', geom_name='gold')
base.visual.face_colors = [37, 94, 64, 255]
whit.visual.face_colors = [246, 243, 236, 255]
gld.visual.face_colors = [228, 177, 59, 255]
scene.export(f'{out}/easton_made_multicolor.3mf')
scene.export(f'{out}/easton_made_preview.glb')
