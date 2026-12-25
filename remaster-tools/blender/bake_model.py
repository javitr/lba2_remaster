"""Bake one prop of a lit scene for the engine: its triangles and one lit picture.

  blender -b SCENE.blend -P bake_model.py -- --model L00_block_030 --out DIR [--samples 512] [--scale 8]

A room is only ever seen from one direction, so the texture is the prop as the
game's camera sees it, with the scene's own light, shadows and materials. The
rest of the scene lights the prop but stays out of the picture. Writes
NAME.png, and NAME.npz with the triangles from the block's corner: x and z in
bricks, y in layers. pack_models.py turns both into the engine's file.
"""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import game_camera as gc

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--samples", type=int, default=512)
ap.add_argument("--scale", type=int, default=8)
ap.add_argument("--camera", type=int, nargs=3, default=(10, 9, 5), help="the scene camera's tile")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
out = Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)

scene = bpy.context.scene
owner = bpy.data.objects[a.model]
anchor = np.array((owner.location.x, owner.location.z * 2, -owner.location.y))
parts = [o for o in owner.children_recursive if o.type == "MESH"]
deps = bpy.context.evaluated_depsgraph_get()
tris = []
for o in parts:
    e = o.evaluated_get(deps)
    me = e.to_mesh()
    me.calc_loop_triangles()
    v = np.array([e.matrix_world @ p.co for p in me.vertices])
    v = np.stack((v[:, 0], v[:, 2] * 2 / gc.HEIGHT_STRETCH, -v[:, 1]), 1) - anchor
    tris.append(v[np.array([t.vertices for t in me.loop_triangles])])
    e.to_mesh_clear()
tris = np.concatenate(tris)

# The picture's window, in game pixels from the block's corner (dx, dy, dz = 0).
px = np.stack((24 * (tris[..., 0] - tris[..., 2]), 12 * (tris[..., 0] + tris[..., 2]) - 15 * tris[..., 1]), -1)
lo, hi = np.floor(px.reshape(-1, 2).min(0)) - 3, np.ceil(px.reshape(-1, 2).max(0)) + 3
d = anchor - np.array(a.camera)
corner = np.array((gc.CENTRE[0] + 24 * (d[0] - d[2]), gc.CENTRE[1] + 12 * (d[0] + d[2]) - 15 * d[1]))

for o in scene.objects:
    if o.type == "MESH":
        o.visible_camera = o in parts
r = scene.render
r.film_transparent = True
r.resolution_percentage = 100 * a.scale
r.use_border = r.use_crop_to_border = True
r.border_min_x, r.border_max_x = (corner[0] + lo[0]) / 640, (corner[0] + hi[0]) / 640
r.border_min_y, r.border_max_y = 1 - (corner[1] + hi[1]) / 480, 1 - (corner[1] + lo[1]) / 480
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for x in prefs.devices:
    x.use = x.type == "OPTIX"
scene.cycles.samples = a.samples
r.filepath = str(out / f"{a.model}.png")
bpy.ops.render.render(write_still=True)
np.savez(out / f"{a.model}.npz", tris=tris.astype(np.float32), window=np.concatenate((lo, hi)))
print("BAKED", a.model, len(tris), "triangles, window", lo, hi, "bounds", tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0))
