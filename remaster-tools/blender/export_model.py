"""Export finished models from a working scene, one GLB per named object.

  blender -b house.blend -P export_model.py -- --out DIR [--only NAME ...]

Objects are taken with their children. Names follow the plan: L00_block_030 or
body_000. The scene's 2% height stretch belongs to the camera and is left out,
so a model is exported at its true size with Y up.
"""
import argparse
import re
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--only", nargs="*")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
out = Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)

world = bpy.data.objects.get("GameWorld")
if world:
    world.matrix_world = Matrix.Identity(4)
names = a.only or [o.name for o in bpy.data.objects if re.fullmatch(r"(L\d\d_block|body)_\d{3}", o.name)]
for name in names:
    o = bpy.data.objects[name]
    bpy.ops.object.select_all(action="DESELECT")
    for x in [o, *o.children_recursive]:
        x.hide_set(False)
        x.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=str(out / f"{name}.glb"), use_selection=True, export_format="GLB",
                              export_yup=True, export_apply=False)
print("EXPORTED", len(names), out)
