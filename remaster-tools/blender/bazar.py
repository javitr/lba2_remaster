"""Desert Island shop, room 36. blender -b --factory-startup -P bazar.py -- --out DIR"""
import math
import sys
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, P, add, box, frame, glow, lathe, paint, rgb, rod, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, bowl, fill, light, options, ring
from stone_parts import display
from desert_parts import band, earth, floor, mosaic, pier, turn, urn, wall
from bazaar_parts import horseshoe, palm, register, shelves

WINDOW = (-392, -208, 400, 392)
a = options()
TOP = 4

M.update(
    adobe=earth("sand", "A87F60", "EBC59B"),  # paler than the houses
    lime=earth("lime", "898682", "DFDBD1", True),
    wire=paint("wire", "473E35", .54, .56, bump=.36),
    pane=glow("pane", "80C7D3", .84),
    wax_shop=paint("wax_shop", "F0E7A8", .46, coat=.18),
    biscuit=paint("biscuit", "E4AF7E", .35, coat=.42),
    plush=paint("plush", "82BBC2", .93, bump=.75, dirt=.22),
    flannel=paint("flannel", "B6DBD8", .91, bump=.59),
    bunny=paint("bunny", "C78C66", .94, bump=.82, dirt=.22),
    oatmeal=paint("oatmeal", "F1C59D", .9, bump=.65),
    rose=paint("rose", "D8887B", .85, bump=.56),
    bead=paint("bead", "251920", .14, coat=.82),
    thread=paint("thread", "71473F", .83),
)


# 18, 20, 21. Mitred stripes follow both one-brick recesses at the display cases.
def stripe(path, inset):
    def offset(distance):
        result = []
        for i, (x, z) in enumerate(path):
            px, pz = path[i-1]
            nx, nz = path[(i+1) % len(path)]
            result.append((x-distance*((nz > pz)-(nz < pz)), z+distance*((nx > px)-(nx < px))))
        return result

    for width, mat in ((.1, "ink"), (.2, "sea"), (.1, "ink")):
        outer, inner = offset(inset), offset(inset+width)
        for i in range(len(path)):
            corners = outer[i-1], outer[i], inner[i], inner[i-1]
            solid("inlay", *[[(x, y, z) for x, z in corners] for y in (.96, 1.001)],
                  mat, bevel=.001, carve=False)
        inset += width


# The paving is at walking height. Lift the glaze just clear of it.
floor(1, 1, 1, 14, 14)
perimeter = [(1, 1), (6, 1), (6, 2), (10, 2), (10, 1), (15, 1),
             (15, 15), (1, 15), (1, 10), (2, 10), (2, 6), (1, 6)]
for gap in (.01, .78):
    stripe(perimeter, gap)
    stripe([(4, 4), (12, 4), (12, 12), (4, 12)], gap)
stripe([(6, 6), (10, 6), (10, 10), (6, 10)], .015)


# 35, 36. Two wire panels per bay. A lozenge interrupts the square mesh.
def screen():
    for centre in (1, 3):
        def wire(u, v, s, t, depth=.5, radius=.012):
            rod("wire", (centre+u, 8+2*v, depth), (centre+s, 8+2*t, depth), radius, "wire")

        for i in range(-6, 7):
            u = i/6
            cut = max(0, .92*(1-abs(u)/.64))
            if cut:
                wire(u, -1.51, u, -cut)
                wire(u, cut, u, 1.51)
            else:
                wire(u, -1.51, u, 1.51)
        for i in range(-8, 9):
            v = i/6
            cut = max(0, .64*(1-abs(v)/.92))
            wire(-1, v, -cut, v, .518)
            wire(cut, v, 1, v, .518)
        for sign in (-1, 1):
            for side in (-1, 1):
                wire(.64*sign, 0, 0, .92*side, .513, .021)
        for i in range(1, 16):
            t = i/8-1
            wire(.32*(t-1), .46*(t+1), .32*(t+1), .46*(t-1), .509)


