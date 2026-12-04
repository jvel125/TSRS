# TSRS logo plaque (3D print)

Made from the official logo (`tsrs_logo_source.jpg`, "Logo w/M1003.jpg" from Drive).

**Size:** 149.5 × 136.1 mm, 4.2 mm thick (3.0 mm base + 1.2 mm raised artwork). Fits the 256 × 256 mm bed of a Bambu Lab P1S.

![preview](preview.png)

## Files
| File | Use |
|---|---|
| `tsrs_logo_plaque.3mf` | **Multi-color (AMS).** Three aligned parts: navy base, gold logo, white text. When Bambu Studio asks, choose **Yes** to load as a single object with multiple parts. Then assign a filament to each part. |
| `tsrs_plaque_base.stl` / `_gold.stl` / `_white.stl` | The same parts as separate STLs. |
| `tsrs_plaque_single.stl` | **Single color.** One merged body. Tip: in Bambu Studio, add a filament change at layer height 3.0 mm to get a navy base with gold/white raised artwork using one spool swap. |
| `build_plaque.py` | Regenerates everything. `python3 build_plaque.py tsrs_logo_source.jpg` (needs opencv-python-headless, shapely, trimesh, mapbox_earcut, manifold3d). Edit the size constants at the top to resize. |

## Suggested settings
- Print flat, raised side up, no supports.
- 0.2 mm layers, 0.4 mm nozzle, PLA. A textured PEI plate gives the back a nice finish.
- Smallest features (tagline letters) are about 1 mm wide, which is fine for a 0.4 mm nozzle.
