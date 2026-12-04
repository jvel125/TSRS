// =====================================================================
//  Seat Hat Rack - single headrest-post hard hat + vest hanger
//  Clips around ONE headrest post; a tapered arm reaches past the seat
//  back and ends in an upturned stop. Hat suspension sits over the arm,
//  vest hangs on the arm underneath it.
//
//  The whole body is one side profile extruded across its width, so it
//  prints lying on its side: no supports, layers run the length of the
//  arm (strongest direction), and the flag/logo come out on top.
//
//  Exports (all in print position, they line up when imported together):
//    part = "onepiece"   body + flag + logo, single colour (blackout look)
//    part = "body"       body only (for multi-colour)
//    part = "flag"       2-tone flag: red stripes + canton (stars cut out)
//    part = "flag_white" / "flag_red" / "flag_blue"   full-colour flag
//    part = "logo"       logo / text relief
//    part = "assembly"   preview on a ghost seat
//
//  Retention: split twist-lock clip. The lower jaw opens to one side, the
//  upper jaw to the other, and the window between them is open to the front.
//  Install: raise the headrest, hold the rack rolled onto its side (arm still
//  pointing back), push it forward so the post slides into the window, roll
//  it upright. Remove: roll it back and pull it off rearward. Needs about collar diagonal (~55 mm) of
//  exposed post to roll; if your headrest pops out, just slide it on instead.
// =====================================================================

part = "assembly"; // [assembly, body_use, onepiece, body, flag, flag_white, flag_red, flag_blue, logo]

/* [Measure your seat] */
post_d    = 14;     // headrest post diameter
seat_rear = 45;     // post centre to rear face of seat back
side      = 1;      // 1 = flag on the right-hand face, -1 = left (mirror for the other seat)

/* [Size] */
width     = 32;     // across the seat
collar_h  = 45;     // height of the clip on the post (needs this much exposed post)
reach     = 200;    // post centre to end of arm
end_h     = 24;     // arm height at the tip
stop_h    = 20;     // upturned stop above the arm

/* [Branding] */
logo_text = ["YOUR LOGO"];   // one string per line
logo_svg  = "";              // e.g. "logo.svg" - only artwork you have rights to
logo_size = 9;
logo_w    = 99;              // artwork width on the arm (mm)
logo_max_h = 19;             // artwork height limit (mm)
logo_thin = 0.12;            // shrink artwork outline so thin gaps stay open (mm)
relief    = 0.8;             // height of raised flag/logo
flag_h    = 26;              // flag height (width = 1.9 x height)

/* [Preview] */
flag_colours = true;
show_seat    = true;
show_post    = false;  // preview only: solid post for close-ups
body_colour  = [0.11, 0.11, 0.12];  // preview only

install_roll = 0;     // preview only: 90 = install position, 0 = locked
install_back = 0;     // preview only: rack pulled back off the post (mm)

/* [Hidden] */
$fn = 64;
eps = 0.01;
post_r  = post_d/2 + 0.25;
col_y   = 19;                         // collar half-depth (front/back of post)
window_h = post_d + 4;                // gap between jaws, must exceed post_d
jaw_h    = (collar_h - window_h) / 2;
s       = side;
flag_c  = [42, 26];                   // flag centre (y, z) on the side face
logo_c  = [127, 32];                  // logo centre (y, z)
black   = body_colour;

// ---------------- body ----------------
module profile2d() {   // Y-Z side profile
    offset(r = 3) offset(delta = -3)          // round outside corners
    offset(r = -6) offset(delta = 6)          // fillet inside corners
    union() {
        translate([-col_y, 0]) square([2*col_y, collar_h]);
        polygon([[col_y - 1, 0], [reach, collar_h - end_h], [reach, collar_h], [col_y - 1, collar_h]]);
        // upturned stop with a rounded top
        hull() {
            translate([reach - 18, collar_h - 1]) square([18, 1]);
            translate([reach - 9, collar_h + stop_h - 9]) circle(9);
        }
    }
}

module body() {
    difference() {
        rotate([90, 0, 90]) translate([0, 0, -width/2]) linear_extrude(width) profile2d();
        // post hole
        translate([0, 0, -eps]) cylinder(r = post_r, h = collar_h + 2*eps);
        // SPLIT TWIST-LOCK CLIP
        //   lower jaw opens to +X, upper jaw opens to -X, and a through-window
        //   between them. Hold the rack rolled 90 deg (on its side), pass the
        //   post through the window, roll it upright: the jaws swing round the
        //   post from opposite sides and it cannot come out sideways either way.
        slot_w = 2*post_r - 0.2;
        translate([0, -slot_w/2, -eps])               cube([width, slot_w, jaw_h + eps]);           // lower -> +X
        // window between the jaws, open to the FRONT so the post can enter
        // sideways while the rack is held on its side
        translate([-width/2 - 1, -col_y - 1, jaw_h])  cube([width + 2, col_y + 1 + slot_w/2, window_h]);
        // lead-in chamfers on the window mouth
        for (z = [jaw_h, jaw_h + window_h]) translate([-width/2 - 1, -col_y, z])
            rotate([45, 0, 0]) cube([width + 2, 2.5, 2.5], center = true);
        translate([-width, -slot_w/2, jaw_h + window_h - eps]) cube([width, slot_w, collar_h - jaw_h - window_h + 2*eps]); // upper -> -X
        // lead-in chamfers on the post hole, both ends
        for (z = [-eps, collar_h + eps]) translate([0, 0, z])
            mirror([0, 0, z > 1 ? 1 : 0]) cylinder(r1 = post_r + 1.2, r2 = post_r, h = 1.2);
    }
}

