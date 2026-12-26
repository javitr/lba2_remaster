"""Contact sheet of characters, original or new: a tile for each GLB, from the front and a little above.

  blender -b --factory-startup -P lineup.py -- --out SHEET.png [--turn 25] [--tile 200 260] [--cols 12] GLB...

Each is scaled to its tile; the label is its file name and its height in world units.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--turn", type=float, default=25)
ap.add_argument("--tile", type=int, nargs=2, default=(200, 260))
ap.add_argument("--cols", type=int, default=12)
ap.add_argument("--same", action="store_true", help="one scale for all")
ap.add_argument("files", type=Path, nargs="+")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
w, h = a.tile
cols = min(a.cols, len(a.files))
rows = -(-len(a.files) // cols)
tilt, tall = math.radians(14), h / w
view = Matrix.Rotation(-tilt, 3, "X").inverted()
made = []
for file in a.files:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(file))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.animation_data_clear()
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"
    root = bpy.data.objects.new("turn", None)
    scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.rotation_euler.z = math.radians(a.turn)
    bpy.context.view_layer.update()
    p = np.array([o.matrix_world @ v.co for o in new if o.type == "MESH" and "Icosphere" not in o.name for v in o.data.vertices])
    screen = np.stack([p[:, 0], p[:, 2] * math.cos(tilt) + p[:, 1] * math.sin(tilt)], 1)
    made.append((file, root, screen.min(0), screen.max(0), np.ptp(p[:, 2]) * 512))
whole = max(max((hi - lo)[0], (hi - lo)[1] / tall * 1.12) for _, _, lo, hi, _ in made)
for i, (file, root, lo, hi, height) in enumerate(made):
    size = 1.06 * (whole if a.same else max((hi - lo)[0], (hi - lo)[1] / tall * 1.12))
    s = 1 / size
    mid = (lo + hi) / 2 * s
    x, y = i % cols + .5, -(i // cols + .5) * tall + .04
    root.scale = (s, s, s)
    # Up the picture is mostly z: the camera looks down by the tilt.
    root.location = (x - mid[0], 0, (y - mid[1]) / math.cos(tilt))
    t = bpy.data.curves.new("label", "FONT")
    t.body, t.size, t.align_x = f"{file.stem.replace('body_', '')}  {height:.0f}", .1, "CENTER"
    o = bpy.data.objects.new("label", t)
    o.rotation_euler.x = math.pi / 2 - tilt
    o.location = (x, -3 * math.cos(tilt), (-(i // cols + 1) * tall + .03) / math.cos(tilt) + 3 * math.sin(tilt))
    scene.collection.objects.link(o)
    m = bpy.data.materials.new("white")
    m.use_nodes = True
    n = m.node_tree.nodes
    n.clear()
    e, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(e.outputs[0], out.inputs[0])
    t.materials.append(m)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(cols, rows * tall), 200
cam.rotation_euler.x = math.pi / 2 - tilt
at = Vector((cols / 2, 0, -rows * tall / 2 / math.cos(tilt)))
cam.location = at + Vector((0, -math.cos(tilt), math.sin(tilt))) * 60
scene.collection.objects.link(cam)
scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.use_shadow = 3, .2, True
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .4, .48, 1)
r = scene.render
r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.filepath = cols * w, rows * h, str(a.out.resolve())
scene.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print("SHEET", a.out)
