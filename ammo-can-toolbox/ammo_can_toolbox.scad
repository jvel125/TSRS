// ============================================================
//  Olive-Drab Ammo Can Style Tool Box  -  3D printable, parametric
//  OpenSCAD 2021.01+
//
//  Set INTERIOR size to fit your tool, pick a `part`, render (F6),
//  export STL. Units: mm.
//
//  Parts: "assembly" (preview), "body", "lid", "handle", "bracket" (x2),
//         "latch", "tray", "gasket" (print in TPU), "plate" (all laid out)
// ============================================================

use <fonts/AllertaStencil-Regular.ttf>

/* [Part] */
part        = "assembly"; // [assembly, body, lid, handle, bracket, latch, tray, gasket, plate]
open_angle  = 0;          // assembly only: lid opening angle (0..110)

/* [Interior - size this to your tool] */
in_l = 220;   // usable interior length (X), measured at the opening
in_w = 110;   // usable interior width  (Y), measured at the opening
in_h = 140;   // usable interior depth  (floor to top of opening)

/* [Stencil markings] */
label1 = "TOOL KIT";
label2 = "TSRS";
label3 = "LOT 12-26";
font   = "Allerta Stencil";

/* [Options] */
use_tray = true;   // lift-out top tray on internal ledges
tray_h   = 40;     // tray height
tray_cells = 3;    // compartments per side of the centre divider

/* [Construction] */
wall     = 2.4;    // body wall
floor_t  = 2.4;    // body floor
r        = 6;      // outside corner radius
lid_wall = 2.4;
top_t    = 3.6;    // lid top (thick enough for gasket groove)
clr      = 0.4;    // fit clearance lid<->neck
neck_h   = 12;     // height of the neck the lid slides over
pin_d    = 1.75;   // hinge pin: 1.75 mm filament (or 2 mm steel rod -> 2.0)
m3       = 3.3;    // hole for M3 bolts (handle + latch pivots)
$fn = 48;

// ---------------- derived ----------------
step     = lid_wall + clr;
L        = in_l + 2*(wall + step);       // outside length
W        = in_w + 2*(wall + step);       // outside width
body_h   = floor_t + in_h;
shoulder = body_h - neck_h;              // where the lid skirt lands
lid_h    = neck_h + 1 + top_t;           // 1 mm gasket gap above the neck
gw       = wall + 1.6;                   // gasket groove width
gd       = 1.8;                          // gasket groove depth

// hinge (back, +Y)
kr   = 4.2;                // knuckle radius
hy   = W/2 + 4.8;          // hinge axis Y
hz   = shoulder;           // hinge axis Z (global) / 0 in lid coords
hn   = 7;                  // knuckle count (odd -> body owns both ends)
hgap = 0.6;
hl   = L - 2*(r + 6);
hsl  = (hl - (hn-1)*hgap)/hn;

// latch (front, -Y)
latch_w = 24;
lug_t   = 5;
lpy     = -W/2 - 5;        // latch pivot Y
lpz_l   = lid_h - 5;       // latch pivot Z in lid coords
latch_len = lid_h - 5 + 16;// pivot to bottom of hook
catch_b = shoulder - 11.8; // underside of body catch

// handle (lid top)
gl     = min(120, L - 80); // grip length
arm_t  = 6;
arm_len= 40;
hp_y   = arm_len/2;        // handle pivot Y on lid
hp_z   = lid_h + 6;        // handle pivot Z in lid coords
bt     = 6;               // bracket ear thickness
br_x0  = gl/2 + arm_t + 0.4; // bracket inner face X
br_screw_y = [-9, 9];      // bracket screw offsets from hp_y

// panels / text
pz0 = 14; pz1 = shoulder - 14; pzc = (pz0 + pz1)/2; ph = pz1 - pz0;

OD     = "#4B5320";   // olive drab
STENCIL= "#E8D44D";   // stencil yellow
STEEL  = "#8a8d8f";

// ============================================================
//  helpers
// ============================================================
module rr2d(l, w, rad) {
    rad = max(rad, 0.3);
    offset(r = rad) square([l - 2*rad, w - 2*rad], center = true);
}
module rbox(l, w, h, rad) linear_extrude(h) rr2d(l, w, rad);
module xcyl(rad, len, center = true) rotate([0, 90, 0]) cylinder(r = rad, h = len, center = center);

module stencil_text(t, s) text(t, size = s, font = font, halign = "center", valign = "center");

