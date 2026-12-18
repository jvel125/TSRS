// Replacement window clip (clear part), v5. Pivots on a screw through the hub.
// Overall length measured (30.5);
// other dims scaled from photos to match; verify with calipers
// (see crank_handle_caliper_check.pdf). All dimensions in mm.
// Z = 0 is the hub underside (bench). The arm floats above it: a matching
// dome on each side of the knob end, the lower dome stopping BENCH_GAP above Z = 0.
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

ARM_T     = 2.9;   // arm plate thickness  MEASURED
ARM_W_HUB = 7.9;   // arm width at hub end
ARM_W_KNB = 6.3;   // arm width at knob end
RIB_W     = 1.2;   // top center rib width
RIB_TO_PEAK = true; // rib top level with dome peak (fits under KNOB_TOP); false = use RIB_H_MEAS
RIB_H_MEAS  = 2.7;  // measured rib reading (conflicts with KNOB_TOP when arm floats)
KNOB_D    = 6.3;   // knob dome diameter
KNOB_TOP  = 6.4;   // top dome peak above bench  MEASURED
BENCH_GAP = 1.7;   // lower dome bottom above bench  MEASURED

LENGTH    = OVERALL - HUB_D/2 - KNOB_D/2;  // bore center to knob center
echo(LENGTH = LENGTH, OVERALL_CHECK = HUB_D/2 + LENGTH + KNOB_D/2);

// same dome both sides: BENCH_GAP + dome + plate + dome = KNOB_TOP
KNOB_H  = (KNOB_TOP - BENCH_GAP - ARM_T) / 2;  // height of each dome
ARM_Z   = BENCH_GAP + KNOB_H;                  // plate underside above bench
RIB_H   = RIB_TO_PEAK ? KNOB_H : RIB_H_MEAS;  // rib height above plate
echo(KNOB_H = KNOB_H, ARM_Z = ARM_Z, RIB_TOP = ARM_Z + ARM_T + RIB_H, CB_D = CB_D);

module dome(up = true)
  intersection() {
    scale([1, 1, KNOB_H / (KNOB_D/2)]) sphere(d = KNOB_D);
    translate([-KNOB_D, -KNOB_D, up ? 0 : -KNOB_D]) cube([2*KNOB_D, 2*KNOB_D, KNOB_D]);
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
    translate([0, 0, ARM_Z]) linear_extrude(ARM_T) arm2d();             // arm plate
    translate([-RIB_W/2, HUB_D/2 - 0.2, ARM_Z + ARM_T - 0.01])          // top rib (starts outside hub)
      cube([RIB_W, LENGTH - HUB_D/2 + 0.2, RIB_H + 0.01]);
    translate([0, LENGTH, ARM_Z + ARM_T - 0.01]) dome(true);            // top dome
    translate([0, LENGTH, ARM_Z + 0.01]) dome(false);                   // bench-side dome
  }
  bore();
  counterbore();
  translate([0, 0, -50]) cube(100, center = true);
}
