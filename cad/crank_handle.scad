// Replacement window clip (clear part), v4. Pivots on a screw through the hub.
// Overall length measured (30.5);
// other dims scaled from photos to match; verify with calipers
// (see crank_handle_caliper_check.pdf). All dimensions in mm.
// Z = 0 is the underside: hub face, rib and knob pad all sit on this plane.

$fn = 96;

OVERALL   = 30.5;  // MEASURED: hub edge to knob edge
HUB_D     = 10.0;   // hub outer diameter  MEASURED
HUB_H     = 6.3;   // hub total height
HOLE_D    = 3.9;   // screw hole  MEASURED on original (fits #6 / M3.5 with free-turn clearance)
HOLE_COMP = 0.1;   // printer compensation: FDM holes print small; set 0 if your slicer compensates
HOLE_FLAT = 0;     // >0 = D-shaped bore, distance cut off one side

// underside hub pocket with notched inner collar
POCKET_D     = 7.9;  // pocket outer diameter (outer wall ID)
COLLAR_D     = 5.8;  // inner collar OD around the bore
POCKET_DEPTH = 1.4;
SLOT_W       = 1.2;  // 4 radial slots through the collar
SLOTS        = 4;

ARM_T     = 2.9;   // arm plate thickness  MEASURED
ARM_W_HUB = 7.9;   // arm width at hub end
ARM_W_KNB = 6.3;   // arm width at knob end
RIB_W     = 1.2;   // underside center rib width
RIB_H     = 2.7;   // rib height (lifts the plate off the underside plane)  MEASURED
KNOB_D    = 6.3;   // knob dome / underside pad diameter
KNOB_TOP  = 6.4;   // knob top above underside plane  MEASURED

LENGTH    = OVERALL - HUB_D/2 - KNOB_D/2;  // bore center to knob center
echo(LENGTH = LENGTH, OVERALL_CHECK = HUB_D/2 + LENGTH + KNOB_D/2);

KNOB_H  = KNOB_TOP - RIB_H - ARM_T;  // dome height above plate top
echo(KNOB_H = KNOB_H);

PLATE_Z = RIB_H;
TOP_Z   = RIB_H + ARM_T;

module arm2d()
  hull() { circle(d = ARM_W_HUB); translate([0, LENGTH]) circle(d = ARM_W_KNB); }

module bore()
  difference() {
    translate([0, 0, -1]) cylinder(d = HOLE_D + HOLE_COMP, h = HUB_H + 2);
    if (HOLE_FLAT > 0)
      translate([HOLE_D/2 - HOLE_FLAT, -HOLE_D, -2]) cube([HOLE_D, 2*HOLE_D, HUB_H + 4]);
  }

module pocket()
  translate([0, 0, -1]) {
    difference() {
      cylinder(d = POCKET_D, h = POCKET_DEPTH + 1);
      cylinder(d = COLLAR_D, h = POCKET_DEPTH + 1);
    }
    for (i = [0 : SLOTS - 1]) rotate(i * 360 / SLOTS + 45)
      translate([0, -SLOT_W/2, 0]) cube([COLLAR_D/2 + 0.1, SLOT_W, POCKET_DEPTH + 1]);
  }

difference() {
  union() {
    cylinder(d = HUB_D, h = HUB_H);                                    // hub
    translate([0, 0, PLATE_Z]) linear_extrude(ARM_T) arm2d();           // arm plate
    translate([-RIB_W/2, 0, 0]) cube([RIB_W, LENGTH, RIB_H + 0.01]);    // underside rib
    translate([0, LENGTH, 0]) cylinder(d = KNOB_D, h = RIB_H + 0.01);   // underside knob pad
    translate([0, LENGTH, TOP_Z])                                       // top knob dome
      scale([1, 1, KNOB_H / (KNOB_D/2)]) sphere(d = KNOB_D);
  }
  bore();
  pocket();
  translate([0, 0, -50]) cube(100, center = true);
}
