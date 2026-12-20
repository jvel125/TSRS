#!/usr/bin/env python3
"""Easton Made .45 ACP ammo cabinet: one housing, four 50-round drawers (200 rounds).

Each drawer is a tray with a 5 x 10 grid of cartridge sockets and a flat
front plate with a round finger-groove grip. The housing is printed as one
piece with four stacked bays separated by shelves, a thumb notch at each bay
opening. Two small ribs in each bay click into grooves on
the drawer so it stays shut.

Cabinets stack both ways: raised squares on the top and +Y side drop into a
square grid on the bottom and -Y side of the next cabinet.

    python3 ammo_cabinet_45.py              # writes STLs, report.json
    python3 ammo_cabinet_45.py --bays 3

Needs: pip install manifold3d trimesh numpy matplotlib
Units are mm. Axes: X = depth (drawer openings at x=0, drawers slide in +X),
Y = width, Z = up.
"""
import argparse
import json
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, OpType
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

SEG = 48

# .45 ACP (SAAMI): rim 12.19 mm (0.480 in), max overall length 32.39 mm (1.275 in)
RIM_D = 12.19
OAL = 32.4


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rrect_cs(x0, y0, x1, y1, r):
    w, d = x1 - x0, y1 - y0
    r = min(r, w / 2 - 0.01, d / 2 - 0.01)
    return CrossSection.square((w - 2 * r, d - 2 * r)).translate((x0 + r, y0 + r)).offset(r, quality=SEG)


def rbox(x0, y0, z0, x1, y1, z1, r):
    return rrect_cs(x0, y0, x1, y1, r).extrude(z1 - z0).translate((0, 0, z0))


def zcyl(r, x, y, z0, z1):
    return Manifold.cylinder(z1 - z0, r, quality=SEG).translate((x, y, z0))


def text_cs(text, size, weight="bold"):
    tp = TextPath((0, 0), text, size=size, prop=FontProperties(family="DejaVu Sans", weight=weight))
    polys = [p for p in tp.to_polygons() if len(p) >= 3]
    cs = CrossSection.even_odd(polys)
    x0, y0, x1, y1 = np.ravel(cs.bounds())
    return cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2))


