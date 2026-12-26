"""Room 14, the shop. Blender -- --out DIR [--samples N] [--crop X0 Y0 X1 Y1] [--light]."""
import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, add, box, frame, lathe, paint, rod, sheet, smooth_profile, wood
from house_parts import LAMPS, aim, bake, bowl, fill, light, options
from stone_parts import (arch, checked_floor, counter, display, potted_plant, post,
                         register, shelf, stone_corner, stone_wall)

WINDOW = (-288, -192, 384, 336)
a = options()
FLOOR, TOP = 4, 6
pi, sin, cos = math.pi, math.sin, math.cos
M.update(
    earthenware=paint("earthenware", "B4744C", .51, bump=.43, coat=.18),
    biscuit=paint("biscuit", "E4AF7E", .35, coat=.42),
    lacquer=paint("lacquer", "BA392E", .23, coat=.62),
    cobalt=paint("cobalt", "137FB1", .2, coat=.72),
    sky=paint("sky", "55C6DF", .21, coat=.63),
    goblet=paint("goblet", "89949B", .17, .54, coat=.64),
    rush=paint("rush", "73616D", .73, bump=.53),
    rattan=paint("rattan", "514758", .77, bump=.56),
    cork=paint("cork", "A77851", .84, bump=.8),
    ivory=paint("ivory", "FFF1A4", .43, coat=.14),
    drum=paint("drum", "897994", .29, .55, coat=.42),
    strap=paint("strap", "789193", .35, .63, bump=.38),
    packing=wood("packing", "563420", "986436", "C79352"),
    plush=paint("plush", "82BBC2", .93, bump=.75, dirt=.22),
    flannel=paint("flannel", "B6DBD8", .91, bump=.59),
    bunny=paint("bunny", "C78C66", .94, bump=.82, dirt=.22),
    oatmeal=paint("oatmeal", "F1C59D", .9, bump=.65),
    rose=paint("rose", "D8887B", .85, bump=.56),
    bead=paint("bead", "251920", .14, coat=.82),
    thread=paint("thread", "71473F", .83),
)

# 3/32. The dark perimeter runs behind the benches. No black pairs in the field.
checked_floor(1, 1, 15, 11, FLOOR, lambda i, j: i in (0, 27) or j in (0, 19))
for side, end, near in (("x", 11, 15.5), ("z", 15, 11.5)):
    stone_wall(side, .5, 1, end, 3, 12)
    stone_wall(side, near, 1, 2, 0, 6, False)
    post(side, near, 1.5, 6, 12, backing=-1)
stone_wall("z", 11.5, 2, 15, 0, 6)
stone_wall("x", 15.5, 2, 4, 0, 6)
stone_wall("x", 15.5, 8, 11, 0, 6)
stone_wall("x", 15.5, 4, 8, 0, 3, False)
for u in (4, 7):
    stone_wall("x", 15.5, u, u+1, 3, 4, False)
for x, z, sx, sz, h in ((1,1,-1,-1,12), (15,1,1,-1,12), (1,11,-1,1,12), (15,11,1,1,6)):
    stone_corner(x, z, sx, sz, 0, h)
arch("x", 15.5, 6)

# 60-68. The two round ends have centres (5,8) and (8,5).
counter(4, FLOOR, 4, 5, return_length=3)
display(5.5, 7, 8.5, red=True)  # 76
display(8.5, 7, 5.5)            # 90
register(7, 7, 8)                # 91
potted_plant(1, FLOOR, 1, 2)     # 73


def turn(name, x, z, profile, mat, base=TOP):
    lathe(name, (x,z), smooth_profile([(r,base+h) for r,h in profile], 4), mat, 40)


def bench(x, z, facing):
    shelf(x, TOP, z, turn=facing, jars=False)
    with frame(x, FLOOR, z, facing, 3, 1):
        for u in (.5, 2.5):
            turn("pedestal", u, .5, [(0,0),(.38,0),(.41,.1),(.4,.16),(.38,.21),
                                     (.38,1.58),(.4,1.68),(.39,1.73),(0,1.74)], "counter_metal", 0)
            lathe("shoe", (u,.5), [(.401,.04),(.417,.07),(.416,.13),(.4,.15)], "iron", 40)


for z in (3, 7):
    bench(1, z, 1)
for x in (3, 7, 11):
    bench(x, 1, 0)


# 176. Three stemmed cups, hollow blue vase and a red lidded ginger jar.
for x, z in ((1.62,5.46), (1.31,4.14), (1.68,4.1)):
    turn("cup", x, z, [(0,0),(.13,.01),(.12,.06),(.035,.13),(.028,.39),
                        (.104,.52),(.137,.82),(.129,1.04),(.107,1.04),(.109,.76),
                        (.077,.57),(0,.5)], "goblet")
    lathe("lip", (x,z), [(.13,7.01),(.138,7.045),(.125,7.064)], "nickel", 32)

