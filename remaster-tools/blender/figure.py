"""A character from its shapes to a skinned, painted model.

  blender -b --factory-startup -P figure.py -- twinsen|zoe|zoe_umbrella|zoe_pram|dinofly... [--shapes FILE.npz] [--out DIR] [--size 2048]

Thins what assets/twinsen.py, zoe.py or dinofly.py made, unwraps it, bakes where each texel is and how
open it is, paints from that, and exports body_NNN.glb with one joint per group of
the 1997 body. One metre is 512 world units, as in every export.
"""
import argparse
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
UNIT = 512.0
BODY = dict(twinsen=0, zoe=26, zoe_umbrella=27, zoe_pram=203, dinofly=167, dinofly_rider=166, dinofly_wizard=168)
ap = argparse.ArgumentParser()
ap.add_argument("who", choices=BODY)
ap.add_argument("--shapes", type=Path)
ap.add_argument("--skeleton", type=Path)
ap.add_argument("--out", type=Path)
ap.add_argument("--size", type=int, default=2048)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
number = f"{BODY[a.who]:03}"
a.shapes = a.shapes or ROOT / f"remaster-work/art/{a.who}.npz"
a.skeleton = a.skeleton or ROOT / f"remaster-work/reference/body_{number}.glb"
a.out = a.out or ROOT / f"remaster-work/art/{a.who}"
file = f"body_{number}.glb"
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
look = __import__(a.who.split("_")[0] + "_paint")
getattr(look, "dress", str)(a.who)               # what one body wears and another does not
a.out.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.skeleton))
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    bpy.data.objects.remove(o)
rig.animation_data_clear()
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
rig.data.pose_position = "REST"
scene = bpy.context.scene


