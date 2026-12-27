"""Room 28, the sewer stair hall. Bake each door leaf separately with --sprite 133 or 134."""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, Nodes, P, add, box, frame, lathe, paint, rod, scene, sheet, smooth_profile, solid, wood, picture_material
from house_parts import LAMPS, aim, bake, book, fill, light, options, ring
from sewer_parts import course, floor, low_wall, pillar_lamp, stone, wall

WINDOW = (520, 152, 1528, 960)
a = options()
steps, proxy = [], []


def blue_glass():
    n = Nodes("blue opal")
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0, "67E5FF"), (.36, "43B6DD"), (1, "24495B"))
    emission = n.new("ShaderNodeEmission")
    n.put(c, emission.inputs[0])
    emission.inputs[1].default_value = .83
    both = n.new("ShaderNodeAddShader")
    n.put(emission.outputs[0], both.inputs[0])
    n.put(n.surface(c, .24, coat=.16, spec=.18), both.inputs[1])
    return n.done(both.outputs[0])


def paving(name, tone):
    """Cold mineral deposits catch light on the sloping edges of damp setts."""
    n = Nodes(name)
    v = n.uv(1, 1, "Object")
    grain = n.noise(v, 12, 4, .67)
    colour = n.ramp(n.noise(v, 2, 5), (.28, "463735"), (.52, tone), (.74, "818479"))
    normal = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Normal"], normal.inputs[0])
    edge = n.ramp(normal.outputs["Z"], (.64, 1.), (.99, 0.))
    damp = n.ramp(n.noise(v, .68, 3), (.38, .05), (.6, .95))
    wet = n.math("MULTIPLY", edge, damp)
    return n.done(n.surface(n.mix(wet, colour, "508E99"), .63, n.bump(grain, .4, .016), coat=.09))


for i, tone in enumerate(("585451", "545354", "58544C", "635854")):
    M["sett%d" % i] = paving("paving%d" % i, tone)

M.update(
    cave=stone("hall rock", "413936", "5F6464", "87897C", .14),
    coping=stone("hall coping", "524340", "747C79", "A8B1A2", .042),
    bedrock=stone("hall bedrock", "453937", "646C69", "939C8B", .066),
    grout=stone("damp joints", "201D22", "30393A", "56818A", .012),
    stave=wood("old oak", "322012", "614024", "91643A"),
    opal=blue_glass(),
    inside=paint("inside", "906049", .43, coat=.18),
    calf=paint("calf", "40291C", .54, bump=.36),
    morocco=paint("morocco", "211C1E", .51, bump=.32),
    blued=paint("blued", "172735", .36, .58, bump=.36, coat=.18),
    edge=paint("edge", "58737B", .35, .68),
    seal=paint("seal", "414047", .4, .55),
    return_green=paint("return_green", "167E83", .23, .42, coat=.56),
    honey=paint("honey", "DA9958", .46, bump=.17, coat=.18),
    pottery=paint("pottery", "E2B78A", .31, coat=.5),
    cork=stone("cork", "432313", "875230", "B98952", .018),
    cherry=wood("cherry", "250E0B", "53211A", "713923"))


# 1-5, 16, 18. The high wall carries on above the lintel. Its two reveals
# face across a three-brick opening, wider and taller than the kit doorway.
wall("x", 41, 0, 17, 22, [2]*11)
box("upper rock", 41, 12, 0, 49, 17, 1, "cave", .014)
for i in range(5):
    box("stair rock", 49+i, 12-i, 0, 50+i, 17, 1, "cave", .012)
for x0, x1 in ((54, 56), (59, 63)):
    box("reveal", x0, 8, 0, x1, 16, 1, "cave", .018)
for x0, x1 in ((54, 55), (60, 63)):
    box("head", x0, 16, 0, x1, 17, 1, "cave", .009)
