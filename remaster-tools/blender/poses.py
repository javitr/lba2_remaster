"""A body in the poses of its clips, 1997's or a new model, as the engine bends it: a tile for each view.

  py poses.py --out SHEET.png [--cols 6] [--tile 320 260] [--frame X Y Z SIZE] VIEW...

A VIEW is BODY[=MODEL.glb],CLIP:KEY,TURN[,TILT]: `167,830:2,40` is the original in keyframe 2 of
animation 830 turned 40 degrees; `167=new.glb,rest,40` the new model at rest. A key may be between
two (`2.5`). --frame looks at a part: its centre and width in world units.
"""
import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]


def posed(view):
    sys.path.insert(0, str(HERE.parents[1] / "assets"))
    import lba2data as L
    import models as M
    import pack_body
    what, clip, *angle = view.split(",")
    number, _, model = what.partition("=")
    body = M.Body(L.hqr("BODY.HQR").entry(int(number)))
    path = Path(model) if model else ROOT / f"remaster-work/reference/body_{int(number):03}.glb"
    if not path.exists():
        M.body_glb(body, path)
    rows = None
    if clip != "rest":
        n, _, key = clip.partition(":")
        frames, _ = M.animation(int(n))
        i = int(float(key))
        a, b, t = frames[i][2], frames[min(i + 1, len(frames) - 1)][2], float(key) % 1
        rows = a.astype(float)
        turn = (b - a)[:, 1:]
        turn = np.where((a[:, :1] & 1) > 0, turn, (turn + 2048) % 4096 - 2048)
        rows[:, 1:] += turn * t
        rows = np.round(rows).astype(int)
    rest, _ = body.pose()
    now, mats = body.pose(rows)
    # Where each joint stands: its pivot and, for a group that also moves, how far it went.
    first = np.concatenate([[0], np.cumsum(body.groups[:-1, 2])])
    stands = [now[i] - mats[j] @ body.points[i] if body.groups[j, 2] else now[body.groups[j, 1]] for j, i in enumerate(first)]
    pivot = body.groups[:, 1]
    out = []
    for p in pack_body.read(path):
        v, n = np.zeros_like(p["place"]), np.zeros_like(p["normal"])
        for k in range(p["joints"].shape[1]):
            g, w = p["joints"][:, k], p["weights"][:, k, None] / 255
            for j in np.unique(g[w[:, 0] > 0]):
                at = g == j
                r = rest[pivot[j]] if j else np.zeros(3)
                q = stands[j] if j else np.zeros(3)
                v[at] += w[at] * ((p["place"][at] - r) @ mats[j].T + q)
                n[at] += w[at] * (p["normal"][at] @ mats[j].T)
        out.append((v, n, p["colour"], p["uv"], None if p["image"] is None else np.asarray(p["image"])))
    return out, [float(x) for x in angle] + [14.0][:2 - len(angle)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--tile", type=int, nargs=2, default=(320, 260))
    ap.add_argument("--frame", type=float, nargs=4)
    ap.add_argument("views", nargs="+")
    a = ap.parse_args()
    data = dict(cols=a.cols, tile=a.tile, frame=a.frame or [])
    for i, view in enumerate(a.views):
        parts, angle = posed(view)
        data[f"{i}/angle"] = angle
        for k, (v, n, c, uv, im) in enumerate(parts):
            data.update({f"{i}/{k}/v": v, f"{i}/{k}/n": n, f"{i}/{k}/c": c})
            if im is not None:
                data.update({f"{i}/{k}/uv": uv, f"{i}/{k}/im": im})
    with tempfile.TemporaryDirectory() as d:
        np.savez(Path(d) / "views.npz", **data)
        blender = next((ROOT / "remaster-work/deps/blender").glob("*/blender.exe"))
        log = subprocess.run([blender, "-b", "--factory-startup", "-P", HERE, "--", Path(d) / "views.npz", a.out.resolve()],
                             capture_output=True, text=True, errors="replace")
    print(a.out if "SHEET" in log.stdout else log.stdout[-3000:] + log.stderr[-3000:])


def draw(source, out):
    import bpy
    from mathutils import Euler
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, d = bpy.context.scene, np.load(source)
    count = len([k for k in d.files if k.endswith("/angle")])
    cols, (w, h) = min(int(d["cols"]), count), d["tile"]
    rows, tall, images = -(-count // cols), h / w, {}
    for i in range(count):
        turn, tilt = np.radians(d[f"{i}/angle"])
        c, s, ct, st = math.cos(turn), math.sin(turn), math.cos(tilt), math.sin(tilt)
        # The camera stands at +z and looks along -z; the body turns to its left.
        view = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]]) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        ks = sorted({int(k.split("/")[1]) for k in d.files if k.startswith(f"{i}/") and k.count("/") == 2})
        every = np.concatenate([d[f"{i}/{k}/v"] for k in ks]) @ view.T
        if len(d["frame"]):
            mid, size = d["frame"][:3] @ view.T, d["frame"][3]
        else:
            lo, hi = every.min(0), every.max(0)
            mid, size = (lo + hi) / 2, 1.05 * max((hi - lo)[0], (hi - lo)[1] / tall)
        for k in ks:
            v = (d[f"{i}/{k}/v"] @ view.T - mid) / size
            inside = np.repeat((np.abs(v.reshape(-1, 3, 3)[..., :2]) < (.5, tall / 2)).all((1, 2)), 3)
            if not inside.any():
                continue
            v = v[inside]
            v = v + ((i % cols) + .5, -(i // cols + .5) * tall, 0)
            me = bpy.data.meshes.new("m")
            me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 3).tolist())
            n = d[f"{i}/{k}/n"][inside] @ view.T
            me.shade_smooth()
            me.normals_split_custom_set((n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).tolist())
            mat = bpy.data.materials.new("m")
            mat.use_nodes = True
            mat.use_backface_culling = True         # wings have a face for each side in one place
            t = mat.node_tree
            skin = t.nodes["Principled BSDF"]
            skin.inputs["Roughness"].default_value = .85
            if f"{i}/{k}/im" in d.files:
                im = d[f"{i}/{k}/im"]
                key = hash(im.tobytes())
                if key not in images:
                    images[key] = bpy.data.images.new("t", im.shape[1], im.shape[0])
                    images[key].pixels.foreach_set((im[::-1] / 255).astype("f").ravel())
                    images[key].update()
                    images[key].pack()
                uv = d[f"{i}/{k}/uv"][inside] * (1, -1) + (0, 1)
                me.uv_layers.new().data.foreach_set("uv", uv.astype("f").ravel())
                tex = t.nodes.new("ShaderNodeTexImage")
                tex.image = images[key]
            else:
                col = me.attributes.new("c", "BYTE_COLOR", "CORNER")
                col.data.foreach_set("color_srgb", np.hstack([d[f"{i}/{k}/c"][inside] / 255, np.ones((len(v), 1))]).astype("f").ravel())
                tex = t.nodes.new("ShaderNodeVertexColor")
                tex.layer_name = "c"
            t.links.new(tex.outputs[0], skin.inputs["Base Color"])
            me.materials.append(mat)
            scene.collection.objects.link(bpy.data.objects.new("m", me))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(cols, rows * tall), 100
    cam.location = (cols / 2, -rows * tall / 2, 20)
    scene.collection.objects.link(cam)
    scene.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, .1
    sun.rotation_euler = Euler((math.radians(-42), math.radians(-32), 0))
    scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .4, .48, 1)
    r = scene.render
    r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {e.identifier for e in type(r).bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.filepath = int(cols * w), int(rows * h), out
    scene.view_settings.view_transform = "Standard"
    bpy.ops.render.render(write_still=True)
    print("SHEET", out)


if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules or sys.argv[0].endswith("blender.exe"):
        draw(*sys.argv[sys.argv.index("--") + 1:])
    else:
        main()
