# Seat Hat Rack: headrest hard hat + vest hanger

![preview](rack_preview.png)

A single-piece hanger that locks around **one** headrest post with a split twist-lock clip. A tapered arm reaches past the seat back and ends in an upturned stop. The hard hat's suspension sits over the arm, and the vest hangs on the arm underneath it. The flag and logo are on the side face.

Source: `seat_hat_rack.scad` (OpenSCAD, parametric). The ready-to-print files are in `stl/`.

## Measure first
| Parameter | What | Default |
|---|---|---|
| `post_d` | Headrest post diameter | 14 mm |
| `collar_h` | Clip height. With the headrest raised you need about 55 mm of post showing so you can roll it on | 45 mm |
| `reach` | Arm length from the post | 200 mm |
| `side` | `1` puts the flag on the right-hand face, `-1` on the left | 1 |
| `logo_text` / `logo_svg` | Your branding | "YOUR LOGO" |

## Ready-to-print (Bambu Studio / OrcaSlicer / PrusaSlicer)
- `SeatHatRack_flag.3mf`: black body plus the flag on filament 2
- `SeatHatRack_flag_logo.3mf`: the same, with the logo text also on filament 2
- `SeatHatRack_Leopardo.3mf`: black body, with the flag and Leopardo logo on filament 2 (white)
- `SeatHatRack_Leopardo_fullcolor.3mf`: AMS with four colours. 1 black body, 2 white (stripes, stars, logo), 3 red, 4 blue

The logo artwork is in `logos/leopardo.svg`, traced from the supplied image. To use other artwork, set `logo_svg`.
The outline is shrunk by `logo_thin` (0.12 mm) so the thin white lines in the icon stay open when printed.

Each file is one object with its parts already assigned: body = filament 1 (black), flag/logo = filament 2 (white or grey). Without an AMS, put a filament change at the layer where the flag starts (about 32 mm). Rebuild the files with `make_3mf.py` after changing the `.scad`.

## Printing
The part lies on its side with the flag facing up, so it needs no supports. The layers run the length of the arm, which is its strongest direction. It is 219 mm long, so on a 220 mm bed turn it diagonally.

**Material:** black PETG or ASA. Not PLA: it softens in a hot cab. Use 5 walls and 30–40 % infill.

| Look | Files to load |
|---|---|
| All black (blackout flag) | `rack_onepiece.stl` |
| Black + one accent colour | Use `rack_onepiece.stl` and change filament at the layer where the raised flag starts (28 mm), or load `rack_body` + `rack_flag` + `rack_logo` as one multi-part object |
| Full red/white/blue flag (AMS) | `rack_body` + `rack_flag_red` + `rack_flag_white` + `rack_flag_blue` + `rack_logo`, loaded as one object with a colour per part |

The stars are about 2.4 mm across, so use a 0.2 mm nozzle if you want them crisp.

## Install: split twist-lock clip
![install](install_steps.png)

The lower jaw opens to one side and the upper jaw to the other. The gap between them is open at the front.

1. Raise the headrest.
2. Hold the rack on its side, with the arm still pointing to the back of the seat and the open gap facing the post.
3. Push it forward so the post slides into the gap.
4. Roll it upright. The jaws close around the post from opposite sides, so it can't come off forward, backward, left or right.
5. Lower the headrest. To remove it, roll it back onto its side and pull it off rearward.

The hat's weight pulls back and down, which presses the post into solid jaw walls.

`check_fit.py` simulates this whole sequence against a fixed post. Run it after any change to the clip.

If your headrest pops out, you can skip the roll: pull the headrest, slide the rack down the post, and put the headrest back.

## Logos
The US flag design is public domain. For a company logo, get that company's written permission before you print it on anything you sell.

An earlier two-post back-plate design is in `plate-version/`.