course("x", 55, 0, 16, [1, 2, 2])
box("threshold", 56, 7, 0, 59, 8, 1, "bedrock", .02)
course("z", 41, 1, 12.12, [2, 2])
box("terrace", 42, 12, 1, 49, 13, 5, "bedrock", .018, carve=False)
box("landing", 54, 7, 1, 62, 8, 5, "bedrock", .018, carve=False)
course("x", 54, 5, 7, [2]*4)

# 14. Running bond continues through the gap between the two middle columns.
floor(42, 4, 6, 11, 4, seed=28)
floor(42, 4, 10, 20, 8, seed=29)
floor(52, 4, 18, 3, 4, seed=30)

# 16-21, 55-58. The near faces expose one course below floor level.
def masonry(axis, x, z, count, bottom, top):
    dx, dz = (1, 0) if axis == "x" else (0, 1)
    for i in range(count):
        u, v = x+i*dx, z+i*dz
        for y in range(bottom, top, 2):
            box("ashlar", u, y, v, u+1, min(top, y+2), v+1, "bedrock", .023)


masonry("z", 41, 6, 13, 4, 12)
course("z", 41, 6, 12, [2, 1, 2, 2, 1, 2, 1, 2])
masonry("x", 41, 5, 8, 4, 12)
course("x", 41, 5, 12, [2]*4)
for i in range(5):
    x, y = 49+i, 12-i
    masonry("x", x, 5, 1, 4, y-1)
    course("x", x, 5, y-1, [1])
    box("half coping", x, y-.06, 5, x+.5, y+.5, 6, "coping", .022)

masonry("z", 53, 6, 4, 4, 8)
course("z", 53, 6, 8, [2, 2])
for x, lengths in ((42, [2, 2, 2, 1, 1, 2]), (55, [2, 2, 2, 1])):
    low_wall("x", x, 18, 4, lengths)
course("x", 41, 18, 3, [2, 1, 2, 2, 1, 1, 2])
course("x", 55, 18, 3, [2, 1, 2, 2])
course("z", 62, 0, 3, [2]*9+[1])
masonry("z", 62, 0, 10, 4, 8)
course("z", 62, 1, 8, [2, 2, 1, 2, 2])
low_wall("z", 62, 10, 4, [1, 1, 2, 1, 1, 1, 2])
for x in (51, 55):
    course("z", x, 19, 3, [2, 1])
course("x", 51, 22, 3, [2, 1, 2])


# 73, 74. Each slope brick has two half-height drops. Keep the nose rounded
# and the walking surface level. Only the lowered slope goes into the depth pass.
def flight(x, y, z, run, width, turn):
    with frame(x, y, z, turn, width, run):
        for k in range(2*run):
            h, d = -.5*(k+1), .5*k
            for u in range(0, width, 2):
                steps.append(box("step", u+.003, h-.64, d, u+1.997, h, d+.5,
                                 "coping", .019, 0, carve=False))
            steps.append(box("joint", .015, h-.58, d, width-.015, h-.065, d+.47, "slate", 0))
        profile = [(0, -.45), (run, -run-.45), (run, -run-1), (0, -1)]
        proxy.append(solid("ramp", [(0, h, d) for d, h in profile],
                           [(width, h, d) for d, h in profile], "joint", bevel=0))


flight(49, 13, 1, 5, 4, 1)
flight(54, 8, 6, 4, 8, 0)