// ============================================================
//  BODY
// ============================================================
module body_shell() {
    difference() {
        union() {
            hull() {
                rbox(L - 1.6, W - 1.6, 0.01, r - 0.8);          // elephant-foot chamfer
                translate([0, 0, 0.8]) rbox(L, W, 0.01, r);
            }
            translate([0, 0, 0.8]) rbox(L, W, shoulder - 0.8, r);
            translate([0, 0, shoulder - 0.01]) rbox(in_l + 2*wall, in_w + 2*wall, neck_h + 0.01, r - step);
        }
        // lower cavity (slightly wider than the opening)
        translate([0, 0, floor_t]) rbox(in_l + 2*step, in_w + 2*step, shoulder - step - floor_t, r - wall);
        // 45 deg transition into the neck (prints without support)
        hull() {
            translate([0, 0, shoulder - step - 0.01]) rbox(in_l + 2*step, in_w + 2*step, 0.01, r - wall);
            translate([0, 0, shoulder]) rbox(in_l, in_w, 0.01, r - wall - step);
        }
        translate([0, 0, shoulder - 0.01]) rbox(in_l, in_w, neck_h + 1, r - wall - step);

        // pressed side panels
        for (s = [1, -1]) mirror([0, s > 0 ? 0 : 1, 0])
            translate([0, -W/2 + 0.8, pzc]) rotate([90, 0, 0]) linear_extrude(3)
                rr2d(L - 2*(r + 12), ph, 4);
        for (s = [1, -1]) mirror([s > 0 ? 0 : 1, 0, 0])
            translate([L/2 - 0.8, 0, pzc]) rotate([0, 90, 0]) linear_extrude(3)
                rr2d(ph, W - 2*(r + 8), 4);

        // detent groove under the catch
        translate([0, -W/2 - 1.0, catch_b - 0.2]) xcyl(0.8, latch_w);
    }
}

module body_catch() {
    cw = latch_w - 2;
    difference() {
        hull() {
            translate([-cw/2, -W/2 - 1.6, catch_b]) cube([cw, 2.1, 2]);
            translate([-cw/2, -W/2 - 0.01, catch_b]) cube([cw, 0.51, 5]);
        }
        translate([0, -W/2 - 1.0, catch_b - 0.2]) xcyl(0.8, cw + 1);
    }
}

module body_knuckles() {
    for (i = [0 : 2 : hn - 1]) {
        x0 = -hl/2 + i*(hsl + hgap);
        difference() {
            hull() {
                translate([x0, hy, hz]) rotate([0, 90, 0]) cylinder(r = kr, h = hsl);
                translate([x0, W/2 - 0.5, hz - 12]) cube([hsl, 0.5, 11]);
            }
            translate([x0 - 1, hy, hz]) rotate([0, 90, 0]) cylinder(d = pin_d + 0.25, h = hsl + 2, $fn = 24);
        }
    }
}

module tray_ledges() {
    lz = body_h - 2 - tray_h;            // ledge top = tray bottom
    p  = step + 6;                       // protrusion from the lower wall
    for (s = [1, -1]) mirror([s > 0 ? 0 : 1, 0, 0]) {
        xw = in_l/2 + step;              // inner face of lower end wall
        hull() {
            translate([xw - p, -in_w*0.3, lz - 2]) cube([p + 0.5, in_w*0.6, 2]);
            translate([xw - 0.01, -in_w*0.3, lz - 2 - p]) cube([0.5, in_w*0.6, p + 2]);
        }
    }
}

module body_text() {
    translate([0, -W/2 + 0.81, 0]) rotate([90, 0, 0]) linear_extrude(0.61) {
        translate([0, pzc + 30]) stencil_text(label1, 12);
        translate([0, pzc])      stencil_text(label2, 28);
        translate([0, pzc - 30]) stencil_text(label3, 9);
    }
}

module body() {
    color(OD) {
        body_shell();
        body_catch();
        body_knuckles();
        if (use_tray) tray_ledges();
    }
    color(STENCIL) body_text();
}

