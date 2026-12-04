"""TSRS badge (outline + letters + tracks) as a shapely geometry, traced from the logo image."""
import os
import numpy as np
import cv2
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tsrs_logo_source.jpg")

def badge_geometry(width_mm, min_feature=0.0):
    """Gold badge artwork scaled to width_mm, centred on the origin (x right, y up)."""
    up = 4
    img = cv2.imread(SRC)
    crop = img[160:600, 160:870]                       # badge only, no wordmark
    crop = cv2.resize(crop, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    crop = cv2.GaussianBlur(crop, (0, 0), up * 0.8)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((h >= 8) & (h <= 35) & (s > 70) & (v > 110)).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (up * 2 + 1,) * 2)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    hier = hier[0]
    H = m.shape[0]
    polys = []
    for i, c in enumerate(cs):
        if hier[i][3] != -1 or len(c) < 3:
            continue
        holes, j = [], hier[i][2]
        while j != -1:
            if len(cs[j]) >= 3:
                holes.append([(x, H - y) for x, y in cs[j][:, 0, :]])
            j = hier[j][0]
        p = Polygon([(x, H - y) for x, y in c[:, 0, :]], holes).buffer(0)
        if p.area > 2000:
            polys.append(p)
    g = unary_union(polys)
    minx, miny, maxx, maxy = g.bounds
    g = affinity.translate(g, -(minx + maxx) / 2, -(miny + maxy) / 2)
    g = affinity.scale(g, width_mm / (maxx - minx), width_mm / (maxx - minx), origin=(0, 0))
    if min_feature:
        # thicken anything thinner than min_feature so it survives a 0.4 mm nozzle
        r = min_feature / 2
        g = g.union(g.buffer(-r).buffer(r * 2).intersection(g.buffer(r)))
    return g.simplify(0.02).buffer(0)