# 9, 22, 23. The two intersecting springers are all that remains of each vault.
def column(x, y, z):
    c = x+.5, z+.5
    lathe("drum", c, [(.49, y), (.5, y+.09), (.48, y+.22), (.474, y+5.8),
                      (.49, y+5.96), (.49, y+6)], "cave", 48)
    lathe("neck", c, [(.476, y+5.79), (.51, y+5.86), (.52, y+5.99),
                      (.475, y+6.08), (0, y+6.08)], "forged", 48)
    lathe("bell", c, [(.47, y+6), (.54, y+6.12), (.65, y+7.13),
                      (.69, y+7.95), (.724, y+8.54), (.73, y+8.72)], "bedrock", 48)
    # Both arms of the broken vault end in one level, chipped cross.
    outline = []
    rng = random.Random(x*31+z)
    for k in range(4):
        for u, v in ((.53, -.53), (.98, -.44), (1.5, -.5), (1.44, -.13),
                     (1.47, .09), (1.5, .5), (1.08, .45)):
            for _ in range(k):
                u, v = -v, u
            outline.append((c[0]+u*rng.uniform(.964, 1), c[1]+v*rng.uniform(.964, 1)))
    underside = [(u, y+8.68+rng.uniform(-.08, .04), v) for u, v in outline]
    solid("flare", [(c[0]+.43*(u-c[0]), y+7.64, c[1]+.43*(v-c[1])) for u, v in outline],
          underside, "bedrock", bevel=0)
    solid("abacus", underside, [(u, y+9, v) for u, v in outline], "bedrock", bevel=.013, carve=False)


for x in (42, 51, 55, 62):
    column(x, 7, 18)
column(62, 9, 9)


# 25-28, 30, 167. The taller runs rise gently between the piers.
def fence(x, y, z, length, turn=0, high=True):
    radius = .084 if (x, y, z) == (41, 13, 1) else .058
    with frame(x, y, z, turn, length, 1):
        for h in (.91, 3.28 if high else 2.25):
            box("flat bar", -.09, h-.103, .505, length+.09, h+.103, .615, "blued", .012, carve=False)
        for i in range(round(2.5*length)):
            u = (i+.5)*length/round(2.5*length)
            h = 3.72+1.22*math.sin(math.pi*u/length) if high else 2.91
            box("picket", u-radius, -.05, .435, u+radius, h, .55, "blued", .012, carve=False)
            for level in (.91, 3.28 if high else 2.25):
                rod("rivet", (u, level, .609), (u, level, .642), .036, "edge")


fence(42, 13, 5, 6)
fence(41, 13, 1, 4, 1)
fence(43, 7, 18, 8)
fence(56, 7, 18, 6)
for x in (51, 55):
    fence(x, 4, 19, 2, 1)
    fence(x, 4, 21, 2, 1, False)
fence(62, 9, 1, 8, 1, False)
fence(62, 7, 10, 8, 1, False)


# 47-49. Bottom edges of the individual overhangs, measured in WINDOW pixels.
# The knuckle at X=792 is the intersection of x=57 and z=24.
def crags():
    contours = [
        [(655,875), (659,880), (663,880), (671,871)],
        [(671,871), (675,879), (685,887), (692,895), (695,893), (697,881)],
        [(697,881), (703,891), (711,905), (717,907), (726,888)],
        [(726,888), (729,898), (734,910), (744,914), (752,926), (760,924), (763,922)],
        [(763,922), (770,927), (781,942), (787,945), (796,946), (800,943), (804,934)],
        [(804,934), (809,937), (815,934), (818,927), (832,923), (835,916)],
        [(835,916), (841,917), (849,913), (857,904), (865,890)],
        [(865,890), (867,906), (873,905), (877,895), (886,889), (889,883), (896,878)],
        [(896,878), (899,890), (905,884), (917,887), (921,881), (922,870)]]
    rng = random.Random(47)
    box("ledge", 51, 2.45, 19, 56, 3.15, 23, "cave", .06)
    for i, contour in enumerate(contours):
        bm = bmesh.new()
        previous = None
        for j, (u, v) in enumerate(contour):
            # Run back from the two outside planes into the stone under the coping.
            x = min(57, 24+u/24)
            z = x-u/24
            end = j in (0, len(contour)-1)
            recess = .24 if end else rng.uniform(.025, .18)
            h = (12*(x+z-2*recess)-v)/15
            def point(d, height):
                return bm.verts.new(P(max(51, x-d), height, max(18, z-d)))
            ridge = .28 if end else rng.uniform(.01, .13)
            section = [point(recess, h), point(ridge, max(h+.32, rng.uniform(2.28, 2.74))),
                       point(.42 if end else rng.uniform(.22, .39), max(h+.49, rng.uniform(3.13, 3.39))),
                       point(.88, 3.63), point(1.24, 3.1), point(1.16, h+.16)]
            if previous is None:
                bm.faces.new(section)
            else:
                for k in range(len(section)):
                    bm.faces.new((previous[k-1], previous[k], section[k], section[k-1]))
            previous = section
        bm.faces.new(list(reversed(previous)))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        add("crag", bm, "cave" if i%3 == 1 else "bedrock", .012, carve=False)


