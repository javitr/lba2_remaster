"""The game's interior camera as a Blender camera. Shared by the scene scripts."""
import math

import bpy
from mathutils import Euler, Vector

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
