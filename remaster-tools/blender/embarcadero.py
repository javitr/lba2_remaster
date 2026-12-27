"""Room 32, the landing stage. Use --sprite 142 for the moving lift alone."""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, P, add, box, lathe, paint, rgb, rod, scene, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options
from cave_parts import crag_material, rock_wall, water
from sewer_parts import stone

a = options()
WINDOW = (-576, -192, 560, 544)
rng = random.Random(32)


def roof_material():
    n = Nodes("lake_slate")
    grain = n.noise(n.uv(1, 1, "Object"), 13, 6, .82)
    c = n.ramp(grain, (.36, "122227"), (.48, "2F474A"), (.56, "3B5659"), (.64, "6A6464"))
    return n.done(n.surface(c, .88, n.bump(grain, .24, .012), spec=.16))


def lens_material():
    n = Nodes("opal_blue")
    facing = n.new("ShaderNodeLayerWeight").outputs["Facing"]
    c = n.ramp(facing, (0, "7DEBF8"), (.35, "38B9D3"), (1, "14566F"))
    lit = n.new("ShaderNodeEmission")
    n.put(c, lit.inputs[0])
    lit.inputs[1].default_value = .5
    both = n.new("ShaderNodeAddShader")
    n.put(lit.outputs[0], both.inputs[0])
    n.put(n.surface(c, .18, coat=.65), both.inputs[1])
    return n.done(both.outputs[0])


# Keep the cave shaders' fold attribute, wave normals and contact darkening.
M["lake_rock"] = crag_material(("101F22", "273D40", "415C5F", "67656A"), "0E181B")
M["lake_rock"].name = "lake_rock"


def ledge_material():
    """The near banks: the same rock, with a trodden dark floor wherever it lies flat."""
    m = M["lake_rock"].copy()
    m.name = "lake_ledge"
    t = m.node_tree
    body = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    old = body.links[0].from_socket
    xyz, up = t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeMapRange")
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], xyz.inputs[0])
    t.links.new(xyz.outputs[2], up.inputs[0])
    up.inputs[1].default_value, up.inputs[2].default_value = .8, .93
    grain, tone = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeValToRGB")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 34, 5
    for stop, (at, c) in zip(tone.color_ramp.elements, ((.36, "142225"), (.66, "3B5152"))):
        stop.position, stop.color = at, rgb(c)
    t.links.new(t.nodes.new("ShaderNodeTexCoord").outputs["Object"], grain.inputs["Vector"])
    t.links.new(grain.outputs[0], tone.inputs[0])
    mix = t.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    t.links.new(up.outputs[0], mix.inputs[0])
    t.links.new(old, mix.inputs[6])
    t.links.new(tone.outputs[0], mix.inputs[7])
    t.links.new(mix.outputs[2], body)
    return m


M["lake_ledge"] = ledge_material()
pool = M["backwater"].copy()
pool.name = "lake_water"
for node in pool.node_tree.nodes:
    if node.type == "VALTORGB" and len(node.color_ramp.elements) == 5:
        for stop, tone in zip(node.color_ramp.elements, ("22424A", "3E6469", "587E80", "769898", "48706F")):
            stop.color = rgb(tone)
M.update(
    lake_water=pool, slate=roof_material(), lens=lens_material(),
    render_coat=stone("brown_render", "3B3032", "615051", "7D6964", .025),
    joint=paint("tile_joint", "17262C", .88), peacock=paint("peacock", "1D3A40", .5, coat=.26),
    celadon=paint("celadon", "3F5E5E", .5, coat=.3), ivory=paint("old_ivory", "726D67", .55, coat=.24),
    plum=paint("plum", "4C3D3D", .55, coat=.2), deep=paint("deep", "172E39", .46, coat=.3),
    coping=stone("coping", "6D6765", "938B86", "ABA29B", .009),
    lip=paint("chalk_edge", "E2D6C1", .54), deck=paint("deck", "585457", .46, .42, bump=.45),
    nickel=paint("nickel", "9CC2CB", .31, .56, coat=.2), socket=paint("socket", "24252B", .48, .62),
    enamel=paint("black_enamel", "191922", .3, .48, coat=.46),
    rust=stone("oxidation", "1C1417", "3F2A28", "6B4538", .013),
    crate=wood("crate", "2C2728", "584B49", "7D6E6A"),
    batten=wood("batten", "393133", "655653", "8C7C77"))