def engrave_on_x_face(text, size, x_face, cy, cz, depth, facing=-1):
    """Cut text into a face normal to X (facing -X if facing=-1)."""
    cs = text_cs(text, size)
    m = cs.extrude(depth + 0.5)
    # text (u, v, w) -> world: u along -Y when viewed from -X so it reads correctly
    if facing < 0:
        m = m.transform([[0, 0, 1, 0], [-1, 0, 0, 0], [0, 1, 0, 0]])
        return m.translate((x_face - 0.5, cy, cz))
    m = m.transform([[0, 0, -1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    return m.translate((x_face + 0.5, cy, cz))


def engrave_on_y_face(text, size, y_face, cx, cz, depth):
    """Cut text into the y=y_face side (the face looking toward -Y)."""
    cs = text_cs(text, size)
    m = cs.extrude(depth + 0.5)
    m = m.transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])
    return m.translate((cx, y_face - 0.5, cz))


def build(a):
    P = a.pitch
    hole_d = RIM_D + a.hole_clear
    wall_t = 2.0          # drawer walls
    floor_t = 2.0         # drawer floor
    grid_h = a.socket_depth
    sw = a.sleeve_wall
    c = a.clear           # drawer-to-sleeve clearance per side

    # ---- drawer (tray) body
    tl = a.cols * P + 2 * wall_t
    tw = a.rows * P + 2 * wall_t
    th = a.tray_height
    ty0 = sw + c
    tz0 = sw
    tx0 = 0.0
    tray = rbox(tx0, ty0, tz0, tx0 + tl, ty0 + tw, tz0 + th, 1.0)
    # hollow above the socket block
    tray -= box(tx0 + wall_t, ty0 + wall_t, tz0 + floor_t + grid_h, tx0 + tl - wall_t, ty0 + tw - wall_t, tz0 + th + 1)
    # sockets
    holes = []
    for i in range(a.cols):
        for j in range(a.rows):
            cx = tx0 + wall_t + P / 2 + i * P
            cy = ty0 + wall_t + P / 2 + j * P
            holes.append(zcyl(hole_d / 2, cx, cy, tz0 + floor_t, tz0 + floor_t + grid_h + 1))
            # small chamfer-ish lead-in
            holes.append(Manifold.cylinder(1.0, hole_d / 2, hole_d / 2 + 0.8, quality=SEG)
                         .translate((cx, cy, tz0 + floor_t + grid_h - 0.999)))
    tray -= Manifold.batch_boolean(holes, OpType.Add)
    # lead-in chamfers on the back corners so the drawer finds the detent ribs
    ch = 1.6
    for yy, sgn in ((ty0, 1), (ty0 + tw, -1)):
        pts = np.array([[tx0 + tl + 0.01, yy - 0.01 * sgn], [tx0 + tl - ch, yy - 0.01 * sgn], [tx0 + tl + 0.01, yy + ch * sgn]])
        if sgn < 0:
            pts = pts[::-1]
        tray -= CrossSection([pts]).extrude(th + 2).translate((0, 0, tz0 - 1))

    # ---- housing with `bays` stacked bays
    sl = tl + a.back_gap + sw
    swd = tw + 2 * c + 2 * sw
    rounds_top = floor_t + OAL                 # above the drawer bottom
    bay_h = rounds_top + a.top_gap             # clear height of one bay
    bp = bay_h + a.shelf_t                     # bay pitch
    sh = 2 * sw + a.bays * bay_h + (a.bays - 1) * a.shelf_t
    sleeve = rbox(0, 0, 0, sl, swd, sh, 1.2)
    for k in range(a.bays):
        z = sw + k * bp
        sleeve -= box(-1, sw, z, sl - sw, swd - sw, z + bay_h)

    # detent ribs inside each bay's side walls, grooves in the drawer
    rib_x = a.detent_x
    rib_r = 1.0
    rib_proud = c + a.detent_interf    # how far the rib reaches past the side wall face
    ribs, grooves = [], []
    for yw, s_ in ((sw, 1), (swd - sw, -1)):
        yc = yw + s_ * (rib_proud - rib_r)
        for k in range(a.bays):
            z = tz0 + k * bp
            rib = zcyl(rib_r, rib_x, yc, z + 4, z + th - 4)
            rib = rib ^ box(rib_x - 2, min(yw, yw + 2 * s_), z, rib_x + 2, max(yw, yw + 2 * s_), z + th)
            ribs.append(rib)
        grooves.append(zcyl(rib_r + 0.3, rib_x, yc, tz0 - 1, tz0 + th + 1))
    for rb in ribs:
        sleeve += rb
    tray -= grooves[0] + grooves[1]

    # ---- square-pad stacking (both ways)
    # Raised square pads on the top and the +Y side. The bottom and the -Y side carry a
    # raised grid with square windows. Pads of one cabinet drop into the windows of the
    # next, so stacked or side-by-side cabinets can't slide around.
    pad, ph_, ch_ = a.pad, a.pad_h, 1.0          # pad size, height, top chamfer
    fh = a.pad_h + 0.3                           # grid height (= gap between cabinets)
    win = pad + 2 * a.stack_clear                # window size
    n_cols = 4
    xa, xb = 14.0, sl - 2.0
    col_x = [xa + (xb - xa) / n_cols * (i + 0.5) for i in range(n_cols)]
    side_z = [sw + k * bp + bay_h / 2 for k in range(a.bays)]
    top_y = [swd / 2 - pad / 2 - 7.0, swd / 2 + pad / 2 + 7.0]

    def sq(cu, cv, size, r=1.0):
        return rrect_cs(cu - size / 2, cv - size / 2, cu + size / 2, cv + size / 2, r)

    def pad_solid(cu, cv):
        base = sq(cu, cv, pad).extrude(ph_ - ch_ + 0.2).translate((0, 0, -0.2))
        top = Manifold.batch_hull([sq(cu, cv, pad).extrude(0.01).translate((0, 0, ph_ - ch_ - 0.01)),
                                   sq(cu, cv, pad - 2 * ch_, 0.5).extrude(0.01).translate((0, 0, ph_ - 0.01))])
        return base + top

    # local (u, v, w) -> world; w is the height off the face
    to_top = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, sh]]
    to_bot = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, 0]]
    to_pos_y = [[1, 0, 0, 0], [0, 0, 1, swd], [0, 1, 0, 0]]
    to_neg_y = [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]]

    pads_top = Manifold.batch_boolean([pad_solid(x, y) for x in col_x for y in top_y], OpType.Add)
    pads_side = Manifold.batch_boolean([pad_solid(x, z) for x in col_x for z in side_z], OpType.Add)
    sleeve += pads_top.transform(to_top) + pads_side.transform(to_pos_y)

    def grid(u0, v0, u1, v1, centres):
        cs = rrect_cs(u0, v0, u1, v1, 1.2)
        for cu, cv in centres:
            cs -= sq(cu, cv, win, 1.2)
        return cs.extrude(fh + 0.2).translate((0, 0, -0.2))

    sleeve += grid(0, 0, sl, swd, [(x, y) for x in col_x for y in top_y]).transform(to_bot)
    sleeve += grid(12.0, 0, sl, sh, [(x, z) for x in col_x for z in side_z]).transform(to_neg_y)


    # thumb notches: a half-round cut in both side walls at the mouth of every bay
    notch_r = a.notch_r
    for k in range(a.bays):
        zc = sw + k * bp + bay_h / 2
        for y0_, y1_ in ((-2, sw + 0.01), (swd - sw - 0.01, swd + 2)):
            cyl = Manifold.cylinder(y1_ - y0_, notch_r, quality=SEG).rotate((-90, 0, 0)).translate((0, y0_, zc))
            sleeve -= cyl

    # branding engraved in the strip between the top pads
    top_txt = text_cs("EASTON MADE  \u00b7  .45 ACP  \u00b7  200 RDS", 5.0).extrude(1.0).translate((sl / 2, swd / 2, sh - 0.6))
    sleeve -= top_txt

    # ---- drawer front plate + round grip
    pt = a.plate_t
    # plates of neighbouring drawers leave a 0.6 mm gap
    plate_top = tz0 + bp - 0.6
    plate = rbox(-pt, 0, tz0, 0.0, swd, plate_top, 1.2)
    grip_r, grip_out = a.grip_r, a.grip_out
    gy, gz = swd * 0.73, (tz0 + plate_top) / 2
    # flat-bottomed teardrop so it prints without support (drawer prints floor-down)
    t = grip_r * np.tan(np.radians(22.5))
    tear = CrossSection.batch_hull([CrossSection.circle(grip_r, SEG),
                                    CrossSection.square((2 * t, 0.01)).translate((-t, -grip_r * 1.08))])
    grip = tear.extrude(grip_out + 0.5)                       # local (y, z, -x)
    grip = grip.transform([[0, 0, -1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]).translate((-pt + 0.5, gy, gz))
    # three horizontal finger grooves across the grip face
    for dz in (-5.0, 0.0, 5.0):
        grip -= box(-pt - grip_out - 1, gy - grip_r - 1, gz + dz - 0.8, -pt - grip_out + 1.0, gy + grip_r + 1, gz + dz + 0.8)
    plate += grip
    lip_out = grip_out
    plate -= engrave_on_x_face(".45 ACP", 7.5, -pt, swd * 0.3, gz, 0.8)
    # drawer = body + plate (overlap 0.5 so they fuse)
    drawer = tray + rbox(-0.01, ty0, tz0, 0.5, ty0 + tw, tz0 + th, 0.5) + plate
    return dict(sleeve=sleeve, drawer=drawer, bp=bp, side_pitch=swd + fh, up_pitch=sh + fh, dims=dict(
        sleeve_len=sl, sleeve_w=swd, sleeve_h=sh, pad=pad, pad_h=ph_, grid_h=fh,
        drawer_len=tl + pt + lip_out, drawer_body_len=tl, drawer_w=tw, drawer_h=th, plate_t=pt, plate_w=swd,
        plate_h=plate_top - tz0, bays=a.bays, bay_pitch=bp, bay_h=bay_h, lip_out=lip_out, hole_d=hole_d, pitch=P, socket_depth=grid_h, rounds=a.rows * a.cols,
        rows=a.rows, cols=a.cols, stack_play=a.stack_clear))


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=True)


