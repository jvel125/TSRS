// Window Screen Retainer Clip - replacement for a clear plastic offset clip
// Swivel clip: screws to the window frame next to the screen and rotates
// over the screen frame to hold it in place.
//
// Default sizes were measured from photos of the original clip, using a
// 3x5 index card for scale (about +/-0.5 mm). Check them against the real
// part with calipers before a big batch.
//
// Modelled in "installed" orientation (hub against the wall, Z up = away
// from wall). Set print_orientation = true to flip it for printing: flat
// top face on the bed, so no supports are needed.

/* [Print] */
print_orientation = true;

/* [Screw] */
screw_d        = 3.6;   // clearance for a #6 screw (original hole is about 3.5 mm)
head_style     = "counterbore"; // [counterbore, countersink, none]
head_d         = 7.0;   // counterbore / countersink diameter
counterbore_depth = 1.0;

/* [Body] */
pivot_d        = 10;    // round hub around the screw
arm_length     = 26.5;  // screw centre to tip end (overall length = this + pivot_d/2)
tip_width      = 6.5;   // width / diameter of the round tip
arm_thickness  = 2.9;   // thickness of the lever
spacer_h       = 3.0;   // standoff under the hub (total hub height = spacer_h + arm_thickness)
spacer_d       = 10;

/* [Tip] */
tip_pad_d      = 6.5;   // round pad under the tip that presses on the screen frame
tip_pad_h      = 1.8;   // how far the pad drops toward the wall
                        // (spacer_h - tip_pad_h = gap over the screen frame)

/* [Grip] */
grip_grooves   = 0;     // optional finger-grip grooves across the top face
groove_depth   = 0.5;

$fn = 64;
eps = 0.01;

tip_c = arm_length - tip_width/2;   // centre of the round tip
top   = spacer_h + arm_thickness;

module outline2d() {
    hull() {
        circle(d = pivot_d);
        translate([tip_c, 0]) circle(d = tip_width);
    }
}

module clip() {
    difference() {
        union() {
            // lever arm
            translate([0, 0, spacer_h]) linear_extrude(arm_thickness) outline2d();
            // standoff hub under the pivot
            cylinder(d = spacer_d, h = spacer_h + eps);
            // round pressure pad under the tip
            translate([tip_c, 0, spacer_h - tip_pad_h])
                cylinder(d = tip_pad_d, h = tip_pad_h + eps);
        }
        // grip grooves (cut into the top face; tiny bridges, print fine face-down)
        if (grip_grooves > 0)
            for (i = [0 : grip_grooves - 1])
                translate([pivot_d/2 + 2 + i * 3, -50, top - groove_depth])
                    cube([1.2, 100, 1]);
        // screw hole
        translate([0, 0, -1]) cylinder(d = screw_d, h = 50);
        // screw head seat
        if (head_style == "countersink")
            translate([0, 0, top - (head_d - screw_d)/2])
                cylinder(d1 = screw_d, d2 = head_d, h = (head_d - screw_d)/2 + eps);
        else if (head_style == "counterbore")
            translate([0, 0, top - counterbore_depth]) cylinder(d = head_d, h = counterbore_depth + 1);
    }
}

if (print_orientation)
    translate([0, 0, top]) rotate([180, 0, 0]) clip();
else
    clip();
