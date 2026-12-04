"""Simulate installing the rack on a fixed headrest post (headrest blocks the top).

Checks the whole path, not just the end state:
  A) rack held on its side, pushed forward onto the post
  B) rolled upright
  C) once locked, it must be blocked in every direction
Usage: openscad -o body_use.stl -D 'part="body_use"' seat_hat_rack.scad
       python3 check_fit.py body_use.stl [post_d]
"""
import sys, numpy as np, trimesh
T = trimesh.transformations
body = trimesh.load(sys.argv[1])
post_d = float(sys.argv[2]) if len(sys.argv) > 2 else 14.0
collar_h = 45.0
zm = collar_h / 2                       # window centre (jaws are symmetric)
post = trimesh.creation.cylinder(radius=post_d / 2, height=400, sections=72)
hit = lambda m: trimesh.boolean.intersection([m, post], engine="manifold").volume
def pose(roll, dy):
    M = (T.translation_matrix([0, dy, zm]) @ T.rotation_matrix(np.radians(roll), [0, 1, 0])
         @ T.translation_matrix([0, 0, -zm]))
    return body.copy().apply_transform(M)
a = max(hit(pose(90, dy)) for dy in np.arange(80, -0.1, -2))
b = max(hit(pose(r, 0)) for r in range(90, -1, -3))
locks = {n: hit(body.copy().apply_translation(v)) for n, v in
         [("forward", [0, -4, 0]), ("rearward", [0, 4, 0]), ("left", [-4, 0, 0]), ("right", [4, 0, 0])]}
ok = a < 0.5 and b < 0.5 and all(v > 50 for v in locks.values())
print(f"A slide on: {a:.1f} mm3   B roll up: {b:.1f} mm3   locked: " +
      ", ".join(f"{k} {'blocked' if v > 50 else 'FREE'}" for k, v in locks.items()))
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
