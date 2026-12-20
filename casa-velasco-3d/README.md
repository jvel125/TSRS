# Casa Velasco (2044): 3D-printable relief

A shallow, flat-backed relief of the facade, made to be framed like a picture
(for example, in a frame built from the building's old flooring).

- `casa_velasco_2044_relief.stl`: ready to print. The building sits on a 3 mm backing plaque,
  141 × 215 mm overall and 19.5 mm deep, with "2044" raised on the plaque above the
  building and "Casa Velasco" (in script) and "Est. 1983" below it and a 9 mm margin all round for the frame lip.
- `build_model.py [scale] [plaque_w plaque_h]`: regenerates the STL.
  To fit a frame, pass the plaque size in mm (the opening plus the lip on each side),
  e.g. `python build_model.py 1.5 152.4 177.8` for 6 × 7 in.
  Needs `pip install manifold3d trimesh numpy fonttools`.
- `casa_velasco_2044_color.3mf`: the same model as one object made of 4 colored parts,
  ready for a multi-color printer (Bambu AMS, Prusa MMU, etc.).
- `color_parts/`: the same 4 parts as separate STLs (red, cream, white, charcoal) that share
  one origin, for slicers that prefer STLs.
- `render_preview.py`: makes the preview PNGs.

## Ornament version

`ornament/` holds a small hanging version: **62 × 107 mm (about 2.4 × 4.2 in)** including the loop,
9.7 mm deep, with rounded corners and a 5 mm hole for a hook or ribbon. Same 4 colors and files
(`casa_velasco_ornament_color.3mf`, `color_parts/`, a one-color STL). At this size the brick lines,
score lines, awning stripes and window frames are made coarser and the lettering is thickened and enlarged,
so every detail is at least about 0.4 mm wide. Rebuild with `python build_model.py ornament`
(add a scale, e.g. `python build_model.py ornament 0.8`, to make it bigger).

## Colors

| Filament | Used for |
|---|---|
| Brick red | brick walls, soldier-brick bands, garden arch, awning |
| Cream | limestone trim and coping, sills, quoins, steps, sidewalk, door, "2044", "Casa Velasco", "Est. 1983" |
| White | window frames and mullions, door frame, awning stripes and scallops |
| Charcoal (black or dark grey) | backing plaque, window glass, door glass |

**Multi-color printer:** open the 3MF (in Bambu Studio / OrcaSlicer / PrusaSlicer), or select all four
STLs in `color_parts/` and choose "load as a single object with multiple parts". Then assign a
filament to each part. Print face-up, flat back on the bed.

**Single-color printer:** print `casa_velasco_2044_relief.stl` in cream or white and paint it. Use the
color preview as the guide; the raised trim and recessed glass make masking easy.

To use more or fewer colors, edit `FILAMENT` and `RGB` near the end of `build_model.py`.

**Printing:** lay it face-up with the flat back on the bed. No supports are needed.
A 0.2 mm layer height and a 0.4 mm nozzle keep the brick lines and the "2044" crisp.

The script lettering uses Dancing Script Bold (`fonts/`), and the house number uses Libre Baskerville Bold, both under the SIL Open Font License (see `fonts/`).
