"""Model the bedroom corner once and render it in one of three looks.

  blender -b --factory-startup -P look_test.py -- --style miniature --out DIR [--samples 256] [--scale 5] [--save FILE]

Styles: miniature, storybook, realistic, and house, the chosen mix: miniature
materials, the realistic bed, and the realistic light a little brighter. Positions are in the game's grid:
x and z in bricks, y in layers of half a brick. They were measured on the
original frame, so the picture lines up with the 1997 one.
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import game_camera as gc

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "remaster-work" / "art" / "look-textures"
CROP = (112, 0, 472, 276)                       # part of the 640x480 frame

ap = argparse.ArgumentParser()
ap.add_argument("--style", choices=("house", "miniature", "storybook", "realistic"), required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--scale", type=int, default=5)
ap.add_argument("--save")
ap.add_argument("--bed", choices=("all", "cloth"), default="all", help="house style: how much of the realistic bed to use")
ap.add_argument("--masks", action="store_true", help="only write one silhouette per prop at 640x480")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
HOUSE = a.style == "house"
MINI, STORY, REAL = a.style in ("miniature", "house"), a.style == "storybook", a.style == "realistic"
OUT = Path(a.out).resolve()
OUT.mkdir(parents=True, exist_ok=True)
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
world = bpy.data.objects.new("GameWorld", None)
scene.collection.objects.link(world)
world.scale = (1, 1, gc.HEIGHT_STRETCH)
cam = gc.make_camera((10, 9, 5))


def P(x, y, z):
    return Vector((x, -z, y / 2))


# ---------------------------------------------------------------- materials
def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c) + (1,)


class Nodes:
    """Short helpers around one material's node tree."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.new("ShaderNodeOutputMaterial")

    def new(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, value, socket):
        if hasattr(value, "is_output"):
            self.t.links.new(value, socket)
        elif value is not None:
            socket.default_value = value

    def uv(self, sx=1, sy=1, kind="UV"):
        m = self.new("ShaderNodeMapping")
        self.put(self.new("ShaderNodeTexCoord").outputs[kind], m.inputs[0])
        m.inputs["Scale"].default_value = (sx, sy, sx)
        return m.outputs[0]

    def noise(self, vec, scale=1, detail=4, rough=.55, warp=0):
        n = self.new("ShaderNodeTexNoise")
        self.put(vec, n.inputs["Vector"])
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", warp)):
            n.inputs[k].default_value = v
        return n.outputs[0]

    def ramp(self, fac, *stops):
        n = self.new("ShaderNodeValToRGB")
        self.put(fac, n.inputs[0])
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for x, (pos, col) in zip(e, stops):
            x.position, x.color = pos, rgb(col) if isinstance(col, str) else (col, col, col, 1)
        return n.outputs[0]

    def mix(self, fac, c1, c2, mode="MIX"):
        n = self.new("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for v, i in ((fac, 0), (c1, 6), (c2, 7)):
            self.put(rgb(v) if isinstance(v, str) else v, n.inputs[i])
        return n.outputs[2]

    def math(self, op, x, y=0.0):
        n = self.new("ShaderNodeMath", operation=op)
        self.put(x, n.inputs[0])
        self.put(y, n.inputs[1])
        return n.outputs[0]

    def image(self, name, vec):
        n = self.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(TEX / name), check_existing=True)
        n.image.colorspace_settings.name = "Non-Color"
        self.put(vec, n.inputs[0])
        return n.outputs[0]

    def bump(self, height, strength, distance=.02, normal=None):
        n = self.new("ShaderNodeBump")
        self.put(height, n.inputs["Height"])
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
        self.put(normal, n.inputs["Normal"])
        return n.outputs[0]

    def dabs(self, colour, amount=.16, scale=9):
        """Brush dabs: cells of slightly different value and warmth, and a wash over the room's height."""
        pos = self.new("ShaderNodeNewGeometry").outputs["Position"]
        warp = self.new("ShaderNodeVectorMath", operation="ADD")
        wob = self.new("ShaderNodeTexNoise")
        self.put(pos, wob.inputs["Vector"])
        wob.inputs["Scale"].default_value = 5
        s = self.new("ShaderNodeVectorMath", operation="SCALE")
        self.put(wob.outputs[1], s.inputs[0])
        s.inputs["Scale"].default_value = .22
        self.put(pos, warp.inputs[0])
        self.put(s.outputs[0], warp.inputs[1])
        stretch = self.new("ShaderNodeMapping")
        self.put(warp.outputs[0], stretch.inputs[0])
        stretch.inputs["Rotation"].default_value = (.5, .3, .6)
        stretch.inputs["Scale"].default_value = (1, .33, 1.6)
        for size, k in ((scale, amount), (scale * 2.6, amount * .6)):
            v = self.new("ShaderNodeTexVoronoi")
            self.put(stretch.outputs[0], v.inputs["Vector"])
            v.inputs["Scale"].default_value = size
            grey = self.new("ShaderNodeSeparateColor")
            self.put(v.outputs["Color"], grey.inputs[0])
            colour = self.mix(1.0, colour, self.ramp(grey.outputs[0], (0, 1 - k * 1.5), (1, 1.0)), "MULTIPLY")
            colour = self.mix(self.math("MULTIPLY", grey.outputs[1], k * .55), colour, "F2B27A", "SOFT_LIGHT")
        return colour

    def surface(self, colour, rough=.6, normal=None, metal=0, coat=0, sheen=0, spec=.5, dab=.16):
        if STORY:
            colour = self.dabs(colour, dab)
            d = self.new("ShaderNodeBsdfDiffuse")
            t = self.new("ShaderNodeBsdfToon")
            t.inputs["Size"].default_value, t.inputs["Smooth"].default_value = .62, .3
            for n in (d, t):
                self.put(colour, n.inputs["Color"])
            m = self.new("ShaderNodeMixShader")
            m.inputs[0].default_value = .5
            self.put(d.outputs[0], m.inputs[1])
            self.put(t.outputs[0], m.inputs[2])
            return m.outputs[0]
        p = self.new("ShaderNodeBsdfPrincipled")
        for k, v in (("Base Color", colour), ("Roughness", rough), ("Normal", normal), ("Metallic", metal),
                     ("Coat Weight", coat), ("Coat Roughness", .25), ("Sheen Weight", sheen), ("Specular IOR Level", spec)):
            self.put(v, p.inputs[k])
        return p.outputs[0]

    def done(self, shader):
        self.put(shader, self.out.inputs[0])
        return self.m


