"""The house look as a kit: materials and shapes for modelling a room.

House style only, taken from look_test.py: miniature materials, the realistic
bed. Points are in the game's grid, x and z in bricks and y in layers of half a
brick, and go through frame(), so a piece of furniture is modelled once in its
own corner and placed with quarter turns.
"""
import contextlib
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
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
world = bpy.data.objects.new("GameWorld", None)
scene.collection.objects.link(world)
world.scale = (1, 1, gc.HEIGHT_STRETCH)

FRAME = [(0, 0, 0, 0, 1, 1)]


@contextlib.contextmanager
def frame(x, y, z, turn=0, w=1, d=1):
    """Local points: a w by d footprint whose lowest corner lands on (x, y, z).
    turn is in quarters; turned once, what faced +z faces +x."""
    FRAME.append((x, y, z, turn % 4, w, d))
    yield
    FRAME.pop()


def P(x, y, z):
    ox, oy, oz, turn, w, d = FRAME[-1]
    x, z = ((x, z), (z, w - x), (w - x, d - z), (d - z, x))[turn]
    return Vector((x + ox, -(z + oz), (y + oy) / 2))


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

    def surface(self, colour, rough=.6, normal=None, metal=0, coat=0, sheen=0, spec=.5):
        p = self.new("ShaderNodeBsdfPrincipled")
        for k, v in (("Base Color", colour), ("Roughness", rough), ("Normal", normal), ("Metallic", metal),
                     ("Coat Weight", coat), ("Coat Roughness", .25), ("Sheen Weight", sheen), ("Specular IOR Level", spec)):
            self.put(v, p.inputs[k])
        return p.outputs[0]

    def done(self, shader):
        self.put(shader, self.out.inputs[0])
        return self.m



def wood(name, dark, mid, light):
    """Carved and stained by hand: broad grain, tool marks, matte wax."""
    n = Nodes(name)
    g = n.noise(n.uv(1.6, 15), 1, 3, .6, 1.2)
    c = n.ramp(g, (.28, dark), (.5, mid), (.74, light))
    wear = n.noise(n.uv(1, 1, "Object"), 4, 5)
    c = n.mix(n.math("MULTIPLY", n.ramp(wear, (.52, 0.0), (.7, 1.0)), .3), c, light)
    b = n.bump(n.noise(n.uv(3, 9), 1.4, 1), .55, .035, n.bump(g, .5, .012))
    return n.done(n.surface(c, .58, b, coat=.12))


def varnished(name, dark, mid, light):
    """The bed's: fine pores under satin varnish."""
    n = Nodes(name)
    g = n.noise(n.uv(1.1, 26), 1, 8, .62, .7)
    pores = n.noise(n.uv(5, 150), 1, 2, .5)
    plain = n.ramp(g, (.3, dark), (.52, mid), (.75, light))
    c = n.mix(.55, n.mix(.35, plain, n.ramp(pores, (.35, dark), (.6, light)), "MULTIPLY"), plain)
    return n.done(n.surface(c, n.ramp(g, (.3, .42), (.8, .3)), n.bump(pores, .12, .004), coat=.35))


def felt(name, dark, light, sheen=.5):
    n = Nodes(name)
    f = n.noise(n.uv(1, 1, "Object"), 48, 6, .75)
    h = n.mix(.35, f, n.noise(n.uv(1, 1, "Object"), 3, 3))
    return n.done(n.surface(n.ramp(h, (.32, dark), (.66, light)), .95, n.bump(f, .75, .016), sheen=sheen, spec=.15))


def woven(name, dark, light, weave):
    n = Nodes(name)
    c = n.new("ShaderNodeTexChecker")
    n.put(n.uv(), c.inputs[0])
    c.inputs["Scale"].default_value = weave * 1.6
    h = n.mix(.3, n.noise(n.uv(), 9, 4), c.outputs[1])
    return n.done(n.surface(n.ramp(h, (.2, dark), (.8, light)), .85, n.bump(c.outputs[1], .16, .003), sheen=.35, spec=.25))


def paint(name, colour, rough=.6, metal=0, bump=.25, coat=0, dirt=.3):
    n = Nodes(name)
    v = n.noise(n.uv(1, 1, "Object"), 7, 4)
    c = n.mix(n.ramp(v, (.3, .0), (.8, dirt)), colour, "101418")
    return n.done(n.surface(c, rough, n.bump(v, bump, .02), metal, coat))