turn("vase", 1.48, 4.93, [(0,0),(.19,.01),(.236,.28),(.238,.72),(.2,1.1),
                           (.26,1.27),(.23,1.39),(.18,1.36),(.146,1.12),(.18,.57),(0,.12)], "cobalt")
for h, r in ((.12,.226), (1.24,.26), (1.33,.259)):
    lathe("blue_border", (1.48,4.93), [(r,6+h-.025),(r+.008,6+h),(r,6+h+.025)], "sky", 40)
for i in range(10):
    def fern(u, v):
        t = i*pi/5+.42*u+.085*sin(pi*u)*(2*v-1)
        r = .246-.032*u**3+.012*sin(pi*v)
        return 1.48+r*cos(t), 6.24+.78*u, 4.93+r*sin(t)
    sheet("slip", fern, 16, 5, "sky", thick=.006)
turn("jar", 1.49, 3.5, [(0,0),(.29,.01),(.388,.24),(.35,.68),(.218,1.06),
                         (.222,1.27),(.294,1.36),(.29,1.48),(0,1.48)], "lacquer")
turn("seal", 1.49, 3.5, [(.22,1.1),(.267,1.16),(.276,1.28),(.25,1.31)], "nickel")
turn("lid", 1.49, 3.5, [(.27,1.46),(.23,1.54),(.14,1.58),(0,1.6)], "goblet")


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


# 178, 189, 188. Leave (4.5,1.5) clear for actor 6.
bowl(3.5, TOP, 1.5, .37, .31)
for i in range(6):
    t = i*2*pi/5+.21
    r = .221 if i < 5 else 0
    x, z = 3.5+r*cos(t), 1.5+r*sin(t)
    y = 6.42+.04*sin(3*t) if i < 5 else 6.77
    oval("tomato", (x,y,z), (.149,.145,.12), "berry", t)
    for k in range(5):
        s = t+k*2*pi/5
        rod("sepal", (x,y+.25,z), (x+.076*cos(s),y+.21,z+.076*sin(s)), .01, "trim")

turn("saucer", 5.5, 1.5, [(0,0),(.24,.01),(.47,.23),(.482,.3),(.45,.32),
                           (.28,.17),(0,.124)], "petrol")
turn("pillar", 5.5, 1.5, [(0,.12),(.153,.15),(.166,.31),(.141,.48),(.145,2.14),
                           (.165,2.35),(.127,2.41),(.088,2.34),(0,2.31)], "ivory")
for t, drop in ((.27,.56), (1.03,.22), (1.58,.85)):
    x, z = 5.5+.14*cos(t), 1.5+.14*sin(t)
    oval("drip", (x,8.35-drop/2,z), (.021,.021,drop/4), "ivory")
rod("wick", (5.5,8.3,1.5), (5.48,8.56,1.51), .014, "iron")


# 177. A basket of dark willow around the lower half of the glass.
def demijohn(x, z):
    turn("carboy", x, z, [(0,0),(.32,.02),(.4,.92),(.426,1.45),(.366,1.81),
                           (.119,2.09),(.075,2.29),(.076,2.94),(.102,3.04),
                           (.085,3.17),(0,3.17)], "aqua")
    turn("stopper", x, z, [(.047,3.1),(.054,3.23),(.041,3.3),(0,3.31)], "cork")
    def weave(t, h, offset):
        r = .335+.074*h+offset
        return x+r*cos(t), TOP+h, z+r*sin(t)
    for i in range(24):
        t = i*pi/12
        rod("stake", weave(t,.04,0), weave(t,1.45,0), .017, "rattan")
    for j in range(13):
        def row(u, v):
            t = 2*pi*u
            return weave(t,.035+.105*j+.102*v,.017*cos(12*t+j*pi)+.008*sin(v*pi))
        sheet("willow", row, 144, 3, "rush" if j%2 else "rattan", thick=.012)
    for h in (.06, 1.4):
        r = .335+.074*h
        turn("binding", x, z, [(r,h-.065),(r+.025,h),(r,h+.065)], "rattan")


demijohn(7.58, 1.48)
turn("tagine", 8.54, 1.49, [(0,0),(.25,.01),(.34,.17),(.457,.44),(.47,.56),
                             (.39,.62),(.21,.98),(.1,1.29),(.104,1.47),
                             (.071,1.53),(.051,1.48),(0,1.38)], "earthenware")
turn("lid_joint", 8.54, 1.49, [(.45,.48),(.48,.53),(.458,.58)], "thread")
for h,r in ((.26,.39),(.62,.404),(1.44,.106)):
    lathe("slip", (8.54,1.49), [(r,6+h-.022),(r+.009,6+h),(r,6+h+.022)], "biscuit", 48)
