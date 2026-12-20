"""Shop drawing (11x17, third-angle) for the Easton Made .45 ACP ammo cabinet."""
import json, sys, os
from reportlab.lib.pagesizes import landscape, TABLOID as ledger
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor

D_DIR = sys.argv[1]
R = "/tmp/r3/"
d = json.load(open(os.path.join(D_DIR, "report.json")))
dm, parts = d["dims_mm"], d["parts"]
G, CR, AU, INK, PG = HexColor("#205B3F"), HexColor("#F4F2E9"), HexColor("#E6B23A"), HexColor("#17261E"), HexColor("#E8EFE7")
PW, PH = landscape(ledger)                       # 17 x 11 in, points
S = 0.4                                          # paper mm per model mm (scale 2:5)
PX = 8.0                                         # render px per model mm
X, Y, Z, PAD = (-5, 150.8), (-2.8, 84.1), (-2.5, 154.8), 4
mid = lambda a: (a[0] + a[1]) / 2
half = lambda a: (a[1] - a[0]) / 2 + PAD
inch = lambda v: f'{v / 25.4:.2f}"'
both = lambda v: f'{v / 25.4:.2f}" ({v:.1f})'

c = canvas.Canvas(os.path.join(D_DIR, "ammo_cabinet_45_shop_drawing.pdf"), pagesize=(PW, PH))
c.setTitle("Easton Made .45 ACP ammo cabinet - shop drawing")


class View:
    """Places an ortho render; maps model (u, v) in view axes to paper points."""
    def __init__(self, img, cx_mm, cy_mm, cu, cv, hu, hv, title, toff=5):
        self.cx, self.cy, self.cu, self.cv = cx_mm * mm, cy_mm * mm, cu, cv
        w, h = 2 * hu * S * mm, 2 * hv * S * mm
        c.drawImage(R + img, self.cx - w / 2, self.cy - h / 2, w, h)
        self.top = self.cy + h / 2
        self.bot = self.cy - h / 2
        c.setFillColor(G); c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(self.cx, self.bot - toff * mm, title)

    def p(self, u, v):
        return self.cx + (u - self.cu) * S * mm, self.cy + (v - self.cv) * S * mm


def arrow(x, y, dx, dy):
    s = 3.2
    p = c.beginPath(); p.moveTo(x, y)
    p.lineTo(x + dx * s - dy * s * 0.35, y + dy * s + dx * s * 0.35)
    p.lineTo(x + dx * s + dy * s * 0.35, y + dy * s - dx * s * 0.35); p.close()
    c.drawPath(p, fill=1, stroke=0)


def dim(p0, p1, off, label, vertical=False, fs=6.3):
    """Linear dimension between paper points p0, p1, offset (points) perpendicular."""
    c.setStrokeColor(INK); c.setFillColor(INK); c.setLineWidth(0.35)
    (x0, y0), (x1, y1) = p0, p1
    if vertical:
        xd = x0 + off
        c.line(x0, y0, xd + (2 if off > 0 else -2), y0); c.line(x1, y1, xd + (2 if off > 0 else -2), y1)
        c.line(xd, y0, xd, y1); arrow(xd, y0, 0, 1 if y1 > y0 else -1); arrow(xd, y1, 0, -1 if y1 > y0 else 1)
        c.saveState(); c.translate(xd - 2.2, (y0 + y1) / 2); c.rotate(90)
        c.setFont("Helvetica", fs); c.drawCentredString(0, 0, label); c.restoreState()
    else:
        yd = y0 + off
        c.line(x0, y0, x0, yd + (2 if off > 0 else -2)); c.line(x1, y1, x1, yd + (2 if off > 0 else -2))
        c.line(x0, yd, x1, yd); arrow(x0, yd, 1 if x1 > x0 else -1, 0); arrow(x1, yd, -1 if x1 > x0 else 1, 0)
        c.setFont("Helvetica", fs); c.drawCentredString((x0 + x1) / 2, yd + 1.8, label)


