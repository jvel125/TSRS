# Window Screen Retainer Clip (replacement)

A swivel clip for holding a window screen in place. You screw it to the frame next to the screen, then turn it over the edge of the screen frame.

- `window_screen_clip.stl`: ready to slice. It's already flipped so the flat top face sits on the bed, which means it needs no supports.
- `window_screen_clip.scad`: the parametric source. Open it in OpenSCAD, change the values in the Customizer, and export a new STL.
- `preview.png`: renders of the clip as installed and as printed.
- `dimensions.png`: dimensioned top and side views at the default size. To redraw it, run `python3 tools/make_dimension_drawing.py` (it has its own copy of the default values).

## Default size
- 50 × 16 × 7 mm overall (42 mm from the screw centre to the tip)
- Screw hole is 4.3 mm, countersunk for a #8 / M4 flat-head screw
- The 3 mm spacer under the pivot lets the arm sit over the screen frame. The 1.5 mm pad at the tip presses on the screen frame.

## Fitting it to your window
Measure an old clip or your window, then adjust these values:
| Parameter | What it controls |
|---|---|
| `spacer_h` | How high the arm sits off the wall. Set it to about your screen frame's thickness, plus the tip pad. |
| `tip_pad_h` | How far down the tip reaches. Gap over the screen frame = `spacer_h - tip_pad_h`. |
| `arm_length` | How far the clip reaches over the screen. |
| `screw_d`, `screw_head_d`, `countersink` | Match these to your screw. Set `countersink=false` for a pan-head screw. |

## Print settings
- PETG or ASA, since they hold up to sun and heat outdoors. PLA will warp in a sunny window.
- 0.2 mm layers, 4 walls, 40%+ infill
- No supports
- Leave the screw a little loose so the clip can still turn.
