"""Check a working scene: animation playback against the engine, and an export round trip.

  blender -b house.blend -P check_scene.py -- --body 0 --clip 1 --armature Armature --render walk.png --exported DIR
"""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import lba2data as L
import models as M

ap = argparse.ArgumentParser()
ap.add_argument("--body", type=int, default=0)
ap.add_argument("--clip", type=int, default=1)
ap.add_argument("--armature", default="Armature")
ap.add_argument("--render")
ap.add_argument("--exported")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
scene = bpy.context.scene

arm = bpy.data.objects[a.armature]
mesh = next(o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))
action = bpy.data.actions[f"anim_{a.clip}"]
arm.animation_data_create()
for track in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(track)
arm.animation_data.action = action
if hasattr(arm.animation_data, "action_slot") and action.slots:
    arm.animation_data.action_slot = action.slots[0]
body = M.Body(L.hqr("BODY.HQR").entry(a.body))
keys, _ = M.animation(a.clip)
rate = scene.render.fps / scene.render.fps_base
start = action.frame_range[0]
time = 0
worst, travel, first = 0, 0, None
for k, key in enumerate(keys):
    time += key[0] if k else 0
    frame = start + time / 1000 * rate
    scene.frame_set(int(frame), subframe=frame - int(frame))
    ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    local = arm.matrix_world.inverted() @ ev.matrix_world
    pts = np.array([local @ v.co for v in ev.data.vertices])
    pts = np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], 1) * M.UNIT      # back to Y up, world units
    want, _ = body.pose(key[2])
    want = want[np.unique(np.concatenate([f[0] for f in body.faces]))]
    d = np.array([np.abs(want - p).max(1).min() for p in pts])
    back = np.array([np.abs(pts - p).max(1).min() for p in want])
    worst = max(worst, d.max(), back.max())
    first = pts if first is None else first
    travel = max(travel, np.abs(pts - first).max())
print(f"CHECK clip {a.clip}: {len(keys)} keyframes, worst distance {worst:.3f} units, largest movement {travel:.0f} units")

if a.exported:
    n, far = 0, 0
    for path in sorted(Path(a.exported).glob("L*_block_*.glb")):
        source = bpy.data.objects[path.stem]
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        got = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
        p = np.array([source.matrix_basis @ v.co for v in source.data.vertices])
        q = np.array([got.matrix_world @ v.co for v in got.data.vertices])
        far = max(far, np.abs(p.min(0) - q.min(0)).max(), np.abs(p.max(0) - q.max(0)).max())
        assert len(source.data.polygons) == len(got.data.polygons), path
        n += 1
    print(f"CHECK export: {n} models return with the same faces, worst bounds error {far * 512:.3f} units")
