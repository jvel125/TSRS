// Replacement window clip (clear part), v4. Pivots on a screw through the hub.
// Overall length measured (30.5);
// other dims scaled from photos to match; verify with calipers
// (see crank_handle_caliper_check.pdf). All dimensions in mm.
// Z = 0 is the flat underside: hub face and arm plate sit on this plane.
// Screw countersink is in the hub top.
// Center rib and knob dome are on the top side.

$fn = 96;

OVERALL   = 30.5;  // MEASURED: hub edge to knob edge
HUB_D     = 10.0;   // hub outer diameter  MEASURED
HUB_H     = 6.3;   // hub total height
HOLE_D    = 3.9;   // screw hole  MEASURED on original (screw 3.8 + 0.1)
HOLE_COMP = 0.1;   // printer compensation: FDM holes print small; set 0 if your slicer compensates
HOLE_FLAT = 0;     // >0 = D-shaped bore, distance cut off one side

// countersink in hub top for a flat-head pivot screw
SCREW_D   = 3.8;   // screw shank  MEASURED
CSK_DEPTH = 2.5;   // countersink depth from hub top  MEASURED
CSK_ANGLE = 82;    // included angle (82 = US flat head, 90 = metric)
CSK_D     = HOLE_D + 2 * CSK_DEPTH * tan(CSK_ANGLE / 2);  // top diameter (derived)

ARM_T     = 2.9;   // arm plate thickness  MEASURED
ARM_W_HUB = 7.9;   // arm width at hub end
ARM_W_KNB = 6.3;   // arm width at knob end
RIB_W     = 1.2;   // top center rib width
RIB_H     = 2.7;   // top rib height above plate  MEASURED (underside is flat)
KNOB_D    = 6.3;   // knob dome diameter
KNOB_TOP  = 6.4;   // knob top above underside plane  MEASURED

LENGTH    = OVERALL - HUB_D/2 - KNOB_D/2;  // bore center to knob center
echo(LENGTH = LENGTH, OVERALL_CHECK = HUB_D/2 + LENGTH + KNOB_D/2);

KNOB_H  = KNOB_TOP - ARM_T;  // dome height above plate top
echo(KNOB_H = KNOB_H, CSK_D = CSK_D, CSK_WALL = (HUB_D - CSK_D) / 2);

TOP_Z   = ARM_T;

module arm2d()
  hull() { circle(d = ARM_W_HUB); translate([0, LENGTH]) circle(d = ARM_W_KNB); }

module bore()
  difference() {
    translate([0, 0, -1]) cylinder(d = HOLE_D + HOLE_COMP, h = HUB_H + 2);
    if (HOLE_FLAT > 0)
      translate([HOLE_D/2 - HOLE_FLAT, -HOLE_D, -2]) cube([HOLE_D, 2*HOLE_D, HUB_H + 4]);
  }

module countersink()
  translate([0, 0, HUB_H - CSK_DEPTH])
    cylinder(d1 = HOLE_D + HOLE_COMP, d2 = CSK_D + HOLE_COMP, h = CSK_DEPTH + 0.01);

difference() {
  union() {
    cylinder(d = HUB_D, h = HUB_H);                                    // hub
    linear_extrude(ARM_T) arm2d();                                      // arm plate
    translate([-RIB_W/2, 0, ARM_T - 0.01]) cube([RIB_W, LENGTH, RIB_H + 0.01]); // top rib
    translate([0, LENGTH, TOP_Z])                                       // top knob dome
      scale([1, 1, KNOB_H / (KNOB_D/2)]) sphere(d = KNOB_D);
  }
  bore();
  countersink();
  translate([0, 0, -50]) cube(100, center = true);
}
