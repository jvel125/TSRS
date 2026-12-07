import numpy as np, cv2
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity

def trace_bear(im, bx, UP=4):
    x0, y0, x1, y1 = bx
    crop = im[y0:y1, x0:x1]
    big = cv2.resize(crop, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    big = cv2.bilateralFilter(big, 9, 40, 9)
    lab = cv2.cvtColor(big, cv2.COLOR_BGR2LAB).astype(float)
    hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV).astype(float)
    # soft class scores
    orange = ((hsv[..., 0] >= 3) & (hsv[..., 0] <= 24) & (hsv[..., 1] > 115) & (hsv[..., 2] > 100)).astype(np.float32)
    dark = (hsv[..., 2] < 105).astype(np.float32)
    def soft(m, s): return cv2.GaussianBlur(m, (0, 0), s * UP)
    o = soft(orange, 0.8) > 0.6
    core = soft(np.maximum(orange, dark), 1.0) > 0.5
    core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (8 * UP + 1, 8 * UP + 1)))
    cs, _ = cv2.findContours(core, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    core = np.zeros_like(core); cv2.drawContours(core, [c], -1, 1, -1)
    o &= core > 0
    def poly(mask, min_area):
        mask = mask.astype(np.uint8) * 255
        cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        out = []
        if hier is None: return Polygon()
        hier = hier[0]
        for i, cc in enumerate(cs):
            if hier[i][3] != -1 or len(cc) < 3: continue
            holes = []; j = hier[i][2]
            while j != -1:
                if len(cs[j]) >= 3 and cv2.contourArea(cs[j]) > min_area: holes.append(cs[j][:, 0, :] / UP)
                j = hier[j][0]
            p = Polygon(cc[:, 0, :] / UP, holes).buffer(0)
            if p.area * UP * UP > min_area: out.append(p)
        g = unary_union(out)
        return affinity.translate(g, x0 + 0.5 / UP, y0 + 0.5 / UP)
    return poly(core > 0, 60 * UP * UP), poly(o, 6 * UP * UP)
