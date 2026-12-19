#!/usr/bin/env python3
"""Easton Made ammo can: a printable box in the style of the military M2A1 can.

Generates four STL parts (body, lid, handle, hinge pin), an assembly preview,
and reports volumes plus a lid-swing interference check.

    python3 ammo_box.py --length 280 --width 150 --height 180 --text1 "CAL .50"

Needs: pip install manifold3d trimesh matplotlib numpy
Units are mm. Axes: X = length, Y = width (front face at y=0), Z = up.
"""
import argparse
import json
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

SEG = 64  # circle segments


def rrect(w, d, r, inset=0.0):
    """Rounded rectangle in XY with lower-left corner at (0,0), shrunk by inset."""
    r = max(r, 0.01)
    base = CrossSection.square((w - 2 * r, d - 2 * r)).translate((r, r))
    return base.offset(r - inset, quality=SEG)


def box_from(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def xcyl(r, x0, x1, y, z):
    """Cylinder along X."""
    return Manifold.cylinder(x1 - x0, r, quality=SEG).rotate((0, 90, 0)).translate((x0, y, z))


def yz_prism(pts, x0, x1):
    """Extrude a polygon given in (y, z) along X from x0 to x1."""
    m = CrossSection(np.array(pts, dtype=float)).extrude(x1 - x0)
    m = m.transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    return m.translate((x0, 0, 0))


def text_front(text, size, cx, cz, depth, font="DejaVu Sans", weight="bold"):
    """Raised text on the front (y=0) face, standing proud in -Y by `depth`."""
    tp = TextPath((0, 0), text, size=size, prop=FontProperties(family=font, weight=weight))
    polys = [p for p in tp.to_polygons() if len(p) >= 3]
    cs = CrossSection.even_odd(polys)
    x0, y0, x1, y1 = np.ravel(cs.bounds())
    cs = cs.translate((cx - (x0 + x1) / 2, cz - (y0 + y1) / 2))
    m = cs.extrude(depth + 0.3)  # 0.3 sunk into the wall
    # (x, y, z_extrude) -> (x, -z_extrude, y)
    m = m.transform([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]])
    return m.translate((0, 0.3, 0))


def text_top(text, size, cx, cy, z_top, depth, font="DejaVu Sans", weight="bold"):
    """Text cutter for engraving into a top (XY) face, reading from the front."""
    tp = TextPath((0, 0), text, size=size, prop=FontProperties(family=font, weight=weight))
    cs = CrossSection.even_odd([p for p in tp.to_polygons() if len(p) >= 3])
    x0, y0, x1, y1 = np.ravel(cs.bounds())
    cs = cs.translate((cx - (x0 + x1) / 2, cy - (y0 + y1) / 2))
    return cs.extrude(depth + 1).translate((0, 0, z_top - depth))


