# Casa Velasco (2044): 3D-printable relief

A shallow, flat-backed relief of the facade, made to be framed like a picture
(for example, in a frame built from the building's old flooring).

- `casa_velasco_2044_relief.stl`: ready to print. 123 × 147 mm, 16.5 mm deep (entry bay recessed 2.5 mm × scale behind the main facade).
- `build_model.py [scale]`: regenerates the STL. `python build_model.py 2.0` gives about 164 × 196 mm.
  Needs `pip install manifold3d trimesh numpy`.
- `render_preview.py`: makes the preview PNGs.

**Printing:** lay it face-up with the flat back on the bed. No supports are needed.
A 0.2 mm layer height and a 0.4 mm nozzle keep the brick lines and the "2044" crisp.