def note(x, y, txt, tx, ty, fs=6.3):
    """Leader from paper point (x, y) to text at (tx, ty)."""
    c.setStrokeColor(INK); c.setFillColor(INK); c.setLineWidth(0.35)
    c.line(x, y, tx, ty); c.circle(x, y, 0.8, fill=1, stroke=0)
    c.setFont("Helvetica", fs)
    (c.drawRightString if tx < x else c.drawString)(tx + (-1.5 if tx < x else 1.5), ty - 2, txt)


# ---- frame
c.setFillColor(CR); c.rect(0, 0, PW, PH, fill=1, stroke=0)
c.setStrokeColor(G); c.setLineWidth(1.2); c.rect(8 * mm, 8 * mm, PW - 16 * mm, PH - 16 * mm)

# ---- views (third-angle): top above front, bottom below, left view left, right view right
fx, fy = 120, 140
sx_gap = 22
front = View("ortho_front.png", fx, fy, -mid(Y), mid(Z), half(Y), half(Z), "FRONT", toff=3.5)
lx = fx - (half(Y) + half(X)) * S - sx_gap
rx = fx + (half(Y) + half(X)) * S + sx_gap
left = View("ortho_left.png", lx, fy, -mid(X), mid(Z), half(X), half(Z), "LEFT SIDE (raised)", toff=16)
right = View("ortho_right.png", rx, fy, mid(X), mid(Z), half(X), half(Z), "RIGHT SIDE (pockets)")
ty_ = fy + (half(Z) + half(X)) * S + 22
by_ = fy - (half(Z) + half(X)) * S - 12
top = View("ortho_top.png", fx, ty_, -mid(Y), mid(X), half(Y), half(X), "TOP (pockets)")
bot = View("ortho_bottom.png", fx, by_, -mid(Y), -mid(X), half(Y), half(X), "BOTTOM (raised)")

# front view dims
dim(front.p(-84.1, Z[1]), front.p(2.8, Z[1]), 20, "overall " + both(86.9))
dim(front.p(-81.6, Z[1]), front.p(0, Z[1]), 10, "body " + both(81.6))
dim(front.p(2.8, Z[0]), front.p(2.8, Z[1]), 14, "overall " + both(157.3), vertical=True)
z0 = 2.4 + dm["bay_z"][1]
dim(front.p(-84.1, z0), front.p(-84.1, z0 + dm["plate_h"]), -6, "face " + both(dm["plate_h"]), vertical=True, fs=5.6)
tx, ty = front.p(-1, Z[1] - 3)
note(tx, ty, "6 mm (0.24\") bevel, top, all round", tx + 26, ty + 28)
bx, by = front.p(-1, 2)
note(bx, by, "4 mm (0.16\") bevel, bottom, all round", bx + 30, by - 30)

# left side view dims (u = -x)
dim(left.p(-150.8, Z[1]), left.p(5, Z[1]), 20, "overall depth " + both(155.8))
dim(left.p(-150.8, Z[1]), left.p(0, Z[1]), 10, "housing " + both(150.8))
rr = dm["side_rects"]
zt_row = rr[3][1]
dim(left.p(-(113.1 + 25.55), zt_row + 11.65), left.p(-(113.1 - 25.55), zt_row + 11.65), 6, both(51.1), fs=5.6)
dim(left.p(-(113.1 + 25.55), zt_row - 11.65), left.p(-(113.1 + 25.55), zt_row + 11.65), -6, both(23.3), vertical=True, fs=5.6)
dim(left.p(-(37.7 + 11.65), zt_row + 11.65), left.p(-(37.7 - 11.65), zt_row + 11.65), 6, "sq " + both(23.3), fs=5.6)
dim(left.p(0, Z[0]), left.p(-37.7, Z[0]), -9, inch(37.7), fs=5.6)
dim(left.p(0, Z[0]), left.p(-113.1, Z[0]), -17, "centres from front: square " + inch(37.7) + ", rectangle " + inch(113.1), fs=5.6)
dim(left.p(-150.8, rr[0][1]), left.p(-150.8, rr[1][1]), -6, inch(rr[1][1] - rr[0][1]), vertical=True, fs=5.6)
c.setFont("Helvetica-Oblique", 5.6); c.setFillColor(INK)
c.drawCentredString(left.cx, left.bot - 20 * mm, "row pitch 1.44\" / 1.50\" (middle shelf) / 1.44\"")

