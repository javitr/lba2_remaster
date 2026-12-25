"""Model the secret room behind Twinsen's bedroom, room 1, and bake it for the engine.

  blender -b --factory-startup -P den.py -- --out DIR [--samples 256] [--scale 4] [--crop X0 Y0 X1 Y1] [--save FILE]

As house.py: every position follows the 1997 grid, which still decides collisions.
Needs what look_textures.py and assets/funfrock.py write.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import game_camera as gc
from house_kit import M, P, ROOT, Nodes, add, box, frame, glow, lathe, paint, picture_material, rgb, rod, scene, sheet, smooth_profile, solid, wood
from house_parts import (LAMPS, LEATHER, aim, armchair, bake, book, bowl, cabinet, candle, chair, dress, fill, floor_lamp, grid, light,
                         moulding, options, quarter, ring, straight, tiles, wall)

WINDOW = (-560, -232, 488, 440)     # the whole room, in game pixels from the grid's corner
a = options()
tau = math.tau
HIGH, LOW, FLOOR = 13, 6, 4         # feet of the mouldings, and the floor


# --------------------------------------------------------------- materials
def statue_material():
    """Old garden stone, weathered blue, crazed all over."""
    n = Nodes("statue")
    vec = n.uv(1, 1, "Object")
    warp = n.new("ShaderNodeTexNoise")
    n.put(vec, warp.inputs["Vector"])
    warp.inputs["Scale"].default_value = 3
    edge = n.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    n.put(n.mix(.16, vec, warp.outputs[1], "LINEAR_LIGHT"), edge.inputs["Vector"])
    edge.inputs["Scale"].default_value = 1.7
    c = n.ramp(n.noise(vec, 2.2, 6, .65), (.32, "5E8A8E"), (.5, "8FADAC"), (.68, "B3ABA0"))
    grain = n.noise(vec, 22, 5, .7)
    c = n.mix(n.ramp(grain, (.38, .45), (.62, 0.0)), c, "52686A")
    crack = n.ramp(edge.outputs[0], (0, 0.0), (.009, 1.0))
    c = n.mix(crack, "5E6A66", c)
    deep = n.new("ShaderNodeAmbientOcclusion", samples=8)          # dirt settled in the hollows
    deep.inputs["Distance"].default_value = .22
    c = n.mix(n.ramp(deep.outputs["AO"], (.3, 0.0), (.85, 1.0)), "33403F", c)
    return n.done(n.surface(c, .85, n.bump(grain, .3, .015, n.bump(crack, .8, .02)), spec=.2))


def bottle_glass():
    """Thick old panes with the lamp's gold caught in them."""
    n = Nodes("bottle_glass")
    vec = n.uv(1, 1)
    v = n.new("ShaderNodeTexVoronoi")
    n.put(n.mix(.05, vec, n.noise(vec, 6, 2), "LINEAR_LIGHT"), v.inputs["Vector"])
    v.inputs["Scale"].default_value = 5.5
    tone = n.new("ShaderNodeSeparateColor")
    n.put(v.outputs["Color"], tone.inputs[0])
    c = n.mix(n.ramp(v.outputs["Distance"], (.05, 1.0), (.55, 0.0)), "241A10", n.ramp(tone.outputs[0], (0, "7A4A18"), (.45, "C98A34"), (.75, "6E7A3C"), (1, "D8A95A")))
    e = n.new("ShaderNodeEmission")
    n.put(c, e.inputs[0])
    e.inputs[1].default_value = .5
    both = n.new("ShaderNodeAddShader")
    n.put(e.outputs[0], both.inputs[0])
    n.put(n.surface(c, .2, n.bump(v.outputs["Distance"], .8, .05), coat=.6), both.inputs[1])
    return n.done(both.outputs[0])