def select(*objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def tidy(me):
    """Thinning a flat patch leaves folded triangles with hardly any area; they shade as nicks."""
    bm = bmesh.new()
    bm.from_mesh(me)
    for _ in range(12):
        bmesh.ops.dissolve_degenerate(bm, dist=.6 / UNIT, edges=bm.edges)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=0)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.normal_update()
        bad = [v for v in bm.verts if v.link_faces and min(f.normal.dot(v.normal) for f in v.link_faces) < .2]
        if not bad:
            break
        bmesh.ops.smooth_vert(bm, verts=list({w for v in bad for e in v.link_edges for w in e.verts}), factor=.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    print("FIGURE", me.name, "folds left", len(bad), "open edges", sum(len(e.link_faces) != 2 for e in bm.edges))
    bm.to_mesh(me)
    bm.free()


def seams(me):
    """Cut where the surface turns to another side of a box, in few large pieces: a
    scrap smaller than a texel shows as a speck."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    pairs = np.array([[f.index for f in e.link_faces] for e in bm.edges if len(e.link_faces) == 2])
    normal = np.array([f.normal[:] for f in bm.faces])
    for _ in range(12):
        around = normal.copy()
        np.add.at(around, pairs[:, 0], normal[pairs[:, 1]])
        np.add.at(around, pairs[:, 1], normal[pairs[:, 0]])
        normal = around / np.maximum(np.linalg.norm(around, axis=1, keepdims=True), 1e-9)
    side = np.hstack([normal, -normal]).argmax(1)
    near = [[g.index for e in f.edges for g in e.link_faces if g != f] for f in bm.faces]
    for _ in range(20):
        seen, small = np.zeros(len(side), bool), 0
        for first in range(len(side)):
            if seen[first]:
                continue
            piece, seen[first] = [first], True
            for i in piece:
                for k in near[i]:
                    if not seen[k] and side[k] == side[first]:
                        seen[k] = True
                        piece.append(k)
            edge = [side[k] for i in piece for k in near[i] if side[k] != side[first]]
            if len(piece) < 40 and edge:
                side[piece] = np.bincount(edge).argmax()
                small += 1
        if not small:
            break
    for e in bm.edges:
        e.seam = len(e.link_faces) != 2 or side[e.link_faces[0].index] != side[e.link_faces[1].index]
    bm.to_mesh(me)
    bm.free()


# ---------------------------------------------------------------- meshes
shapes = np.load(a.shapes)
names = list(dict.fromkeys(k.split("/")[0] for k in shapes.files))
parts = []
for number, name in enumerate(names):
    v, f, w = (shapes[f"{name}/{k}"] for k in "vfw")
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) / UNIT, [], f.tolist())
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    for g in range(w.shape[1]):
        vg = o.vertex_groups.new(name=f"group_{g:02d}")
        for value in np.unique(np.round(w[:, g], 3)):
            if value > 0:
                vg.add(np.flatnonzero(np.round(w[:, g], 3) == value).tolist(), float(value), "REPLACE")
    m = o.modifiers.new("thin", "DECIMATE")
    m.ratio = min(1, int(shapes[f"{name}/n"]) / len(f))
    select(o)
    bpy.ops.object.modifier_apply(modifier="thin")
    tidy(o.data)
    o.data.attributes.new("part", "FLOAT", "FACE").data.foreach_set("value", [number + 1.0] * len(o.data.polygons))
    parts.append(o)
select(*parts)
bpy.ops.object.join()
body = bpy.context.object
body.name = body.data.name = a.who
bpy.ops.object.shade_smooth()
seams(body.data)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="CONFORMAL", margin=.006)
if getattr(look, "FLAT", None):
    # Thin or small closed parts have no side to cut along: their two faces are laid flat, seen along an axis.
    bpy.ops.object.mode_set(mode="OBJECT")
    me = body.data
    mark, place, normal = (np.empty(len(me.polygons) * k, "f") for k in (1, 9, 3))
    me.attributes["part"].data.foreach_get("value", mark)
    me.polygons.foreach_get("normal", normal)
    at = np.empty(len(me.vertices) * 3, "f")
    me.vertices.foreach_get("co", at)
    index = np.empty(len(me.loops), "i")
    me.loops.foreach_get("vertex_index", index)
    place, normal = at.reshape(-1, 3)[index].reshape(-1, 3, 3), normal.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2, "f")
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    for i, name in enumerate(names):
        if name in look.FLAT:
            axis, one = look.FLAT[name], mark == i + 1
            uv[one] = place[one][..., [k for k in range(3) if k != axis]]
            uv[one, :, 0] += 20 * (normal[one, axis, None] > 0) + 40 * (place[one][..., 0].mean(1, keepdims=True) > 0) + 100 * i
    me.uv_layers.active.data.foreach_set("uv", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")
# The face gets more of the sheet than the soles.
part = np.empty(len(body.data.polygons), "f")
body.data.attributes["part"].data.foreach_get("value", part)
loops = np.repeat(part, 3).astype(int) - 1
assert len(loops) == len(body.data.loops), "only triangles"
uv = np.empty(len(loops) * 2, "f")
body.data.uv_layers.active.data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
for i, name in enumerate(names):
    uv[loops == i] *= look.SHEET.get(name, 1)
body.data.uv_layers.active.data.foreach_set("uv", uv.ravel())
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(margin=.012, margin_method="FRACTION", rotate=True)      # wide: the engine draws steep sides from small copies
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------------------------------------------------------- bakes
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.bake.margin = 0           # painted from places, so the rest is filled in at the end
mat = bpy.data.materials.new("bake")
mat.use_nodes = True
tree = mat.node_tree
tree.nodes.clear()
output, light = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeEmission")
tree.links.new(light.outputs[0], output.inputs[0])
target = tree.nodes.new("ShaderNodeTexImage")
tree.nodes.active = target
body.data.materials.clear()
body.data.materials.append(mat)
select(body)


def bake(name, socket, samples):
    image = bpy.data.images.new(name, a.size, a.size, float_buffer=True, is_data=True)
    target.image = image
    tree.links.new(socket, light.inputs[0])
    scene.cycles.samples = samples
    bpy.ops.object.bake(type="EMIT")
    px = np.empty(a.size * a.size * 4, "f")
    image.pixels.foreach_get(px)
    return px.reshape(a.size, a.size, 4)[..., :3].astype(float)


geometry = tree.nodes.new("ShaderNodeNewGeometry")
which = tree.nodes.new("ShaderNodeAttribute")
which.attribute_name = "part"
shade = tree.nodes.new("ShaderNodeAmbientOcclusion")
shade.inputs["Distance"].default_value = .14
place = bake("place", geometry.outputs["Position"], 1)
place = np.stack([place[..., 0], place[..., 2], -place[..., 1]], -1) * UNIT
both = tree.nodes.new("ShaderNodeCombineXYZ")
both.inputs[1].default_value = 1
tree.links.new(which.outputs["Fac"], both.inputs[0])
seen = bake("part", both.outputs[0], 1)
# -1 where no triangle lies. A texel half off its piece is an average with nothing, so its place and part are wrong.
number = np.where(seen[..., 1] > .999, np.rint(seen[..., 0]).astype(int), 0) - 1
# What touches the body only at rest, like a cloth over the head, stands aside so neither shades the other.
loose = np.isin(part.astype(int) - 1, [i for i, name in enumerate(names) if name in getattr(look, "LOOSE", ())])
aside = np.unique(np.array([f.vertices[:] for f in body.data.polygons])[loose])
for v in aside:
    body.data.vertices[int(v)].co.z += 4
opening = bake("open", shade.outputs["Color"], 24)[..., 0]
for v in aside:
    body.data.vertices[int(v)].co.z -= 4

# Shade is soft; a lone dark texel is a nick in the mesh.
stack = np.stack([np.roll(opening, (y, x), (0, 1)) for y in range(-2, 3) for x in range(-2, 3)])
stack[np.stack([np.roll(number, (y, x), (0, 1)) for y in range(-2, 3) for x in range(-2, 3)]) != number] = np.nan
opening = np.where(number >= 0, np.nanmedian(np.where(number >= 0, stack, 0), 0), 1)

# ---------------------------------------------------------------- paint
from twinsen_paint import paint  # noqa: E402
worn = lambda some: [n for n in some if n in names]
rgb = paint(place, number, opening, names, look.LOOK, worn(look.FACE), worn(getattr(look, "FAIR", ())))


def fill(c, w):
    """Colour for every texel no triangle covers: smaller copies of a texture mix them in."""
    if len(c) == 1:
        return c / np.maximum(w, 1e-9)
    h = len(c) // 2
    small = fill((c * w).reshape(h, 2, h, 2, 3).sum((1, 3)) / np.maximum(w.reshape(h, 2, h, 2, 1).sum((1, 3)), 1e-9),
                 np.minimum(w.reshape(h, 2, h, 2, 1).sum((1, 3)), 1))
    return c * w + small.repeat(2, 0).repeat(2, 1) * (1 - w)


rgb = fill(rgb, (number >= 0)[..., None].astype(float))
sheet = bpy.data.images.new(a.who, a.size, a.size)
sheet.pixels.foreach_set(np.dstack([rgb, np.ones(rgb.shape[:2])]).astype("f").ravel())
sheet.filepath_raw, sheet.file_format = str(a.out / f"{a.who}.png"), "PNG"
sheet.save()

tree.nodes.clear()
output, skin = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeBsdfPrincipled")
target = tree.nodes.new("ShaderNodeTexImage")
target.image = sheet
skin.inputs["Roughness"].default_value = .8
tree.links.new(target.outputs[0], skin.inputs["Base Color"])
tree.links.new(skin.outputs[0], output.inputs[0])
mat.name = a.who

# ---------------------------------------------------------------- skin and export
select(body)
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
body.parent = rig
body.modifiers.new("skin", "ARMATURE").object = rig
select(body, rig)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out / f"{a.who}.blend"))
bpy.ops.export_scene.gltf(filepath=str(a.out / file), use_selection=True, export_format="GLB", export_yup=True,
                          export_animations=False, export_rest_position_armature=True, export_all_influences=False)
print("FIGURE", len(body.data.polygons), "triangles", len(body.data.vertices), "vertices")
