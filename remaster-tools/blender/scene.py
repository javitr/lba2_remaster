"""Build a Blender working scene that looks through the game's interior camera.

  blender -b --factory-startup -P scene.py -- --room 0 --camera 10 9 5 --out house.blend
      [--capture frame.png] [--body body_000.glb X Y Z BETA] [--check DIR]

One Blender unit is one brick. The importer turns the game's Y up into
Blender's Z up, so game (x, y, z) lands on Blender (x, -z, y).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from game_camera import HEIGHT_STRETCH, engine_pixel, game, make_camera

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "remaster-work" / "reference"
def import_glb(path, parent):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.parent is None:
            o.parent = parent
    return new


def background(cam, image):
    bg = cam.data.background_images.new()
    bg.image = bpy.data.images.load(str(image))
    bg.alpha = 0.5
    bg.display_depth = "FRONT"
    cam.data.show_background_images = True


def blender_pixel(cam, world):
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    v = world_to_camera_view(s, cam, world)
    return v.x * s.render.resolution_x, (1 - v.y) * s.render.resolution_y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--room", type=int, default=0)
    ap.add_argument("--camera", type=int, nargs=3, default=(10, 9, 5))
    ap.add_argument("--capture")
    ap.add_argument("--body", nargs=5, action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--check")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    world = bpy.data.objects.new("GameWorld", None)     # holds the 2% height stretch
    scene.collection.objects.link(world)
    world.scale = (1, 1, HEIGHT_STRETCH)
    cam = make_camera(a.camera)
    if a.capture:
        background(cam, Path(a.capture).resolve())
    room = import_glb(REF / f"room_{a.room:03d}.glb", world)
    for name, *place in a.body:
        x, y, z, beta = map(float, place)
        holder = bpy.data.objects.new(name.split(".")[0], None)
        scene.collection.objects.link(holder)
        holder.parent = world
        holder.location = game(x, y, z)
        holder.rotation_euler = (0, 0, beta * math.tau / 4096)
        import_glb(REF / name, holder)
    bpy.context.view_layer.update()

    # Camera match: every corner of every room volume, against the engine formula.
    worst = 0
    count = 0
    for o in room:
        if o.type != "MESH":
            continue
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            g = (w.x * 512, w.z / HEIGHT_STRETCH * 512, -w.y * 512)
            e, b = engine_pixel(g, a.camera), blender_pixel(cam, w)
            worst = max(worst, abs(e[0] - b[0]), abs(e[1] - b[1]))
            count += 1
    print(f"CHECK camera: {count} vertices, worst distance {worst:.4f} px")

    if a.check:
        out = Path(a.check).resolve()
        out.mkdir(parents=True, exist_ok=True)
        clips = {}
        for arm in (o for o in bpy.data.objects if o.type == "ARMATURE"):
            clips[arm.name] = len(arm.data.bones)
        print("CHECK armatures:", json.dumps(clips), "actions:", [x.name for x in bpy.data.actions])
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "RANDOM"
        scene.render.film_transparent = True
        scene.render.filepath = str(out / "volume.png")
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.out).resolve()))


main()
