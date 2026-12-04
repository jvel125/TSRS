# Headrest Hard Hat + Safety Vest Holder

A 3D-printable holder that hangs a hard hat and a hi-vis vest from the back of a vehicle seat. It hooks around the two headrest posts.

![assembly](assembly_rear.png)

## Before printing: measure your seat
Open `hardhat_holder.scad` in [OpenSCAD](https://openscad.org) (free) and set these:

| Parameter | What to measure | Default |
|---|---|---|
| `post_d` | Headrest post diameter (calipers) | 14 mm |
| `post_spacing` | Post centre to centre | 160 mm |
| `seat_rear` | Post centre to the rear face of the seat back | 45 mm |
| `snap` | Snap tightness (set 0 if it's too stiff) | 1.0 mm |

Then export each part: set `part` to `mount`, `plate`, `peg` and `badge` in turn and press F6, then F7. The STLs in this folder use the default sizes.

## Parts and print settings
| Part | Orientation (already set) | Notes |
|---|---|---|
| mount | Bar flat, flange up | 5 walls, 40% gyroid |
| plate | Seat side down | 4 walls, 25% |
| peg | Lying on its flat side | 6 walls, 50%+. Layers run along the peg, which makes it strong |
| badge | Flat | Swap colour at the 1.6 mm layer for two-tone lettering |

**Material:** PETG or ASA. Do not use PLA. A cab in summer passes 60 °C, and PLA sags at that heat.

**Hardware:** 4 × M5×14 button-head screws and 4 × M5 hex nuts. The nuts press into the hex traps.

## Install
1. Raise the headrest.
2. Slide the mount sideways onto both posts until it snaps on. The clip openings face left.
3. Lower the headrest.
4. Optional: run a strap through the two bottom slots and around the seat to stop rattling.
5. Hang the vest on the bottom hook first, then hang the hard hat on the peg by its suspension.

## Branding / logo
The badge is a separate part, so one plate design can carry any customer's branding.
Set `badge_text`, or set `logo_svg = "yourlogo.svg"` to use artwork.
**Only use a company logo with that company's written permission.** See the notes in chat.