def wood(name, dark, mid, light):
    n = Nodes(name)
    if MINI:       # carved and stained by hand: broad grain, tool marks, matte wax
        g = n.noise(n.uv(1.6, 15), 1, 3, .6, 1.2)
        c = n.ramp(g, (.28, dark), (.5, mid), (.74, light))
        wear = n.noise(n.uv(1, 1, "Object"), 4, 5)
        c = n.mix(n.math("MULTIPLY", n.ramp(wear, (.52, 0.0), (.7, 1.0)), .3), c, light)
        b = n.bump(n.noise(n.uv(3, 9), 1.4, 1), .55, .035, n.bump(g, .5, .012))
        return n.done(n.surface(c, .58, b, coat=.12))
    if REAL:       # fine pores under satin varnish
        g = n.noise(n.uv(1.1, 26), 1, 8, .62, .7)
        pores = n.noise(n.uv(5, 150), 1, 2, .5)
        c = n.mix(.35, n.ramp(g, (.3, dark), (.52, mid), (.75, light)), n.ramp(pores, (.35, dark), (.6, light)), "MULTIPLY")
        c = n.mix(.55, c, n.ramp(g, (.3, dark), (.52, mid), (.75, light)))
        return n.done(n.surface(c, n.ramp(g, (.3, .42), (.8, .3)), n.bump(pores, .12, .004), coat=.35))
    g = n.noise(n.uv(.9, 11), 1, 2, .5, 1.6)
    return n.done(n.surface(n.ramp(g, (.3, dark), (.38, mid), (.62, mid), (.72, light)), dab=.12))


def cloth(name, dark, light, weave=60, soft=.5):
    n = Nodes(name)
    if MINI:       # felt and coarse linen at doll's-house scale
        f = n.noise(n.uv(1, 1, "Object"), 48, 6, .75)
        tone = n.noise(n.uv(1, 1, "Object"), 3, 3)
        if name != "blanket":
            h = n.mix(.35, f, tone)
            return n.done(n.surface(n.ramp(h, (.32, dark), (.66, light)), .95, n.bump(f, .75, .016), sheen=.5, spec=.15))
        xyz = n.new("ShaderNodeSeparateXYZ")        # knitted V stitches
        n.put(n.uv(11, 11), xyz.inputs[0])
        side = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", xyz.outputs[0]), .5))
        row = n.math("SINE", n.math("MULTIPLY", n.math("SUBTRACT", xyz.outputs[1], n.math("MULTIPLY", side, 1.5)), math.tau))
        groove = n.math("SUBTRACT", 1.0, n.math("POWER", n.math("MULTIPLY", side, 2), 6))
        yarn = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", row, .5), .5), groove)
        h = n.math("ADD", n.math("MULTIPLY", yarn, .75), n.math("MULTIPLY", f, .25))
        return n.done(n.surface(n.ramp(h, (0.0, dark), (1.0, light)), .95, n.bump(h, .9, .035), sheen=.45, spec=.12))
    if REAL:
        c = n.new("ShaderNodeTexChecker")
        n.put(n.uv(), c.inputs[0])
        c.inputs["Scale"].default_value = weave * 1.6
        f = n.noise(n.uv(), 9, 4)
        h = n.mix(.3, f, c.outputs[1])
        return n.done(n.surface(n.ramp(h, (.2, dark), (.8, light)), .85, n.bump(c.outputs[1], .16, .003), sheen=.35, spec=.25))
    return n.done(n.surface(n.ramp(n.noise(n.uv(1, 1), 3.2, 2), (.35, dark), (.65, light)), dab=.05 if name in ("curtain", "linen") else .15))


def paint(name, colour, rough=.6, metal=0, bump=.25):
    n = Nodes(name)
    v = n.noise(n.uv(1, 1, "Object"), 7 if MINI else 18, 4)
    c = n.mix(n.ramp(v, (.3, .0), (.8, .3)), colour, "101418")
    return n.done(n.surface(c, rough, n.bump(v, bump if MINI else bump * .3, .02), metal, dab=.1))


def paper_material(name, ground, motif, eye):
    n = Nodes(name)
    vec = n.uv(.5, .5)
    m = n.image("paper.png" if REAL else "paper_hand.png", vec)
    c = n.mix(m, ground, motif)
    c = n.mix(n.ramp(m, (.3, 0.0), (.35, 1.0), (.37, 1.0), (.42, 0.0)), c, eye)
    age = n.noise(n.uv(), 1.3, 5)
    c = n.mix(n.ramp(age, (.35, .0), (.8, .28)), c, motif)
    if MINI:       # block-printed paper glued on card: raised ink and slight cockling
        b = n.bump(m, .5, .012, n.bump(n.noise(n.uv(), 2.2, 3), .35, .05))
        return n.done(n.surface(c, .82, b, spec=.25))
    return n.done(n.surface(c, n.mix(m, (.62,) * 3 + (1,), (.4,) * 3 + (1,)), n.bump(m, .15, .003), dab=.13))


def dado_material():
    n = Nodes("dado")
    s = n.new("ShaderNodeSeparateColor")
    n.put(n.image("dado.png", n.uv(.5, .5)), s.inputs[0])
    light, dark, flower = s.outputs
    c = n.mix(dark, "29484C", "152A30")
    c = n.mix(light, c, "4A7674" if not STORY else "5C918A")
    c = n.mix(flower, c, {MINI: "3C93BE", STORY: "46B4E0", REAL: "2F7FA8"}[True])
    h = n.math("ADD", light, flower)
    return n.done(n.surface(c, .8 if MINI else .5, n.bump(h, .55 if MINI else .15, .012 if MINI else .003), spec=.3, dab=.12))