# right side
xa, ya = right.p(113.1, rr[3][1] + 12)
note(xa, ya, "pockets: 2.04\" x 0.94\" and 0.94\" sq, beveled", xa + 10, right.top + 6)
xa, ya = right.p(0, rr[3][1])
note(xa, ya, "thumb notch R " + inch(9.0), xa - 4, right.top + 6)

# top view dims (u = -y, v = x)
dim(top.p(-(22.15 + 11.65), 113.1 + 25.55), top.p(-(22.15 - 11.65), 113.1 + 25.55), 5, both(23.3), fs=5.6)
dim(top.p(-(22.15 - 11.65), 113.1 - 25.55), top.p(-(22.15 - 11.65), 113.1 + 25.55), 18, both(51.1), vertical=True, fs=5.6)
dim(top.p(-84.1, 0), top.p(-84.1, 150.8), -8, "housing " + both(150.8), vertical=True, fs=5.6)
c.setFont("Helvetica-Oblique", 5.6)
c.drawCentredString(top.cx, top.top + 3, "4 pockets 51.7 x 23.9 mm at the rim, beveled; centres 1.48\" / 4.45\" from front")
# bottom view
c.drawCentredString(bot.cx, bot.bot - 9 * mm, "4 raised 51.1 x 23.3 mm, 2.5 mm tall, 1.5 mm bevel in to the tip")

# ---- isometric
iw = 72 * mm
c.drawImage(R + "ortho_iso.png", 262 * mm, 160 * mm, iw, iw)
c.setFillColor(G); c.setFont("Helvetica-Bold", 8.5); c.drawCentredString(262 * mm + iw / 2, 158 * mm, "ISOMETRIC (not to scale)")

# ---- drawer detail (top view of a middle drawer) at 2:5
dv = View("ortho_drawer.png", 360, 205, -40.8, 71.5, 40.8 + PAD, 76.5 + PAD, "DRAWER, TOP (middle shown)")
dim(dv.p(-78.8, 148), dv.p(-2.8, 148), 6, "body " + both(76.0), fs=5.6)
dim(dv.p(-2.8, -5), dv.p(-2.8, 148), 10, "overall " + both(153.0), vertical=True, fs=5.6)
xa, ya = dv.p(-2.8 - 2 - 7.2, 2 + 7.2)
note(xa, ya, "50 x \u00d8" + inch(12.69) + " x " + inch(12) + " deep", xa - 8, dv.bot - 1)
c.setFont("Helvetica", 5.6); c.setFillColor(INK)
c.drawString(dv.cx + 23 * mm, dv.cy, "5 x 10 on")
c.drawString(dv.cx + 23 * mm, dv.cy - 7, inch(14.4) + " ctrs")

# ---- parts list
bx0, by0 = 262 * mm, 104 * mm
c.setFillColor(G); c.setFont("Helvetica-Bold", 9); c.drawString(bx0, by0 + 34 * mm, "PARTS LIST")
rows = [("#", "Part", "Qty", "File", "Print"),
        ("1", "Housing", "1", "housing.stl", "plate 1, on its back"),
        ("2", "Drawer, top (6 mm bevel)", "1", "drawer_top.stl", "plate 1, floor down"),
        ("3", "Drawer, middle", "2", "drawer_middle_x2.stl", "plate 2, floor down"),
        ("4", "Drawer, bottom (4 mm bevel)", "1", "drawer_bottom.stl", "plate 1, floor down")]
