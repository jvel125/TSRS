// =====================================================================
//  Headrest-mount Hard Hat + Safety Vest Holder  (parametric)
//  Hangs from the two headrest posts on the back of a vehicle seat.
//
//  Parts (print each separately, no supports needed):
//    part = "mount"  - hooks around both headrest posts, flange drops down
//    part = "plate"  - back plate: badge pocket, hat peg mount, vest hook
//    part = "peg"    - hard hat peg (hat suspension hangs over it)
//    part = "badge"  - swappable logo badge, glues into the plate pocket
//    part = "assembly" - preview only, everything in place
//
//  Hardware: 4x M5x14 button-head screws, 4x M5 hex nuts.
//
//  Axes (as installed): X = across the seat, Y = toward the rear of
//  the seat (away from the person sitting), Z = up.
// =====================================================================

part = "assembly"; // [assembly, mount, plate, peg, badge]

/* [Measure your seat] */
post_d        = 14;   // headrest post diameter (calipers!)
post_spacing  = 160;  // headrest post centre-to-centre distance
seat_rear     = 45;   // post centre to the rear surface of the seat back
snap          = 1.0;  // snap interference; 0 = slides on loose

/* [Back plate] */
plate_w   = 130;
plate_h   = 210;
plate_t   = 7;
peg_drop  = 155;      // bar top down to hat peg centre

/* [Hat peg] */
peg_r     = 15;
peg_len   = 95;
cap_r     = 21;       // mushroom end that stops the hat sliding off

/* [Badge] */
badge_w     = 80;
badge_h     = 34;
badge_depth = 1.6;    // pocket depth in plate
badge_text  = "YOUR LOGO";
logo_svg    = "";     // e.g. "logo.svg" - only use artwork you have rights to
text_size   = 9;

/* [Hidden] */
$fn = 72;
eps = 0.01;
bar_t     = 10;              // mount bar thickness
wall      = 4.2;             // clip ring wall
flange_t  = 8;
flange_h  = 55;
flange_w  = 140;
post_r    = post_d/2 + 0.2;  // clearance
ring_r    = post_r + wall;
Yp        = seat_rear + flange_t + plate_t;   // plate rear face
z_top     = bar_t;
z_peg     = z_top - peg_drop;
z_fbolt   = bar_t - flange_h/2;               // plate<->flange bolts
x_fbolt   = 52;
m5        = 5.5;
nut_d     = 8.4 / cos(30);   // M5 nut across corners (+clearance)
z_flat    = -(peg_r - 1.5);  // flat on peg underside (print face)

// ---------- helpers ----------
module rrect(w, h, r) {  // rounded rect in XY, centred
    offset(r) square([w - 2*r, h - 2*r], center = true);
}
module ycyl(r, l, fn = $fn) { rotate([-90, 0, 0]) cylinder(r = r, h = l, $fn = fn); }

// ---------- MOUNT ----------
// Each clip is a C opening toward -X: slide the whole bar sideways onto
// both posts, then lower the headrest. Load pulls the bar rearward,
// which the solid rear of each ring takes - the snap only resists
// sideways creep.
module mount() {
    xs = [-post_spacing/2, post_spacing/2];
    difference() {
        union() {
            // clip rings
            for (x = xs) translate([x, 0, 0]) cylinder(r = ring_r, h = bar_t);
            // bar body, kept behind the posts so they can slide past
            translate([-post_spacing/2 - ring_r, post_r + 0.6, 0])
                cube([post_spacing + 2*ring_r, seat_rear - post_r - 0.6 + flange_t, bar_t]);
            // drop flange
            translate([-flange_w/2, seat_rear, bar_t - flange_h])
                cube([flange_w, flange_t, flange_h]);
            // gussets under the bar
            for (x = [-flange_w/2 + 3, -3, flange_w/2 - 9])
                translate([x, seat_rear, 0]) rotate([90, 0, 90])
                    linear_extrude(6) polygon([[0, 0], [-16, 0], [0, -16]]);
        }
        for (x = xs) translate([x, 0, 0]) {
            translate([0, 0, -eps]) cylinder(r = post_r, h = bar_t + 2*eps);
            // C opening (slightly narrower than the post = snap)
            translate([-ring_r - 1, -(post_d - snap)/2, -eps])
                cube([ring_r + 1, post_d - snap, bar_t + 2*eps]);
        }
        // plate bolts + nut traps on the seat side of the flange
        for (x = [-x_fbolt, x_fbolt]) translate([x, seat_rear - eps, z_fbolt]) {
            ycyl(m5/2, flange_t + 2*eps, 24);
            rotate([0, 30, 0]) ycyl(nut_d/2, 4.5, 6);
        }
    }
}