// ============================================================
//  LID   (coordinates: z = 0 at the skirt's bottom edge)
// ============================================================
module lid_shell() {
    difference() {
        rbox(L, W, lid_h, r);
        // pressed-panel outline groove (flat top so the lid prints face-down)
        translate([0, 0, lid_h - 0.6]) difference() {
            rbox(L - 24, W - 24, 1, 4);
            translate([0, 0, -1]) rbox(L - 26, W - 26, 3, 3);
        }
        // bracket bolt holes, countersunk from inside
        for (s = [1, -1], y = br_screw_y) translate([s*(br_x0 + 5), hp_y + y, 0]) {
            cylinder(d = m3, h = lid_h + 1);
            translate([0, 0, lid_h - top_t - 0.01]) cylinder(d1 = 6.6, d2 = m3, h = 1.7);
            translate([0, 0, lid_h - top_t - 5]) cylinder(d = 6.6, h = 5);
        }
        translate([0, 0, -0.01]) rbox(L - 2*lid_wall, W - 2*lid_wall, lid_h - top_t + 0.01, r - lid_wall);
        // gasket groove, centred over the neck wall
        translate([0, 0, lid_h - top_t - 0.01]) difference() {
            rbox(in_l + 2*wall + 1.6, in_w + 2*wall + 1.6, gd + 0.01, r - step + 0.8);
            translate([0, 0, -1]) rbox(in_l - 1.6, in_w - 1.6, gd + 2, 0.5);
        }
    }
}

module lid_knuckles() {
    for (i = [1 : 2 : hn - 1]) {
        x0 = -hl/2 + i*(hsl + hgap);
        difference() {
            hull() {
                translate([x0, hy, 0]) rotate([0, 90, 0]) cylinder(r = kr, h = hsl);
                translate([x0, W/2 - 0.5, 1]) cube([hsl, 0.5, lid_h - 3]);
            }
            translate([x0 - 1, hy, 0]) rotate([0, 90, 0]) cylinder(d = pin_d + 0.25, h = hsl + 2, $fn = 24);
        }
    }
}

module lid_latch_lugs() {
    for (s = [1, -1]) {
        x0 = s > 0 ? latch_w/2 + 0.5 : -latch_w/2 - 0.5 - lug_t;
        difference() {
            hull() {
                translate([x0, lpy, lpz_l]) rotate([0, 90, 0]) cylinder(r = 4.5, h = lug_t);
                translate([x0, -W/2, lid_h - 14]) cube([lug_t, 0.5, 14]);
            }
            translate([x0 - 1, lpy, lpz_l]) rotate([0, 90, 0]) cylinder(d = m3, h = lug_t + 2);
        }
    }
}

// Handle bracket, separate part. Local coords: x = 0 inner face, foot on z = 0,
// pivot axis along X at (y = 0, z = hp_z - lid_h). Bolts down with 2x M3x10 countersunk.
module bracket() {
    pz = hp_z - lid_h;
    color(OD) difference() {
        hull() {
            translate([0, 0, pz]) rotate([0, 90, 0]) cylinder(r = 5, h = bt);
            translate([0, -13, 0]) cube([10, 26, 4]);
        }
        translate([-1, 0, pz]) rotate([0, 90, 0]) cylinder(d = m3, h = bt + 2);
        for (y = br_screw_y) translate([5, y, 0]) {
            translate([0, 0, -1]) cylinder(d = m3, h = 10);
            translate([0, 0, 4 - 2.4]) cylinder(d = 6.4, h = 20, $fn = 6);   // M3 nut, reads as a rivet head
        }
    }
}
module lid_handle_brackets() {
    for (s = [1, -1]) mirror([s > 0 ? 0 : 1, 0, 0])
        translate([br_x0, hp_y, lid_h]) bracket();
}

module lid() {
    color(OD) {
        lid_shell();
        lid_knuckles();
        lid_latch_lugs();
    }
}

// ============================================================
//  HANDLE  (pivot axis = X axis through origin; lies toward -Y)
// ============================================================
module handle() {
    color(OD) difference() {
        union() {
            for (s = [1, -1]) {
                x0 = s > 0 ? gl/2 : -gl/2 - arm_t;
                hull() {
                    translate([x0, 0, 0]) rotate([0, 90, 0]) cylinder(r = 4.5, h = arm_t);
                    translate([x0, -arm_len - 3, -4.5]) cube([arm_t, 6, 9]);
                }
            }
            // grip: rounded bar with a flat underside for printing
            hull() for (y = [-3, 3], z = [-2, 2])
                translate([-gl/2 - arm_t, -arm_len + y, z]) rotate([0, 90, 0]) cylinder(r = 2.5, h = gl + 2*arm_t);
        }
        translate([0, 0, 0]) xcyl(m3/2, gl + 2*arm_t + 2);
        // finger grooves
        for (k = [-1.5 : 1 : 1.5]) translate([k*gl/4.5, -arm_len, -10]) cylinder(r = 1.2, h = 20);
    }
}

