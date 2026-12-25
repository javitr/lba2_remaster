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
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "remaster-work" / "reference"
BRICK = 512.0

# The engine maps a point to X = CX + (x - z) * 3/64 and
# Y = CY + ((x + z) * 6 - y * 15) / 256 (PRLIISO.CPP). That is an orthographic
# view 30 degrees above the horizon, turned 45, with heights 2% taller than a
# true camera would show. The stretch goes on the game's height axis.
PIXELS_PER_BRICK = 24 * math.sqrt(2)
HEIGHT_STRETCH = (15 / 256) / ((3 / 64) * math.sqrt(2) * math.cos(math.radians(30)))
CENTRE = (311, 241)


def game(x, y, z):
    """World units to Blender, before the height stretch."""
    return Vector((x / BRICK, -z / BRICK, y / BRICK))


def engine_pixel(p, camera):
    x, y, z = p[0] - camera[0] * 512, p[1] - camera[1] * 256, p[2] - camera[2] * 512
    return CENTRE[0] + (x - z) * 3 / 64, CENTRE[1] + ((x + z) * 6 - y * 15) / 256


def make_camera(tile, width=640, height=480):
    cam = bpy.data.objects.new("GameCamera", bpy.data.cameras.new("GameCamera"))
    bpy.context.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.ortho_scale = width / PIXELS_PER_BRICK
    # The engine centres the camera tile on (311, 241), not on (320, 240).
    cam.data.shift_x = (width / 2 - CENTRE[0]) / width
    cam.data.shift_y = (CENTRE[1] - height / 2) / width
    cam.data.clip_end = 400
    turn = Euler((math.radians(60), 0, math.radians(45)))
    cam.rotation_euler = turn
    target = game(tile[0] * 512, tile[1] * 256, tile[2] * 512)
    target.z *= HEIGHT_STRETCH
    cam.location = target + turn.to_matrix() @ Vector((0, 0, 150))
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = width, height
    return cam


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
