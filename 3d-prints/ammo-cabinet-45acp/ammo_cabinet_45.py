#!/usr/bin/env python3
"""Easton Made .45 ACP ammo cabinet: one housing, four 50-round drawers (200 rounds).

Each drawer is a tray with a 5 x 10 grid of cartridge sockets and a flat
front plate engraved .45 ACP. The housing is printed as one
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
    pt = a.plate_t
    tx0 = 0.0                # drawer body starts at the housing front; its face sits in front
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
    # Lightened socket block (prints floor-down, no supports):
    #  core 1: round cores between every four sockets
    #  core 2: everything between the sockets is cored, leaving each socket a tube with a
    #          core_wall thick wall; cores are open at the bottom and capped 1.2 mm under the
    #          top so nothing shows from above
    #  push holes: a hole through the floor under each socket (push a round up from below);
    #          the case head still sits on a ring ledge
    cap_z = tz0 + floor_t + grid_h - 1.2
    if a.core == 1:
        rc_ = (P / np.sqrt(2) - hole_d / 2) - a.core_wall
        cores = [zcyl(rc_, tx0 + wall_t + (i + 1) * P, ty0 + wall_t + (j + 1) * P, tz0 - 1, cap_z)
                 for i in range(a.cols - 1) for j in range(a.rows - 1)]
        tray -= Manifold.batch_boolean(cores, OpType.Add)
    elif a.core == 2:
        cs = CrossSection.square((tl - 2 * wall_t, tw - 2 * wall_t)).translate((tx0 + wall_t, ty0 + wall_t))
        for i in range(a.cols):
            for j in range(a.rows):
                cs -= CrossSection.circle(hole_d / 2 + a.core_wall, SEG).translate(
                    (tx0 + wall_t + P / 2 + i * P, ty0 + wall_t + P / 2 + j * P))
        # skip slivers too thin to print
        cs = cs.offset(-0.6, quality=SEG).offset(0.6, quality=SEG)
        tray -= cs.extrude(cap_z - tz0 + 1).translate((0, 0, tz0 - 1))
    elif a.core == 3:
        # open tray: no socket block. A floor with a shallow seat under each round, and a
        # free-standing star-shaped post at every point where four rounds meet. Each round is
        # held by the posts around it (and the walls at the edges).
        tray -= box(tx0 + wall_t, ty0 + wall_t, tz0 + floor_t, tx0 + tl - wall_t, ty0 + tw - wall_t, tz0 + th + 1)
        posts = []
        for i in range(a.cols - 1):
            for j in range(a.rows - 1):
                px_, py_ = tx0 + wall_t + (i + 1) * P, ty0 + wall_t + (j + 1) * P
                cs = CrossSection.circle(a.post_r, SEG).translate((px_, py_))
                for di in (-0.5, 0.5):
                    for dj in (-0.5, 0.5):
                        cs -= CrossSection.circle(hole_d / 2, SEG).translate((px_ + di * P, py_ + dj * P))
                posts.append(cs)
        pc = posts[0]
        for q in posts[1:]:
            pc += q
        post_h = grid_h
        tray += pc.extrude(post_h - 0.6 + 0.01).translate((0, 0, tz0 + floor_t - 0.01))
        tray += pc.offset(-0.45, quality=SEG).extrude(0.6).translate((0, 0, tz0 + floor_t + post_h - 0.6))
        seats = [zcyl(hole_d / 2, tx0 + wall_t + P / 2 + i * P, ty0 + wall_t + P / 2 + j * P,
                      tz0 + floor_t - a.seat_depth, tz0 + floor_t + 0.5)
                 for i in range(a.cols) for j in range(a.rows)]
        tray -= Manifold.batch_boolean(seats, OpType.Add)
    if a.push_hole > 0:
        ph = [zcyl(a.push_hole / 2, tx0 + wall_t + P / 2 + i * P, ty0 + wall_t + P / 2 + j * P, tz0 - 1, tz0 + floor_t + 0.5)
              for i in range(a.cols) for j in range(a.rows)]
        tray -= Manifold.batch_boolean(ph, OpType.Add)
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
    # Only one shelf, in the middle. Elsewhere drawers sit a small gap apart and hang on
    # side rails that run in grooves in the housing walls.
    gap = a.drawer_gap
    mid = a.bays // 2
    bay_z = []                                 # drawer offsets (z of each bay floor minus sw)
    z = 0.0
    for k in range(a.bays):
        bay_z.append(z)
        z += bay_h + (a.shelf_t if k == mid - 1 else gap)
    bp = bay_h + gap                           # face pitch between neighbouring drawers
    sh = 2 * sw + bay_z[-1] + bay_h
    sleeve = rbox(0, 0, 0, sl, swd, sh, 1.2)
    sleeve -= box(-1, sw, sw, sl - sw, swd - sw, sw + bay_z[mid - 1] + bay_h)        # lower pair
    sleeve -= box(-1, sw, sw + bay_z[mid], sl - sw, swd - sw, sh - sw)               # upper pair

    # slide rails: beveled groove in each side wall per drawer, matching rail on the drawer
    g_d, g_wo, g_wi = a.rail_depth, a.rail_w_outer, a.rail_w_inner
    rail_zc = tz0 + a.rail_z                   # rail height on the drawer side wall
    def rail_prism(yw, s_, w_out, w_in, depth, x0, x1, zc):
        # trapezoid in (y, z): w_out wide at the wall face y=yw, w_in wide at depth (toward s_)
        pts = [[yw, zc - w_out / 2], [yw + s_ * depth, zc - w_in / 2], [yw + s_ * depth, zc + w_in / 2], [yw, zc + w_out / 2]]
        pts = np.array(pts, dtype=float)
        x_, y_ = pts[:, 0], pts[:, 1]
        if np.dot(x_, np.roll(y_, -1)) - np.dot(y_, np.roll(x_, -1)) < 0:
            pts = pts[::-1]
        m = CrossSection([pts]).extrude(x1 - x0)
        return m.transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]).translate((x0, 0, 0))
    grooves = []
    for k in range(a.bays):
        zc = rail_zc + bay_z[k]
        grooves.append(rail_prism(sw + 0.01, -1, g_wo, g_wi, g_d + 0.01, -1, sl - sw - 0.01, zc))
        grooves.append(rail_prism(swd - sw - 0.01, 1, g_wo, g_wi, g_d + 0.01, -1, sl - sw - 0.01, zc))
    sleeve -= Manifold.batch_boolean(grooves, OpType.Add)
    # drawer rails: same profile, 0.2 mm smaller all round, reaching across the side clearance
    rc = a.rail_clear
    for yw, s_ in ((ty0 + 0.5, -1), (ty0 + tw - 0.5, 1)):
        reach = 0.5 + c + g_d - rc
        w_out = g_wo - 2 * rc + 2 * (0.5 + c) * (g_wo - g_wi) / (2 * g_d)   # keep the bevel line
        w_in = g_wi - 2 * rc
        tray += rail_prism(yw, s_, w_out, w_in, reach, 1.0, tl - 1.0, rail_zc)

    # catch: the thumb notch splits the front of each side wall into two short flexible
    # fingers (above and below the notch). Small bumps on the drawer sides, just behind the
    # face, push those fingers apart and snap into dimples in them when the drawer is shut.
    bump_r = 1.3
    bump_reach = c + a.detent_interf           # how far the bump stands off the drawer side
    catch_dz = a.notch_r + 4.0                 # above/below the notch centre
    bump_x = 2.5
    bumps, dimples = [], []
    for yw, s_ in ((ty0, -1), (ty0 + tw, 1)):
        yc = yw + s_ * (bump_reach - bump_r)
        for dz in (-catch_dz, catch_dz):
            zc = tz0 + (bay_h) / 2 + dz - 0.0
            b = Manifold.sphere(bump_r, SEG).translate((bump_x, yc, zc))
            bumps.append(b)
            for k in range(a.bays):
                dimples.append(Manifold.sphere(bump_r + 0.25, SEG).translate((bump_x, yc, zc + bay_z[k])))
    sleeve -= Manifold.batch_boolean(dimples, OpType.Add)

    notch_r = a.notch_r
    # ---- stacking (both ways)
    # Bottom: four raised rectangles (rect_x by rect_y) whose sides bevel inward toward the tip.
    # Top: a rim with matching beveled rectangular pockets.
    # Left (+Y) side: raised rectangles; right (-Y) side: rim with matching pockets.
    # Pads of one cabinet drop into the windows of the next, so stacked or
    # side-by-side cabinets can't slide around.
    pad, ph_, ch_ = a.pad, a.pad_h, 1.0          # side square size, height, top chamfer
    fh = a.pad_h + 0.3                           # grid height (= gap between cabinets)
    c_ = a.stack_clear
    win = pad + 2 * c_                           # side window size
    n_cols = 4
    xa, xb = 14.0, sl - 2.0
    col_x = [xa + (xb - xa) / n_cols * (i + 0.5) for i in range(n_cols)]
    side_z = [sw + bay_z[k] + bay_h / 2 for k in range(a.bays)]
    rx, ry, tb = a.rect_x, a.rect_y, a.rect_taper
    top_x = [sl / 4, 3 * sl / 4]
    top_y = [swd / 2 - ry / 2 - 7.0, swd / 2 + ry / 2 + 7.0]

    def sq(cu, cv, size, r=1.0):
        return rrect_cs(cu - size / 2, cv - size / 2, cu + size / 2, cv + size / 2, r)

    def rect(cu, cv, hu, hv, r=1.0):
        return rrect_cs(cu - hu, cv - hv, cu + hu, cv + hv, r)

    def pad_solid(cu, cv):
        base = sq(cu, cv, pad).extrude(ph_ - ch_ + 0.2).translate((0, 0, -0.2))
        top = Manifold.batch_hull([sq(cu, cv, pad).extrude(0.01).translate((0, 0, ph_ - ch_ - 0.01)),
                                   sq(cu, cv, pad - 2 * ch_, 0.5).extrude(0.01).translate((0, 0, ph_ - 0.01))])
        return base + top

    slope = tb / ph_                             # inward bevel per mm of height

    def rect_pad(cu, cv, lu=None):
        hu, hv = (lu or rx) / 2, ry / 2
        return Manifold.batch_hull([
            rect(cu, cv, hu + 0.2 * slope, hv + 0.2 * slope).extrude(0.01).translate((0, 0, -0.2)),
            rect(cu, cv, hu - tb, hv - tb, 0.6).extrude(0.01).translate((0, 0, ph_ - 0.01))])

    def rect_window(cu, cv, lu=None):
        # w is measured from the housing face; the outer face of the grid is at w = fh.
        hu, hv = (lu or rx) / 2, ry / 2
        def at(w):
            d = c_ - slope * (fh - w)
            return rect(cu, cv, hu + d, hv + d, 0.6).extrude(0.01).translate((0, 0, w))
        return Manifold.batch_hull([at(-0.3), at(fh + 0.3)])

    # sides: one row per drawer, lined up with the top/bottom columns: a full rectangle
    # under the back column and a small square (ry x ry) centred under the front column,
    # which keeps it clear of the thumb notch.
    side_cols = [(top_x[1], rx), (top_x[0], ry)]
    xs0 = top_x[0] - ry / 2
    side_rects = [(x, z, lu) for x, lu in side_cols for z in side_z]

    # local (u, v, w) -> world; w is the height off the face
    to_top = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, sh]]
    to_bot = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, 0]]
    to_pos_y = [[1, 0, 0, 0], [0, 0, 1, swd], [0, 1, 0, 0]]
    to_neg_y = [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]]

    pads_top = Manifold.batch_boolean([rect_pad(x, y) for x in top_x for y in top_y], OpType.Add)
    pads_side = Manifold.batch_boolean([rect_pad(x, z, lu) for x, z, lu in side_rects], OpType.Add)
    sleeve += pads_top.transform(to_bot) + pads_side.transform(to_pos_y)

    def grid(u0, v0, u1, v1, centres):
        cs = rrect_cs(u0, v0, u1, v1, 1.2)
        for cu, cv in centres:
            cs -= sq(cu, cv, win, 1.2)
        return cs.extrude(fh + 0.2).translate((0, 0, -0.2))

    bot = rrect_cs(0, 0, sl, swd, 1.2).extrude(fh + 0.2).translate((0, 0, -0.2))
    bot -= Manifold.batch_boolean([rect_window(x, y) for x in top_x for y in top_y], OpType.Add)
    sleeve += bot.transform(to_top)
    rgt = rrect_cs(notch_r + 4.0, 0, sl, sh, 1.2).extrude(fh + 0.2).translate((0, 0, -0.2))
    rgt -= Manifold.batch_boolean([rect_window(x, z, lu) for x, z, lu in side_rects], OpType.Add)
    sleeve += rgt.transform(to_neg_y)


    # thumb notches: a half-round cut in both side walls at the mouth of every bay
    for k in range(a.bays):
        zc = sw + bay_z[k] + bay_h / 2
        for y0_, y1_ in ((-2, sw + 0.01), (swd - sw - 0.01, swd + 2)):
            cyl = Manifold.cylinder(y1_ - y0_, notch_r, quality=SEG).rotate((-90, 0, 0)).translate((0, y0_, zc))
            sleeve -= cyl

    # branding engraved in the strip between the top pockets
    top_txt = text_cs("EASTON MADE  \u00b7  .45 ACP  \u00b7  200 RDS", 5.0).extrude(1.0).translate((sl / 2, swd / 2, sh + fh - 0.6))
    sleeve -= top_txt

    # ---- drawer face: covers the whole front of its section, so the closed drawers ARE the
    # front of the cabinet. Front top edge has a large bevel, bottom edge a small one.
    def make_drawer(et=0.0, eb=0.0):
        # et / eb: extra inset of the recessed panel where the cabinet bevel crosses the face
        zb, zt = tz0, tz0 + bp - 0.3                  # 0.3 mm gap to the next drawer face
        ct, cb = a.bevel_top, a.bevel_bottom
        prof = CrossSection([np.array([[0.0, zb], [0.0, zt], [-pt + ct, zt], [-pt, zt - ct],
                                       [-pt, zb + cb], [-pt + cb, zb]], dtype=float)])
        plate = prof.extrude(swd).transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])   # (x, z, y) -> (x, y, z)
        plate += Manifold.batch_boolean(bumps, OpType.Add)
        plate += rbox(-0.5, ty0, tz0, 0.5, ty0 + tw, tz0 + th, 0.5)   # ties the face to the drawer body
        # full-height side posts just behind the face carry the upper catch bumps
        post_top = tz0 + bay_h - c
        for y0_ in (ty0, ty0 + tw - wall_t):
            plate += box(-0.5, y0_, tz0, 6.0, y0_ + wall_t, post_top)
        xf = -pt
        gz = (zb + cb + zt - ct) / 2
        lip_out = pt
        # recessed panel: inset from the face edges, 2 mm deep, walls beveled inward at 45 degrees
        rd, rv, rs = a.recess_depth, a.recess_inset_v, a.recess_inset_side
        outer = rrect_cs(rs, zb + rv + eb, swd - rs, zt - rv - et, 1.0)
        inner = outer.offset(-rd, quality=SEG)
        def yz_sheet(cs, x):    # cross-section in (y, z) placed as a thin slab at x
            return cs.extrude(0.01).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]).translate((x, 0, 0))
        recess = Manifold.batch_hull([yz_sheet(outer, xf - 0.01), yz_sheet(inner, xf + rd - 0.01)])
        recess += outer.extrude(1.0).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]).translate((xf - 1.0, 0, 0))
        plate -= recess
        panel_h = (zt - rv - et) - (zb + rv + eb)
        # ".45 ACP" on the panel floor, letters a.label_h tall
        lab = text_cs(".45 ACP", 10.0)
        lx0, ly0, lx1, ly1 = np.ravel(lab.bounds())
        size = 10.0 * a.label_h / (ly1 - ly0)
        gzp = (zb + rv + eb + zt - rv - et) / 2
        plate -= engrave_on_x_face(".45 ACP", size, xf + rd, swd / 2, gzp, 0.8)
        # drawer = body + plate (overlap 0.5 so they fuse)
        drawer = tray + plate
        return drawer, panel_h, zb, zt, ct, cb, gz, lip_out

    drawer, panel_h, zb, zt, ct, cb, gz, lip_out = make_drawer()
    drawer_top = make_drawer(et=a.cab_bevel_top)[0]
    drawer_bot = make_drawer(eb=a.cab_bevel_bottom)[0]
    return dict(sleeve=sleeve, drawer=drawer, drawer_top=drawer_top, drawer_bot=drawer_bot, bp=bp, tz0=tz0, pt=pt, bay_z=bay_z, side_pitch=swd + fh, up_pitch=sh + fh, dims=dict(side_rects=[[round(x, 2), round(z, 2), round(lu, 2)] for x, z, lu in side_rects],
        sleeve_len=sl, sleeve_w=swd, sleeve_h=sh, pad=pad, pad_h=ph_, grid_h=fh, rect_x=rx, rect_y=ry, rect_taper=tb,
        drawer_len=tl + pt, drawer_body_len=tl, drawer_w=tw, drawer_h=th, plate_t=pt, plate_w=swd, panel_h=panel_h, label_h=a.label_h, bevel_top=ct, bevel_bottom=cb,
        plate_h=zt - zb, catch_dz=catch_dz, bump_reach=bump_reach, bays=a.bays, bay_pitch=bp, bay_z=[round(z, 2) for z in bay_z], bay_h=bay_h, lip_out=lip_out, hole_d=hole_d, pitch=P, socket_depth=grid_h, rounds=a.rows * a.cols,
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
    p.add_argument("--tray-height", type=float, default=16.0, help="drawer side wall height (rounds are held by the sockets)")
    p.add_argument("--rail-z", type=float, default=12.0, help="rail centre above the drawer bottom")
    p.add_argument("--sleeve-wall", type=float, default=2.4)
    p.add_argument("--shelf-t", type=float, default=2.0, help="the one shelf, between drawers 2 and 3")
    p.add_argument("--drawer-gap", type=float, default=0.6, help="space between drawers that share a bay pair")
    p.add_argument("--rail-depth", type=float, default=1.05)
    p.add_argument("--rail-w-outer", type=float, default=7.3, help="groove width at the wall face")
    p.add_argument("--rail-w-inner", type=float, default=5.7, help="groove width at the bottom")
    p.add_argument("--rail-clear", type=float, default=0.2)
    p.add_argument("--clear", type=float, default=0.4, help="drawer clearance per side")
    p.add_argument("--back-gap", type=float, default=0.4)
    p.add_argument("--top-gap", type=float, default=1.6, help="space over the bullet tips")
    p.add_argument("--plate-t", type=float, default=5.0)
    p.add_argument("--notch-r", type=float, default=9.0, help="thumb notch radius")
    p.add_argument("--bevel-top", type=float, default=0.0, help="bevel on the top front edge of each drawer face")
    p.add_argument("--cab-bevel-top", type=float, default=6.0, help="45-degree bevel across the top front of the cabinet, measured down the top drawer face")
    p.add_argument("--cab-bevel-bottom", type=float, default=4.0, help="45-degree bevel across the bottom front, measured up the bottom drawer face")
    p.add_argument("--bevel-bottom", type=float, default=0.0, help="bevel on the bottom front edge")
    p.add_argument("--label-h", type=float, default=9.5, help="letter height of .45 ACP on the face")
    p.add_argument("--recess-depth", type=float, default=2.0)
    p.add_argument("--recess-inset-v", type=float, default=3.0, help="recess inset from top and bottom of the face")
    p.add_argument("--recess-inset-side", type=float, default=5.8, help="recess inset from the face sides")
    p.add_argument("--detent-interf", type=float, default=0.3, help="how far the catch bumps squeeze the notch fingers")
    p.add_argument("--pad", type=float, default=24.0, help="stacking square size")
    p.add_argument("--core", type=int, default=3, help="0 solid, 1 round cores, 2 thin-wall tubes, 3 open tray with star posts")
    p.add_argument("--post-r", type=float, default=6.6, help="star post reach from its centre (keeps posts separate)")
    p.add_argument("--seat-depth", type=float, default=0.8, help="shallow round seat in the floor under each round")
    p.add_argument("--push-hole", type=float, default=0.0, help="hole through the floor under each socket (0 = none)")
    p.add_argument("--core-wall", type=float, default=0.9, help="socket tube wall (about 2 lines with a 0.4 nozzle)")
    p.add_argument("--rect-x", type=float, default=51.1, help="top/bottom stacking rectangle length (mm)")
    p.add_argument("--rect-y", type=float, default=23.3, help="top/bottom stacking rectangle width (mm)")
    p.add_argument("--rect-taper", type=float, default=1.5, help="inward bevel of the rectangle sides over its height (mm)")
    p.add_argument("--pad-h", type=float, default=2.5, help="stacking square height")
    p.add_argument("--stack-clear", type=float, default=0.3)
    p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    a = p.parse_args()

    r = build(a)
    housing, drawer, d, bp = r["sleeve"], r["drawer"], r["dims"], r["bp"]
    # one 45-degree bevel runs across the front top edge of the housing and the top drawer face,
    # and a smaller one across the bottom edge and the bottom drawer face
    pt_, nb = r["pt"], a.bays
    zt_top = r["tz0"] + r["bay_z"][-1] + d["plate_h"]           # top edge of the top drawer face
    zb_bot = r["tz0"] + r["bay_z"][0]                           # bottom edge of the bottom drawer face
    # keep z - x <= k_top  and  z + x >= k_bot
    k_top = zt_top - a.cab_bevel_top + pt_
    k_bot = zb_bot + a.cab_bevel_bottom - pt_
    def keep_top(m):
        return m.trim_by_plane((np.sqrt(0.5), 0.0, -np.sqrt(0.5)), -k_top * np.sqrt(0.5))
    def keep_bot(m):
        return m.trim_by_plane((np.sqrt(0.5), 0.0, np.sqrt(0.5)), k_bot * np.sqrt(0.5))
    # the same bevels carry on along the four long edges (front to back), measured from the
    # side walls (y = 0 and y = width) and the top of the pocket rim / the floor of the housing
    h2 = np.sqrt(0.5)
    z_hi = d["sleeve_h"] + d["grid_h"]
    w_ = d["sleeve_w"]
    bt, bb = a.cab_bevel_top, a.cab_bevel_bottom
    def keep_long(m):
        m = m.trim_by_plane((0.0, h2, -h2), -(z_hi - bt) * h2)          # top right:  z - y <= z_hi - bt
        m = m.trim_by_plane((0.0, -h2, -h2), -(z_hi - bt + w_) * h2)    # top left:   z + y <= z_hi - bt + w
        m = m.trim_by_plane((0.0, h2, h2), bb * h2)                     # bottom right: y + z >= bb
        m = m.trim_by_plane((0.0, -h2, h2), (bb - w_) * h2)             # bottom left:  z - y >= bb - w
        return m
    housing = keep_long(keep_bot(keep_top(housing)))
    zt_k, zb_k = r["bay_z"][-1], r["bay_z"][0]
    dtop = keep_long(keep_top(r["drawer_top"].translate((0, 0, zt_k)))).translate((0, 0, -zt_k))
    dbot = keep_long(keep_bot(r["drawer_bot"].translate((0, 0, zb_k)))).translate((0, 0, -zb_k))
    kinds = [dbot] + [drawer] * (nb - 2) + [dtop]
    drawers = [kinds[k].translate((0, 0, z)) for k, z in enumerate(r["bay_z"])]
    report = dict(dims_mm={k: (round(v, 2) if isinstance(v, float) else v) for k, v in d.items()})
    report["parts"] = dict(housing=info(housing), drawer_middle=info(drawer), drawer_top=info(dtop), drawer_bottom=info(dbot))
    report["cabinet_bevel_mm"] = dict(top=a.cab_bevel_top, bottom=a.cab_bevel_bottom)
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
                                    for dx in (0, 0.5, 1.5, 2.5, 4, 10, 80, 160)}
    report["pull_out_overlap_mm3_[housing,other_drawers]"] = slide
    report["note_pull"] = ("Only during the first ~4 mm of pull does the housing value go above 0: that is the four catch "
                           "bumps on the drawer face pushing past the notch fingers (the planned click). After that the "
                           "drawer slides free. Other drawers must always read 0.")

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
    sb["note"] = "Rectangles hold the pair in line front/back and up/down; you separate them by pulling sideways."
    report["side_by_side"] = sb
    report["cabinet_on_cabinet"] = dict(overlap_mm3=round((housing ^ upper).volume(), 3), side_play_mm=play)
    report["overall_mm"] = dict(depth=round(d["sleeve_len"] + d["plate_t"], 1),
                                width=round(d["sleeve_w"] + d["pad_h"] + d["grid_h"], 1),
                                height=round(d["sleeve_h"] + d["pad_h"] + d["grid_h"], 1))

    out = a.out
    os.makedirs(out, exist_ok=True)
    # drawers print floor-down as exported
    to_trimesh(dtop).export(os.path.join(out, "drawer_top.stl"))
    to_trimesh(drawer).export(os.path.join(out, "drawer_middle_x2.stl"))
    to_trimesh(dbot).export(os.path.join(out, "drawer_bottom.stl"))
    # housing prints standing on its closed back, openings facing up
    h_print = housing.rotate((0, -90, 0))
    b = np.array(h_print.bounding_box())
    to_trimesh(h_print.translate((-b[0], -b[1], -b[2]))).export(os.path.join(out, "housing.stl"))
    asm = housing
    for k, dr in enumerate(drawers):
        asm += dr.translate((-60 if k == a.bays - 1 else 0, 0, 0))
    to_trimesh(asm).export(os.path.join(out, "assembly_preview.stl"))
    # ---- fit test: the front 35 mm of one middle bay plus the front of a middle drawer.
    # Checks the rail slide, the click and the face fit before the full print.
    sw_, swd_ = 2.4, d["sleeve_w"]
    zk = r["bay_z"][1]
    za, zb_ = sw_ + zk - 0.3, sw_ + r["bay_z"][2] - 2.0 + 2.0
    cut = 35.0
    coupon_h = housing ^ Manifold.cube((cut + 1, swd_ + 10, zb_ - za)).translate((-1, -5, za))
    coupon_h += Manifold.cube((cut, swd_, 2.4)).translate((0, 0, za - 2.4))
    coupon_d = drawers[1] ^ Manifold.cube((cut + 6, swd_ + 2, 60)).translate((-6, -1, za - 5))
    report["fit_test"] = dict(overlap_mm3=round((coupon_h ^ coupon_d).volume(), 3),
                              pull_overlap_2p5mm=round((coupon_h ^ coupon_d.translate((-2.5, 0, 0))).volume(), 2),
                              housing_cm3=round(coupon_h.volume() / 1000, 1), drawer_cm3=round(coupon_d.volume() / 1000, 1))
    ch_ = coupon_h.rotate((0, -90, 0)); cb_ = np.array(ch_.bounding_box())
    ch_ = ch_.translate((-cb_[0], -cb_[1], -cb_[2]))
    cd_ = coupon_d; db_ = np.array(cd_.bounding_box()); cd_ = cd_.translate((-db_[0], -db_[1], -db_[2]))
    hx = ch_.bounding_box()[3]
    fit = ch_ + cd_.translate((hx + 8, 0, 0))
    to_trimesh(fit).export(os.path.join(out, "fit_test.stl"))

    # ---- build plates for a 256 x 256 mm bed (Bambu P1S / P1P / X1 / P2S)
    def at_origin(m):
        bb = np.array(m.bounding_box()); return m.translate((-bb[0], -bb[1], -bb[2]))
    hp = at_origin(h_print)
    hb = hp.bounding_box()
    dt_r, dm_r, db_r = (at_origin(m.rotate((0, 0, 90))) for m in (dtop, drawer, dbot))
    dwx, dwy = dt_r.bounding_box()[3], dt_r.bounding_box()[4]
    m0, g = 5.0, 6.0
    plate1 = [("housing", hp.translate((m0, m0, 0))),
              ("drawer_top", dt_r.translate((m0, m0 + hb[4] + g, 0))),
              ("drawer_bottom", db_r.translate((m0 + dwx + g, m0 + hb[4] + g, 0)))]
    plate2 = [("drawer_middle_1", dm_r.translate((m0, m0, 0))),
              ("drawer_middle_2", dm_r.translate((m0 + dwx + g, m0, 0)))]
    plates = {}
    for name, items in (("plate1_housing_top_bottom", plate1), ("plate2_middle_drawers", plate2)):
        allm = Manifold.batch_boolean([m for _, m in items], OpType.Add)
        bb = allm.bounding_box()
        plates[name] = dict(size_mm=[round(bb[3] + m0, 1), round(bb[4] + m0, 1), round(bb[5], 1)],
                            fits_256=bool(bb[3] + m0 <= 256 and bb[4] + m0 <= 256 and bb[5] <= 256),
                            parts=[n for n, _ in items])
        to_trimesh(allm).export(os.path.join(out, name + ".stl"))
        try:
            import trimesh as _t
            sc = _t.Scene()
            for n, m in items:
                sc.add_geometry(to_trimesh(m), node_name=n, geom_name=n)
            sc.export(os.path.join(out, name + ".3mf"))
        except Exception as e:      # 3MF export needs lxml/networkx; the STL is always written
            plates[name]["3mf_error"] = str(e)
    report["plates"] = plates

    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