crags()


# 7. The same rolled S as in cofre.py, which builds its whole room on import.
def emblem():
    def at(u, v, d):
        return 45.045+u, 17.02+2*v, 1+d
    def oval(r, d):
        return [at(.72*r*math.cos(k*math.tau/64), .88*r*math.sin(k*math.tau/64), d) for k in range(64)]
    solid("seal", oval(1, 0), oval(1, .057), "seal", bevel=.012, carve=False)
    solid("ground", oval(.95, .054), oval(.93, .083), "iron", bevel=.011, carve=False)
    for sign in (-1, 1):
        def curl(u, v):
            t, r = .16+2.55*u, 1-.34*v
            return at(sign*.63*r*math.cos(t), sign*(.17+.52*r*math.sin(t)), .1+.023*v)
        sheet("glint", curl, 30, 4, "return_green" if sign == 1 else "forged", thick=.019)
    path = smooth_profile([(.68,.27),(.59,.68),(.29,.83),(-.32,.82),(-.69,.55),
                           (-.56,.26),(0,0),(.57,-.27),(.69,-.55),(.32,-.82),
                           (-.3,-.81),(-.6,-.63),(-.69,-.25)], 7)
    def ribbon(u, v):
        i = round(u*(len(path)-1))
        x, y = path[i]
        p, q = path[max(0, i-1)], path[min(len(path)-1, i+1)]
        t = math.atan2(q[1]-p[1], q[0]-p[0])
        w = (.035+.069*math.sin(math.pi*u))*(2*v-1)
        return at(x-w*math.sin(t), y+w*math.cos(t), .145+.047*math.sin(math.pi*v))
    sheet("scroll", ribbon, len(path)-1, 8, "edge", thick=.035)


emblem()


# 177. A cork panel with a pale raised bead and separately curled slips.
def board():
    with frame(42, 6, 10, 1, 4, 1):
        box("back", .24, .33, -.08, 3.76, 4.67, .045, "door", .022)
        box("cork", .29, .41, .04, 3.71, 4.59, .08, "cork", .008, carve=False)
        for u in (.25, 3.67):
            box("stile", u, .33, .035, u+.08, 4.67, .134, "arm", .012, carve=False)
            rod("bead", (u+.04, .36, .135), (u+.04, 4.64, .135), .022, "cream")
        for h in (.33, 4.51):
            box("rail", .33, h, .035, 3.67, h+.16, .134, "arm", .012, carve=False)
            rod("bead", (.29, h+.08, .135), (3.71, h+.08, .135), .022, "cream")

        def notice(name, x, y, w, h, tilt, colour, pin):
            file = "escaleras_"+name+".png"
            M[name] = picture_material(name, file, .85) if (TEX/file).is_file() else paint(name, colour, .86)
            def paper(u, v):
                s, t = w*(u-.5), h*(v-.5)
                curl = .058*(1-v)**6*(.3+u) + .008*math.sin(9*u+3*v)
                return x+s-tilt*t/2, y+t+2*tilt*s, .105+curl
            sheet(name, paper, 16, 20, name, thick=.006)
            p, q, d = paper(pin, .91)
            rod("pin", (p, q, .08), (p, q, d+.056), .018, "iron")
            rod("head", (p, q, d+.044), (p, q, d+.092), .052, "blued")
        notice("memo", 1.10, 3.16, .65, 1.64, -.06, "E6DFCF", .2)
        notice("ticket", 1.81, 3.01, .30, .39, .03, "88A7A0", .48)
        notice("slip", 2.45, 3.37, .67, .70, .04, "E2DAC9", .66)
        notice("decree", 3.05, 2.04, .68, 1.86, -.03, "E9D7BB", .77)
        notice("card", 2.11, 1.25, .56, .61, .02, "E6B484", .52)


