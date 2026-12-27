"""Room 33. The open sanctuary and its eight switches (--sprite 144)."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, box, lathe, paint, rod, scene, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import _slab
from sewer_parts import spikes, stone
from cave_parts import linked, slab, sweep

WINDOW = (-488, -128, 304, 440)
a = options()
steps, proxy = [], []
sin, cos, tau = math.sin, math.cos, math.tau


def lit_glass():
    n = Nodes("illuminated button")
    facing = n.new("ShaderNodeLayerWeight").outputs["Facing"]
    colour = n.ramp(facing, (0, "C8FFFF"), (.35, "61EAF8"), (1, "23779A"))
    e = n.new("ShaderNodeEmission")
    n.put(colour, e.inputs[0])
    e.inputs[1].default_value = 1.15
    both = n.new("ShaderNodeAddShader")
    n.put(e.outputs[0], both.inputs[0])
    n.put(n.surface(colour, .19, coat=.6), both.inputs[1])
    return n.done(both.outputs[0])


def grooved(name, tone):
    """A dull polish that goes black wherever something stands close."""
    n = Nodes(name)
    ao = n.new("ShaderNodeAmbientOcclusion", samples=12)
    ao.inputs["Distance"].default_value = .2
    c = n.ramp(ao.outputs["AO"], (.42, "0D0C0E"), (.72, "4F4D4B"), (.95, tone))
    grain = n.noise(n.uv(1, 1, "Object"), 30, 4)
    return n.done(n.surface(c, .42, n.bump(grain, .12, .01), metal=.2, coat=.2))


M.update(
    paving=stone("weathered paving", "474A46", "71746D", "9DA099", .033),
    bedrock=stone("sanctuary ashlar", "393839", "676562", "959490", .063),
    coping=stone("worn nosing", "505052", "807B79", "A9AAA8", .029),
    slate=stone("altar slate", "29282B", "504E4E", "777573", .021),
    basalt=paint("polished basalt", "100F13", .32, .36, bump=.09),
    black=paint("black cut surface", "070709", .92, .85, bump=.04),
    lead=paint("blackened silver", "484145", .34, .74, bump=.26),
    silver=paint("worn silver", "9C9A94", .32, .65, bump=.21),
    pearl=grooved("pearl moulding", "A19F99"),
    milk=paint("milk glass", "BDC5CB", .26, .12, coat=.52),
    pin=paint("switch pin", "292338", .23, .53, coat=.35),
    active=lit_glass())


# 5 and 201 form one continuous mottled surface, without tile joints.
# Leave four half-brick strips for the flush bottom treads.
for z,b,cuts in ((4,8,()), (8,8.5,(6,10)), (8.5,10,()),
                 (10,14,(4,4.5,11.5,12)), (14,15.5,()),
                 (15.5,16,(6,10)), (16,19,())):
    edges = (0,*cuts,15)
    for x,end in zip(edges[::2],edges[1::2]):
        box("paving", x,0,z, end,1,b, "paving", 0)
# 199, 200 and 17. Only the three stones in the passage have pale tops.
for x,z in [(i,19) for i in range(15)] + [(15,j) for j in range(4,20)]:
    box("edge ashlar", x,0,z, x+1,.96,z+1, "bedrock", .018)
    mat = "paving" if x == 15 and 8 <= z < 11 else "jet"
    box("edge face", x,.91,z, x+1,1,z+1, mat, .011, carve=False)


# 151,153,161,162,179-184,186. Each pair of paths meets at a mitre.
# The deep three-bead section turns into a low half-round on the near edges.
def border():
    def path(d):
        return [(16-d,12), (16-d,20-d), (2+d,20-d),
                (2+d,18-d), (d,18-d), (d,13+d), (2+d,13+d),
                (2+d,11-d), (d,11-d), (d,6+d), (2+d,6+d),
                (2+d,4+d), (7-d,4+d), (7-d,6+d), (9+d,6+d),
                (9+d,4+d), (14-d,4+d), (14-d,6+d), (16-d,6+min(.997,d)), (16-d,7)]

    # Four round beads step down to the floor, with a black groove under each.
    beads = [(0,1.78)]
    for k in range(4):
        top = 2-.25*k
        beads += [(.25*k+.125-.095*cos(t),top-.19+.19*sin(t)) for t in
                  (math.pi*m/8 for m in range(9))]
        beads.append((.25*k+.245,max(1,top-.42)))
    beads.append((1,1))
    roll = [(0,1.05),(.26,1.08),(.30,1.19),(.30,1.67),(.34,1.85),
            (.42,1.97),(.5,2),(.58,1.97),(.66,1.85),(.70,1.67),
            (.70,1.25),(.74,1.24),(.8,1.33),(.89,1.3),(.97,1.16),(1,1)]
    for i in range(len(path(0))-1):
        section = roll if i in (0,1,2,18) else beads

        def end(k):
            return [(path(d)[k][0],h,path(d)[k][1]) for d,h in
                    [(0,.96), *section, (1,.96)]]

        solid("moulding", end(i), end(i+1), "pearl", bevel=.008, carve=False)


border()


def radial(x, z, t, r, h):
    return x+r*cos(t), h, z+r*sin(t)


def column(x,z):
    """150,152. Turned foot, twelve hollow flutes and two tiers of leaves."""
    c = x,z
    for y in (1,10.57):
        box("square lip", x-1,y,z-1, x+1,y+.39,z+1, "lead", .037, carve=False)
        box("cut", x-.98,y+.36,z-.98, x+.98,y+.43,z+.98, "black", .012, carve=False)
    lathe("foot", c, [(0,1.39),(.72,1.39),(.76,1.46),(.745,1.6),(.65,1.67),
                      (.59,1.69),(.64,1.78),(.64,1.88),(.57,1.96),(.5,2.03)], "silver")
    lathe("fillet", c, [(.54,1.94),(.57,2),(.56,2.09),(.49,2.14)], "lead")
    rings = []
    for h,depth in ((2,0),(2.14,.02),(2.32,.06),(6.85,.06),(7.04,.02),(7.12,0)):
        rings.append([radial(x,z,t,.523-depth*abs(sin(6*t))**.64,h)
                      for t in (tau*j/144 for j in range(144))])
    sweep("fluted shaft", rings, "basalt")
    for j in range(12):     # pale worn fillets between the flutes
        t = tau*j/12
        rod("fillet", radial(x,z,t,.521,2.1), radial(x,z,t,.521,7.02), .012, "silver")
    lathe("astragal", c, [(.49,6.94),(.535,6.98),(.56,7.1),(.55,7.23),
                          (.51,7.28),(.54,7.36)], "silver")
    lathe("calyx", c, [(.51,7.2),(.54,7.65),(.62,8.52),(.75,9.43),
                       (.88,10.18),(.99,10.62)], "lead")
    for h,r in ((7.43,.55),(8.44,.63),(9.46,.77),(10.39,.96)):
        lathe("cord", c, [(r-.04,h-.07),(r+.02,h-.04),(r+.03,h+.04),(r-.02,h+.09)], "silver")
    for tier in range(2):
        for j in range(12):
            t = (j+.5*tier)*tau/12
            rings = []
            for u,w,lift in ((0,.045,0),(.28,.14,.02),(.6,.21,.046),
                             (.78,.18,.085),(.91,.132,.115),(1,.015,.065)):
                h = 7.32+tier*1.25+u*1.72
                r = .535+.062*(h-7.2)+.019*(h-7.2)**2+lift
                rings.append([radial(x,z,t+w*b,r+q,h) for b,q in
                              ((-1,-.04),(-1,.005),(-.58,.03),(-.25,.014),
                               (0,.056),(.25,.014),(.58,.03),(1,.005),(1,-.04))])
            sweep("acanthus", rings, "silver")
    lathe("echinus", c, [(.81,10.15),(.95,10.25),(.99,10.4),(.98,10.59)], "silver")


for x,z in ((1,5),(8,5),(15,5),(1,12),(1,19)):
    linked("sanctuary column", x,1,z,lambda: column(x,z))


def ornament(x,z,along_x):
    """188/189. Mirrored wrought straps curl back under a shallow cup."""
    c = x,z
    lathe("pendant", c, [(0,8.52),(.072,8.56),(.115,8.72),(.09,8.88),
                         (.18,9.12),(.23,9.29),(.17,9.54)], "lead")
    lathe("cup", c, [(0,9.25),(.2,9.29),(.34,9.44),(.46,9.66),(.475,9.76),
                     (.45,9.8),(.42,9.75),(.34,9.6),(.2,9.51),(0,9.48)], "silver")
    lathe("chased rim", c, [(.435,9.6),(.47,9.65),(.478,9.71),(.45,9.74)], "lead")

    def point(u,h,d):
        return (x+u,h,z+d) if along_x else (x+d,h,z+u)

    # The long scrolls hang in the plane of the colonnade. Two smaller
    # returns fold out towards the room, leaving daylight between the bands.
    for sign in (-1,1):
        for short in (False,True):
            path = smooth_profile([(.09,9.44),(.31,9.2),(.42,8.71),(.56,8.1),
                                   (.86,7.53),(1.19,7.51),(1.39,7.94),(1.4,8.48),
                                   (1.24,8.91),(1.02,9),(.86,8.77),(.89,8.49),
                                   (1.02,8.42),(1.09,8.57)], 6)
            rings = []
            for i,(u,h) in enumerate(path):
                q = i/(len(path)-1)
                u0,h0 = path[max(0,i-1)]
                u1,h1 = path[min(i+1,len(path)-1)]
                t = math.atan2((h1-h0)*.5,u1-u0)
                width = .034+.043*(1-q)**4+.046*q**9
                ring = []
                for b,d in ((-1,-.05),(1,-.05),(1,.05),(.58,.073),
                            (0,.056),(-.58,.073),(-1,.05)):
                    v = u-b*width*sin(t)
                    y = h+2*b*width*cos(t)
                    if short:
                        ring.append(point(sign*v*.34,9.46+(y-9.46)*.57,.27*v+d))
                    else:
                        ring.append(point(sign*v,y,d))
                rings.append(ring)
            sweep("folded leaf" if short else "volute", rings, "silver" if short else "lead")
        p,_,r = point(.33*sign,9,.245)
        lathe("bud", (p,r), [(.001,8.47),(.074,8.56),(.102,8.76),(.085,8.96),
                             (.05,9.1),(.001,9.18)], "lead", 24)


for x,z,along in ((.5,8.5,False),(.5,15.5,False),(4.5,4.5,True),(11.5,4.5,True)):
    linked(("cup",along),x,7,z,lambda: ornament(x,z,along))
    LAMPS.append(((x,10.06,z),.095,.32))


# 73,74,136,137 and the four corner returns 13,139,140,216.
# The outer flight stops short of each pair of switch stones.
def square(r,h):
    return [(8-r,h,12-r),(8+r,h,12-r),(8+r,h,12+r),(8-r,h,12+r)]


def tread(x,z,w,d,h):
    steps.append(box("riser", x+.022,h-.56,z+.022, x+w-.022,h-.09,z+d-.022,
                     "bedrock", .013, carve=False))
    steps.append(box("nosing", x,h-.15,z, x+w,h,z+d, "coping", .019, carve=False))


for i in range(4):
    r = 3-.5*i
    tread(8-r,12-r,2*r,2*r,2+i*.5)
# Closed sloping envelope replaces only the treads in the depth pass.
proxy.append(solid("dais slope", square(3,2), square(1,4), "joint", bevel=0))
box("foundation", 5,1,9, 11,1.48,15, "bedrock", .01, carve=False)
proxy.append(box("dais core", 5,1,9, 11,2,15, "joint", 0))
for s in (-1,1):
    for swap in (False,True):
        def edge(r,h):
            return [(8+s*r,h,12+b) if swap else (8+b,h,12+s*r) for b in (-2,2)]

        x,z = (8+s*3.25,12) if swap else (8,12+s*3.25)
        w,d = (.5,4) if swap else (4,.5)
        tread(x-w/2,z-d/2,w,d,1.5)
        # The bottom half-tread is flush with the surrounding paving.
        x,z = (8+s*3.75,12) if swap else (8,12+s*3.75)
        box("apron", x-w/2,0,z-d/2, x+w/2,1,z+d/2, "bedrock", .012, carve=False)
        proxy.append(solid("foot slope", edge(3,2)+edge(4,1)[::-1],
                           edge(3,1)+edge(4,.94)[::-1], "joint", bevel=0))
slab(7,4,11,2,2,92,.195)


# 1,149,99. The threshold is open between the two spiked posts.
for z in (7,11):
    box("gate pier", 15,1,z, 16,4.95,z+1, "bedrock", .025)
    box("neck", 15.025,4.91,z+.025, 15.975,5.08,z+.975, "joint", .015, carve=False)
    slab(15,6,z,1,1,149,.125)
    spikes(15,6,z)


def button(x,z,lit=False):
    c = x,z
    lathe("bezel", c, [(0,2),(.345,2),(.369,2.045),(.369,2.11),
                       (.344,2.16),(.312,2.14),(.31,2.08)], "lead", 48)
    lathe("lens", c, [(.34,2.09),(.337,2.15),(.312,2.18),(.25,2.22),
                      (.17,2.25),(.08,2.27),(0,2.27)], "active" if lit else "milk", 48)
    lathe("pin", c, [(.1,2.24),(.103,2.3),(.079,2.35),(.078,2.43),
                     (.057,2.47),(0,2.48)], "pin", 32)


# 187 includes the unlit switch. Omit the first lens assembly during
# the sprite bake so it cannot shadow its illuminated replacement.
switches = [(10,15),(11,14),(11,9),(10,8),(5,8),(4,9),(4,14),(5,15)]
for i,(x,z) in enumerate(switches):
    _slab("switch stone", [(x,z),(x+1,z),(x+1,z+1),(x,z+1)], 1,1,"bedrock",.023)
    if i or a.sprite is None:
        button(x+.5,z+.5)


def active_button():
    button(10.5,15.5,True)
    return (5376,512,7936), (-136,270,-102,294)


bpy.context.view_layer.update()
key = light("SUN", "key", (13,30,17), "FFE9D2", 1.65, angle=math.radians(20))
aim(key,(8,9,4))
for at,k,size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*k, shadow_soft_size=size)
fill("9CAAB8", .56)
if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at,window = {144: active_button}[a.sprite]()
    for o in room:
        o.visible_camera = False
    for o in proxy:
        o.hide_render = True
    bake(a, window, at=at)

# Painter's list: none. All ornament is modelled in relief.