def floor_material():
    n = Nodes("floor")
    r = n.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    if MINI:
        base = n.ramp(r, (0, "8F6654"), (.35, "A67B67"), (.7, "B58B76"), (1, "987060"))
        v = n.noise(n.uv(1, 1, "Object"), 5, 6, .65)
        c = n.mix(n.ramp(v, (.35, .55), (.65, 0.0)), base, "6E4C40")
        c = n.mix(n.ramp(n.noise(n.uv(1, 1, "Object"), 28, 3), (.6, 0.0), (.72, .35)), c, "D2B09C")
        b = n.bump(n.noise(n.uv(1, 1, "Object"), 3.2, 3), .5, .06, n.bump(v, .4, .02))
        return n.done(n.surface(c, n.ramp(v, (.3, .38), (.7, .62)), b, coat=.18))
    if REAL:
        base = n.ramp(r, (0, "7F5A4B"), (.4, "906A5A"), (.75, "9F7867"), (1, "866457"))
        v = n.noise(n.uv(1, 3, "Object"), 3.4, 9, .68, .5)
        c = n.mix(n.ramp(v, (.3, .6), (.7, 0.0)), base, "684334")
        pits = n.noise(n.uv(1, 1, "Object"), 70, 3)
        return n.done(n.surface(c, n.ramp(v, (.3, .22), (.7, .46)), n.bump(pits, .12, .004, n.bump(v, .12, .02))))
    base = n.ramp(r, (0, "B96F52"), (.35, "CC8562"), (.7, "D99A74"), (1, "BE7A63"))
    return n.done(n.surface(base, dab=.17))


def glow(name, colour, strength):
    n = Nodes(name)
    e = n.new("ShaderNodeEmission")
    n.put(rgb(colour), e.inputs[0])
    e.inputs[1].default_value = strength
    return n.done(e.outputs[0])


def shade_material():
    """Lit parchment behind metal scrolls. Inside, plain warm lining."""
    n = Nodes("shade")
    k = {MINI: 1.15, STORY: 1.0, REAL: 1.5}[True]
    m = n.image("filigree.png", n.uv())
    coord = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), coord.inputs[0])
    lit = n.new("ShaderNodeEmission")
    n.put(n.ramp(coord.outputs[1], (0, "F2A238"), (.5, "C8741E"), (1, "8A4310")), lit.inputs[0])
    lit.inputs[1].default_value = k
    metal = n.surface(rgb({MINI: "E3D6BC", STORY: "F6EACB", REAL: "DCD2BE"}[True]), .4, n.bump(m, .8, .02), 0 if STORY else .85)
    front = n.new("ShaderNodeMixShader")
    n.put(n.ramp(m, (.25, 0.0), (.45, 1.0)), front.inputs[0])
    n.put(lit.outputs[0], front.inputs[1])
    n.put(metal, front.inputs[2])
    inner = n.new("ShaderNodeEmission")
    n.put(n.ramp(coord.outputs[1], (.45, "FFE2A0"), (1, "F0A24A")), inner.inputs[0])
    inner.inputs[1].default_value = k * .95
    both = n.new("ShaderNodeMixShader")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Backfacing"], both.inputs[0])
    n.put(front.outputs[0], both.inputs[1])
    n.put(inner.outputs[0], both.inputs[2])
    return n.done(both.outputs[0])


W = {MINI: ("5F4433", "8C6A50", "AE8C6C"), STORY: ("7C4A30", "AC6F4A", "CC9266"), REAL: ("3B281D", "68493A", "8A6650")}[True]
D = {MINI: ("3E2B1F", "604632", "80624A"), STORY: ("553019", "824C2A", "A2683E"), REAL: ("2A180E", "4C2D1A", "6B452A")}[True]
M = dict(
    wood=wood("wood", *W), moulding=wood("moulding", *W), door=wood("door", *D),
    upper=paper_material("upper", *{MINI: ("5F8B98", "223E4A", "93B4B8"), STORY: ("6CA9AE", "2B5766", "B4DAD2"), REAL: ("4C7380", "1D3641", "7C9CA4")}[True]),
    dado=dado_material(), floor=floor_material(),
    trim=paint("trim", {MINI: "1F3B40", STORY: "28545A", REAL: "1A3237"}[True], .55, bump=.4),
    line=paint("line", {MINI: "8A7480", STORY: "CFA0A6", REAL: "6E5F6B"}[True], .5),
    grout=paint("grout", {MINI: "4A3A36", STORY: "5B3A3A", REAL: "3A302D"}[True], .95),
    brass=paint("brass", {MINI: "B98548", STORY: "E0A24C", REAL: "A87A42"}[True], .34, 0 if STORY else .8),
    iron=paint("iron", "1B1E24", .5, 0 if STORY else .5),
    teal=cloth("teal", *{MINI: ("23474D", "3F6E73"), STORY: ("2F6A70", "4B9294"), REAL: ("1E3D43", "355D63")}[True]),
    blanket=cloth("blanket", *{MINI: ("1F414A", "42707A"), STORY: ("2C666E", "58A2A2"), REAL: ("1B3940", "3B666C")}[True], weave=40),
    linen=cloth("linen", *{MINI: ("D9BC86", "F3E0B4"), STORY: ("F0CC8C", "FFECC0"), REAL: ("CDB78F", "E9DAB9")}[True], weave=90),
    curtain=cloth("curtain", *{MINI: ("CFA772", "F0D6A2"), STORY: ("EBBE82", "FFE4B0"), REAL: ("C2A379", "E3CDA2")}[True], weave=80),
    wax=paint("wax", "EFE8D8", .5), flame=glow("flame", "FFC46A", 12), shade=shade_material(),
    sky=glow("sky", {MINI: "5F98A6", STORY: "7CC4CC", REAL: "5B8FA6"}[True], {MINI: .8, STORY: .85, REAL: 1.1}[True]),
)