cols = [0, 6, 50, 60, 100]
for i, row in enumerate(rows):
    yy = by0 + 28 * mm - i * 5 * mm
    c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 6.5); c.setFillColor(INK)
    for cx_, t in zip(cols, row):
        c.drawString(bx0 + cx_ * mm, yy, t)
    c.setStrokeColor(G); c.setLineWidth(0.3); c.line(bx0, yy - 1.6 * mm, bx0 + 150 * mm, yy - 1.6 * mm)

# ---- notes
ny = 92 * mm
c.setFillColor(G); c.setFont("Helvetica-Bold", 9); c.drawString(bx0, ny, "NOTES")
notes = ["PLA, no supports. Bambu P1S. Housing 0.24 mm layers, drawers 0.20 mm.",
         "Holds 200 rds .45 ACP (4 drawers x 50), primer down.",
         "Walls 2.4 mm (0.09\"). One 2 mm shelf between drawers 2 and 3.",
         "Drawers ride on beveled side rails; 4 snap bumps click at the notch.",
         "Drawer faces: 2 mm recessed panel, \".45 ACP\" 9.5 mm letters.",
         "Stacks up and side by side, 0.3 mm play. Dims in (mm). Scale 2:5 on 11x17.",
         "Plate 1: housing + top + bottom drawer. Plate 2: 2 middle drawers.",
         "Print fit_test.stl first (~2 h) to check rails and click.",
         "Drawers: thin-wall socket tubes cored from below, 9 mm push-out holes, 16 mm walls."]
c.setFont("Helvetica", 6.5); c.setFillColor(INK)
for i, t in enumerate(notes):
    c.drawString(bx0, ny - (5 + i * 4.2) * mm, f"{i + 1}. {t}")

# ---- title block
tbx, tby, tbw, tbh = 262 * mm, 12 * mm, 158 * mm, 34 * mm
c.setStrokeColor(G); c.setLineWidth(1); c.rect(tbx, tby, tbw, tbh)
c.setFillColor(G); c.rect(tbx, tby + tbh - 11 * mm, tbw, 11 * mm, fill=1, stroke=0)
c.setFillColor(CR); c.setFont("Helvetica-Bold", 14); c.drawString(tbx + 4 * mm, tby + tbh - 8 * mm, "EASTON MADE")
c.setFont("Helvetica", 8.5); c.drawString(tbx + 52 * mm, tby + tbh - 7.5 * mm, ".45 ACP ammo cabinet, 4 drawers / 200 rds")
c.setFillColor(AU); c.rect(tbx, tby + tbh - 11.6 * mm, tbw, 0.6 * mm, fill=1, stroke=0)
c.setFillColor(INK); c.setFont("Helvetica", 7)
cells = [("DRAWING", "EM-45ACP-200"), ("REV", "C"), ("DATE", "2026-12-20"), ("SCALE", "2:5 (11x17)"), ("UNITS", "in (mm)"), ("MATERIAL", "PLA")]
for i, (k, v) in enumerate(cells):
    x_ = tbx + 4 * mm + (i % 3) * 52 * mm; y_ = tby + tbh - 17 * mm - (i // 3) * 6 * mm
    c.setFont("Helvetica-Bold", 6.5); c.drawString(x_, y_, k); c.setFont("Helvetica", 7); c.drawString(x_ + 17 * mm, y_, v)
c.setStrokeColor(G); c.line(tbx, tby + 9 * mm, tbx + tbw, tby + 9 * mm)
c.setFont("Helvetica-Bold", 7); c.drawString(tbx + 4 * mm, tby + 3.5 * mm, "APPROVED:")
c.setLineWidth(0.4); c.line(tbx + 22 * mm, tby + 3 * mm, tbx + 90 * mm, tby + 3 * mm)
c.drawString(tbx + 96 * mm, tby + 3.5 * mm, "DATE:"); c.line(tbx + 106 * mm, tby + 3 * mm, tbx + 150 * mm, tby + 3 * mm)
c.showPage(); c.save()
print("ok")