def paper_material(name, ground, motif, eye):
    """Block-printed paper glued on card: raised ink and slight cockling."""
    n = Nodes(name)
    m = n.image("paper_hand.png", n.uv(.5, .5))
    c = n.mix(m, ground, motif)
    c = n.mix(n.ramp(m, (.3, 0.0), (.35, 1.0), (.37, 1.0), (.42, 0.0)), c, eye)
    c = n.mix(n.ramp(n.noise(n.uv(), 1.3, 5), (.35, .0), (.8, .28)), c, motif)
    return n.done(n.surface(c, .82, n.bump(m, .5, .012, n.bump(n.noise(n.uv(), 2.2, 3), .35, .05)), spec=.25))


def dado_material():
    n = Nodes("dado")
    s = n.new("ShaderNodeSeparateColor")
    n.put(n.image("dado.png", n.uv(.5, .5)), s.inputs[0])
    light, dark, flower = s.outputs
    c = n.mix(flower, n.mix(light, n.mix(dark, "29484C", "152A30"), "4A7674"), "3C93BE")
    return n.done(n.surface(c, .8, n.bump(n.math("ADD", light, flower), .55, .012), spec=.3))


def stars_material():
    """The nursery's paper: gold moons, suns and stars on deep teal."""
    n = Nodes("stars")
    m = n.image("stars.png", n.uv(.5, .5))
    tone = n.noise(n.uv(), 1.7, 5)
    c = n.mix(m, n.ramp(tone, (.3, "0E4752"), (.75, "17626C")), n.ramp(tone, (.3, "C99A4E"), (.75, "EBCB86")))
    return n.done(n.surface(c, n.ramp(m, (0, .85), (1, .45)), n.bump(m, .5, .012, n.bump(n.noise(n.uv(), 2.2, 3), .35, .05)), spec=.3))


def plaster_material():
    """Bare trowelled plaster, waiting for its paper."""
    n = Nodes("plaster")
    big, fine = n.noise(n.uv(1, 1.6), 2.6, 6, .62, .8), n.noise(n.uv(), 16, 5, .7)
    c = n.ramp(n.mix(.35, big, fine), (.3, "4E8488"), (.5, "74A6A8"), (.72, "9CC4C2"))
    return n.done(n.surface(c, .9, n.bump(fine, .45, .02, n.bump(big, .7, .06)), spec=.2))


def stone_material():
    """Fieldstone outside: rounded stones in dark joints, lost in black towards the ground."""
    n = Nodes("stone")
    vec = n.uv(1, 1)
    warp = n.new("ShaderNodeTexNoise")
    n.put(vec, warp.inputs["Vector"])
    warp.inputs["Scale"].default_value = 2.5
    off = n.mix(.09, vec, warp.outputs[1], "LINEAR_LIGHT")
    edge, cell = n.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"), n.new("ShaderNodeTexVoronoi")
    for v in (edge, cell):
        n.put(off, v.inputs["Vector"])
        v.inputs["Scale"].default_value = 3.1
    tone = n.new("ShaderNodeSeparateColor")
    n.put(cell.outputs["Color"], tone.inputs[0])
    grain = n.noise(vec, 13, 7, .7)
    c = n.ramp(tone.outputs[0], (0, "77736A"), (.35, "9A9386"), (.7, "B5AC99"), (1, "868C8C"))
    c = n.mix(n.ramp(grain, (.35, .6), (.7, 0.0)), c, "4E4B46")
    joint = n.ramp(edge.outputs[0], (.0, 0.0), (.075, 1.0))
    c = n.mix(joint, "26252A", c)
    pos = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Position"], pos.inputs[0])
    ramp = lambda v, start, size: n.math("MINIMUM", 1.0, n.math("MAXIMUM", 0.0, n.math("DIVIDE", n.math("SUBTRACT", v, start), size)))
    fade, side = (n.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=k).outputs[2] for k in ("fade", "side"))
    lit = ramp(pos.outputs[2], fade, 2.2)
    # Where "side" is 1 its left edge fades too, up to the part that hangs beside it.
    beside = n.math("MAXIMUM", n.math("MAXIMUM", ramp(pos.outputs[2], 4 * gc.HEIGHT_STRETCH, 2.2), ramp(pos.outputs[0], 15.0, 1.6)), n.math("SUBTRACT", 1.0, side))
    c = n.mix(n.math("MULTIPLY", lit, beside), "000000", c)
    dome = n.ramp(edge.outputs[0], (0, 0.0), (.09, .7), (.3, 1.0))
    return n.done(n.surface(c, .88, n.bump(grain, .5, .02, n.bump(dome, .95, .09)), spec=.12))