# Batch the thousands of little glazed blocks and punched studs by finish.
def prism(batch, mat, bottom, top):
    bm = batch.get(mat)
    if bm is None:
        bm = batch[mat] = bmesh.new()
    lo, hi = [[bm.verts.new(P(*p)) for p in ring] for ring in (bottom, top)]
    bm.faces.new(lo)
    bm.faces.new(reversed(hi))
    for k in range(len(lo)):
        bm.faces.new((lo[k-1], hi[k-1], hi[k], lo[k]))


def finish(batch, bevel):
    for mat, bm in batch.items():
        add("inlay_" + mat, bm, mat, bevel, carve=False, segments=2)


# The roof is one continuous slab, including the two returns around the lift.
outline = [(1, 0), (17, 0), (17, 10), (9, 10), (9, 12), (7, 12),
           (7, 14), (9, 14), (9, 24), (1, 24)]
solid("roof", [(x, 12.82, z) for x, z in outline], [(x, 13, z) for x, z in outline],
      "slate", bevel=.035, carve=False)
solid("building", [(x, 1, z) for x, z in outline], [(x, 12.84, z) for x, z in outline],
      "render_coat", bevel=.025, carve=False)
box("lift_well", 7, 1, 12, 9, 3, 14, "slate", .02, carve=False)


def facade(axis, plane, start, end, piers=(), scales=0):
    """u runs along the wall. Positive d projects out towards the camera."""
    def pt(u, y, d):
        return (plane+d, y, u) if axis == "x" else (u, y, plane+d)

    def slab(mat, u, v, low, high, back, front):
        corners = [(u, low), (v, low), (v, high), (u, high)]
        prism(batch, mat, [pt(s, h, back) for s, h in corners], [pt(s, h, front) for s, h in corners])

    batch = {}
    for y, h in ((1, 1), (6.62, 1.38), (11.64, 1.24)):
        slab("joint", start, end, y, y+h, -.04, .018)
        count = (end-start)*6
        for row, mat in enumerate(("peacock", "celadon", "plum", "ivory")):
            for i in range(count):
                s = start+i/6
                tone = mat if i % 4 != 0 else ("deep", "ivory", "peacock", "celadon")[row]
                slab(tone, s+.009, s+1/6-.009, y+row*h/4+.018, y+(row+1)*h/4-.018,
                     .012, rng.uniform(.048, .064))
    for u, v, tall in [(start, start+.34, True), (end-.34, end, True)] + [
            (p-.4, p+.4, False) for p in piers]:
        cols = 2 if tall else 5
        for low, high in ([(2, 6.62), (8, 11.64)] if tall else [(2, 6.62)]):
            slab("joint", u, v, low, high, -.03, .02)
            rows = round((high-low)*3)
            for i in range(cols):
                for j in range(rows):
                    mat = ("ivory" if j % 3 else "plum") if i == 0 else ("peacock" if i % 2 else "celadon")
                    slab(mat, u+i*(v-u)/cols+.008, u+(i+1)*(v-u)/cols-.008,
                         low+j*(high-low)/rows+.015, low+(j+1)*(high-low)/rows-.015, .015, rng.uniform(.05, .072))
    if scales:
        # Nested pointed leaves with bowed shoulders and a rolled terminal at each end.
        pitch = (end-start-.72)/scales
        for i in range(scales):
            c = start+.36+(i+.5)*pitch
            for j, mat in enumerate(("deep", "celadon", "peacock", "ivory", "deep")):
                w, tip = pitch*.5-.064*j, 9.91+.215*j
                edge = [(c+w*t, tip+(11.67-tip)*(1-(1-abs(t))**1.45)) for t in (k/8 for k in range(-8, 9))]
                prism(batch, mat, [pt(s, h, .006+.012*j) for s, h in edge],
                      [pt(s, h, .021+.012*j) for s, h in edge])
        for side, sign in ((start+.38, 1), (end-.38, -1)):
            path = [(side, 11.5), (side+.43*sign, 10.63)]
            for k in range(37):
                t = 1.65*math.tau*k/36
                r = .52-.45*k/36
                path.append((side+sign*(.39+r*math.sin(t)), 9.36+2*r*math.cos(t)))
            for p, q in zip(path, path[1:]):
                rod("curl", pt(*p, .073), pt(*q, .073), .052, "peacock")
    finish(batch, .006)


facade("x", 17, 0, 10, (2.5, 6.5), 5)
facade("z", 10, 9, 17, scales=4)
facade("x", 9, 10, 12)
facade("z", 12, 7, 9)
facade("x", 7, 12, 14)
facade("x", 9, 14, 24, (16.5, 20.5), 5)
facade("z", 24, 1, 9, scales=4)