with frame(9, TOP, 1):
    box("tin", .21,0,.065,.8,.58,.94, "violet", .032, carve=False)
    box("tin_lid", .19,.55,.045,.82,.67,.96, "nickel", .018, carve=False)
    box("inset", .22,.655,.08,.79,.69,.925, "rattan", .009, carve=False)
    box("red_panel", .797,.07,.12,.812,.51,.89, "lacquer", .005, carve=False)
    for u in (.33,.66):
        rod("hinge", (u-.074,.55,.94), (u+.074,.55,.94), .024, "iron")


# 179. Graduated corked bottles behind the arch, then nested dishes.
for x, z, r, h, shoulder in ((11.52,1.48,.278,2.64,.61), (12.18,1.31,.284,1.81,.3),
                             (12.69,1.64,.246,1.48,.45)):
    profile = [(0,0),(.72,.008),(.96,.075),(1,shoulder),(.81,shoulder+.085),
               (.37,shoulder+.17),(.33,.86),(.57,.89),(.53,.95),(.27,.96)]
    turn("flask", x, z, [(r*s,h*v) for s,v in profile], "aqua")
    turn("cork", x, z, [(.25*r,.94*h),(.32*r,h),(.25*r,h+.034),(0,h+.04)], "cork")
lathe("paper", (11.52,1.48), [(.294,6.42),(.295,7.15)], "cream", 48)
for k, mat in enumerate(("rim", "aqua", "earthenware", "biscuit")):
    r = .45-.034*k
    turn("dish", 13.5, 1.5, [(0,0),(.45*r,.01),(.8*r,.14),(r,.25),(.94*r,.3),
                              (.65*r,.17),(.42*r,.113),(0,.1)], mat, 6+.134*k)


# 175, 186, 187. Both toys sit facing across the room. Keep the centre for actor 5.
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


toy(7.52, False)
toy(9.38, True)


# 85. Pressed violet drums, recessed heads with a bung and a buff ticket.
def barrel(x, z):
    turn("drum", x, z, [(0,0),(.49,.02),(.515,.21),(.504,.43),(.586,1.64),
                         (.564,2.64),(.515,3.35),(.57,3.6),(.56,3.77),(.505,3.84),
                         (.447,3.8),(.427,3.675),(0,3.67)], "drum", FLOOR)
    for h, r in ((4.14,.522), (7.68,.575)):
        lathe("rolled_edge", (x,z), [(r-.025,h-.083),(r,h-.033),(r,h+.05),(r-.025,h+.094)], "violet")
    lathe("head", (x,z), [(.433,7.69),(.427,7.714),(0,7.714)], "rattan")
    turn("bung", x-.23, z+.092, [(.129,0),(.135,.055),(.107,.121),(.068,.135),(0,.14)], "petrol", 7.71)
    box("slot", x-.29,7.84,z+.077, x-.17,7.855,z+.103, "iron", .003, carve=False)

    def ticket(u, v):
        return x+.009+.224*u+.063*v, 7.727+.021*v**6, z-.266+.393*v-.035*u
    sheet("ticket", ticket, 4, 10, "cork", thick=.006)


barrel(12.5, 10.5)
barrel(14.5, 8.5)

# 135. Four boards across the lid, angle iron around the edges, crossed steel bands.
with frame(13, FLOOR, 9):
    for k in range(4):
        u = .18+.408*k
        box("board", .19,.03,u,1.81,2.91,u+.402, "packing", .008, 0, carve=False)
    for facing in range(2):
        def plank(name, u, y, v, w, h, d, mat, bevel=.008):
            def point(i, j, k):
                return (k,j,i) if facing else (i,j,k)
            box(name, *point(u,y,v), *point(u+w,y+h,v+d), mat, bevel, facing*2, carve=False)
        for v in (.18, 1.72):
            for y in (.02, 2.82):
                plank("angle", .17,y,v, 1.66,.125,.11, "strap")
            for u in (.17,1.72):
                plank("corner", u,.05,v, .11,2.85,.108, "strap")
            for u in (.224,1.776):
                for h in (.18, 2.74):
                    oval("rivet", (v+.055,h,u) if facing else (u,h,v+.055),
                         (.062,.032,.026) if facing else (.032,.062,.026), "nickel")
        for v in (.164,1.809):
            plank("band", .972,0,v, .056,2.976,.027, "nickel", .004)
        plank("band", .972,2.95+.026*facing,.164, .056,.026,1.672, "nickel", .004)

bpy.context.view_layer.update()
key = light("SUN", "key", (13,30,17), "FFF4E8", 1.5, angle=math.radians(15))
aim(key, (10,9,3))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFD3A2", 92*k, shadow_soft_size=size)
fill("A9ABB2", .5)
bake(a, WINDOW)

# No paintings. The bottle label and the tickets on the drums are plain stock.
