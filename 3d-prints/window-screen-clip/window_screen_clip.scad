// Window Screen Retainer Clip - parametric replacement
// Swivel clip: screws to the window frame next to the screen and
// rotates over the screen frame to hold it in place.
//
// Modelled in "installed" orientation (spacer against the wall, Z up = away
// from wall). Set print_orientation = true to flip it for printing:
// flat top face on the bed, so no supports are needed.

/* [Print] */
print_orientation = true;

/* [Screw] */
screw_d        = 4.3;   // clearance for #8 / M4 screw
screw_head_d   = 8.6;   // countersink top diameter (flat-head screw)
countersink    = true;  // false = flat seat for pan-head screw

/* [Body] */
pivot_d        = 16;    // round end around the screw
arm_length     = 42;    // screw centre to tip end
tip_width      = 11;    // width at the tip
arm_thickness  = 4;     // thickness of the lever
spacer_h       = 3;     // standoff under the pivot (= screen frame clearance)
spacer_d       = 14;

/* [Tip] */
tip_pad_len    = 8;     // pad at the tip that presses on the screen frame
tip_pad_h      = 1.5;   // how far the pad drops toward the screen frame
                        // (spacer_h - tip_pad_h = gap over screen frame)

/* [Grip] */
grip_grooves   = 4;     // finger-grip grooves across the top face (0 = none)
groove_depth   = 0.6;

$fn = 64;
eps = 0.01;

module outline2d() {
    hull() {
        circle(d = pivot_d);
        translate([arm_length - tip_width/2, 0]) circle(d = tip_width);
    }
}

module clip() {
    difference() {
        union() {
            // lever arm
            translate([0, 0, spacer_h]) linear_extrude(arm_thickness) outline2d();
            // standoff spacer under the pivot
            cylinder(d = spacer_d, h = spacer_h + eps);
            // pressure pad at the tip
            translate([0, 0, spacer_h - tip_pad_h])
                linear_extrude(tip_pad_h + eps)
                intersection() {
                    outline2d();
                    translate([arm_length - tip_pad_len, -50]) square([tip_pad_len, 100]);
                }
        }
        // grip grooves (cut into the top face; tiny bridges, print fine face-down)
        for (i = [0 : grip_grooves - 1]) if (grip_grooves > 0)
            translate([pivot_d/2 + 5 + i * 3.5, -50, spacer_h + arm_thickness - groove_depth])
                cube([1.4, 100, 1]);
        // screw hole
        translate([0, 0, -1]) cylinder(d = screw_d, h = 50);
        // countersink / head seat
        top = spacer_h + arm_thickness;
        if (countersink)
            translate([0, 0, top - (screw_head_d - screw_d)/2])
                cylinder(d1 = screw_d, d2 = screw_head_d, h = (screw_head_d - screw_d)/2 + eps);
        else
            translate([0, 0, top - 1.5]) cylinder(d = screw_head_d + 0.4, h = 2);
    }
}

if (print_orientation)
    // flip so the flat top face sits on the bed
    translate([0, 0, spacer_h + arm_thickness]) rotate([180, 0, 0]) clip();
else
    clip();