# The two sheets meet at z=10 with the same wave phase.
before = set(scene.objects)
water(17, 1, 0, 4, 10, 32)
water(9, 1, 10, 12, 13, 32)
for obj in set(scene.objects) - before:
    obj.data.materials[0] = pool


def bank(axis, x, z, length, high, seed, width=1):
    # rock_wall adds .30 at each end. Keep the exposed ends inside the grid.
    o = rock_wall(axis, x+(.3 if axis == "x" else 0), 2, z+(.3 if axis == "z" else 0),
                  length-.6, high-2, seed, width)
    o.data.materials[0] = M["lake_rock"]
    if high == 4:
        # A flat, broken ledge runs along the crest of the near banks.
        o.data.materials[0] = M["lake_ledge"]
        for v in o.data.vertices:
            if v.co.z > 1.65:
                v.co.z = 2-.05*(2-v.co.z)
            v.co.z = max(v.co.z, 1 + .26*max(0, v.co.x-v.co.y-47))
        o.data.update()


bank("x", 1, 24, 8, 8, 1)
bank("z", 22, 0, 11, 8, 2)
bank("x", 8.6, 23, 14.4, 4, 3, 2)
bank("z", 21, 8, 16.65, 4, 4, 2)
# The high bank turns inward by one cell at the wheel.
bank("z", 21, 10, 1, 8, 5, 1.55)


def wheel(right):
    """The two quarter wheels emerge from the stone at the end of the high bank."""
    def at(s, h, d=0):
        return (22.5+d, 4.3+h*2, 11+s) if right else (9+s, 4.3+h*2, 24.5+d)

    def polar(t, r, d=0):
        return at(r*math.cos(t), r*math.sin(t), d)

    for k in range(5):
        t = k*math.pi/8
        rod("spoke", at(0, 0), polar(t, 2.98), .048, "rust")
        for r in (.64, 1.52, 2.36):
            rod("rivet", polar(t, r, -.075), polar(t, r, .09), .069, "rust")
    for r in (.64, 1.52, 2.36):
        def arc(d):
            return [polar(k*math.pi/80, r+offset, d)
                    for offset, steps in ((.05, range(41)), (-.05, range(40, -1, -1))) for k in steps]
        solid("felloe", arc(-.045), arc(.045), "rust", bevel=.009, carve=False)
    rod("hub", at(0, 0, -.16), at(0, 0, .15), .29, "rust")
    rod("axle", at(0, 0, .145), at(0, 0, .21), .14, "socket")


wheel(False)
wheel(True)


def studs(x, y, z, count):
    """Four studs to a brick in each direction. Dark stamped seats and bright bevelled heads."""
    batch = {}
    for i in range(count):
        for j in range(count):
            cx, cz = x+(i+.5)/4, z+(j+.5)/4

            def circle(r, h):
                return [(cx+r*math.cos(k*math.tau/10), y+h, cz+r*math.sin(k*math.tau/10)) for k in range(10)]
            prism(batch, "socket", circle(.113, -.012), circle(.107, .014))
            prism(batch, "nickel", circle(.086, .013), circle(.07, .047))
    finish(batch, .003)


# Thin cantilevered rim. Only the two round feet of 138 reach the water.
for z in (10.5, 16.5):
    lathe("pile", (15.5, z), [(.38, .98), (.39, 1.16), (.33, 1.24), (.33, 2.54), (.42, 2.65), (.42, 2.78)], "socket")
box("stage_edge", 9, 2.77, 10, 17, 2.91, 18, "lip", .026, carve=False)
box("stage", 9.02, 2.89, 10.02, 16.98, 2.951, 17.98, "deck", .008, carve=False)
for x in range(9, 17):
    for z in range(10, 18):
        if x in (9, 16) or z in (10, 17):
            box("coping", x+.009, 2.9, z+.009, x+.991, 3, z+.991, "coping", .012, carve=False)
for x in (10, 16):
    box("inset", x-.03, 2.93, 11, x+.03, 3, 17, "lip", .008, carve=False)
for z in (11, 17):
    box("inset", 10, 2.93, z-.03, 16, 3, z+.03, "lip", .008, carve=False)
studs(10, 2.953, 11, 24)