BED = {}
if HOUSE:           # the bed keeps the realistic materials
    MINI, REAL = False, True
    BED = dict(teal=cloth("bed_teal", "1E3D43", "355D63"), blanket=cloth("bed_blanket", "1B3940", "3B666C", weave=40),
               linen=cloth("bed_linen", "CDB78F", "E9DAB9", weave=90))
    if a.bed == "all":
        BED["wood"] = wood("bed_wood", "3B281D", "68493A", "8A6650")
    MINI, REAL = True, False

# ----------------------------------------------------------------- geometry
PROPS = {}


def prop(name, anchor):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.parent = world
    e.location = P(*anchor)
    PROPS[name] = e
    return e


def add(name, bm, mat, owner=None, bevel=0.0, smooth=False, carve=True, segments=3):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if bm.faces and not smooth else None
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.parent = owner or world
    if owner:
        me.transform(Matrix.Translation(-owner.location))
    in_bed = owner and owner.name == "L00_block_054"
    me.materials.append(BED[mat] if in_bed and mat in BED else M[mat])
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel * (1.5 if MINI else 1.2 if STORY else 1), 1 if MINI and carve else segments, "ANGLE"
        if MINI and carve:
            s = o.modifiers.new("cut", "SUBSURF")
            s.subdivision_type, s.levels, s.render_levels = "SIMPLE", 2, 3
            t = bpy.data.textures.get("hand") or bpy.data.textures.new("hand", "CLOUDS")
            t.noise_scale = .35
            d = o.modifiers.new("hand", "DISPLACE")
            d.texture, d.texture_coords, d.strength, d.mid_level = t, "GLOBAL", .05, .5
    if smooth or bevel:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if not smooth:
            me.set_sharp_from_angle(angle=math.radians(35))
    return o


def grain_uv(bm, axis):
    uv = bm.loops.layers.uv.verify()
    ox, oy = random.uniform(0, 50), random.uniform(0, 50)
    others = [i for i in range(3) if i != axis]
    for f in bm.faces:
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (c[axis] + ox, (-c[0] if axis == 1 else c[others[0]]) + c[others[1]] * 1.13 + oy)


def solid(name, ring_a, ring_b, mat, owner=None, axis=0, bevel=.02, **kw):
    """Prism between two matching rings of game points. axis is Blender's, for the grain."""
    bm = bmesh.new()
    A, B = [bm.verts.new(P(*p)) for p in ring_a], [bm.verts.new(P(*p)) for p in ring_b]
    bm.faces.new(A)
    bm.faces.new(reversed(B))
    for i in range(len(A)):
        j = (i + 1) % len(A)
        bm.faces.new((A[j], A[i], B[i], B[j]))
    grain_uv(bm, axis)
    return add(name, bm, mat, owner, bevel, **kw)


def box(name, x0, y0, z0, x1, y1, z1, mat, owner=None, bevel=.02, axis=None, **kw):
    size = (x1 - x0, z1 - z0, (y1 - y0) / 2)
    axis = size.index(max(size)) if axis is None else axis
    return solid(name, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
                 [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], mat, owner, axis, bevel, **kw)


def lathe(name, centre, profile, mat, owner=None, steps=72, repeat=5, cap=False):
    """Turn (radius, layer) pairs around the vertical through centre."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new(P(centre[0] + r * math.cos(k / steps * math.tau), y, centre[1] - r * math.sin(k / steps * math.tau)))
              for k in range(steps)] for r, y in profile]
    for i in range(len(rings) - 1):
        for k in range(steps):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % steps], rings[i + 1][(k + 1) % steps], rings[i + 1][k]))
            f.smooth = True
            for l, (u, v) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (u / steps * repeat, v / (len(rings) - 1))
    if cap:
        bm.faces.new(rings[-1])
    return add(name, bm, mat, owner, smooth=True)


def smooth_profile(points, n=8):
    """Catmull-Rom through the profile points."""
    p = [points[0], *points, points[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for s in range(n):
            t = s / n
            out.append(tuple(.5 * (2 * p[i][k] + (p[i + 1][k] - p[i - 1][k]) * t + (2 * p[i - 1][k] - 5 * p[i][k] + 4 * p[i + 1][k] - p[i + 2][k]) * t * t
                                   + (3 * p[i][k] - p[i - 1][k] - 3 * p[i + 1][k] + p[i + 2][k]) * t ** 3) for k in (0, 1)))
    return out + [points[-1]]


def sheet(name, fn, nu, nv, mat, owner=None, su=1, sv=1, thick=.02):
    """Cloth from fn(u, v) in game points."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    g = [[bm.verts.new(P(*fn(i / nu, j / nv))) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (u / nu * su, v / nv * sv)
    o = add(name, bm, mat, owner, smooth=True)
    if thick:
        s = o.modifiers.new("thick", "SOLIDIFY")
        s.thickness = thick
    return o


# Walls: horizontal bands around one opening each.
def cut(rect, hole):
    (u0, y0, u1, y1), (a0, b0, a1, b1) = rect, hole
    if a0 >= u1 or a1 <= u0 or b0 >= y1 or b1 <= y0:
        return [rect]
    parts = [(u0, y0, a0, y1), (a1, y0, u1, y1), (max(u0, a0), y0, min(u1, a1), b0), (max(u0, a0), b1, min(u1, a1), y1)]
    return [r for r in parts if r[2] - r[0] > 1e-4 and r[3] - r[1] > 1e-4]


BANDS = [(8, 8.45, "trim", .07), (8.45, 8.5, "line", .078), (8.5, 10.71, "dado", 0), (10.71, 10.76, "line", .068),
         (10.76, 11.05, "trim", .06), (11.05, 15.03, "upper", 0), (15.03, 15.08, "line", .05), (15.08, 16.02, "trim", .035)]