def build(a):
    L, W, H = a.length, a.width, a.height
    t, r, c = a.wall, a.corner, a.clearance
    lip_h, lip_t = 10.0, 2.0
    seam = H - lip_h                      # top of the main body wall, where the lid meets it
    lid_bot = seam + 0.3
    lid_top = H + a.lid_headroom + t      # outer top of the lid
    parts = {}

    # ---------------- body ----------------
    outer = rrect(L, W, r)
    body = box_from(outer, 0, seam)
    lip_out = t + c                       # lip outer face inset from the body's outer face
    lip_in = lip_out + lip_t
    body += box_from(rrect(L, W, r, lip_out), seam - 1, H - 1.5)
    # chamfered top edge of the lip so the lid front clears it while swinging open
    body += Manifold.batch_hull([
        box_from(rrect(L, W, r, lip_out), H - 1.5, H - 1.49),
        box_from(rrect(L, W, r, lip_out + 1.2), H - 0.01, H),
    ])
    # hollow: straight cavity, then a 45 degree shoulder up to the narrower lip opening
    shoulder = lip_in - t
    body -= box_from(rrect(L, W, r, t), t, seam - shoulder)
    body -= Manifold.batch_hull([
        box_from(rrect(L, W, r, t), seam - shoulder - 0.01, seam - shoulder),
        box_from(rrect(L, W, r, lip_in), seam - 0.01, seam),
    ])
    body -= box_from(rrect(L, W, r, lip_in), seam - 0.01, H + 1)

    # base reinforcing strip
    body += box_from(rrect(L, W, r).offset(1.2, quality=SEG), 0, 8) - box_from(outer, -1, 9)
    # raised end panels
    pz0, pz1 = 18, seam - 15
    for x0 in (-1.0, L - 0.3):
        body += Manifold.cube((1.3, W - 24, pz1 - pz0)).translate((x0, 12, pz0))
    # front lettering
    body += text_front(a.text1, a.text1_size, L / 2, seam * 0.55, 0.8)
    body += text_front(a.text2, a.text2_size, L / 2, seam * 0.55 - a.text1_size - 4, 0.8)

    # ---------------- hinge layout ----------------
    hy, hz, kr = W + 5.5, seam, 5.0       # hinge axis and knuckle radius
    pin_r, hole_r = 1.5, 1.75
    hinge_len = min(164.0, L - 36)
    gap = 0.5
    seg_len = (hinge_len - 4 * gap) / 5
    hx0 = (L - hinge_len) / 2
    segs = [(hx0 + i * (seg_len + gap), hx0 + i * (seg_len + gap) + seg_len) for i in range(5)]

    for i in (0, 2, 4):                   # body knuckles, web runs down the back wall at 45 deg
        x0, x1 = segs[i]
        body += Manifold.batch_hull([
            xcyl(kr, x0, x1, hy, hz),
            Manifold.cube((x1 - x0, 1, 14)).translate((x0, W - 1, hz - 14)),
        ])
        body -= xcyl(hole_r, x0 - 1, x1 + 1, hy, hz)
    for i in (1, 3):                      # keep the body clear of the lid knuckles' swing
        x0, x1 = segs[i]
        body -= xcyl(kr + 0.6, x0 - gap + 0.01, x1 + gap - 0.01, hy, hz)

    # latch catch: ramp on the body front, sloped on top, flat undercut below
    lw = 30.0
    lx0 = L / 2 - lw / 2
    catch_z = seam - 12
    body += yz_prism([(0.2, catch_z + 5), (0.2, catch_z), (-1.5, catch_z)], lx0 + 3, lx0 + lw - 3)
    parts["body"] = body

    # ---------------- lid ----------------
    lid = box_from(outer, lid_bot, lid_top)
    lid -= box_from(rrect(L, W, r, t), lid_bot - 1, lid_top - t)
    # decorative frame groove in the top face (the top prints face down, so it stays flat)
    lid -= box_from(rrect(L, W, r, 6), lid_top - 0.6, lid_top + 1) - box_from(rrect(L, W, r, 8), lid_top - 1, lid_top + 2)

    for i in (1, 3):                      # lid knuckles, web runs up the back wall
        x0, x1 = segs[i]
        lid += Manifold.batch_hull([
            xcyl(kr, x0, x1, hy, hz),
            Manifold.cube((x1 - x0, 1, 12)).translate((x0, W - 1, lid_bot + 0.5)),
        ])
        lid -= xcyl(hole_r, x0 - 1, x1 + 1, hy, hz)
    for i in (0, 2, 4):                   # notch the lid where the body knuckles sit
        x0, x1 = segs[i]
        lid -= xcyl(kr + 3.3, x0 - gap + 0.01, x1 + gap - 0.01, hy, hz)

    # latch tab: flexible plate hanging down the front, hook at the bottom, pull lip
    tab_t = 2.0
    ti = -1.5 - c                         # tab inner face (clears the catch tip)
    to = ti - tab_t
    tab_bot = catch_z - 4.0
    lid += Manifold.cube((lw, -to, 7)).translate((lx0, to, lid_bot))          # root block on lid wall
    lid += Manifold.cube((lw, tab_t, lid_bot - tab_bot + 0.5)).translate((lx0, to, tab_bot))
    hook_top = catch_z - c
    lid += yz_prism([(ti - 0.5, tab_bot), (-c, tab_bot + 1.5), (-c, hook_top), (ti - 0.5, hook_top)],
                    lx0, lx0 + lw)
    lid += Manifold.cube((lw, 3, 2)).translate((lx0, to - 3, tab_bot))       # pull lip

    # engraved name on the lid top, between the handle mounts and behind the folded grip
    if a.lid_text:
        lid -= text_top(a.lid_text.upper(), a.lid_text_size, L / 2, W * 0.6, lid_top, 0.8)

    # handle mounts: separate parts that press (and glue) into two holes each in the lid top
    m_w, m_d, m_h = 10.0, 14.0, 11.0
    peg_r, mhole_r = 2.5, 2.75
    piv_y = W / 2
    piv_z = lid_top + 6.0                 # handle pivot height
    mx = [L * 0.175 - m_w / 2, L * 0.825 - m_w / 2]
    mount_pegs = [(m_w / 2, m_d / 2 - 3.5), (m_w / 2, m_d / 2 + 3.5)]
    mounts = []
    for x0 in mx:
        mt = Manifold.cube((m_w, m_d, m_h)).translate((x0, piv_y - m_d / 2, lid_top))
        mt -= xcyl(mhole_r, x0 - 1, x0 + m_w + 1, piv_y, piv_z)
        for px, py in mount_pegs:
            mt += Manifold.cylinder(t - 0.2 + 0.01, 2.0, quality=SEG).translate(
                (x0 + px, piv_y - m_d / 2 + py, lid_top - t + 0.2))
            lid -= Manifold.cylinder(t + 2, 2.15, quality=SEG).translate(
                (x0 + px, piv_y - m_d / 2 + py, lid_top - t - 1))
        mounts.append(mt)
    # keep everything on the lid clear of the body's outer walls below the seam
    lid -= box_from(rrect(L, W, r).offset(c - 0.02, quality=SEG), -1, seam + 0.01)
    parts["lid"] = lid
    parts["mount"] = mounts[0]
    parts["mount_r"] = mounts[1]

    # ---------------- handle (assembled position, folded flat toward the front) ----------------
    arm_w, arm_h = 4.0, 5.0
    hz0 = piv_z - arm_h / 2
    ax_l = mx[0] - 0.4 - arm_w
    ax_r = mx[1] + m_w + 0.4
    reach = W / 2 - 20                    # pivot to grip centre
    handle = Manifold()
    for x0 in (ax_l, ax_r):
        boss = xcyl(5.5, x0, x0 + arm_w, piv_y, piv_z)
        boss = boss ^ Manifold.cube((arm_w + 2, 20, arm_h)).translate((x0 - 1, piv_y - 10, hz0))
        handle += Manifold.batch_hull([boss, Manifold.cube((arm_w, 1, arm_h)).translate((x0, piv_y - reach, hz0))])
    grip = Manifold.cube((ax_r + arm_w - ax_l, 10, arm_h)).translate((ax_l, piv_y - reach - 10, hz0))
    for k in range(9):                    # finger ridges
        gx = L / 2 - 40 + k * 10
        grip += Manifold.cube((3, 10, 1.2)).translate((gx - 1.5, piv_y - reach - 10, hz0 + arm_h - 0.01))
    handle += grip
    handle += xcyl(peg_r, ax_l + arm_w - 0.01, mx[0] + m_w - 1.5, piv_y, piv_z)
    handle += xcyl(peg_r, mx[1] + 1.5, ax_r + 0.01, piv_y, piv_z)
    parts["handle"] = handle

    # ---------------- hinge pin ----------------
    pin = xcyl(pin_r, hx0 - 1, hx0 + hinge_len + 1, hy, hz)
    parts["pin"] = pin

    geo = dict(hinge_axis=(hy, hz), lid_top=lid_top, segs=segs, handle_pivot=(piv_y, piv_z))
    return parts, geo


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def rot_about_x(m, deg, y, z):
    return m.translate((0, -y, -z)).rotate((deg, 0, 0)).translate((0, y, z))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--length", type=float, default=200)
    p.add_argument("--width", type=float, default=100)
    p.add_argument("--height", type=float, default=130, help="body height including the 10 mm lip")
    p.add_argument("--wall", type=float, default=2.4)
    p.add_argument("--corner", type=float, default=4)
    p.add_argument("--clearance", type=float, default=0.35)
    p.add_argument("--lid-headroom", type=float, default=12.6)
    p.add_argument("--text1", default="AMMUNITION")
    p.add_argument("--text2", default="HANDLE WITH CARE")
    p.add_argument("--lid-text", default="VELASCO", help="engraved on the lid top (empty for none)")
    p.add_argument("--lid-text-size", type=float, default=18)
    p.add_argument("--text1-size", type=float, default=16)
    p.add_argument("--text2-size", type=float, default=9)
    p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    a = p.parse_args()

    parts, geo = build(a)
    hy, hz = geo["hinge_axis"]
    report = {}

    # interference: closed, and lid (+handle) swung open in steps
    lid_asm = parts["lid"] + parts["handle"] + parts["mount"] + parts["mount_r"]
    clash = {}
    for deg in range(0, 121, 5):
        v = (rot_about_x(lid_asm, -deg, hy, hz) ^ parts["body"]).volume()
        clash[deg] = round(v, 3)
    report["lid_body_overlap_mm3_by_open_angle"] = clash
    mounts = parts["mount"] + parts["mount_r"]
    report["mount_lid_overlap_mm3"] = round((mounts ^ parts["lid"]).volume(), 3)
    # handle swinging up from folded-flat to carry position and over
    py, pz = geo["handle_pivot"]
    report["handle_overlap_mm3_by_lift_angle"] = {
        deg: round((rot_about_x(parts["handle"], -deg, py, pz) ^ (parts["lid"] + mounts)).volume(), 3)
        for deg in range(0, 181, 10)}
    report["pin_knuckle_overlap_mm3"] = round((parts["pin"] ^ (parts["body"] + parts["lid"])).volume(), 3)

    # print orientations
    lid_print = parts["lid"].rotate((180, 0, 0))
    handle_print = parts["handle"]
    pin_print = parts["pin"].rotate((0, 0, 0))
    mount_print = parts["mount"].rotate((180, 0, 0))   # top face down, pegs up
    out = {"body": parts["body"], "lid": lid_print, "handle": handle_print, "pin": pin_print,
           "handle_mount_x2": mount_print}

    report["parts"] = {}
    for name, m in out.items():
        bb = m.bounding_box()
        m = m.translate((-bb[0], -bb[1], -bb[2]))
        tm = to_trimesh(m)
        tm.export(os.path.join(a.out, f"{name}.stl"))
        bb = m.bounding_box()
        report["parts"][name] = dict(
            volume_cm3=round(m.volume() / 1000, 1),
            size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
            watertight=bool(tm.is_watertight), genus=m.genus())

    asm = parts["body"] + parts["lid"] + parts["handle"] + parts["pin"] + mounts
    to_trimesh(asm).export(os.path.join(a.out, "assembly_preview.stl"))
    bb = asm.bounding_box()
    report["assembled_size_mm"] = [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]
    with open(os.path.join(a.out, "report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