def beacon(x, z, large=False):
    c = (x, z)
    base = 8 if large else 3

    def turn(name, profile, mat):
        lathe(name, c, smooth_profile([(r, base+h*(1.48 if large else 1.22)) for r, h in profile], 5), mat, 64)

    if large:
        turn("foot", [(.32, -.55), (.35, .1), (.5, .3), (.72, .45), (1.03, .94), (1.15, 1.4),
                      (1.14, 1.63), (.91, 1.74), (0, 1.74)], "enamel")
        turn("collar", [(.89, .69), (1.02, .82), (1.04, .94), (1.02, 1.02)], "nickel")
        turn("reflector", [(.94, 1.7), (.87, 1.86), (.63, 2.08), (.55, 2.13)], "nickel")
        radius, seat, height = .61, 3.02, 1.28
    else:
        turn("foot", [(.37, 0), (.42, .12), (.42, .31), (.34, .5), (.31, .75),
                      (.34, .97), (.42, 1.13), (.41, 1.24), (0, 1.24)], "enamel")
        turn("collar", [(.36, .38), (.4, .44), (.37, .53), (.33, .55)], "nickel")
        turn("reflector", [(.41, 1.13), (.44, 1.21), (.4, 1.31), (.29, 1.44)], "nickel")
        radius, seat, height = .31, 1.71, .72
    lathe("dome", c, [(radius*math.cos(t), base+seat+height*math.sin(t))
                       for t in (k*math.pi/40 for k in range(21))], "lens")
    LAMPS.append(((x, base+seat+height+.32, z), .34 if large else .115, radius*1.3))


for x in (9.5, 16.5):
    for z in (10.5, 17.5):
        beacon(x, z)
beacon(22.5, 1.5, True)


# Crate 144 is clipped to two by two. The battens stand proud of the recessed boards.
box("crate_inside", 14.11, 3.04, 10.11, 15.89, 6.78, 11.89, "door", .018)
for x in (14.02, 15.81):
    for z in (10.02, 11.81):
        box("post", x, 3, z, x+.17, 7, z+.17, "batten", .015, 2)
for i in range(5):
    u = .19+i*.324
    box("lid_board", 14.18, 6.76, 10+u, 15.82, 6.94, 10+u+.314, "crate", .012, 0)
    for edge in (0, 1):
        x, z = 14.06+1.79*edge, 10.06+1.79*edge
        box("board", x, 3.3, 10+u, x+.09, 6.7, 10+u+.314, "crate", .012, 2)
        box("board", 14+u, 3.3, z, 14+u+.314, 6.7, z+.09, "crate", .012, 2)
        if i:
            x, z = 14.025+1.85*edge, 10.025+1.85*edge
            box("rib", x, 3.29, 10+u-.04, x+.1, 6.72, 10+u+.04, "batten", .009, 2)
            box("rib", 14+u-.04, 3.29, z, 14+u+.04, 6.72, z+.1, "batten", .009, 2)
for h in (3, 6.68):
    for d in (.02, 1.81):
        box("rail", 14.18, h, 10+d, 15.82, h+.32, 10+d+.17, "batten", .014, 0)
        box("rail", 14+d, h, 10.18, 14+d+.17, h+.32, 11.82, "batten", .014, 1)
    for d in (.1, 1.9):
        rod("nail", (14+d, h+.16, 11.96), (14+d, h+.16, 11.995), .034, "iron")
        rod("nail", (15.96, h+.16, 10+d), (15.995, h+.16, 10+d), .034, "iron")


def lift():
    """The four coloured panels share a continuous opaque backing."""
    at = (4080, 1872, 6640)
    x, y, z = at[0]/512, at[1]/256, at[2]/512
    box("lift", x-1, y, z-1, x+1, y+.10, z+1, "socket", .016, carve=False)
    for i in (-1, 0):
        for j in (-1, 0):
            u, v = x+i, z+j
            box("lift_rim", u+.006, y+.08, v+.006, u+.994, y+.16, v+.994,
                "plum" if i == j else "celadon", .012, carve=False)
            box("lift_panel", u+.14, y+.15, v+.14, u+.86, y+.19, v+.86, "deck", .008, carve=False)
            studs(u+.125, y+.19, v+.125, 3)
    return at, (-171, 112, -67, 167)


bpy.context.view_layer.update()
key = light("SUN", "key", (21, 30, 14), "FFF6EA", 1.55, angle=math.radians(20))
aim(key, (8, 9, 10))
for pos, strength, size in LAMPS:
    light("POINT", "lamp", pos, "7FE9FF", 34*strength, shadow_soft_size=size)
fill("8AA2BC", .40)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {142: lift}[a.sprite]()
    for obj in room:
        obj.visible_camera = False
        if obj.type == "MESH":
            obj.hide_render = True
    bake(a, window, at=at)

# No painted plates. The tile borders, scrolls and lift panels are modelled.
