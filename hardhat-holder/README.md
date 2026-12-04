# Seat Hat Rack: headrest hard hat + vest hanger

![preview](rack_preview.png)

A single-piece hanger that clips around **one** headrest post. A tapered arm reaches past the seat back and ends in an upturned stop. The hard hat's suspension sits over the arm, and the vest hangs on the arm underneath it. The flag and logo are on the side face.

Source: `seat_hat_rack.scad` (OpenSCAD, parametric). The ready-to-print files are in `stl/`.

## Measure first
| Parameter | What | Default |
|---|---|---|
| `post_d` | Headrest post diameter | 14 mm |
| `collar_h` | Clip height. You need at least this much post showing with the headrest raised | 45 mm |
| `reach` | Arm length from the post | 200 mm |
| `side` | `1` puts the flag on the right-hand face, `-1` on the left | 1 |
| `logo_text` / `logo_svg` | Your branding | "YOUR LOGO" |

## Printing
The part lies on its side with the flag facing up, so it needs no supports. The layers run the length of the arm, which is its strongest direction. It is 219 mm long, so on a 220 mm bed turn it diagonally.

**Material:** black PETG or ASA. Not PLA: it softens in a hot cab. Use 5 walls and 30–40 % infill.

| Look | Files to load |
|---|---|
| All black (blackout flag) | `rack_onepiece.stl` |
| Black + one accent colour | Use `rack_onepiece.stl` and change filament at the layer where the raised flag starts (28 mm), or load `rack_body` + `rack_flag` + `rack_logo` as one multi-part object |
| Full red/white/blue flag (AMS) | `rack_body` + `rack_flag_red` + `rack_flag_white` + `rack_flag_blue` + `rack_logo`, loaded as one object with a colour per part |

The stars are about 2.4 mm across, so use a 0.2 mm nozzle if you want them crisp.

## Install
Raise the headrest, slide the clip sideways onto a post, and lower the headrest. Run one zip tie or Velcro strap through the two slots so it closes the opening around the post.

## Logos
The US flag design is public domain. For a company logo, get that company's written permission before you print it on anything you sell.

An earlier two-post back-plate design is in `plate-version/`.
