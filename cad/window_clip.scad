// Replacement window clip (clear part), v8. Pivots on a screw through the hub.
// Overall length measured (30.5);
// other dims scaled from photos to match; verify with calipers
// (see window_clip_caliper_check.pdf). All dimensions in mm.
// Z = 0 is the hub underside (bench). Arm underside is flat at ARM_Z; the lower dome
// stops BENCH_GAP above Z = 0. Arm top is flush with the hub top at the hub edge and
// tapers down to the plate top at the knob center, so the top dome stands proud.
// Square counterbore for the screw head is in the hub top. Center rib on top.

$fn = 96;

OVERALL   = 30.5;  // MEASURED: hub edge to knob edge
HUB_D     = 10.0;   // hub outer diameter  MEASURED
HUB_H     = 6.3;   // hub total height
HOLE_D    = 3.9;   // screw hole  MEASURED on original (screw 3.8 + 0.1)
HOLE_COMP = 0.1;   // printer compensation: FDM holes print small; set 0 if your slicer compensates
HOLE_FLAT = 0;     // >0 = D-shaped bore, distance cut off one side

// square counterbore in hub top for the pivot screw head
SCREW_D  = 3.8;   // screw shank  MEASURED
CB_DEPTH = 2.5;   // counterbore depth from hub top  MEASURED
CB_WALL  = 1.1;   // hub wall at counterbore edge  MEASURED
CB_D     = HUB_D - 2 * CB_WALL;  // counterbore diameter (derived, 7.8)

ARM_T     = 2.2;   // arm plate thickness  MEASURED
ARM_W_HUB = 7.9;   // arm width at hub end
ARM_W_KNB = 6.3;   // arm width at knob end
RIB_W     = 1.2;   // top center rib width
KNOB_D    = 6.3;   // knob dome diameter
KNOB_H    = 2.0;   // height of each dome (top and bench side)
BENCH_GAP = 1.7;   // lower dome bottom above bench  MEASURED

LENGTH    = OVERALL - HUB_D/2 - KNOB_D/2;  // bore center to knob center
echo(LENGTH = LENGTH, OVERALL_CHECK = HUB_D/2 + LENGTH + KNOB_D/2);

// same dome both sides, lower dome stops BENCH_GAP above bench
KNOB_TOP = BENCH_GAP + 2 * KNOB_H + ARM_T;     // top dome peak above bench (derived)
ARM_Z   = BENCH_GAP + KNOB_H;                  // plate underside above bench
RIB_H   = HUB_H - ARM_Z - ARM_T;              // rib top flush with hub top
echo(KNOB_TOP = KNOB_TOP, ARM_Z = ARM_Z, RIB_TOP = ARM_Z + ARM_T + RIB_H, CB_D = CB_D);

module dome(up = true)
  intersection() {
    scale([1, 1, KNOB_H / (KNOB_D/2)]) sphere(d = KNOB_D);
    translate([-KNOB_D, -KNOB_D, up ? 0 : -KNOB_D]) cube([2*KNOB_D, 2*KNOB_D, KNOB_D]);
  }

// arm top tapers: flush with hub top at the hub edge, sloping down to the plate top
// (ARM_Z + ARM_T) at the knob center, so the top dome stands proud. Underside is flat at ARM_Z.
TAPER_START = HUB_D / 2;   // y where taper begins (hub edge)
PLATE_TOP   = ARM_Z + ARM_T;
module arm_body()
  difference() {
    translate([0, 0, ARM_Z]) linear_extrude(HUB_H - ARM_Z) arm2d();
    hull() {                                                   // sloped top cutter
      translate([-20, TAPER_START, HUB_H]) cube([40, 0.01, 1]);
      translate([-20, LENGTH, PLATE_TOP]) cube([40, 0.01, HUB_H - PLATE_TOP + 1]);
    }
    translate([-20, LENGTH, PLATE_TOP]) cube([40, 20, HUB_H]);  // flat beyond knob center
  }

module arm2d()
  hull() { circle(d = ARM_W_HUB); translate([0, LENGTH]) circle(d = ARM_W_KNB); }

module bore()
  difference() {
    translate([0, 0, -1]) cylinder(d = HOLE_D + HOLE_COMP, h = HUB_H + 2);
    if (HOLE_FLAT > 0)
      translate([HOLE_D/2 - HOLE_FLAT, -HOLE_D, -2]) cube([HOLE_D, 2*HOLE_D, HUB_H + 4]);
  }

module counterbore()
  translate([0, 0, HUB_H - CB_DEPTH]) cylinder(d = CB_D + HOLE_COMP, h = CB_DEPTH + 1);

difference() {
  union() {
    cylinder(d = HUB_D, h = HUB_H);                                    // hub
    arm_body();                                                         // tapered arm
    translate([-RIB_W/2, HUB_D/2 - 0.2, ARM_Z + ARM_T - 0.01])          // top rib (starts outside hub)
      cube([RIB_W, LENGTH - HUB_D/2 + 0.2, RIB_H + 0.01]);
    translate([0, LENGTH, ARM_Z + ARM_T - 0.01]) dome(true);            // top dome
    translate([0, LENGTH, ARM_Z + 0.01]) dome(false);                   // bench-side dome
  }
  bore();
  counterbore();
  translate([0, 0, -50]) cube(100, center = true);
}