// ---------- PLATE ----------
module plate() {
    zc = z_top - plate_h/2;
    difference() {
        union() {
            translate([0, Yp - plate_t, zc]) rotate([-90, 0, 0])
                linear_extrude(plate_t) rrect(plate_w, plate_h, 10);
            vest_hook();
        }
        // badge pocket on the rear face, top of plate (visible above the hat)
        translate([0, Yp - badge_depth, z_top - 5 - badge_h/2]) rotate([-90, 0, 0])
            linear_extrude(badge_depth + eps) rrect(badge_w, badge_h, 4);
        // bolts to mount flange
        for (x = [-x_fbolt, x_fbolt]) translate([x, Yp - plate_t - eps, z_fbolt])
            ycyl(m5/2, plate_t + 2*eps, 24);
        // peg bolts, counterbored on the seat side so heads sit flush
        for (x = [-15, 15]) translate([x, Yp - plate_t - eps, z_peg + 32]) {
            ycyl(m5/2, plate_t + 2*eps, 24);
            ycyl(4.9, 3.5, 36);
        }
        // weight-saving window (hidden behind the hat)
        translate([0, Yp - plate_t - eps, z_peg + 77]) rotate([-90, 0, 0])
            linear_extrude(plate_t + 2*eps) rrect(80, 40, 8);
        // strap slots - optional strap around the seat to stop swinging
        for (x = [-45, 45]) translate([x, Yp - plate_t - eps, z_top - plate_h + 18])
            rotate([-90, 0, 0]) linear_extrude(plate_t + 2*eps) rrect(28, 5, 2.4);
    }
}

module vest_hook() {
    zh = z_top - plate_h + 22;
    translate([-11, Yp - eps, zh]) rotate([90, 0, 90]) linear_extrude(22) {
        hull() { translate([0, 0]) circle(5); translate([26, 0]) circle(5); }
        hull() { translate([26, 0]) circle(5); translate([28, 14]) circle(4); }
        // fillet into plate
        polygon([[0, -5], [0, -14], [12, -5]]);
    }
}

// ---------- PEG ----------
module peg() {
    translate([0, Yp, z_peg]) intersection() {
        difference() {
            union() {
                // mounting flange against the plate
                translate([-25, 0, z_flat]) cube([50, 10, 46 - z_flat]);
                ycyl(peg_r, peg_len);
                translate([0, 10, 0]) rotate([-90, 0, 0]) cylinder(r1 = 22, r2 = peg_r, h = 9);
                // mushroom cap with chamfers
                translate([0, peg_len - 10, 0]) rotate([-90, 0, 0]) {
                    cylinder(r1 = peg_r, r2 = cap_r, h = 4);
                    translate([0, 0, 4]) cylinder(r1 = cap_r, r2 = cap_r - 2, h = 6);
                }
            }
            for (x = [-15, 15]) translate([x, -eps, 32]) {
                ycyl(m5/2, 10 + 2*eps, 24);
                translate([0, 10 - 4.5 + eps, 0]) rotate([0, 30, 0]) ycyl(nut_d/2, 4.5 + eps, 6);
            }
        }
        // flat underside: prints lying down so layers run along the peg
        translate([-60, -1, z_flat]) cube([120, 200, 120]);
    }
}

// ---------- BADGE ----------
module badge() {
    bw = badge_w - 0.6; bh = badge_h - 0.6;
    linear_extrude(badge_depth) rrect(bw, bh, 3.7);
    translate([0, 0, badge_depth - eps]) linear_extrude(1.0) {
        if (logo_svg != "")
            resize([bw - 8, bh - 8], auto = true) import(logo_svg, center = true);
        else
            text(badge_text, size = text_size, font = "Liberation Sans:style=Bold",
                 halign = "center", valign = "center");
    }
    // thin raised border
    translate([0, 0, badge_depth - eps]) linear_extrude(1.0)
        difference() { rrect(bw - 2, bh - 2, 3); rrect(bw - 4.4, bh - 4.4, 2); }
}

// ---------- OUTPUT ----------
module ghost_posts() {
    %for (x = [-post_spacing/2, post_spacing/2])
        translate([x, 0, -60]) cylinder(d = post_d, h = 140);
}

if (part == "assembly") {
    ghost_posts();
    color("dimgray") mount();
    color("orange") plate();
    color("gold") peg();
    // badge reads correctly when standing behind the seat
    color("white") translate([0, Yp - badge_depth, z_top - 5 - badge_h/2])
        rotate([90, 0, 180]) badge();
}
// print orientations
if (part == "mount") translate([0, 0, bar_t]) rotate([180, 0, 0]) mount();
if (part == "plate") translate([0, 0, -(Yp - plate_t)]) rotate([90, 0, 0]) plate(); // rear face up
if (part == "peg")   translate([0, -Yp, -(z_peg + z_flat)]) peg();
if (part == "badge") badge();