# 1, 2, 3, 10, 14. The last two piers stand on the cut-away returns.
wall(0, 0, 1, 1, top=5, base=1, ends="ES")
pier(0, 5, 0, 8)
for k in (0, 5, 10):
    for facing in (0, 1):
        x, z = (k+1, 0) if not facing else (0, k+1)
        with frame(x, 0, z, facing, 4):
            wall(0, 0, 4, 1, top=5, base=1, ends="S")
            screen()
            band(0, 11, 0, 4, 1, ends="NS")
        x, z = (k+5, 0) if not facing else (0, k+5)
        foot = 5 if k == 10 else 1
        pier(x, foot, z, 13-foot)


# 23, 30, 31. Rough exterior lime render, warm plaster on the inside.
def parapet(x, z, length, facing, ends="NS"):
    with frame(x, 0, z, facing, length):
        band(0, 0, 0, length, 1, ends=ends, tiled=False)
        box("plaster", 0, 1, 0, length, 4, 1, "lime", .018)
        box("render", .025, 1, -.004, length-.025, 4, .045, "adobe", .009, carve=False)
        band(0, 4, 0, length, 1, True, ends=ends)


parapet(0, 15, 16, 0, "NES")
parapet(15, 0, 10, 1)
parapet(15, 14, 1, 1)
# 5, 6, 32. The original sill occupies just the bottom layer.
band(15, 0, 10, 1, 4, ends="EW")
for z in (10, 13):
    box("jamb", 15, 1, z, 16, 4, z+1, "ivory", .018, carve=False)
    mosaic(lambda u, v, h: (16+h, 1+2*v, z+u), 1, 1.5, True)
    mosaic(lambda u, v, h: (15+u, 1+2*v, 11+h if z == 10 else 13-h), 1, 1.5, True)
    band(15, 4, z, 1, 1, ends="ESW", tiled=False)
horseshoe(15, 5, 10, facing=1)


# 27, 28. Curved brass wall arms, pierced collars and six tapered lights.
def lantern():
    rod("rose", (.5, 12.35, -.01), (.5, 12.35, .065), .16, "bronze")
    rod("boss", (.5, 12.35, .05), (.5, 12.35, .13), .096, "gold")
    curve = smooth_profile([(.1, 12.35), (.27, 12.29), (.46, 11.96), (.53, 11.45), (.53, 10.37)], 5)
    for (d, h), (e, k) in zip(curve, curve[1:]):
        rod("crook", (.5, h, d), (.5, k, e), .022, "bronze")
    turn("finial", .5, 9.91, .53, [(0, 0), (.14, .04), (.105, .21), (.055, .25),
         (.086, .33), (.035, .51), (0, .54)], "gold")
    lathe("hood", (.5, .53), [(.45, 9.39), (.45, 9.48), (.29, 9.72), (.13, 9.98), (0, 10)], "bronze", 8)
    lathe("light", (.5, .53), [(.252, 8.32), (.427, 9.42)], "pane", 8)
    turn("shoe", .5, 8.12, .53, [(0, 0), (.15, .06), (.28, .17), (.27, .24), (0, .24)], "bronze")
    for i in range(8):
        def point(r, y):
            return .5+r*cos(i*pi/4), y, .53+r*sin(i*pi/4)
        rod("lead", point(.255, 8.3), point(.435, 9.45), .024, "bronze")
        rod("spike", point(.433, 9.43), point(.44, 9.74), .016, "gold")
        rod("rib", point(.44, 9.46), point(.105, 9.97), .014, "gold")


for k in (5, 10, 15):
    with frame(k, 0, 1):
        lantern()
    with frame(1, 0, k, 1):
        lantern()
    LAMPS.extend([((k+.5, 8.52, 2.03), .42, .24), ((2.03, 8.52, k+.5), .42, .24)])


# 16, 17. Empty brass standards, one cut down to the lower socket.
urn(2.5, 1, 1.5)
for z in (1.5, 2.5):
    turn("foot", 1.5, 1, z, [(0, 0), (.46, 0), (.53, .13), (.52, .26), (.44, .36),
         (.23, .42), (.16, .57), (.13, 1.98), (.2, 2.09), (.19, 2.19), (0, 2.19)], "bronze")
    for h, r in ((.21, .52), (.48, .2), (2.12, .2)):
        ring("fillet", (1.5, 1+h, z), r, .018, "gold")