DOOR = (5.8, 7, 8.17, 14.15)
WINDOW = (7.02, 11.25, 9.28, 15.0)
for side, hole, u0, u1 in (("left", DOOR, 1, 13), ("right", WINDOW, 5, 16)):
    for y0, y1, mat, proud in BANDS:
        for u, v, uu, vv in cut((u0, y0, u1, y1), hole):
            bm = bmesh.new()
            q = [(u, v), (uu, v), (uu, vv), (u, vv)]
            at = (lambda s, y, d: P(5 + d, y, s)) if side == "left" else (lambda s, y, d: P(s, y, 1 + d))
            F, B = [bm.verts.new(at(s, y, proud)) for s, y in q], [bm.verts.new(at(s, y, -.4)) for s, y in q]
            bm.faces.new(F)
            for i in range(4):
                bm.faces.new((F[i], B[i], B[(i + 1) % 4], F[(i + 1) % 4]))
            uvl = bm.loops.layers.uv.verify()
            for f in bm.faces:
                for l in f.loops:
                    c = l.vert.co
                    l[uvl].uv = ((-c.y if side == "left" else c.x), c.z)
            add(f"wall_{side}_{mat}", bm, mat, bevel=.012 if proud else 0, carve=False)

# Moulding: profile as (distance back from the wall face, layer), mitred at the corner.
prof = smooth_profile([(0, 16.0), (-.13, 16.05), (-.18, 16.2), (-.12, 16.38), (-.02, 16.47)], 6)
prof += [(.03, 16.3), (.075, 16.38)]
prof += smooth_profile([(.08, 16.46), (.16, 16.48), (.24, 16.56), (.31, 16.72), (.38, 16.82), (.43, 16.82)], 6)
prof += [(.445, 16.66), (.475, 16.7)]
prof += smooth_profile([(.475, 16.84), (.53, 16.95), (.6, 16.9), (.64, 16.7)], 6)
prof += [(.64, 16.0)]
for name, run in (("moulding_left", lambda u, y, e: (5 - u, y, 1 - u if e == 0 else 13)),
                  ("moulding_right", lambda u, y, e: (5 - u if e == 0 else 16, y, 1 - u)),
                  ("moulding_low", lambda u, y, e: (16 - u * 1.0, y - 5, 2 if e == 0 else 10))):
    solid(name, [run(u, y, 0) for u, y in prof], [run(u, y, 1) for u, y in prof], "moulding",
          axis=0 if name == "moulding_right" else 1, bevel=0).data.shade_smooth()
    bpy.data.objects[name].data.set_sharp_from_angle(angle=math.radians(40))
box("low_wall", 15.4, 8, 2, 15.98, 11, 10, "trim", bevel=0)

# Floor: loose slabs over grout.
box("grout", 4, 7.5, 1, 16, 7.93 if not REAL else 7.96, 13, "grout", bevel=0)
bm = bmesh.new()
gap = .024 if REAL else .034
for i in range(4, 16):
    for k in range(1, 13):
        j = .012 if MINI else 0
        h = [random.uniform(-.03, .012) if MINI else random.uniform(-.004, .004) for _ in range(4)]
        x, z = i + random.uniform(-j, j), k + random.uniform(-j, j)
        c = [(x + gap, z + gap), (x + 1 - gap, z + gap), (x + 1 - gap, z + 1 - gap), (x + gap, z + 1 - gap)]
        T, B = [bm.verts.new(P(p, 8 + e, q)) for (p, q), e in zip(c, h)], [bm.verts.new(P(p, 7.7, q)) for p, q in c]
        bm.faces.new(T)
        for s in range(4):
            bm.faces.new((T[s], B[s], B[(s + 1) % 4], T[(s + 1) % 4]))
add("floor", bm, "floor", bevel=.022 if MINI else .012, carve=False)

# Door.
o = prop("door", (4, 8, 5))
box("jamb_a", 4.5, 8, 5.76, 5.06, 14.14, 5.92, "wood", o)
box("jamb_b", 4.5, 8, 8.06, 5.06, 14.14, 8.22, "wood", o)
box("lintel", 4.5, 13.9, 5.76, 5.065, 14.18, 8.22, "wood", o)
box("leaf", 4.5, 8, 5.9, 4.6, 14, 8.07, "door", o, axis=2)
arch = [(6.12, 8.4), (7.86, 8.4), (7.86, 12.5)] + [(6.99 + .87 * math.cos(t), 12.5 + .95 * math.sin(t)) for t in (i / 16 * math.pi for i in range(1, 16))] + [(6.12, 12.5)]
small = [(6.99 + (z - 6.99) * .83, 10.9 + (y - 10.9) * .92) for z, y in arch]
for i in range(len(arch)):
    j = (i + 1) % len(arch)
    solid("door_frame", [(4.58, *reversed(p)) for p in (arch[i], arch[j], small[j], small[i])],
          [(4.69, *reversed(p)) for p in (arch[i], arch[j], small[j], small[i])], "wood", o, 2, .012, carve=False)
for k in range(4):
    z = 6.3 + k * .355
    box("plank", 4.58, 8.62, z, 4.625, 12.55 + .72 * math.sin(math.acos(min(1, abs(z + .17 - 6.99) / .8))), z + .335, "door", o, .012, 2)
lathe("knob", (4.76, 6.0), [(.0, 10.38), (.05, 10.42), (.065, 10.52), (.05, 10.62), (0, 10.66)], "iron", o, 20)

# Window, curtains.
o = prop("window", (6, 8, 0))
box("sky", 6.8, 11, .35, 9.5, 15.3, .4, "sky", o, 0)
x0, y0, x1, y1 = WINDOW
box("sill", x0 - .14, 11.02, .8, x1 + .14, 11.32, 1.2, "wood", o)
box("stile_a", x0, 11.25, .82, x0 + .17, y1, 1.06, "wood", o)
box("stile_b", x1 - .17, 11.25, .82, x1, y1, 1.06, "wood", o)
box("rail", x0, 11.3, .82, x1, 11.62, 1.05, "wood", o)
box("head", x0, 14.7, .82, x1, y1 + .05, 1.05, "wood", o)
box("mullion", 8.08, 11.5, .84, 8.21, y1, 1.03, "wood", o)
box("bar", x0, 13.25, .85, x1, 13.45, 1.01, "wood", o)
box("catch", 8.11, 13.12, 1.02, 8.18, 13.58, 1.1, "iron", o, .01, carve=False)