M.update(
    statue=statue_material(), bottle_glass=bottle_glass(), poster=picture_material("poster", "poster.png", .7), marks=picture_material("marks", "carton.png", .8),
    carton=paint("carton", "B98A5C", .85, bump=.15, dirt=.2), tape=paint("tape", "8E9A72", .4, bump=.1, dirt=.2),
    target_white=paint("target_white", "D9D2C2", .75, bump=.3, dirt=.35), target_black=paint("target_black", "26242A", .75, bump=.3, dirt=.3),
    tomato=paint("tomato", "C4231B", .22, bump=.15, coat=.6, dirt=.12), pulp=paint("pulp", "A31C14", .3, bump=.8, coat=.5, dirt=.4), eye=paint("eye", "D9DDD2", .3, bump=.1, coat=.3, dirt=.05), stalk=paint("stalk", "4F6B2C", .7),
    engine=paint("engine", "86BAC2", .38, .25, bump=.25, coat=.3, dirt=.3), engine_dark=paint("engine_dark", "2B4A52", .45, .4, bump=.2, dirt=.4),
    blade=paint("blade", "D8D0BC", .4, .2, bump=.15), fan_back=paint("fan_back", "20301F", .7), rubber=paint("rubber", "17181C", .6, bump=.15),
    bulb=glow("bulb", "7FE3FF", 2.4), button=glow("button", "FF3A24", 1.6),
    canvas_teal=paint("canvas_teal", "86B4BA", .8, bump=.35, dirt=.15), stave=wood("stave", "4A3018", "7A5430", "9C7446"),
    lantern=paint("lantern", "4A3D42", .45, .6, bump=.4, dirt=.4), lantern_glass=glow("lantern_glass", "4F9A9C", .62), mat=paint("mat", "6B5D58", .95, bump=.8, dirt=.5))


def axes(way):
    """Out of a wall that looks to way, and the two directions in it, up last. Blender's."""
    return (Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))) if way == "z" else (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))


def turned(name, at, way, profile, mat, steps=64, arc=(0, tau), repeat=5):
    """Turn (radius, height) pairs around an axis out of the wall. arc leaves a sector."""
    out, side, up = axes(way)
    c, bm = P(*at), bmesh.new()
    uv = bm.loops.layers.uv.verify()
    ts = [arc[0] + (arc[1] - arc[0]) * k / steps for k in range(steps + 1)]
    V = [[bm.verts.new(c + out * h + (side * math.cos(t) + up * math.sin(t)) * r) for t in ts] for r, h in profile]
    for i in range(len(V) - 1):
        for k in range(steps):
            f = bm.faces.new((V[i][k], V[i][k + 1], V[i + 1][k + 1], V[i + 1][k]))
            for l, (u, v) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (u / steps * repeat, v / max(1, len(V) - 1))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = add(name, bm, mat, smooth=True)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def ball(name, at, r, mat, flat=1.0, rough=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1)
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, tau) for _ in range(3)]
    for v in bm.verts:
        t = math.atan2(v.co.y, v.co.x)
        k = 1 + rough * (math.sin(5 * t + ph[0]) * .6 + math.sin(3 * t + ph[1] + v.co.z * 3) * .4)
        v.co = Vector((v.co.x * r * k, v.co.y * r * k, v.co.z * r * flat))
    bm.transform(Matrix.Translation(P(*at)))
    return add(name, bm, mat, smooth=True)


def tomato(x, y, z, r, seed=0):
    """Ribbed, a little squat, standing on y."""
    ball("tomato", (x, y + r * 1.62, z), r, "tomato", .82, .035, seed)
    for k in range(5):
        t = k / 5 * tau + seed
        rod("stalk", (x, y + r * 3.18, z), (x + r * .5 * math.cos(t), y + r * 3.02, z + r * .5 * math.sin(t)), r * .07, "stalk")