turn("standard", 1.5, 3.16, 1.5, [(0, 0), (.14, 0), (.11, .38), (.22, .71),
     (.21, .94), (.13, 1.26), (.23, 1.42), (.19, 1.58), (.14, 1.64), (.16, 3.13),
     (.24, 3.26), (.22, 3.36), (.15, 3.33), (.12, 3.04), (0, 3)], "bronze")
for h, r in ((3.34, .15), (4.6, .22), (6.45, .23)):
    ring("bead", (1.5, h, 1.5), r, .022, "gold")

# 26. The two clipped planters have identical fans in screen space.
palm(2, 1, 14, scale=.93)
palm(14, 1, 2, scale=.93)


# 62, 63. Closed runs on braided plinths. The rolled edge faces the aisle.
def counter(x, z, length, facing=0):
    with frame(x, 0, z, facing, length):
        band(0, 1, 0, length, 1, ends="NESW", tiled=False)
        box("case", .02, 2, .015, length-.02, 3.85, .961, "door", .015)
        for i in range(0, length, 2):
            end = min(i+2, length)
            box("panel", i+.055, 2.11, .945, end-.055, 3.73, .993, "wood", .014, 0)
            for u in (i+.032, end-.032):
                box("stile", u-.028, 2, .94, u+.028, 3.85, 1, "arm", .009, 2, carve=False)
                for h in (2.17, 3.67):
                    rod("pin", (u, h, .995), (u, h, 1.006), .015, "bronze")
        for h in (2.06, 3.79):
            box("rail", 0, h-.06, .935, length, h+.06, 1, "arm", .013)
        box("worktop", 0, 3.84, 0, length, 4, 1, "bronze", .025, carve=False)
        rod("bullnose", (0, 3.92, .98), (length, 3.92, .98), .042, "gold")


counter(6, 1, 4)
counter(1, 6, 4, 1)
counter(5, 10, 6)
counter(10, 5, 5, 1)
# 69, 70. Open on the clerk's side.
for k in (6, 8):
    shelves(k, 1, 5, 2.98)
    shelves(5, 1, k, 2.98, facing=1)
box("corner", 5, 3, 5, 6, 3.86, 6, "wood", .02)
box("worktop", 5, 3.84, 5, 6, 4, 6, "bronze", .025, carve=False)
register(7, 4, 10)                  # 71
display(6.5, 4, 5.5, red=True)      # 97
display(10.5, 4, 5.5)               # 98