// --------------- face placement ---------------
// 2-D artwork drawn with +u = viewer's right, +v = up, placed on the
// flag-side face so it reads correctly when you look at that face.
module on_face(c) {
    multmatrix([[0, 0, s, s * (width/2 - eps)],
                [s, 0, 0, c[0]],
                [0, 1, 0, c[1]],
                [0, 0, 0, 1]]) linear_extrude(relief + eps) children();
}

// --------------- US flag (public-domain design, official proportions) ---------------
fl_B = 1.9; fl_C = 7/13; fl_D = 0.76; fl_E = 0.054; fl_G = 0.063; fl_K = 0.0616;
module star2d(d) polygon([for (i = [0:9]) let(r = (i % 2 == 0) ? d/2 : d/2 * 0.382, a = 90 + i*36) [r*cos(a), r*sin(a)]]);
module fl_stars() for (row = [0:8]) for (col = [0 : (row % 2 == 0 ? 5 : 4)])
    translate([fl_G * (row % 2 == 0 ? 1 + 2*col : 2 + 2*col), 1 - fl_E * (row + 1)]) star2d(fl_K * 1.25);
module fl_red()    for (i = [0 : 2 : 12]) translate([0, 1 - (i + 1)/13]) square([fl_B, 1/13]);
module fl_canton() translate([0, 1 - fl_C]) square([fl_D, fl_C]);
module fl_all()    square([fl_B, 1]);
module fl_place()  translate([-flag_h * fl_B / 2, -flag_h / 2]) scale(flag_h) children();

module flag2d(c) {
    if (c == "two")   fl_place() { difference() { fl_red(); fl_canton(); } difference() { fl_canton(); fl_stars(); } }
    if (c == "red")   fl_place() difference() { fl_red(); fl_canton(); }
    if (c == "blue")  fl_place() difference() { fl_canton(); fl_stars(); }
    if (c == "white") fl_place() { difference() { fl_all(); fl_red(); fl_canton(); } intersection() { fl_stars(); fl_canton(); } }
}

module logo2d() {
    if (logo_svg != "") offset(delta = -logo_thin) resize([logo_w, logo_max_h], auto = [true, true]) import(logo_svg, center = true);
    else for (i = [0 : len(logo_text) - 1])
        translate([0, (len(logo_text) - 1) * logo_size * 0.65 - i * logo_size * 1.3])
            text(logo_text[i], size = logo_size, font = "Liberation Sans:style=Bold",
                 halign = "center", valign = "center");
}

module flag3d(c) on_face(flag_c) flag2d(c);
module logo3d()  on_face(logo_c) logo2d();

// --------------- output ---------------
// print position: flag face up, lying on the opposite face
module print_pos() translate([0, 0, width/2]) rotate([0, s > 0 ? -90 : 90, 0]) children();

if (part == "assembly") {
    // ghost seat back + post
    if (show_seat) %translate([-150, -60, -400]) cube([300, 60 + seat_rear, 400]);
    if (show_seat) %translate([0, 0, -20]) cylinder(d = post_d, h = 140);
    translate([0, install_back, jaw_h + window_h/2]) rotate([0, install_roll, 0]) translate([0, 0, -(jaw_h + window_h/2)]) {
    color(black) body();
    }
    if (show_post) color("silver") translate([0, 0, -30]) cylinder(d = post_d, h = 110);
    translate([0, install_back, jaw_h + window_h/2]) rotate([0, install_roll, 0]) translate([0, 0, -(jaw_h + window_h/2)]) {
    if (flag_colours) {
        color("white") flag3d("white");
        color([0.70, 0.13, 0.20]) flag3d("red");
        color([0.24, 0.23, 0.43]) flag3d("blue");
    } else color([0.25, 0.25, 0.27]) flag3d("two");
    color("white") logo3d();
    }
}
if (part == "body_use")   body();   // as installed, for checks
if (part == "onepiece")   print_pos() { body(); flag3d("two"); logo3d(); }
if (part == "body")       print_pos() body();
if (part == "flag")       print_pos() flag3d("two");
if (part == "flag_white") print_pos() flag3d("white");
if (part == "flag_red")   print_pos() flag3d("red");
if (part == "flag_blue")  print_pos() flag3d("blue");
if (part == "logo")       print_pos() logo3d();
