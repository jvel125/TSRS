# Window Screen Retainer Clip (replacement)

A swivel clip for holding a window screen in place. You screw it to the frame next to the screen, then turn it over the edge of the screen frame.

- `window_screen_clip.stl`: ready to slice. It's already flipped so the flat top face sits on the bed, which means it needs no supports.
- `window_screen_clip.scad`: the parametric source. Open it in OpenSCAD, change the values in the Customizer, and export a new STL.
- `preview.png`: renders of the clip as installed and as printed.
- `dimensions.png`: dimensioned top and side views at the default size. To redraw it, run `python3 tools/make_dimension_drawing.py` (it has its own copy of the default values).

## Default size
These sizes come from photos of the client's original clear plastic clip, scaled using a 3x5 index card. They should be within about ±0.5 mm.
- 31.5 × 10 mm, 5.9 mm tall at the hub. It's 26.5 mm from the screw centre to the tip.
- The arm is 2.9 mm thick and sits on a 3 mm spacer. A Ø6.5 mm pad under the tip drops 1.8 mm, leaving a 1.2 mm gap over the screen frame.
- The screw hole is 3.6 mm, for a **#6 pan-head screw**, with a Ø7 × 1 mm counterbore for the head.

## Fitting it to your window
Measure an old clip or your window, then adjust these values:
| Parameter | What it controls |
|---|---|
| `spacer_h` | How high the arm sits off the wall. Set it to about your screen frame's thickness, plus the tip pad. |
| `tip_pad_h` | How far down the tip reaches. Gap over the screen frame = `spacer_h - tip_pad_h`. |
| `arm_length` | How far the clip reaches over the screen. |
| `screw_d`, `head_d`, `head_style` | Match these to your screw. `head_style` can be `counterbore` (pan head), `countersink` (flat head) or `none`. |

## Print settings
- PETG or ASA, since they hold up to sun and heat outdoors. PLA will warp in a sunny window.
- 0.2 mm layers, 4 walls, 40%+ infill
- No supports
- Leave the screw a little loose so the clip can still turn.
