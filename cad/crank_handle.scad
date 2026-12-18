// Replacement crank handle (clear part), scaled from photos against an 85.6 x 54 mm card.
// All dimensions in mm. Check HOLE_D against your shaft before printing.

$fn = 96;

LENGTH    = 19.0;  // hub center to knob center
HUB_D     = 9.5;   // hub outer diameter
HUB_H     = 4.0;   // hub height (thickness)
HOLE_D    = 2.6;   // bore for the shaft (add ~0.2 for print clearance)
HOLE_FLAT = 0;     // >0 = D-shaped bore, distance cut off one side
ARM_T     = 1.8;   // arm plate thickness
ARM_W_HUB = 7.5;   // arm width at hub end
ARM_W_KNB = 5.5;   // arm width at knob end
RIB_W     = 1.0;   // center stiffening rib width
RIB_H     = 1.2;   // rib height above arm
KNOB_D    = 5.5;   // knob dome diameter
KNOB_H    = 3.0;   // knob height above arm

module arm2d()
  hull() {
    circle(d = ARM_W_HUB);
    translate([0, LENGTH]) circle(d = ARM_W_KNB);
  }

module bore()
  difference() {
    translate([0, 0, -1]) cylinder(d = HOLE_D, h = HUB_H + 2);
    if (HOLE_FLAT > 0)
      translate([HOLE_D/2 - HOLE_FLAT, -HOLE_D, -2]) cube([HOLE_D, 2*HOLE_D, HUB_H + 4]);
  }

difference() {
  union() {
    cylinder(d = HUB_D, h = HUB_H);                              // hub
    linear_extrude(ARM_T) arm2d();                               // arm plate
    translate([-RIB_W/2, 0, 0])                                  // rib
      cube([RIB_W, LENGTH - KNOB_D/2 + 0.5, ARM_T + RIB_H]);
    translate([0, LENGTH, 0]) {                                  // knob
      cylinder(d = KNOB_D, h = ARM_T + KNOB_H - KNOB_D/2);
      translate([0, 0, ARM_T + KNOB_H - KNOB_D/2])
        scale([1, 1, (KNOB_D/2) / (KNOB_D/2)]) sphere(d = KNOB_D);
    }
  }
  bore();
  translate([0, 0, -50]) cube(100, center = true);               // flat print base
}