// ============================================================
//  LATCH  (pivot axis = X axis through origin; hangs -Z; +Y = toward box)
// ============================================================
module latch() {
    Lz = latch_len;
    color(OD) difference() {
        union() {
            xcyl(4.5, latch_w);
            translate([-latch_w/2, -1, -Lz]) cube([latch_w, 4, Lz]);            // plate
            translate([-latch_w/2, 3 - 0.01, -Lz]) cube([latch_w, 1.61, 4]);    // hook
            translate([0, 4.0, -Lz + 4]) xcyl(0.5, latch_w - 4);                // detent nub
            hull() {                                                             // thumb lip
                translate([-latch_w/2, -5, -Lz]) cube([latch_w, 4.01, 2]);
                translate([-latch_w/2, -1, -Lz]) cube([latch_w, 0.01, 6]);
            }
        }
        xcyl(m3/2, latch_w + 2);
        for (k = [-1, 0, 1]) translate([k*6, -1.6, -Lz/2 - 2]) cube([1.2, 1.2, 10], center = true); // grip ribs
    }
}

// ============================================================
//  TRAY
// ============================================================
module tray() {
    tl = in_l - 1.2; tw = in_w - 1.2; tw_ = 1.8; dt = 1.6;
    color(OD) difference() {
        union() {
            difference() {
                rbox(tl, tw, tray_h, 2.4);
                translate([0, 0, 1.6]) rbox(tl - 2*tw_, tw - 2*tw_, tray_h, 1);
            }
            translate([-tl/2, -dt/2, 0]) cube([tl, dt, tray_h]);                // centre divider
            for (i = [1 : tray_cells - 1])                                       // cross dividers
                translate([-tl/2 + i*tl/tray_cells - dt/2, -tw/2, 0]) cube([dt, tw, tray_h - 8]);
        }
        // hand hole in centre divider
        translate([0, 0, tray_h - 6 - 9]) rotate([90, 0, 0]) linear_extrude(10, center = true) rr2d(80, 18, 9);
    }
}

// ============================================================
//  GASKET (TPU)   - or use 3 mm foam cord in the groove instead
// ============================================================
module gasket() {
    color("#222") difference() {
        rbox(in_l + 2*wall + 1.2, in_w + 2*wall + 1.2, gd + 1.4, r - step + 0.6);
        translate([0, 0, -1]) rbox(in_l - 1.2, in_w - 1.2, gd + 4, 0.5);
    }
}

// ============================================================
//  ASSEMBLY / OUTPUT
// ============================================================
module lid_group() {
    lid();
    lid_handle_brackets();
    translate([0, hp_y, hp_z]) handle();
    translate([0, lpy, lpz_l]) rotate([open_angle > 0 ? -60 : 0, 0, 0]) latch();
    color("#222") translate([0, 0, lid_h - top_t - gd]) gasket();
    // hardware
    color(STEEL) {
        translate([0, hy, 0]) xcyl(pin_d/2, hl + 4);
        translate([0, lpy, lpz_l]) xcyl(1.5, latch_w + 2*lug_t + 4);
        for (s = [1, -1]) translate([s*(gl/2 + arm_t/2 + 3), hp_y, hp_z]) xcyl(1.5, 18);
    }
}

module assembly() {
    body();
    if (use_tray) translate([0, 0, body_h - 2 - tray_h + 0.01]) tray();
    translate([0, hy, hz]) rotate([-open_angle, 0, 0]) translate([0, -hy, 0]) lid_group();
}

if (part == "assembly") assembly();
if (part == "body")   body();
if (part == "lid")    translate([0, 0, lid_h]) rotate([180, 0, 0]) lid();   // print top-down
if (part == "bracket") rotate([0, -90, 0]) bracket();   // print on its flat inner face
if (part == "handle") translate([0, 0, 4.5]) handle();
if (part == "latch")  rotate([0, -90, 0]) translate([latch_w/2, 0, 0]) latch(); // print on its side
if (part == "tray")   tray();
if (part == "gasket") gasket();
if (part == "plate") {
    body();
    translate([0, W + 20, lid_h]) rotate([180, 0, 0]) lid();
    translate([L + 20, 0, 0]) tray();
    translate([L + 20, W + 20, 4.5]) handle();
    for (k = [0, 1]) translate([L + 60 + k*30, W + 90, 0]) rotate([0, -90, 0]) bracket();   // print on its flat inner face
    translate([L + 20, -W/2 - 40, 0]) rotate([0, -90, 0]) translate([latch_w/2, 0, 0]) latch();
}