def off_wall(x, y, d):
    """A point d in front of the right wall that keeps its place in the picture."""
    return x + d, y + 1.6 * d, 1 + d


def rod(name, p, q, r, mat, owner):
    p, q = P(*p), P(*q)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=(q - p).length)
    bm.transform(Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return add(name, bm, mat, owner, smooth=True)


rod("rod", off_wall(6.42, 15.1, .17), off_wall(9.62, 15.1, .17), .028, "iron", o)
for x in (6.4, 9.64):
    c = off_wall(x, 15.1, .17)
    lathe("finial", (c[0], c[2]), [(0, c[1] - .17), (.06, c[1] - .12), (.085, c[1]), (.06, c[1] + .12), (0, c[1] + .17)], "iron", o, 24)


def curtain(name, top, tie, bottom, tie_y, seed):
    n = 7
    rnd = random.Random(seed)
    ph = [rnd.uniform(-.5, .5) for _ in range(4)]

    def edge(y, side):
        if y >= tie_y:
            t = max(0, 15.12 - y) / (15.12 - tie_y)
            return top[side] + (tie[side] - top[side]) * (t ** 1.35)
        t = (tie_y - y) / (tie_y - 9.1)
        return tie[side] + (bottom[side] - tie[side]) * min(1, t * 1.6) ** .6

    def at(u, v):
        y = 15.18 - v * (15.18 - 9.1)
        w = edge(y, 1) - edge(y, 0)
        pinch = math.exp(-((y - tie_y) / .35) ** 2)
        amp = min(.075, .085 * (.5 + w * .5)) * (1 - .45 * pinch)
        wave = math.sin(u * n * math.tau + ph[0] * v * 3) + .3 * math.sin(u * n * 2.3 * math.tau + ph[1] + v * 4 * ph[2])
        x = edge(y, 0) + w * (u + .012 * math.sin(u * 31 + v * 9))
        hem = .07 * math.sin(u * n * math.tau + 1) * (v > .97) + .04 * math.sin(u * n * math.tau) * (v < .03)
        return off_wall(x, y + hem, .17 + amp * wave * .85)

    s = sheet(name, at, 180, 90, "curtain", o, 1.5, 3, .012)
    for k in range(5):
        c = off_wall(top[0] + (top[1] - top[0]) * (k + .5) / 5, 15.12, .24)
        bpy.ops.mesh.primitive_torus_add(major_radius=.052, minor_radius=.014, major_segments=24, minor_segments=8,
                                         location=P(*c), rotation=(0, math.pi / 2, 0))
        r = bpy.context.object
        r.data.materials.append(M["iron"])
        r.data.shade_smooth()
        r.parent = o
        r.matrix_parent_inverse = Matrix.Translation(-o.location)
    band = sheet(name + "_tie", lambda u, v: off_wall(tie[0] - .05 + (tie[1] - tie[0] + .1) * u, tie_y + .14 - .3 * v - .16 * (u if name.endswith("a") else 1 - u),
                                                      .17 + .13 * math.sin(math.pi * u)), 24, 4, "teal", o, 1, .2, .03)
    return s, band


curtain("curtain_a", (6.5, 7.93), (6.54, 7.03), (6.52, 7.22), 11.35, 1)
curtain("curtain_b", (8.0, 9.44), (8.94, 9.4), (8.8, 9.42), 11.45, 2)

# Floor lamp and wall lamp share the shade.
o = prop("L00_block_030", (5, 8, 5))
c = (5.5, 5.48)
lathe("lamp_foot", c, smooth_profile([(.40, 8.0), (.445, 8.06), (.43, 8.18), (.33, 8.42), (.2, 8.6), (.135, 8.7), (.165, 8.78), (.155, 8.9), (.12, 9.0), (.1, 9.4), (.082, 10.4), (.075, 11.9)], 6), "brass", o)
lathe("lamp_shade", c, [(.53, 11.8), (.375, 14.0)], "shade", o)
lathe("lamp_rim_low", c, smooth_profile([(.52, 11.76), (.55, 11.8), (.535, 11.88)], 5), "brass", o)
lathe("lamp_rim_top", c, smooth_profile([(.375, 13.94), (.395, 14.0), (.375, 14.05)], 5), "brass", o)
o = prop("L00_block_090", (5, 13, 2))
c = (5.5, 2.5)
lathe("sconce_shade", c, [(.295, 13.8), (.205, 15.0)], "shade", o, repeat=4)
lathe("sconce_rim", c, smooth_profile([(.29, 13.77), (.31, 13.8), (.298, 13.85)], 4), "brass", o)
lathe("sconce_cup", c, smooth_profile([(.0, 13.15), (.07, 13.2), (.05, 13.35), (.1, 13.6), (.12, 13.75)], 6), "brass", o)
rod("sconce_arm", (5.0, 13.25, 2.5), (5.5, 13.3, 2.5), .035, "brass", o)
rod("sconce_plate", (5.0, 13.2, 2.5), (5.07, 13.2, 2.5), .17, "brass", o)
rod("sconce_boss", (5.06, 13.2, 2.5), (5.12, 13.2, 2.5), .1, "brass", o)

# Chair, back to the left wall.
o = prop("L00_block_048", (5, 8, 3))
x0, x1, z0, z1 = 5.1, 5.97, 3.0, 3.93
for z in (z0, z1 - .11):
    pr = [(x0 + .04, 8), (x0 + .15, 8), (x0 + .13, 9.5), (x0 + .05, 12.05), (x0 - .05, 12.05), (x0 + .02, 9.5)]
    solid("chair_post", [(x, y, z) for x, y in pr], [(x, y, z + .11) for x, y in pr], "wood", o, 2, .016)
    box("chair_leg", x1 - .13, 8, z, x1 - .02, 9.3, z + .11, "wood", o, .016)
    box("chair_side", x0 + .1, 8.85, z + .025, x1 - .08, 9.0, z + .085, "wood", o, .01)
for y, h in ((9.95, .27), (10.55, .3), (11.15, .3), (11.7, .27)):
    x = x0 + .085 - (y - 9.5) * .032
    box("chair_slat", x - .025, y - h / 2, z0 + .07, x + .03, y + h / 2, z1 - .07, "wood", o, .014)
box("chair_apron", x0 + .03, 9.12, z0 + .01, x1 - .02, 9.38, z1 - .01, "wood", o, .02, 0)


def cushion(cx, cy, cz, sx, sz, h, sag=0):
    def at(u, v, top=1):
        p, q = u * 2 - 1, v * 2 - 1
        e = (max(0, 1 - abs(p) ** 5) * max(0, 1 - abs(q) ** 5)) ** .5
        s = 1 - .05 * (1 - e) * 0
        return cx + p * sx / 2 * s, cy + top * h * e, cz + q * sz / 2 * s
    return at


for t in (1, -.4):
    f = cushion(x0 + .46, 9.42, (z0 + z1) / 2, .88, .95, .2)
    sheet("chair_seat", lambda u, v: f(u, v, t), 30, 30, "teal", o, 1, 1, 0)

# Bed.
o = prop("L00_block_054", (9, 8, 1))
L, R, Z0, Z1 = 9.2, 11.64, 1.5, 4.55
for x in (L, R - .02):
    pr = [(Z0 + .19, 8), (Z0, 8), (Z0, 9.7), (Z0 - .1, 10.4), (Z0 - .4, 11.95), (Z0 - .2, 12.0), (Z0 + .09, 10.45), (Z0 + .19, 9.7)]
    solid("bed_head_post", [(x, y, z) for z, y in pr], [(x + .2, y, z) for z, y in pr], "wood", o, 2, .022)
    box("bed_foot_post", x, 8, Z1, x + .2, 11.0, Z1 + .2, "wood", o, .025)
for y0, y1 in ((11.2, 11.76), (10.5, 10.9)):
    z = lambda y: Z0 + .02 - (y - 10.4) * .193
    solid("bed_head_rail", [(L + .1, y0, z(y0) - .05), (L + .1, y0, z(y0) + .06), (L + .1, y1, z(y1) + .06), (L + .1, y1, z(y1) - .05)],
          [(R + .08, y0, z(y0) - .05), (R + .08, y0, z(y0) + .06), (R + .08, y1, z(y1) + .06), (R + .08, y1, z(y1) - .05)], "wood", o, 0, .018)
box("bed_head_panel", L + .1, 8.3, Z0 + .03, R + .08, 9.9, Z0 + .12, "wood", o)
for y0, y1 in ((8.18, 8.98), (9.42, 9.84), (10.26, 10.74)):
    box("bed_foot_rail", L + .1, y0, Z1 + .05, R + .08, y1, Z1 + .15, "wood", o, .018)
for x in (L + .03, R + .03):
    box("bed_side", x, 8.3, Z0 + .1, x + .11, 9.05, Z1 + .1, "wood", o)


def spread(u, v):
    """Blanket: flat on top, rolling over both long edges."""
    s = u * 2 - 1
    half = (R - L) / 2 - .06
    k = min(1, abs(s) / .8)
    over = max(0, (abs(s) - .8) / .2)
    x = (L + R) / 2 + .09 + math.copysign(half * (.93 * k + .07 * math.sin(over * math.pi / 2)), s)
    y = 9.83 - 1.1 * over ** 1.5 - .06 * k ** 6
    z = Z0 + .15 + v * (Z1 - Z0 - .12)
    fold = .045 * math.sin(z * 2.7 + x * 1.3) * math.sin(x * 3.1 - z * .8) + .018 * math.sin(z * 9 + x * 5)
    crease = .05 * math.sin(z * 11 + 2 * math.sin(z * 3)) * over
    return x + crease * .3 * math.copysign(1, s), y + fold * (1 - over) * (1.6 if not REAL else 1.2), z


box("mattress", L + .12, 8.4, Z0 + .12, R, 9.6, Z1 + .02, "teal", o, .05, carve=False)
sheet("blanket", spread, 90, 110, "blanket", o, 2.4, 3, .03)
for cx, turn in ((9.98, .06), (11.02, -.05)):
    for top in (1, -.35):
        def pillow(u, v):
            p, q = u * 2 - 1, v * 2 - 1
            e = (max(0, 1 - abs(p) ** 3.2) * max(0, 1 - abs(q) ** 3.2)) ** .55
            pinch = 1 - .1 * (1 - abs(p * q)) * (abs(p) ** 4 + abs(q) ** 4) / 2
            X, Z = p * .5 * pinch, q * .42 * pinch
            wr = .035 * math.sin(p * 7 + q * 4) * math.sin(q * 6 - p * 3) * e
            return cx + X * math.cos(turn) - Z * math.sin(turn), 10.12 - q * .26 + top * (.42 * e + wr), 2.02 + Z * math.cos(turn) + X * math.sin(turn)
        sheet("pillow", pillow, 40, 36, "linen", o, 1, 1, 0)

# Nightstand and candle.
o = prop("L00_block_080", (12, 8, 1))
box("stand_body", 12.14, 8.1, 1.05, 13.86, 10.75, 1.78, "wood", o, .02, 2)
box("stand_top", 12.04, 10.74, 1.02, 13.94, 11.0, 1.92, "wood", o, .03)
box("stand_foot", 12.08, 8, 1.02, 13.92, 8.24, 1.85, "wood", o, .02)
for x in (12.24, 13.05):
    ar = [(x, 8.42), (x + .7, 8.42), (x + .7, 9.95)] + [(x + .35 + .35 * math.cos(t), 9.95 + .42 * math.sin(t)) for t in (i / 10 * math.pi for i in range(1, 10))] + [(x, 9.95)]
    solid("stand_door", [(p, q, 1.77) for p, q in ar], [(p, q, 1.83) for p, q in ar], "wood", o, 2, .014, carve=False)
    inn = [(x + .35 + (p - x - .35) * .72, 9.4 + (q - 9.4) * .76) for p, q in ar]
    solid("stand_panel", [(p, q, 1.8) for p, q in inn], [(p, q, 1.85) for p, q in inn], "door", o, 2, .012, carve=False)
o = prop("L00_block_087", (12, 11, 1))
c = (12.5, 1.5)
lathe("candlestick", c, smooth_profile([(.22, 11.0), (.24, 11.08), (.18, 11.12), (.06, 11.2), (.05, 11.35), (.075, 11.45), (.04, 11.6), (.075, 11.85), (.08, 11.95), (.05, 11.97)], 6), "brass", o)
lathe("candle", c, [(.045, 11.9), (.043, 12.7), (.03, 12.75), (0, 12.74)], "wax", o, 24)
lathe("flame", c, smooth_profile([(0, 12.76), (.022, 12.84), (.024, 12.92), (.0, 13.16)], 6), "flame", o, 16)
box("cabinet", 5, 8, 9.02, 5.98, 11, 12, "wood", bevel=.03)

bpy.context.view_layer.update()

# ------------------------------------------------------------------- output
r = scene.render
r.film_transparent = True
r.image_settings.color_mode = "RGBA"
if a.masks:
    r.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "OFF"
    scene.display.shading.light, scene.display.shading.color_type = "FLAT", "OBJECT"
    for name, e in PROPS.items():
        for x in scene.objects:
            if x.type == "MESH":
                x.hide_render = x not in e.children_recursive
        r.filepath = str(OUT / f"mask_{name}.png")
        bpy.ops.render.render(write_still=True)
    sys.exit()


if HOUSE:
    MINI, REAL = False, True


def light(kind, name, at, colour, power, **kw):
    l = bpy.data.lights.new(name, kind)
    l.color, l.energy = rgb(colour)[:3], power
    for k, v in kw.items():
        setattr(l, k, v)
    x = bpy.data.objects.new(name, l)
    scene.collection.objects.link(x)
    p = P(*at)
    x.location = (p.x, p.y, p.z * gc.HEIGHT_STRETCH)
    return x


def aim(x, at):
    x.rotation_euler = (P(*at) - x.location).to_track_quat("-Z", "Y").to_euler()


sun, sky, lamp = {MINI: (2.3, .5, 85), STORY: (2.7, .9, 40), REAL: (1.2, .28, 95)}[True]
if HOUSE:
    sun, sky, lamp = .92, .2, 125
key = light("SUN", "key", (13, 30, 17), {MINI: "FFE6C4", STORY: "FFEBCB", REAL: "FFE9D2"}[True], sun, angle=math.radians({MINI: 14, STORY: 7, REAL: 20}[True]))
aim(key, (8, 9, 4))
for at, power, size in (((5.5, 13.0, 5.48), lamp, .17 if HOUSE else .1), ((5.5, 14.4, 2.5), lamp * .45, .06), ((12.5, 13.3, 1.5), lamp * (.045 if HOUSE else .12), .04)):
    light("POINT", "lamp", at, "FFB060", power, shadow_soft_size=size)
if REAL or MINI:
    w = light("AREA", "window_light", (8.15, 13.2, 1.6), "8FC2E0", 14 if REAL else 7, size=2, size_y=1.6, shape="RECTANGLE")
    aim(w, (8.6, 8, 5))
    w.visible_camera = False
scene.world = bpy.data.worlds.new("fill")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = rgb({MINI: "9DB4C8", STORY: "B9B2DC", REAL: "8AA2BC"}[True])
bg.inputs[1].default_value = sky

r.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
c = scene.cycles
c.device, c.samples, c.use_denoising, c.denoiser = "GPU", a.samples, True, "OPENIMAGEDENOISE"
c.max_bounces, c.sample_clamp_indirect = 8, 4
scene.view_settings.view_transform = "Standard" if STORY else "AgX"
scene.view_settings.look = "None" if STORY else "AgX - Medium High Contrast"
scene.view_settings.exposure = {MINI: .35, STORY: .22, REAL: .85}[True]
r.resolution_percentage = 100 * a.scale
r.use_border = r.use_crop_to_border = True
r.border_min_x, r.border_max_x = CROP[0] / 640, CROP[2] / 640
r.border_min_y, r.border_max_y = 1 - CROP[3] / 480, 1 - CROP[1] / 480
if STORY:
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    r.line_thickness = a.scale * .42
    fs = bpy.context.view_layer.freestyle_settings
    fs.crease_angle = math.radians(128)
    soft = bpy.data.collections.new("cloth")
    scene.collection.children.link(soft)
    for x in list(scene.objects):
        if x.type == "MESH" and x.name.split(".")[0] in ("curtain_a", "curtain_b", "pillow", "blanket", "chair_seat"):
            soft.objects.link(x)
    for old in list(fs.linesets):
        fs.linesets.remove(old)
    for name in ("hard", "cloth"):
        ls = fs.linesets.new(name)
        ls.select_by_collection, ls.collection = True, soft
        ls.collection_negation = "EXCLUSIVE" if name == "hard" else "INCLUSIVE"
        ls.select_silhouette = ls.select_crease = ls.select_border = name == "hard"
        ls.select_external_contour = name == "cloth"
        st = bpy.data.linestyles.new(name)
        ls.linestyle = st
        st.color, st.alpha, st.thickness = rgb("2A1A26")[:3], .8, a.scale * .42
        m = st.thickness_modifiers.new("press", "ALONG_STROKE")
        m.mapping, m.value_min, m.value_max = "CURVE", .4, 1.15
        m = st.geometry_modifiers.new("shake", "PERLIN_NOISE_1D")
        m.frequency, m.amplitude = 6, a.scale * .25
r.filepath = str(OUT / f"{a.style}.png")
bpy.ops.render.render(write_still=True)
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.save).resolve()))
print("RENDERED", r.filepath)
