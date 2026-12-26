"""Unwrap and shade meshes for assets/people.py, which starts this.

  blender -b --factory-startup -P people.py -- DIR

For each DIR/N.npz (v, tri) writes N.out.npz: a uv for each corner and how open each vertex is.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REACH, RAYS = 130.0, 40
folder = Path(sys.argv[sys.argv.index("--") + 1])
k = np.arange(RAYS) + .5                       # a spiral over the hemisphere, denser at its top
r, turn = np.sqrt(k / RAYS), k * np.pi * (3 - 5 ** .5)
RAY = np.stack([r * np.cos(turn), r * np.sin(turn), np.sqrt(1 - r * r)], 1)

for file in sorted(folder.glob("*.npz")):
    if file.name.endswith(".out.npz"):
        continue
    z = np.load(file)
    v, tri = z["v"], z["tri"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("m")
    me.from_pydata((v / 512).tolist(), [], tri.tolist())
    o = bpy.data.objects.new("m", me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.004, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    large = z["large"]
    if large.any():                 # eyes: laid flat on their own, three times as large
        uv = np.empty(len(me.loops) * 2, "f")
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 3, 2)
        cross = lambda a: np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]).reshape(len(a), -1), axis=1).sum()
        scale = 3 * np.sqrt(cross(uv) / cross(v[tri]))
        for side in (False, True):
            mine = large & ((v[tri][:, :, 0].mean(1) > 0) == side)
            if mine.any():
                q = v[tri[mine]]
                n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]).sum(0)
                n /= max(np.linalg.norm(n), 1e-9)
                x = np.cross((0, 1., 0), n)
                x = x / np.linalg.norm(x) if np.linalg.norm(x) > .1 else np.array((1., 0, 0))
                uv[mine] = np.stack([q @ x, q @ np.cross(n, x)], -1) * scale + (3 + side, 0)
        me.uv_layers.active.data.foreach_set("uv", uv.ravel())
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(margin=.004, rotate=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    assert len(me.polygons) == len(tri), "triangles lost"
    uv = np.empty(len(me.loops) * 2, "f")
    me.uv_layers.active.data.foreach_get("uv", uv)

    fn = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    n = np.zeros_like(v)
    for c in range(3):
        np.add.at(n, tri[:, c], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    tree = BVHTree.FromPolygons(v.tolist(), tri.tolist())
    side = np.cross(n, np.where(np.abs(n[:, :1]) < .7, (1., 0, 0), (0, 1., 0)))
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    up = np.cross(n, side)
    ao = np.ones(len(v))
    for i in range(len(v)):
        way = RAY @ np.stack([side[i], up[i], n[i]])
        start = Vector(v[i] + n[i] * 2)
        shut = inside = 0
        for w in way:
            _, face, _, d = tree.ray_cast(start, Vector(w), REACH)
            if d is not None:
                shut += 1 - d / REACH
                inside += face.dot(Vector(w)) > 0
        ao[i] = 0 if inside > .4 * RAYS else 1 - shut / RAYS        # it sees the inside of another part: buried
    np.savez(file.with_suffix(".out.npz"), uv=uv.reshape(-1, 3, 2), ao=ao)