def floor_material():
    n = Nodes("floor")
    r = n.new("ShaderNodeNewGeometry").outputs["Random Per Island"]
    base = n.ramp(r, (0, "8F6654"), (.35, "A67B67"), (.7, "B58B76"), (1, "987060"))
    v = n.noise(n.uv(1, 1, "Object"), 5, 6, .65)
    c = n.mix(n.ramp(v, (.35, .55), (.65, 0.0)), base, "6E4C40")
    c = n.mix(n.ramp(n.noise(n.uv(1, 1, "Object"), 28, 3), (.6, 0.0), (.72, .35)), c, "D2B09C")
    b = n.bump(n.noise(n.uv(1, 1, "Object"), 3.2, 3), .5, .06, n.bump(v, .4, .02))
    return n.done(n.surface(c, n.ramp(v, (.3, .38), (.7, .62)), b, coat=.18))


def picture_material(name, file, rough=.6):
    n = Nodes(name)
    t = n.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(TEX / file), check_existing=True)
    n.put(n.uv(), t.inputs[0])
    return n.done(n.surface(t.outputs[0], rough, n.bump(n.noise(n.uv(), 60, 2), .2, .005), spec=.25))


def glow(name, colour, strength):
    n = Nodes(name)
    e = n.new("ShaderNodeEmission")
    n.put(rgb(colour), e.inputs[0])
    e.inputs[1].default_value = strength
    return n.done(e.outputs[0])


def shade_material():
    """Lit parchment behind metal scrolls. Inside, plain warm lining."""
    n = Nodes("shade")
    m = n.image("filigree.png", n.uv())
    coord = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), coord.inputs[0])
    lit = n.new("ShaderNodeEmission")
    n.put(n.ramp(coord.outputs[1], (0, "F2A238"), (.5, "C8741E"), (1, "8A4310")), lit.inputs[0])
    lit.inputs[1].default_value = 1.15
    metal = n.surface(rgb("E3D6BC"), .4, n.bump(m, .8, .02), .85)
    front = n.new("ShaderNodeMixShader")
    n.put(n.ramp(m, (.25, 0.0), (.45, 1.0)), front.inputs[0])
    n.put(lit.outputs[0], front.inputs[1])
    n.put(metal, front.inputs[2])
    inner = n.new("ShaderNodeEmission")
    n.put(n.ramp(coord.outputs[1], (.45, "FFE2A0"), (1, "F0A24A")), inner.inputs[0])
    inner.inputs[1].default_value = 1.09
    both = n.new("ShaderNodeMixShader")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Backfacing"], both.inputs[0])
    n.put(front.outputs[0], both.inputs[1])
    n.put(inner.outputs[0], both.inputs[2])
    return n.done(both.outputs[0])