def splat(name, at, way, r, seed, drips=0):
    """What a tomato leaves: a ragged blot with drops round it. way "y" is on the floor."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, tau) for _ in range(4)]
    edge = lambda t: r * (.72 + .16 * math.sin(3 * t + ph[0]) + .13 * math.sin(7 * t + ph[1]) + .10 * math.sin(11 * t + ph[2]))
    out, side, up = (Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))) if way == "y" else axes(way)
    c = P(*at)

    def blot(c, edge, high):
        bm, n = bmesh.new(), 56
        rings = [[bm.verts.new(c + (side * math.cos(k / n * tau) + up * math.sin(k / n * tau)) * edge(k / n * tau) * q + out * high * (1 - q ** 3)) for k in range(n)] for q in (1, .92, .7, .35, .02)]
        for p, q in zip(rings, rings[1:]):
            for k in range(n):
                bm.faces.new((p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]))
        bm.faces.new(rings[-1])
        add(name, bm, "pulp", smooth=True)
    blot(c + out * .004, edge, .045)
    for _ in range(9):
        t, d, s = rnd.uniform(0, tau), rnd.uniform(1.05, 1.8) * r, rnd.uniform(.04, .11) * r * 1.6
        blot(c + (side * math.cos(t) + up * math.sin(t)) * d + out * .004, lambda _: s, .02)
    for k in range(drips):
        s = (k - (drips - 1) / 2) * r * .42
        p, q = c + side * s + out * .012, c + side * s - up * r * rnd.uniform(.9, 1.7) + out * .012
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, segments=12, radius1=r * .05, radius2=r * .09, depth=(q - p).length, cap_ends=True)
        bm.transform(Matrix.Translation((p + q) / 2))
        add(name, bm, "pulp", smooth=True)


# ------------------------------------------------------------------- shell
right = [(3, HIGH), *quarter(3, 10, LOW)]          # straight down, then round
left = [(2, HIGH), *quarter(2, 10, LOW)]
moulding("x", .5, straight(.5, 22.5, HIGH), 1, -1)
moulding("z", .5, straight(.5, 19.5, HIGH), 1, -1)
moulding("x", 19.5, straight(.5, 3, HIGH), -1, "cap")
moulding("x", 19.5, right + straight(5, 7.5, LOW)[1:], "cap", 1)
moulding("z", 7.5, straight(11.5, 19.5, LOW), 1, 1)
moulding("x", 11.5, straight(7.5, 22.5, LOW), 1, 1)
moulding("z", 22.5, straight(.5, 2, HIGH), -1, "cap")
moulding("z", 22.5, left + straight(4, 11.5, LOW)[1:], "cap", 1)

DOOR = (1, FLOOR, 3, HIGH + .1)
GRILLE = (4.12, 7.1, 5.88, 11.0)
inside = dress("stone", FLOOR - .2, HIGH + .02)
wall("x", 1, 1, 22, inside, holes=[GRILLE])
wall("z", 1, 1, 19.1, inside)
for o in list(scene.objects):
    if o.name.startswith("wall_stone"):
        o["fade"], o["side"] = -8.0, 0.0
        if max(v.co.x for v in o.data.vertices) < 1.5:     # or the stones mirror in the corner
            for d in o.data.uv_layers.active.data:
                d.uv.x += 7.31
outside = dress("stone", -1, HIGH + .5)
wall("x", 20, 0, 8, outside, [(0, HIGH), (3, HIGH), *right[1:], (8, LOW)], holes=[DOOR])
wall("z", 8, 12, 20, outside, [(12, LOW), (20, LOW)])
wall("x", 12, 8, 23, outside, [(8, LOW), (23, LOW)])
wall("z", 23, 0, 12, outside, [(0, HIGH), (2, HIGH), *left[1:], (12, LOW)])
for o in scene.objects:
    if o.name.startswith("wall_stone") and "fade" not in o:
        o["fade"], o["side"] = .5, 0.0
for x0, z0, x1, z1, y0, y1 in ((.1, .1, .8, 22.9, 2, HIGH), (.1, .1, 19.9, .8, 2, HIGH), (19.15, 3.1, 19.9, 7.9, 0, LOW), (11.15, 7.15, 19.9, 7.9, 0, LOW),
                               (11.15, 7.15, 11.9, 22.9, 0, LOW), (.1, 22.15, 2, 22.9, 0, HIGH), (2, 22.15, 11.9, 22.9, 0, LOW)):
    box("core", x0, y0, z0, x1, y1, z1, "grout", bevel=0)
tiles(grid(1, 1, 19, 7) + grid(1, 7, 11, 22) + [(19, 1), (19, 2)], FLOOR)
box("grout", 1, FLOOR - .8, 1, 20, FLOOR - .07, 7.2, "grout", bevel=0)
box("grout", 1, FLOOR - .8, 7, 11.2, FLOOR - .07, 22.2, "grout", bevel=0)

# The way back to the bedroom: a lined opening and a worn mat.
box("jamb", 19.0, FLOOR - .1, .92, 20.03, HIGH + .04, 1.06, "door", .015, 2)
box("jamb", 19.0, FLOOR - .1, 2.94, 20.03, HIGH + .04, 3.08, "door", .015, 2)
box("frame", 19.97, FLOOR - .3, .9, 20.09, HIGH + .02, 1.1, "wood", .018, 2)
box("frame", 19.97, FLOOR - .3, 2.92, 20.09, HIGH + .02, 3.12, "wood", .018, 2)
box("sill", 19.9, FLOOR - .35, .9, 20.12, FLOOR + .04, 3.12, "wood", .02)
sheet("mat", lambda u, v: (19.12 + .72 * u, FLOOR + .07 + .02 * math.sin(v * 23) * math.sin(u * 9), 1.16 + 1.7 * v), 14, 40, "mat", 1, 1, .035)

# ------------------------------------------------------------- back corner
z0, y0, z1, y1 = GRILLE
bm = bmesh.new()
f = bm.faces.new([bm.verts.new(P(.93, y, z)) for z, y in ((z0, y0), (z1, y0), (z1, y1), (z0, y1))])
uv = bm.loops.layers.uv.verify()
for l in f.loops:
    l[uv].uv = (-l.vert.co.y, l.vert.co.z)
add("panes", bm, "bottle_glass")
for name, *b in (("sill", 1, y0 - .1, z0 - .1, 1.2, y0 + .14, z1 + .1), ("head", 1, y1 - .14, z0 - .1, 1.14, y1 + .1, z1 + .1),
                 ("stile", 1, y0, z0 - .1, 1.12, y1, z0 + .1), ("stile", 1, y0, z1 - .1, 1.12, y1, z1 + .1)):
    box(name, b[0] - .12, *b[1:], "door", .02)
for k in range(1, 4):                                  # leading, and two bars across
    z = z0 + (z1 - z0) * k / 4
    rod("bar", (.99, y0, z), (.99, y1, z), .024, "iron")
for y in (8.4, 9.7):
    rod("bar", (.99, y, z0), (.99, y, z1), .024, "iron")


def shelf(z, y, width):
    """A board on the wall that looks to +x, its top at y, on two brackets."""
    box("board", 1.0, y - .24, z + .03, 1.97, y, z + width - .03, "wood", .03, 1)
    for k in (.14, .86):
        c = z + width * k
        solid("bracket", [(1.0, y - .24, c - .05), (1.0, y - 1.0, c - .05), (1.1, y - 1.0, c - .05), (1.72, y - .4, c - .05), (1.72, y - .24, c - .05)],
              [(1.0, y - .24, c + .05), (1.0, y - 1.0, c + .05), (1.1, y - 1.0, c + .05), (1.72, y - .4, c + .05), (1.72, y - .24, c + .05)], "wood", 0, .015)


shelf(3, 7, 3)
candle(1.05, 7, 4)
for y in (5, 8, 11):
    shelf(9, y, 3)


def lying(x, y, w, h, d, mat):
    """A closed book flat on y, spine to +z."""
    box("cover", x, y, .1, x + w, y + .07, .1 + d, mat, .008, carve=False)
    box("cover", x, y + h - .07, .1, x + w, y + h, .1 + d, mat, .008, carve=False)
    box("spine", x, y + .02, .1 + d - .07, x + w, y + h - .02, .1 + d + .015, mat, .012, carve=False)
    box("pages", x + .035, y + .06, .13, x + w - .035, y + h - .06, .1 + d - .04, "cream", .004, carve=False)
    for k in (.2, .8):
        box("band", x + w * k - .02, y - .004, .1 + d - .06, x + w * k + .02, y + h + .004, .1 + d + .03, "gold", .004, carve=False)


def stack(x, y, seed, n=3):
    rnd = random.Random(seed)
    for k in range(n):
        h = rnd.uniform(.42, .56)
        lying(x + rnd.uniform(-.04, .04), y, rnd.uniform(.74, .86), h, rnd.uniform(.58, .68), LEATHER[(seed + k * 3) % len(LEATHER)])
        y += h + .005


def row(x, end, y, seed, falling=False):
    rnd, first = random.Random(seed), True
    while x < end - .1:
        w = min(rnd.uniform(.13, .23), end - x)
        k = (x + 0.0) / max(end, .01)
        book(x, y, w - .008, rnd.uniform(1.7, 2.2) * (.82 + .18 * k if falling else 1), rnd.uniform(.56, .68), rnd.choice(LEATHER))
        x += w


# On the shelves the books look to +x: a frame turned once, x from the far end of the row.
with frame(1 - 13.02, 0, 9, 1, 3):
    row(.08, 2.92, 5, 5, True)
    row(1.95, 2.92, 8, 6)
    x = .1
    for k, lean in enumerate((-.98, -.86, -.7, -.52, -.34, -.16)):
        w = (.19, .2, .17, .2, .18, .17)[k]
        book(x + .0, 11.0 + .0, w, (1.9, 2.0, 1.95, 2.1, 2.05, 2.1)[k], .62, LEATHER[k], -lean)
        x += w / math.cos(lean) + .02
with frame(1, 0, 9, 1, 3):
    stack(.12, 8, 2)
    stack(2.1, 11, 5)
chair(1, FLOOR, 7, 1)


# ------------------------------------------------------- target and statue
c = (1.02, 9.0, 15.5)
turned("target_rim", c, "x", [(1.44, 0), (1.46, .1), (1.44, .2), (1.38, .23), (1.33, .2), (1.32, .14)], "wood", 96, repeat=9)
turned("target_back", c, "x", [(1.46, 0), (1.47, .02)], "door", 96)
r = [1.34 - k * .122 for k in range(11)] + [0]
for k in range(11):
    turned("ring", c, "x", [(r[k], .150), (max(r[k + 1], .0) + 1e-4, .150)], "target_black" if k % 2 == 0 else "target_white", 96)
splat("hit", (1.18, 9.05, 15.5), "x", .23, 4, 3)
tomato(1.3, 8.72, 15.5, .15, 2)
splat("missed", (1.55, FLOOR + .02, 14.5), "y", .3, 7)
ball("missed_skin", (1.52, FLOOR + .16, 14.52), .17, "tomato", .5, .12, 3)
splat("missed", (1.5, FLOOR + .02, 20.55), "y", .27, 9)
ball("missed_skin", (1.56, FLOOR + .14, 20.5), .15, "tomato", .45, .14, 5)

# Plinth: a low slab with a sunk border.
solid("plinth", [(1.05, 4, 18.03), (2.95, 4, 18.03), (2.95, 4, 19.95), (1.05, 4, 19.95)], [(1.12, 4.28, 18.1), (2.88, 4.28, 18.1), (2.88, 4.28, 19.88), (1.12, 4.28, 19.88)], "statue", 0, .03)
solid("plinth", [(1.26, 4.2, 18.3), (2.7, 4.2, 18.3), (2.7, 4.2, 19.68), (1.26, 4.2, 19.68)], [(1.32, 4.56, 18.36), (2.64, 4.56, 18.36), (2.64, 4.56, 19.62), (1.32, 4.56, 19.62)], "statue", 0, .03)
z = np.load(ROOT / "remaster-work" / "art" / "funfrock.npz")
TURN = math.radians(27)             # as in 1997, his eye shows


def stand(q):
    ahead, aside = q[2] / 512 * 1.3, -q[0] / 512 * 1.3
    return 1.93 + ahead * math.cos(TURN) - aside * math.sin(TURN), 4.54 + q[1] / 256 * 1.2, 18.96 + ahead * math.sin(TURN) + aside * math.cos(TURN)


mid = z["stone/v"][z["stone/f"]].mean(1)
mid[:, 0] = abs(mid[:, 0])
eyes = np.linalg.norm(mid - z["eye"], axis=1) < 36
parts = {"stone": z["stone/f"][~eyes], "eyes": z["stone/f"][eyes], "pulp": z["pulp/f"]}
for part, look in (("stone", "statue"), ("eyes", "eye"), ("pulp", "pulp")):
    bm = bmesh.new()
    V = [bm.verts.new(P(*stand(q))) for q in z["pulp/v" if part == "pulp" else "stone/v"].tolist()]
    for t in parts[part].tolist():
        bm.faces.new([V[i] for i in t])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    add("funfrock_" + part, bm, look, smooth=True)
x, y, w = stand(z["tomato"].tolist())
tomato(x + .04, y - .1, w + .02, .17, 1)
splat("missed", (2.78, 4.31, 18.9), "y", .12, 14)

# ---------------------------------------------------------------- cartons
def carton(x, y, z, seed, w=.95, h=1.96):
    rnd = random.Random(seed)
    x, z = x + rnd.uniform(.01, .05), z + rnd.uniform(.0, .06)
    box("carton", x, y, z, x + w, y + h, z + w, "carton", .012)
    box("flap", x + w / 2 - .006, y + h - .01, z + .01, x + w / 2 + .006, y + h + .006, z + w - .01, "target_black", 0, carve=False)
    sheet("tape", lambda u, v: (x + w / 2 - .055 + .11 * u, y + h + .012 if v < .72 else y + h + .012 - (v - .72) * .9, z + v / .72 * (w + .008) if v < .72 else z + w + .008), 2, 25, "tape", 1, 1, .004)
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(P(p, q, z + w + .006)) for p, q in ((x + .07, y + h - .86), (x + .75, y + h - .86), (x + .75, y + h - .38), (x + .07, y + h - .38))])
    uv = bm.loops.layers.uv.verify()
    for l, k in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = k
    add("marks", bm, "marks")


for k, at in enumerate(((1, 4, 1), (1, 6, 1), (2, 4, 1), (3, 4, 1), (3, 6, 1), (4, 7.03, 1))):
    carton(*at, k)

# ------------------------------------------------- workbench and its engine
cabinet(4, FLOOR, 2, 0, 5)
box("bench_body", 4.1, FLOOR, 1.02, 8.9, 6.75, 2.1, "wood", .02)
box("bench_top", 4.0, 6.74, 1.0, 9.0, 7.03, 2.96, "wood", .035)
X0, X1, Y0, Y1, Z0, Z1 = 5.25, 7.55, 7.42, 9.95, 1.2, 2.55
box("engine", X0, Y0, Z0, X1, Y1, Z1, "engine", .05)
box("engine_seam", X0 - .012, 9.42, Z0 - .012, X1 + .012, 9.5, Z1 + .012, "engine_dark", .01, carve=False)
box("engine_plate", 6.48, 7.95, Z1 - .02, 7.4, 9.3, Z1 + .03, "engine", .015)
for x in (X0 + .15, X1 - .15):                         # sucker feet
    for z in (Z0 + .12, Z1 - .08):
        lathe("foot", (x, z), smooth_profile([(.2, 7.03), (.19, 7.1), (.08, 7.2), (.06, 7.3), (.07, 7.45)], 5), "rubber", 32)
fan = (5.88, 8.62, Z1)
turned("fan_rim", fan, "z", smooth_profile([(.60, 0), (.62, .06), (.59, .13), (.54, .12), (.53, .03)], 5), "engine_dark", 72)
turned("fan_back", fan, "z", [(.55, .025), (1e-4, .025)], "fan_back", 48)
for k in range(3):
    t = k / 3 * tau + .5
    turned("fan_blade", fan, "z", [(.10, .05), (.3, .095), (.5, .06)], "blade", 18, (t, t + tau / 6.4))
turned("fan_hub", fan, "z", smooth_profile([(.12, .05), (.12, .12), (.07, .16), (1e-4, .165)], 4), "brass", 32)
for y in (9.12, 8.66, 8.2):                            # three taps
    turned("tap", (6.72, y, Z1), "z", smooth_profile([(.1, .02), (.1, .07), (.055, .08), (.05, .14), (1e-4, .145)], 3), "rubber", 24)
    box("tap_lever", 6.69, y - .2, Z1 + .1, 6.75, y + .2, Z1 + .15, "iron", .01, carve=False)
turned("gauge", (7.1, 8.85, Z1), "z", smooth_profile([(.2, .02), (.21, .07), (.18, .09), (.17, .05)], 3), "brass", 40)
turned("gauge_face", (7.1, 8.85, Z1), "z", [(.175, .055), (1e-4, .055)], "cream", 32)
rod("needle", (7.1, 8.82, Z1 + .07), (7.18, 9.02, Z1 + .07), .01, "button")
for k in range(4):
    ball("bulb", (6.55 + k * .22, 7.72, Z1 + .02), .055, "bulb", 1)
lathe("stack", (5.72, 1.72), smooth_profile([(.26, 9.93), (.27, 10.0), (.21, 10.1), (.2, 10.75), (.24, 10.8), (.24, 10.88), (.17, 10.95), (.06, 11.55), (.0, 11.7)], 6), "engine_dark", 48)
for x, z in ((6.32, 2.2), (6.68, 2.2)):
    lathe("socket", (x, z), smooth_profile([(.1, 9.93), (.1, 10.05), (.06, 10.1), (.055, 10.3)], 4), "iron", 24)
    ball("bulb", (x, 10.48, z), .115, "bulb", 1.1)
rod("mast", (7.1, 9.9, 1.75), (7.1, 11.1, 1.75), .022, "iron")
rod("boom", (6.35, 11.0, 1.75), (8.0, 11.0, 1.75), .018, "iron")
for k in range(6):
    x = 6.4 + k * .31
    rod("dipole", (x, 11.0, 1.75 - .42 + k * .03), (x, 11.0, 1.75 + .42 - k * .03), .014, "iron")
box("engine_side", X1 - .01, 7.6, Z0 + .15, X1 + .05, 9.3, Z1 - .15, "engine_dark", .015)
for k in range(3):                                     # exhausts, swept back
    y = 9.1 - k * .32
    pts = [(X1 + .02, y - .2, Z1 - .3), (X1 + .15, y - .22, Z1 - .33), (X1 + .22, y - .1, Z1 - .55), (X1 + .24, y + .05, Z1 - .85), (X1 + .22, y + .3, Z1 - 1.05)]
    for p, q in zip(pts, pts[1:]):
        rod("pipe", p, q, .045, "engine")
        ball("pipe_joint", q, .045, "engine")
turned("button_plate", (X1 + .05, 7.86, 2.15), "x", [(.14, 0), (.13, .03), (1e-4, .03)], "rubber", 32)
ball("button", (X1 + .1, 7.86, 2.15), .075, "button", 1)
rod("cable", (X1, 7.7, 1.5), (8.3, 7.08, 1.35), .02, "rubber")
with frame(8.08, 0, 1.75):
    stack(0, 7.03, 4)


# ------------------------------------------------------------------ barrel
def barrel(cx, y, cz, r, h):
    n = 20
    belly = lambda t: r * (.80 + .20 * math.sin(math.pi * (.07 + .86 * t)))
    for k in range(n):
        t0, t1 = (k + .035) / n * tau, (k + .965) / n * tau

        def at(u, v, t0=t0, t1=t1):
            t, q = t0 + (t1 - t0) * v, belly(u) + .012 * math.sin(math.pi * v)
            return cx + q * math.cos(t), y + h * u, cz + q * math.sin(t)
        o = sheet("stave", at, 20, 4, "stave", 1.7, .12, .05)
        for d in o.data.uv_layers.active.data:
            d.uv.x, d.uv.y = d.uv.x + k * 3.7, d.uv.y + k * 1.3
    lathe("barrel_inside", (cx, cz), [(belly(t / 12) - .05, y + h * t / 12) for t in range(13)], "door", 48)
    for t, w in ((.09, .3), (.33, .26), (.67, .26), (.91, .3)):
        lathe("hoop", (cx, cz), [(belly(t - w / h / 2) + .012, y + h * t - w / 2), (belly(t - w / h / 2) + .035, y + h * t - w / 2), (belly(t + w / h / 2) + .035, y + h * t + w / 2), (belly(t + w / h / 2) + .012, y + h * t + w / 2)], "iron", 72)
    q = belly(.95) - .04
    for k in range(5):                                 # the lid's boards
        s0, s1 = -q + 2 * q * k / 5 + .008, -q + 2 * q * (k + 1) / 5 - .008
        edge = [(s0 + (s1 - s0) * i / 6) for i in range(7)]
        pts = [(cx + s, cz + math.sqrt(max(1e-4, q * q - s * s))) for s in edge] + [(cx + s, cz - math.sqrt(max(1e-4, q * q - s * s))) for s in reversed(edge)]
        solid("lid", [(x, y + h - .4, z) for x, z in pts], [(x, y + h - .24, z) for x, z in pts], "stave", 1, .01, carve=False)


barrel(10.02, FLOOR, 2.02, .96, 3.95)


# -------------------------------------------------------------- camp bed
def sling(u, v):
    s = v * 2 - 1
    return 11.2 + 2.6 * u, 5.22 - .85 * (1 - s * s) ** .8 - .05 * math.sin(math.pi * u) + .012 * math.sin(u * 40) * (1 - s * s), 1.98 + .86 * s


sheet("canvas", sling, 60, 40, "canvas_teal", 3, 2, .02)
for z in (1.12, 2.84):
    rod("rail", (11.02, 5.22, z), (13.98, 5.22, z), .05, "canvas_teal")
    for x in (11.0, 14.0):
        turned("rail_end", (x - .03, 5.22, z), "x", [(.058, 0), (.058, .06), (1e-4, .06)], "iron", 20)
        turned("rail_end", (x - .03, 5.22, z), "x", [(.058, 0), (1e-4, 0)], "iron", 20)
for x in (11.1, 13.9):
    for s in (-1, 1):
        rod("leg", (x + .03 * s, 4.03, 1.98 - .74 * s), (x + .03 * s, 5.22, 1.98 + .86 * s), .042, "rubber")
    turned("pivot", (x + .06, 4.6, 1.98), "x", [(.06, 0), (.05, .04), (1e-4, .04)], "brass", 20)


# --------------------------------------------------------------- lanterns
def lantern(x, y):
    c = (x, 1.56)
    up = lambda pts: [(r, y + h) for r, h in pts]
    lathe("lantern_base", c, smooth_profile(up([(0, 0), (.2, .02), (.33, .08), (.35, .18), (.31, .26), (.27, .3)]), 5), "lantern", 48)
    lathe("lantern_glass", c, up([(.245, .3), (.255, 1.3)]), "lantern_glass", 32)
    for k in range(8):
        t = k / 8 * tau + .2
        rod("lantern_bar", (c[0] + .27 * math.cos(t), y + .28, c[1] + .27 * math.sin(t)), (c[0] + .275 * math.cos(t), y + 1.34, c[1] + .275 * math.sin(t)), .02, "lantern")
    lathe("lantern_flame", c, smooth_profile(up([(0, .45), (.05, .6), (.055, .78), (0, 1.15)]), 5), "flame", 16)
    lathe("lantern_top", c, smooth_profile(up([(.27, 1.3), (.34, 1.34), (.35, 1.44), (.28, 1.56), (.13, 1.74), (.1, 1.86), (.13, 1.94), (.09, 2.04), (0, 2.08)]), 5), "lantern", 48)
    ring("lantern_ring", (x, y + 2.2, c[1]), .085, .018, "iron", (math.pi / 2, 0, 0))
    rod("lantern_arm", (x, y + 2.36, c[1] + .06), (x, y + 2.36, 1.0), .03, "iron")
    rod("lantern_stay", (x, y + 1.75, 1.02), (x, y + 2.34, 1.38), .022, "iron")
    turned("lantern_plate", (x, y + 2.2, 1.0), "z", smooth_profile([(.16, 0), (.16, .03), (.1, .06), (1e-4, .065)], 4), "iron", 32)
    LAMPS.append(((c[0], y + .8, c[1] + .5), .42, .12))


lantern(3.5, 10.15)
lantern(13.5, 10.15)

# ------------------------------------------------------------------ poster
sheet("poster", lambda u, v: (14.18 + 1.62 * u, 10.95 - 3.75 * v, 1.035 + .05 * (max(0, v - .86) / .14) ** 2 * (1 - u) + .015 * math.sin(u * 5) ** 2), 30, 40, "poster", 1, 1, .004)
for o in scene.objects:
    if o.name.startswith("poster"):
        for d in o.data.uv_layers.active.data:
            d.uv.y = 1 - d.uv.y
for x in (14.27, 15.71):
    for y in (10.78, 7.4):
        turned("tack", (x, y, 1.06), "z", smooth_profile([(.04, 0), (.035, .03), (1e-4, .045)], 3), "brass", 16)

# ------------------------------------------- the near side, seen over the wall
floor_lamp(10, FLOOR, 13)
armchair(9, FLOOR, 10, 3)
armchair(9, FLOOR, 15, 3)
box("board", 7.03, 5.76, 21.03, 9.97, 6, 22.0, "wood", .03, 0)
for x in (7.45, 9.5):
    solid("bracket", [(x, 5.76, 22), (x, 5.0, 22), (x, 5.0, 21.9), (x, 5.6, 21.28), (x, 5.76, 21.28)], [(x + .1, 5.76, 22), (x + .1, 5.0, 22), (x + .1, 5.0, 21.9), (x + .1, 5.6, 21.28), (x + .1, 5.76, 21.28)], "wood", 2, .015)
bowl(7.55, 6, 21.5, .44, .42)
for k in range(6):
    t = k / 6 * tau
    tomato(7.55 + .25 * math.cos(t), 6.26, 21.5 + .25 * math.sin(t), .145, k)
tomato(7.55, 6.52, 21.5, .165, 9)
for k in range(6):
    y = 6 + k * .16
    lathe("plate", (9.5, 21.5), smooth_profile([(.18, y), (.2, y + .03), (.36, y + .16), (.4, y + .2), (.37, y + .22), (.2, y + .08), (0, y + .07)], 4), "glaze")

bpy.context.view_layer.update()

# ------------------------------------------------------------------- light
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (8, 9, 4))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125 * k, shadow_soft_size=size)
panes = light("AREA", "pane_light", (1.25, 9.2, 5), "E0A24C", 12, size=1.6, size_y=1.8, shape="RECTANGLE")
aim(panes, (6, 4, 5.4))
panes.visible_camera = False
fill("8AA2BC", .40)
bake(a, WINDOW)