board()


# 101 and 94. Slatted seats and tabletop with paired trestles and pegged ties.
def trestles(length, width, height, count, inset):
    for i in range(count):
        z = width*i/count
        box("plank", .015, height-.26, z+.012, length-.015, height, z+width/count-.012,
            "stave", .033, 0, carve=False)
    for x in (inset, length-inset):
        box("batten", x-.114, height-.49, .04, x+.114, height-.25, width-.04, "door", .018)
        for z in (.17, width-.17):
            box("leg", x-.175, 0, z-.087, x+.175, height-.45, z+.087, "stave", .018, 2)
            rod("peg", (x, height-.68, z-.097), (x, height-.68, z+.097), .039, "door")
            rod("plug", (x, height-.03, z), (x, height+.004, z), .026, "door")
        box("tie", x-.068, .48, .17, x+.068, .75, width-.17, "door", .014)
    box("stretcher", inset, .56, width/2-.06, length-inset, .8, width/2+.06, "stave", .014)


for z in (7, 14):
    with frame(42.06, 4, z, 1, 3, .88):
        trestles(3, .88, 1.67, 3, .45)
with frame(45, 4, 6):
    trestles(4, 2, 3, 5, .96)

# 178, 108. Change the shelf book's page edges and tooling only for this row.
pages, tooling = M["cream"], M["gold"]
M["cream"] = paint("aged edges", "65564B", .84)
M["gold"] = paint("oxblood bands", "762D25", .58)
with frame(45.06, 7, 6.05-13.08):
    rng = random.Random(178)
    for i in range(12):
        cover = "calf" if i in (0, 2, 5, 7, 8, 10) else "morocco"
        book(i*.24, 0, .234, rng.uniform(1.63, 1.98), rng.uniform(.72, .87), cover)
M["cream"], M["gold"] = pages, tooling

lathe("earthenware", (48.5, 7.43), smooth_profile([(.14, 7), (.18, 7.04), (.18, 7.1),
      (.34, 7.27), (.41, 7.52), (.375, 7.55)], 5), "pottery")
lathe("well", (48.5, 7.43), smooth_profile([(.375, 7.55), (.31, 7.32),
      (.19, 7.16), (0, 7.12)], 5), "inside")
ring("lip", (48.5, 7.55, 7.43), .388, .032, "cream")