def info(m):
    t = to_trimesh(m)
    b = t.bounds
    return dict(volume_cm3=round(m.volume() / 1000, 1), size_mm=[round(float(v), 1) for v in (b[1] - b[0])],
                watertight=bool(t.is_watertight), genus=int(m.genus()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bays", type=int, default=4, help="number of drawers in the cabinet")
    p.add_argument("--rows", type=int, default=5)
    p.add_argument("--cols", type=int, default=10)
    p.add_argument("--pitch", type=float, default=14.4)
    p.add_argument("--hole-clear", type=float, default=0.5)
    p.add_argument("--socket-depth", type=float, default=12.0)
    p.add_argument("--tray-height", type=float, default=24.0)
    p.add_argument("--sleeve-wall", type=float, default=2.4)
    p.add_argument("--shelf-t", type=float, default=2.0, help="shelf between bays")
    p.add_argument("--clear", type=float, default=0.4, help="drawer clearance per side")
    p.add_argument("--back-gap", type=float, default=0.6)
    p.add_argument("--top-gap", type=float, default=1.6, help="space over the bullet tips")
    p.add_argument("--plate-t", type=float, default=4.0)
    p.add_argument("--detent-x", type=float, default=16.0)
    p.add_argument("--notch-r", type=float, default=9.0, help="thumb notch radius")
    p.add_argument("--grip-r", type=float, default=11.0)
    p.add_argument("--grip-out", type=float, default=7.0)
    p.add_argument("--detent-interf", type=float, default=0.4)
    p.add_argument("--pad", type=float, default=24.0, help="stacking square size")
    p.add_argument("--pad-h", type=float, default=2.5, help="stacking square height")
    p.add_argument("--stack-clear", type=float, default=0.3)
    p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    a = p.parse_args()

    r = build(a)
    housing, drawer, d, bp = r["sleeve"], r["drawer"], r["dims"], r["bp"]
    drawers = [drawer.translate((0, 0, k * bp)) for k in range(a.bays)]
    report = dict(dims_mm={k: (round(v, 2) if isinstance(v, float) else v) for k, v in d.items()})
    report["parts"] = dict(housing=info(housing), drawer=info(drawer))
    report["capacity_rounds"] = a.bays * a.rows * a.cols

    # all drawers closed: no drawer touches the housing or another drawer
    report["closed_overlap_mm3"] = dict(
        drawer_housing=[round((housing ^ dr).volume(), 3) for dr in drawers],
        drawer_drawer=[round((drawers[k] ^ drawers[k + 1]).volume(), 3) for k in range(a.bays - 1)])

    # pull each drawer out on its own; only the detent ribs may ride on it
    slide = {}
    for k in range(a.bays):
        others = Manifold()
        for j, dr in enumerate(drawers):
            if j != k:
                others += dr
        slide[f"drawer_{k + 1}"] = {str(dx): [round((housing ^ drawers[k].translate((-dx, 0, 0))).volume(), 2),
                                              round((others ^ drawers[k].translate((-dx, 0, 0))).volume(), 2)]
                                    for dx in (0, 10, 40, 80, 140, 170)}
    report["pull_out_overlap_mm3_[housing,other_drawers]"] = slide
    report["note_pull"] = ("The housing value stays at the same small number while a drawer is partly out: that is the "
                           "two detent ribs riding on the drawer walls (the planned click). It drops to 0 once the "
                           "drawer is clear. Other drawers must always read 0.")

    # two cabinets on top of each other: top squares into the bottom grid
    upper = housing.translate((0, 0, r["up_pitch"]))
    play = {}
    for name, (vx, vy) in dict(x=(1, 0), y=(0, 1)).items():
        lo, hi = 0.0, 10.0
        for _ in range(25):
            mid = (lo + hi) / 2
            v = (housing ^ upper.translate((vx * mid, vy * mid, 0))).volume()
            lo, hi = (mid, hi) if v < 1e-3 else (lo, mid)
        play[name] = round(lo, 2)
    # side by side: neighbour on the -Y side, squares seated in its grid
    side = housing.translate((0, -r["side_pitch"], 0))
    sb = dict(overlap_mm3=round((housing ^ side).volume(), 3))
    def free(vec, lim=6.0):
        lo, hi = 0.0, lim
        for _ in range(25):
            mid = (lo + hi) / 2
            v = (housing ^ side.translate(tuple(np.array(vec) * mid))).volume()
            lo, hi = (mid, hi) if v < 1e-3 else (lo, mid)
        return round(lo, 2)
    sb["free_travel_mm"] = {"forward_x": free((-1, 0, 0)), "back_x": free((1, 0, 0)),
                            "up_z": free((0, 0, 1)), "down_z": free((0, 0, -1))}
    sb["note"] = "Squares hold the pair in line front/back and up/down; you separate them by pulling sideways."
    report["side_by_side"] = sb
    report["cabinet_on_cabinet"] = dict(overlap_mm3=round((housing ^ upper).volume(), 3), side_play_mm=play)
    report["overall_mm"] = dict(depth=round(d["drawer_len"] + d["sleeve_len"] - d["drawer_body_len"], 1),
                                width=round(d["sleeve_w"] + d["pad_h"] + d["grid_h"], 1),
                                height=round(d["sleeve_h"] + d["pad_h"] + d["grid_h"], 1))

    out = a.out
    os.makedirs(out, exist_ok=True)
    to_trimesh(drawer).export(os.path.join(out, "drawer_x4.stl"))   # prints floor-down as exported
    # housing prints standing on its closed back, openings facing up
    h_print = housing.rotate((0, -90, 0))
    b = np.array(h_print.bounding_box())
    to_trimesh(h_print.translate((-b[0], -b[1], -b[2]))).export(os.path.join(out, "housing.stl"))
    asm = housing
    for k, dr in enumerate(drawers):
        asm += dr.translate((-60 if k == a.bays - 1 else 0, 0, 0))
    to_trimesh(asm).export(os.path.join(out, "assembly_preview.stl"))
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
