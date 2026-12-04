# 1:16 three-piece freight car truck (3D print kit)

A generic 100-ton AAR-style truck: 36" wheels, 70" wheelbase, standard gauge. At 1:16 it measures about 151 × 145 × 60 mm assembled.
The wheels really roll: the axles turn inside the bearing adapters.

![assembly](preview_assembly.png)

### TSRS badge
![badge](preview_badge.png)

- **Bolster:** a 35 mm badge on both side faces. It's raised 0.8 mm on the face that prints facing up, and recessed 0.6 mm on the face that sits on the bed. Both read correctly from outside.
- **Display track:** a 46 mm raised badge (1.2 mm) on a nameplate apron along the front edge.
- **Making it gold:** paint the raised faces with a gold paint pen, or in Bambu Studio use the *Color Painting* tool to paint the badge faces with a gold filament (needs AMS). The thinnest lines are about 0.6 mm, which a 0.4 mm nozzle handles fine. Enable Arachne walls (the default in Bambu Studio).

## Parts to print (all STLs are already lying flat in their print orientation)
| File | Qty | Notes |
|---|---|---|
| `side_frame_x2.stl` | 2 | Same part for both sides. Flat inboard face down, no supports. The coil springs are printed as part of the frame. |
| `bolster.stl` | 1 | Prints on its side, no supports. Has a 3.2 mm king-pin hole that fits an M3 bolt. |
| `wheel_x4.stl` | 4 | Flange side down. The bore is sized to press onto the axle. |
| `axle_x2.stl` | 2 | Prints lying down, with a small flat on the bottom so it sits on the bed. |
| `bearing_adapter_x4.stl` | 4 | Bearing end cap and adapter in one piece. The axle journal spins inside it. Gold/brass color looks great. |
| `display_track.stl` | 1 | Optional: rails on ties with a TSRS nameplate. 190 × 166 mm. |

`side_frame_x2.stl` also works on its own if you only want a side frame.

**Suggested:** PLA, 0.2 mm layers, 3 walls, 15% infill. Everything fits on a Bambu P1S bed. The side frames and bolster can share one plate.

## Assembly
1. Press two wheels onto each axle, flanges facing inward. Seat each hub against the step where the axle narrows to the journal. If the fit is too tight, sand the axle lightly. If it's loose, add a drop of CA glue.
2. Slide a bearing adapter onto each journal end, with the round cap facing out.
3. Push the bolster ends through the side frame windows so they rest on the springs. The bolster's gib blocks sit against the inboard faces of the frames.
4. Lower the frame assembly onto the wheelsets. The pedestal jaws at the frame ends drop over the adapters.
5. Optional: set the truck on the display track.

## Regenerating / resizing
`python3 build_truck.py` regenerates (the badge is traced from `../tsrs_logo_source.jpg` by `badge.py`) every part. It needs `trimesh shapely manifold3d mapbox_earcut numpy`.
Change `SCALE` at the top to resize (the fit clearances are in mm, so they stay the same). `render.py` makes preview images.