# 95. Curled feet, twisted iron stem and a stub of amber wax with a black wick.
def standard(x, y, z):
    c = x+.5, z+.5
    def turn(name, profile, mat):
        lathe(name, c, [(r, y+h) for r, h in profile], mat, 40)
    turn("socket", [(0,.79),(.28,.86),(.31,.98),(.29,1.08),(.14,1.19),
                    (.125,4.27),(.21,4.34),(.21,4.46)], "iron")
    for k in range(4):
        t = k*math.pi/2+.17
        def scroll(u, v):
            b = u*math.tau*1.15
            r = .31+(.245-.153*u)*math.sin(b)
            h = .40+(1.12-.71*u)*math.cos(b)/2
            return c[0]+r*math.cos(t)-.09*(v-.5)*math.sin(t), y+h, c[1]+r*math.sin(t)+.09*(v-.5)*math.cos(t)
        sheet("foot", scroll, 40, 3, "iron", thick=.047)
        def twist(u, v):
            b = t+u*math.tau*1.3+.46*v
            return c[0]+.136*math.cos(b), y+1.16+3.16*u, c[1]+.136*math.sin(b)
        sheet("twist", twist, 60, 3, "seal", thick=.023)
    turn("saucer", [(0,4.27),(.19,4.29),(.34,4.43),(.465,4.51),(.46,4.62),
                    (.39,4.59),(.29,4.49),(0,4.48)], "blued")
    turn("stub", [(0,4.48),(.26,4.49),(.22,4.61),(.21,5.51),(.225,5.61),
                  (.19,5.68),(.11,5.61),(0,5.58)], "honey")
    for t, h in ((.1, 4.83), (1.35, 4.65), (2, 5.19)):
        lathe("drip", (c[0]+.21*math.cos(t), c[1]+.21*math.sin(t)),
              [(0,y+h),(.035,y+h+.08),(.025,y+5.57),(0,y+5.62)], "honey", 14)
    rod("wick", (c[0], y+5.56, c[1]), (c[0]+.043, y+5.79, c[1]), .018, "iron")
    LAMPS.append(((c[0], y+5.91, c[1]), .066, .15))


standard(55, 8, 1)
standard(53, 4, 10)
warm = len(LAMPS)
for x in (41, 48):
    pillar_lamp(x, 13, 5)
bpy.context.view_layer.update()
key = light("SUN", "key", (13, 30, 17), "FFE9D2", 2, angle=math.radians(20))
aim(key, (8, 9, 4))
for i, (at, k, size) in enumerate(LAMPS):
    light("POINT", "lamp", at, "FFB060" if i < warm else "76E5F4", 125*k, shadow_soft_size=size)
fill("9CAAB8", .68)


def door_leaf(right):
    """133/134. Keep the meeting edges flush and reverse the strap hinges and pulls."""
    x = 57.5 if right else 56
    with frame(x, 8, 0):
        box("back", 0, 0, .431, 1.5, 7.87, .495, "cherry", .006, 2, carve=False)
        for i in range(5):
            box("oak", .3*i+.003, 0, .49, .3*i+.297, 7.87, .537, "cherry", .007, 2, carve=False)
        for i in range(9):
            h = .24+.92*i
            length = 1.48 if i%2 == 0 else .44
            u = 1.49-length if right else .01
            box("strap", u, h-.073, .534, u+length, h+.073, .563, "iron", .007, carve=False)
            for j in range(10 if i%2 == 0 else 3):
                p = u+.068+.148*j
                rod("stud", (p, h, .56), (p, h, .587), .029, "edge")
        p = .35 if right else 1.15
        rod("plate", (p, 5.15, .535), (p, 5.15, .596), .139, "iron")
        rod("lug", (p, 5.15, .59), (p, 5.15, .687), .066, "edge")
        ring("pull", (p, 4.73, .66), .218, .038, "blued", (math.pi/2, 0, 0))
    if right:
        return (29440, 2048, 256), (1364, 454, 1410, 598)
    return (28672, 2048, 256), (1328, 436, 1374, 580)


if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {133: lambda: door_leaf(False), 134: lambda: door_leaf(True)}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if o.type == "MESH":  # Let light reach both edges of the recessed leaf.
            o.hide_render = True
    bake(a, window, at=at)

# Painter's list, width:height, upright, full bleed, no pins or shadows.
# escaleras_memo.png 4:5 - Off-white note, faded blue heading, charcoal strokes
#   in three short groups, dark signature low on the left.
# escaleras_ticket.png 3:2 - Small dusty turquoise ticket with a faint blue rule.
# escaleras_slip.png 2:1 - Pale grey receipt, two columns of fine grey handwriting.
# escaleras_decree.png 3:4 - Ivory sheet with a rust-red heading, red cursive lines
#   and a flourish in the upper two thirds, lower margin left empty.
# escaleras_card.png 9:5 - Plain ochre index card, faint brown pencil marks.