# 74, 99. Adapt the stitched toys from tienda to the brass shelf.
def oval(name, centre, radii, mat, yaw=0, tilt=0):
    """Tilt in the local width/height plane before turning about the vertical."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1)
    x, y, z = centre
    for v in bm.verts:
        u, d, h = v.co.x*radii[0], -v.co.y*radii[1], v.co.z*radii[2]
        u, h = u*cos(tilt)+h*sin(tilt), h*cos(tilt)-u*sin(tilt)
        v.co = P(x+u*cos(yaw)-d*sin(yaw), y+2*h, z+u*sin(yaw)+d*cos(yaw))
    add(name, bm, mat, smooth=True)


def toy(z, rabbit):
    cloth, lining = ("bunny", "oatmeal") if rabbit else ("plush", "flannel")
    seam = "thread" if rabbit else "rim"
    angle = .10 if rabbit else .22

    def at(u, h, d):
        return (1.43 if rabbit else 1.38)+d*cos(angle)-u*sin(angle), TOP+h, z+d*sin(angle)+u*cos(angle)

    def pad(name, u, h, d, w, height, depth, mat=cloth, lean=0):
        oval(name, at(u,h,d), (w,depth,height), mat, pi/2+angle, lean)

    def stitches(path, n):
        for i in range(n):
            rod("stitch", at(*path(i/n)), at(*path((i+.58)/n)), .006, seam)

    pad("body", 0,.72,-.06,.286,.363,.258)
    pad("bib", 0,.7,.105,.201,.273,.119,lining)
    stitches(lambda t: (.185*cos(t*2*pi),.7+.48*sin(t*2*pi),.16), 19)
    pad("head", 0,1.58 if rabbit else 1.62,.034,.246 if rabbit else .274,.287,.249)
    stitches(lambda t: (0,(1.58 if rabbit else 1.62)+.576*sin(t*pi),.034+.251*cos(t*pi)), 15)
    for s in (-1, 1):
        pad("haunch", .213*s,.39,-.07,.154,.191,.19)
        pad("foot", .231*s,.215,.163,.123,.114,.217,lean=.16*s)
        pad("sole", .231*s,.222,.34,.086,.084,.057,lining)
        pad("arm", .263*s,.888,.114,.094,.185,.126,lean=-.28*s)
        pad("paw", .304*s,.64,.214,.093,.092,.093)
        pad("eye", .131*s,1.674,.244,.034,.042,.032,"bead")
        pad("glint", .131*s-.009,1.71,.271,.009,.009,.009,"cream")
        if rabbit:
            pad("ear", .108*s,2.38,-.022,.083,.392,.064,lean=s*.105)
            pad("inner_ear", .108*s,2.4,.022,.054,.306,.029,"rose",s*.105)
            pad("cheek", .064*s,1.437,.25,.089,.074,.066,lining)
            stitches(lambda t: (s*.079*t,1.375-.04*sin(pi*t),.308), 4)
        else:
            pad("ear", .278*s,1.692,-.085,.158,.267,.082,lean=s*.47)
            pad("inner_ear", .292*s,1.692,-.032,.124,.206,.049,lining,s*.47)
            stitches(lambda t: (s*(.287+.122*cos(2*pi*t)),1.692+.39*sin(2*pi*t),-.003), 16)
    if rabbit:
        pad("nose", 0,1.534,.306,.051,.035,.034,"thread")
        pad("tail", 0,.41,-.313,.113,.123,.116,lining)
        for s in (-1,1):
            pad("tooth", s*.023,1.334,.282,.021,.036,.014,"cream")
    else:
        # Sweep a tapering trunk down from the forehead, turning up at the tip.
        path = smooth_profile([(.186,.788),(.291,.715),(.342,.567),(.399,.503),(.463,.55)], 8)

        def trunk(u, v):
            i = round(u*(len(path)-1))
            d,h = path[i]
            p,q = path[max(0,i-1)], path[min(i+1,len(path)-1)]
            t = math.atan2(q[1]-p[1], q[0]-p[0])
            r = .11-.054*u+.021*u**9+.003*cos(12*pi*u)
            return at(r*cos(2*pi*v), 2*(h+r*sin(2*pi*v)*cos(t)), d-r*sin(2*pi*v)*sin(t))
        sheet("trunk", trunk, len(path)-1, 24, cloth, thick=.008)
        pad("tip", 0,1.1,.463,.076,.056,.055,lining)
        for s in (-1,1):
            pad("nostril", .027*s,1.161,.499,.013,.012,.013,seam)


toy(6.5, False)
toy(9.5, True)

# 66. Five tomatoes around a sixth one, in a shallow turquoise dish.
bowl(6.5, 4, 1.5, .37, .31)
for i in range(6):
    t = i*2*pi/5+.21
    r = .221 if i < 5 else 0
    x, z = 6.5+r*cos(t), 1.5+r*sin(t)
    y = 4.42+.04*sin(3*t) if i < 5 else 4.77
    oval("tomato", (x, y, z), (.149, .145, .12), "berry", t)
    for k in range(5):
        s = t+k*2*pi/5
        rod("sepal", (x, y+.25, z), (x+.076*cos(s), y+.21, z+.076*sin(s)), .01, "frond")


def saucer(x, z, mat):
    turn("saucer", x, 4, z, [(0, 0), (.24, .01), (.47, .23), (.482, .3), (.45, .32),
         (.28, .17), (0, .124)], mat)
    ring("gilt", (x, 4.31, z), .469, .009, "gold")


# 67. Unlit candle in a dark glazed saucer.
saucer(9.5, 1.5, "petrol")
turn("pillar", 9.5, 4, 1.5, [(0, .12), (.153, .15), (.166, .31), (.141, .48), (.145, 2.14),
     (.165, 2.35), (.127, 2.41), (.088, 2.34), (0, 2.31)], "wax_shop")
for t, drop in ((.27, .56), (1.03, .22), (1.58, .85)):
    oval("drip", (9.5+.14*cos(t), 6.35-drop/2, 1.5+.14*sin(t)), (.021, .021, drop/4), "wax_shop")
rod("wick", (9.5, 6.3, 1.5), (9.48, 6.56, 1.51), .014, "iron")

# 56. A little fluted cup with a loop handle and a gilt foot.
saucer(10.5, 6.5, "biscuit")
turn("cup", 10.5, 4.13, 6.5, [(0, 0), (.17, 0), (.19, .07), (.2, .47), (.216, .54),
     (.191, .55), (.172, .45), (.15, .12), (0, .1)], "stoneware")
for h, r in ((4.2, .19), (4.66, .21)):
    ring("gilt", (10.5, h, 6.5), r, .01, "gold")
ring("handle", (10.29, 4.42, 6.5), .093, .019, "bronze", (pi/2, 0, 0))
for i in range(12):
    t = i*pi/6
    rod("flute", (10.5+.19*cos(t), 4.25, 6.5+.19*sin(t)),
        (10.5+.2*cos(t), 4.54, 6.5+.2*sin(t)), .009, "bronze")

# 60. Two ears and a nose peeking out of a soft, upturned hat.
turn("hat", 5.5, 4, 9.5, [(0, 0), (.2, 0), (.23, .1), (.245, .51), (.36, .55),
     (.385, .64), (.31, .68), (.208, .62), (.19, .34), (0, .28)], "slip")
ring("hatband", (5.5, 4.47, 9.5), .245, .02, "clay")
oval("head", (5.5, 4.65, 9.57), (.13, .14, .135), "cream")
for s in (-1, 1):
    oval("ear", (5.5+s*.07, 5.02, 9.54), (.044, .042, .215), "cream", 0, s*.16)
    oval("lining", (5.5+s*.07, 5.02, 9.57), (.027, .02, .167), "rose", 0, s*.16)
    oval("eye", (5.5+s*.063, 4.73, 9.686), (.017, .017, .019), "bead")
oval("nose", (5.5, 4.62, 9.71), (.023, .017, .016), "rose")


# 57. Thin blown glass over a bed of snow. Keep the flakes visible through both faces.
def glass():
    n = Nodes("globe")
    clear = n.new("ShaderNodeBsdfTransparent")
    fresnel = n.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.48
    mix = n.new("ShaderNodeMixShader")
    n.put(n.math("ADD", .13, fresnel.outputs[0]), mix.inputs[0])
    n.put(clear.outputs[0], mix.inputs[1])
    n.put(n.surface(rgb("88BDCD"), .13, coat=.8), mix.inputs[2])
    return n.done(mix.outputs[0])


M["globe"] = glass()
turn("stand", 5.5, 4, 10.5, [(0, 0), (.275, 0), (.301, .1), (.24, .21),
     (.235, .38), (.302, .48), (.295, .56), (0, .56)], "petrol")
for h in (4.12, 4.49):
    ring("trim", (5.5, h, 10.5), .292, .012, "bronze")
oval("snow", (5.5, 4.64, 10.5), (.286, .286, .096), "paste")
for i in range(24):
    radius = .28*abs(sin(i*3.1))
    oval("flake", (5.5+radius*cos(i*2.4), 4.8+.84*((i*7)%24)/24, 10.5+radius*sin(i*2.4)),
         (.011, .011, .011), "milk")
oval("globe", (5.5, 5.11, 10.5), (.396, .396, .396), "globe")
turn("stopper", 5.5, 5.86, 10.5, [(0, 0), (.118, 0), (.095, .11), (.055, .15),
     (.076, .22), (0, .27)], "pewter")

bpy.context.view_layer.update()
key = light("SUN", "key", (9, 23, 16), "FFE9D2", 1.3, angle=math.radians(20))
aim(key, (5, 3, 4))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("8AA2BC", .4)
bake(a, WINDOW)

# No paintings or sprite replacements. The mesh, lozenges and inlays are geometry.
