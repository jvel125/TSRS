# Olive-Drab Ammo Can Tool Box (3D printable)

A parametric OpenSCAD model of a tool box styled like a steel ammo can. It has a full-length piano hinge on the back, a cam-style latch with a snap detent on the front, and a folding bail handle on the lid. The sides have pressed-style panels, the front carries raised stencil markings, and there is an optional lift-out tray and a gasket groove.

![Closed](images/closed.png)
![Open with tray](images/open.png)
![Latch and handle detail](images/detail_latch_handle.png)

## Size it to your tool

Open `ammo_can_toolbox.scad` and set the **interior** dimensions at the top:

| Parameter | Default | Meaning |
|---|---|---|
| `in_l` | 220 | usable length at the opening |
| `in_w` | 110 | usable width at the opening |
| `in_h` | 140 | floor to top of opening |

Measure your tool, then add about 10 mm to each dimension for clearance. With the defaults, the outside is **230 × 139 × 158 mm** including the hinge, latch and folded handle. That fits a 256 mm bed (Bambu, Prusa MK4, etc.). Your body length is `in_l + 10.4` mm, so check it against your printer.

The stencil text is set with `label1`, `label2` and `label3`. Set `use_tray = false` if the tool needs the full depth.

## Parts

Set `part` and press F6, then export the STL. Pre-exported STLs for the default size are in `stl/`.

| Part | Qty | Orientation | Notes |
|---|---|---|---|
| body | 1 | as modelled, open side up | No supports needed: the internal step is a 45° chamfer |
| lid | 1 | top face down (exported that way) | No supports |
| bracket | 2 | flat inner face down | Handle pivots, bolted to the lid |
| handle | 1 | flat | |
| latch | 1 | on its side (exported that way) | PETG gives a better snap than PLA |
| tray | 1 | as modelled | Optional |
| gasket | 1 | flat, TPU 95A | Optional: 3 mm foam cord in the groove also works |

**Suggested settings:** 0.2 mm layers, 3–4 walls, 15–20 % gyroid infill. Use PETG or ASA for toughness (or PLA+ for indoor use) in olive drab, around RAL 6003 or FS 34087. To make the stencil pop, paint the raised letters by lightly rolling a foam brush of yellow or white acrylic across them, or swap filament at that height on a multi-colour printer.

## Hardware

| Item | Qty | Use |
|---|---|---|
| 1.75 mm filament, about 230 mm (or 2 mm steel rod) | 1 | Hinge pin. Heat-mushroom both ends. |
| M3 × 40 bolt + nyloc nut (or 3 mm rod) | 1 | Latch pivot |
| M3 × 16 bolt + nyloc nut | 2 | Handle pivots |
| M3 × 10 countersunk bolt + M3 nut | 4 | Brackets to lid (heads inside the lid, nuts sit in the hex recesses like rivets) |

## Assembly

1. Push the gasket into the lid groove, or press in the foam cord.
2. Bolt the two brackets to the lid top.
3. Fit the handle between the brackets, then add the M3 × 16 pivots.
4. Fit the latch between the front lugs and add the M3 × 40 pivot. Tighten the nyloc only until the latch swings with light friction.
5. Line up the lid and body knuckles and push the filament pin through. Melt the ends slightly with a soldering iron or lighter to keep the pin in.
6. Drop in the tray. It rests on two ledges about 42 mm below the rim.

## Fit and tuning

- `clr` (0.4) is the lid-to-neck clearance. Raise it if your printer runs tight.
- If the latch snap is too stiff, reduce the nub radius in `latch()` (0.5). If it is too loose, increase it.
- `pin_d` is the hinge pin diameter. Set it to 2.0 if you use 2 mm rod.
- Interference checks: with the defaults, the lid shows no part overlaps at 0°, 45° and 100° open, and neither do the handle (folded and raised), latch and tray.

Font: Allerta Stencil (SIL Open Font License, `fonts/OFL.txt`).