OAK, DARK = ("5F4433", "8C6A50", "AE8C6C"), ("3E2B1F", "604632", "80624A")
M = dict(
    wood=wood("wood", *OAK), moulding=wood("moulding", *OAK), door=wood("door", *DARK),
    arm=wood("arm", "6A4526", "9A6B3C", "C08F55"),
    upper=paper_material("upper", "5F8B98", "223E4A", "93B4B8"), dado=dado_material(), stars=stars_material(),
    plaster=plaster_material(), stone=stone_material(), floor=floor_material(),
    trim=paint("trim", "1F3B40", .55, bump=.4), line=paint("line", "8A7480", .5), grout=paint("grout", "4A3A36", .95),
    brass=paint("brass", "B98548", .34, .8), gold=paint("gold", "D9A648", .32, .85), iron=paint("iron", "1B1E24", .5, .5),
    teal=felt("teal", "23474D", "3F6E73"), curtain=felt("curtain", "CFA772", "F0D6A2"),
    bed_wood=varnished("bed_wood", "3B281D", "68493A", "8A6650"), bed_teal=woven("bed_teal", "1E3D43", "355D63", 60),
    blanket=woven("blanket", "1B3940", "3B666C", 40), linen=woven("linen", "CDB78F", "E9DAB9", 90),
    wax=paint("wax", "EFE8D8", .5), flame=glow("flame", "FFC46A", 12), shade=shade_material(), sky=glow("sky", "5F98A6", .8),
    glaze=paint("glaze", "5FA9B8", .22, bump=.12, coat=.7, dirt=.12), enamel=paint("enamel", "1F7FA6", .3, bump=.15, coat=.4, dirt=.2),
    cream=paint("cream", "EBD9AE", .8, bump=.12, dirt=.08), paste=paint("paste", "F1EDE2", .45, bump=.5, dirt=.05),
    leather_red=paint("leather_red", "6E1D22", .5, bump=.35, dirt=.4), leather_black=paint("leather_black", "26232A", .5, bump=.35),
    leather_tan=paint("leather_tan", "9C7449", .55, bump=.35), leather_blue=paint("leather_blue", "24485A", .5, bump=.35),
    leaves=paint("leaves", "3F6B34", .6, bump=.3), petal=paint("petal", "F0C24A", .65, bump=.3, dirt=.1), heart=paint("heart", "A8641C", .8),
    page=picture_material("page", "page.png", .8), portrait=picture_material("portrait", "portrait.png", .5),
    visitor=picture_material("visitor", "museo_envoy.png", .5), letter=picture_material("letter", "letter.png", .85), tape=paint("tape", "17626B", .45, bump=.1, dirt=.1),
)

# ----------------------------------------------------------------- geometry
def add(name, bm, mat, bevel=0.0, smooth=False, carve=True, segments=3):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if bm.faces and not smooth else None
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.parent = world
    me.materials.append(M[mat])
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel * 1.5, 1 if carve else segments, "ANGLE"
        if carve:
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


def solid(name, ring_a, ring_b, mat, axis=0, bevel=.02, **kw):
    """Prism between two matching rings of game points. axis is Blender's, for the grain."""
    if FRAME[-1][3] % 2 and axis < 2:
        axis = 1 - axis
    bm = bmesh.new()
    A, B = [bm.verts.new(P(*p)) for p in ring_a], [bm.verts.new(P(*p)) for p in ring_b]
    bm.faces.new(A)
    bm.faces.new(reversed(B))
    for i in range(len(A)):
        j = (i + 1) % len(A)
        bm.faces.new((A[j], A[i], B[i], B[j]))
    grain_uv(bm, axis)
    return add(name, bm, mat, bevel, **kw)


def box(name, x0, y0, z0, x1, y1, z1, mat, bevel=.02, axis=None, **kw):
    size = (x1 - x0, z1 - z0, (y1 - y0) / 2)
    axis = size.index(max(size)) if axis is None else axis
    return solid(name, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
                 [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], mat, axis, bevel, **kw)


def lathe(name, centre, profile, mat, steps=72, repeat=5, cap=False):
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
    return add(name, bm, mat, smooth=True)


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


def sheet(name, fn, nu, nv, mat, su=1, sv=1, thick=.02):
    """Cloth from fn(u, v) in game points."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    g = [[bm.verts.new(P(*fn(i / nu, j / nv))) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (u / nu * su, v / nv * sv)
    o = add(name, bm, mat, smooth=True)
    if thick:
        s = o.modifiers.new("thick", "SOLIDIFY")
        s.thickness = thick
    return o


def rod(name, p, q, r, mat):
    p, q = P(*p), P(*q)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=(q - p).length)
    bm.transform(Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return add(name, bm, mat, smooth=True)


def cushion(cx, cy, cz, sx, sz, h, sag=0):
    def at(u, v, top=1):
        p, q = u * 2 - 1, v * 2 - 1
        e = (max(0, 1 - abs(p) ** 5) * max(0, 1 - abs(q) ** 5)) ** .5
        s = 1 - .05 * (1 - e) * 0
        return cx + p * sx / 2 * s, cy + top * h * e, cz + q * sz / 2 * s
    return at


