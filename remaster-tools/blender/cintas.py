"""Room 16, the conveyor hall. Blender -- --out DIR [--sprite 106|108|109]."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, box, frame, lathe, paint, rod, scene, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import _sweep, arch, post, stone_corner, stone_wall
from tavern_parts import railing
from baggage_parts import carton, conveyor
from game_camera import HEIGHT_STRETCH

WINDOW = (-1304, -232, 1072, 1184)
a = options()
M.update(rail_steel=paint("rail_steel", "637984", .35, .29, coat=.22),
         rail_cast=paint("rail_cast", "645F6D", .39, .32, bump=.32, coat=.24),
         tread=paint("tread", "958F88", .7, .28, bump=.8, dirt=.56),
         paving=paint("paving", "A8A099", .71, bump=.36, dirt=.3),
         stencil=paint("stencil", "A92115", .55, bump=.21))


def trim(name, *bounds, mat="chassis", bevel=.012):
    return box(name, *bounds, mat, bevel, carve=False)


# 104-119, 131,132,134,162. Coordinates are the low corner and the
# exclusive far end along the run. y is the walking surface, not the bed.
# At a right-angle transfer the last row of rollers is only one brick wide.
# Along z: x, y, z0, z1, width.
Z_RUNS = (
    (16,3,42,53,2), (16,3,53,55,1),
    (15,5,14,33,2), (39,5,13,15,1), (38,5,15,45,2),
    (25,5,12,13,2), (25,5,16,48,2), (16,5,33,35,1),
    (7,5,34,53,2), (8,5,53,55,1), (1,5,45,54,2),
    (34,10,2,25,2), (35,10,25,27,1), (25,10,26,48,2),
    (5,15,10,12,1), (5,15,12,24,2), (14,15,23,25,1),
    (13,15,16,23,2), (13,15,25,31,2),
    (1,15,36,38,1), (1,15,38,45,2), (17,15,30,37,2),
    (17,15,28,30,1), (25,15,29,48,2),
    (13,20,3,16,2), (13,20,33,49,2),
)
# Along x: x0, y, z, x1, width.
X_RUNS = (
    (19,3,4,48,2), (17,3,53,30,2),
    (15,5,13,17,1), (17,5,13,39,2), (38,5,45,40,1), (36,5,44,38,2),
    (7,5,33,9,1), (9,5,33,16,2), (1,5,54,3,1), (3,5,53,8,2),
    (15,10,1,34,2), (34,10,1,36,1), (27,10,25,35,2), (25,10,25,27,1),
    (6,15,10,27,2), (5,15,24,7,1), (7,15,23,14,2),
    (2,15,36,17,2), (17,15,37,19,1), (18,15,28,25,2), (25,15,28,28,1),
    (13,20,49,15,1), (15,20,48,25,2),
)
for x, y, z, end, width in Z_RUNS:
    conveyor(x, y-3, z, end-z, width=width)
    trim("pan", x+.08,y-.98,z,x+width-.08,y-.87,end, mat="iron")
for x, y, z, end, width in X_RUNS:
    conveyor(x, y-3, z, end-x, turn=1, width=width)
    trim("pan", x,y-.98,z+.08,end,y-.87,z+width-.08, mat="iron")


# 122,171. The cylindrical piers disappear into the black below the grid.
def pier_material():
    n = Nodes("pier")
    pos = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Position"], pos.inputs[0])
    grit = n.noise(n.uv(1,1,"Object"), 41, 3)
    fade = n.ramp(n.math("ADD", pos.outputs[2], n.math("MULTIPLY", grit, .3)),
                  (.23, 0), (1, 1))
    return n.done(n.surface(n.mix(fade, "000000", "756778"), .38,
                            n.bump(grit, .22, .009), metal=.46))


M["pier"] = pier_material()
for x, z, h in ((16,54,2), (1,54,4), (8,54,4), (7,33,4), (16,34,4),
                (15,13,4), (39,13,4), (35,1,9), (35,26,9), (5,10,14),
                (1,36,14), (17,28,14), (18,37,14), (27,28,14), (13,49,19)):
    lathe("pier", (x+.5,z+.5), [(0,0),(.39,0),(.39,h-.32),(.415,h-.27),
          (.415,h-.15),(.45,h-.12),(.45,h+.04),(0,h+.04)], "pier", 40)


# Coping bridges the open mouths as well as solid walls. Square mitres
# on the shafts, with the same D section and joints as stone_wall.
def crown(side, c, start, end, top):
    def section(u):
        return [(c+d, h, u) if side == "x" else (u, h, c+d)
                for k in range(21) for d,h in [(.5*cos(k*pi/20), top+sin(k*pi/20))]]
    for u in range(start, end):
        _sweep("coping", [section(u+.012), section(u+.988)])


def mitre(x, z, sx, sz, top):
    def section(axis, end):
        points = []
        for i in range(21):
            d = .501+.499*cos(i*pi/20)
            u, v = (d, d) if end else ((d, 0) if axis else (0, d))
            points.append((x+sx*u, top+sin(i*pi/20), z+sz*v))
        return points
    for axis in (0,1):
        _sweep("mitre", [section(axis, False), section(axis, True)])


def tower_cap(x, z, top, feed=False):
    for dx, sx in ((1,-1),(3,1)):
        crown("x", x+dx+.5*sx, z+1, z+3, top)
        for dz, sz in ((1,-1),(3,1)):
            mitre(x+dx, z+dz, sx, sz, top)
    if not feed:
        crown("z", z+.5, x+1, x+3, top)
    crown("z", z+3.5, x+1, x+3, top)


def wall(side, c, start, end, bottom, top):
    stone_wall(side, c, start, end, bottom, top, False)


def foundation(x, z, length, low):
    """33,34. Move the kit's black falloff up to each suspended footing."""
    stone = M["limestone"]
    foot = stone.copy()
    tree = foot.node_tree
    height = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeSeparateXYZ")
    local = tree.nodes.new("ShaderNodeVectorMath")
    local.operation = "SUBTRACT"
    local.inputs[1].default_value = (0,0,low*HEIGHT_STRETCH/2)
    tree.links.new(height.inputs[0].links[0].from_socket, local.inputs[0])
    tree.links.new(local.outputs[0], height.inputs[0])
    M["limestone"] = foot
    try:
        wall("z",z+length-.5,x,x+4,low,low+2)
        wall("x",x+3.5,z,z+length-1,low,low+2)
    finally:
        M["limestone"] = stone


def band(side, face, start, end, y):
    """Exposed riveted channels at the conveyor levels, flush with the stone."""
    def p(u, h, d):
        return (face+d,y+h,u) if side == "x" else (u,y+h,face+d)
    trim("band", *p(start,0,-.96), *p(end,1,.005))
    for j in range(3*(end-start)):
        u = start+(j+.5)/3
        rod("pin", p(u,.53,0), p(u,.53,.035), .063, "iron")
        rod("head", p(u,.53,.034), p(u,.53,.043), .028, "violet")


def guide(side, face, centre, low, high):
    with frame(face if side == "x" else centre, low, centre if side == "x" else face,
               int(side == "x"), 0, 0):
        for u in (-.22,.09):
            trim("guide", u,0,-.03,u+.13,high-low,.065, mat="petrol")
        trim("slot", -.09,0,-.02,.09,high-low,.028, mat="iron")


def panel(x, y, z, turn=0, socket=False):
    """138,169,170. A recessed pair of contacts or a louvred steel shutter."""
    with frame(x,y,z,turn,2,1):
        trim("housing", .01,0,.03,1.99,4,.93, mat="petrol")
        trim("face", .014,.02,.92,1.986,3.98,1.015, mat="casting", bevel=.024)
        trim("inset", .24,.84,1.01,1.76,3.16,1.03, mat="petrol" if socket else "iron")
        if socket:
            for u in (.68,1.32):
                rod("contact", (u,2,1.025), (u,2,1.05), .116, "iron")
        else:
            for i in range(5):
                h = .88+i*.45
                def end(u):
                    return [(u,h,1.09),(u,h+.13,1.1),(u,h+.42,1.016),(u,h+.26,1.016)]
                solid("louvre", end(.25), end(1.75), "violet", bevel=.012, carve=False)
        for u in (.15,1.85):
            for h in (.29,3.71):
                rod("washer", (u,h,1), (u,h,1.04), .079, "iron")
                rod("bolt", (u,h,1.04), (u,h,1.055), .042, "nickel")


# 1,2,33,34,38,57,58,96,97. The two high shafts have lifts instead
# of rollers inside. Keep their wells open all the way to the bottom.
def shaft(x, z, low, top, opening, feed=False):
    tower_cap(x,z,top,feed)
    foundation(x,z,4,low)
    wall("x",x+.5,z+1,z+3,18 if z == 0 else low+2,top)
    wall("z",z+.5,x+1,x+3,top-4 if feed else top-1,top)
    if not feed:
        panel(x+1,top-5,z,socket=True)
    for y in range(low+2,top,5):
        if z == 44 and y == 9:
            wall("x",x+3.5,z,z+4,y,top)
            wall("z",z+3.5,x,x+3,y,top)
            continue
        if z == 0 and y == 9:
            for u in (z,z+3):
                band("x",x+4,u,u+1,y)
                wall("x",x+3.5,u,u+1,y+1,y+5)
            wall("z",.5,14,15,9,14)
        else:
            band("x",x+4,z,z+4,y)
            wall("x",x+3.5,z,z+4,y+1,y+5)
        band("z",z+4,x,x+1 if y == opening else x+3,y)
        wall("z",z+3.5,x,x+1,y+1,y+5)
        if y != opening:
            wall("z",z+3.5,x+1,x+3,y+1,y+5)
            if z == 0:
                guide("z",z+4,x+2,y+1,y+5)


shaft(12,0,7,24,19)
shaft(12,15,12,19,14,True)
shaft(12,30,12,24,19)
shaft(0,44,2,14,4,True)
for x in (13,14):
    trim("well_floor", x,8,1,x+1,9,3, mat="limestone")


# Double tower. The east-west line crosses through the opening at z=13.
tower_cap(24,9,19)
foundation(24,9,10,2)
for start,end in ((9,13),(15,19)):
    band("x",28,start,end,4)
    wall("x",27.5,start,end,5,9)
band("z",19,24,25,4)
wall("z",18.5,24,25,5,9)
wall("z",18.5,24,25,10,14)
wall("x",24.5,16,18,5,9)
wall("z",12.5,26,27,5,8)
guide("x",28,17,5,9)
band("x",28,9,19,9)
band("z",19,24,25,9)
wall("x",27.5,9,19,10,14)
guide("x",28,11,10,14)
band("x",28,9,10,14)
band("x",28,12,13,14)
band("z",13,24,27,14)
wall("z",9.5,24,27,15,19)
wall("z",12.5,24,27,15,19)
for z in (9,12):
    wall("x",27.5,z,z+1,15,19)
panel(27,14,10,1)
panel(25,9,18)
trim("lintel", 27,18,10,28,19,12, mat="limestone")
crown("x",24.5,13,18,14)
crown("x",27.5,13,18,14)
for x,sign in ((25,-1),(27,1)):
    mitre(x,18,sign,1,14)
crown("z",18.5,25,27,14)


def slab(x, y, z, w, d, rim=False):
    """74,75,136,137,153,154. Long flags, some on a steel edging."""
    if rim:
        trim("edging", x,y-1,z,x+w,y-.32,z+d, mat="petrol")
        trim("bead", x,y-.75,z,x+w+.012,y-.66,z+d+.012, mat="violet")
    trim("flag", x+.012,y-(.4 if rim else .99),z+.012,
         x+w-.012,y,z+d-.012, mat="paving", bevel=.019)


for z in range(13,19):
    slab(25,14,z,2,1,z != 18)

# Three suspended ways pass under a common arch. The kit's sill sits
# immediately below the lowest rollers, never across the opening.
arch("z",35.5,26,4,19)
arch("z",47.5,26,4,19)
arch("z",39.5,39,4,9)
wall("z",35.5,25,27,0,3)
for x in (24.5,27.5):
    post("z",35.5,x,0,4,False)
for z in (35,47):
    trim("head_bead", 25,18.86,z+.58,27,19,z+.76, mat="limestone")
trim("head_bead", 38,8.86,39.58,40,9,39.76, mat="limestone")

# The lift well, the three shutters and their numbered stones.
stone_corner(23,50,-1,1,0,19)
wall("z",50.5,23,27,0,4)
wall("z",50.5,23,25,4,19)
crown("z",50.5,23,27,19)
post("z",50.5,27.5,8,19,backing=-1)
wall("x",24.5,48,50,15,19)
guide("x",25,49,15,19)
for x in (22,23):
    slab(x,19,48,1,2,True)
crown("z",47.5,22,25,19)
# The arch already supplies the solid sill under this stop.
trim("stop", 25,3,47.98,27,3.98,48.012, mat="petrol")
trim("bead", 25,3.23,48,27,3.31,48.024, mat="violet")
for x in range(27,30):
    slab(x,4,48,1,2,True)
trim("apron", 25,2,48,27,2.88,50, mat="petrol")
trim("plate", 25,2.85,48,27,3,50, mat="tread")
for i in range(7):
    u = (i+.5)*2/7
    rod("rivet", (25+u,2.46,50), (25+u,2.46,50.025), .081, "iron")
    rod("rivet", (27,2.46,48+u), (27.025,2.46,48+u), .081, "iron")


def numeral(n, floor):
    # Red Roman numerals with common serifs. Local u follows the baseline.
    def stroke(u, v, w, h):
        if floor:
            trim("ink", 31+v,4,45.5-2*(n-1)+u,31+v+h,4.012,45.5-2*(n-1)+u+w,
                 mat="stencil", bevel=.002)
        else:
            y = 6+5*(n-1)
            trim("ink", 24.5+u,y+2*(v-.5),51.012,24.5+u+w,y+2*(v+h-.5),51.026,
                 mat="stencil", bevel=.002)
    width = .38+.17*(n-1)
    for v in (.25,.66):
        stroke(-width/2,v,width,.09)
    for i in range(n):
        stroke((i-(n-1)/2)*.17-.05,.34,.1,.32)


for i in range(3):
    y = 4+5*i
    panel(25,y,50)
    wall("z",50.5,25,27,y+4,y+5)
    trim("tablet", 24.03,y+1.05,50.93,24.97,y+2.95,51.016, mat="paving")
    numeral(i+1,False)
    numeral(i+1,True)

# Booking floor at y=4. Unlike the pharmacy these checks are whole bricks.
trim("bedding", 31,3,40,43,3.94,50, mat="tile_joint")
for x in range(31,43):
    for z in range(40,50):
        trim("tile", x+.017,3.86,z+.017,x+.983,4,z+.983,
             mat="paving" if (x+z)%2 == 0 else "chalk", bevel=.014)
for z in range(50,64):
    slab(31,4,z,2,1)
slab(30,4,48,1,2)
wall("z",63.5,30,33,0,3)
wall("z",63.5,30,31,3,4)
wall("x",33.5,51,64,0,6)
wall("x",30.5,51,64,4,6)
for x in (30,33):
    crown("x",x+.5,51,64,6)

# Low parapets, stepped returns and the raised row of lever sockets.
wall("z",39.5,30,37,4,6)
wall("z",39.5,41,43,4,6)
crown("z",39.5,31,37,6)
crown("z",39.5,41,43,6)
wall("x",43.5,39,51,0,6)
crown("x",43.5,40,50,6)
wall("z",50.5,33,43,0,6)
crown("z",50.5,34,43,6)
wall("x",30.5,40,47,4,6)
stone_wall("x",30.5,41,46,6,8)
for z,back in ((40.5,1),(46.5,-1)):
    post("x",30.5,z,6,8,backing=back)
for z in (47,50):
    wall("z",z+.5,28,31,4 if z == 47 else 0,6)
    if z == 50:
        wall("z",50.5,27,28,0,8)
    post("z",z+.5,28.5,6,8,backing=-1)
    crown("z",z+.5,29,30,6)
for x,z,sx,sz in ((31,40,-1,-1),(43,40,1,-1),(43,50,1,1),
                  (31,47,-1,1),(30,51,1,-1),(34,51,-1,-1)):
    mitre(x,z,sx,sz,6)

for z in (41,43,45):
    with frame(31,6,z,1):
        trim("escutcheon", .18,.15,-.02,.82,1.84,.045, mat="casting", bevel=.018)
        trim("slide", .41,.4,.042,.59,1.6,.063, mat="iron")
        for u in (.26,.74):
            for h in (.33,1.66):
                rod("screw", (u,h,.042), (u,h,.07), .033, "nickel")

# 75,124,145,161. Cast balusters, opal globes and two alternating chains.
for z in (40,46):
    for k in (0,2):
        slab(36,5,z+k,1,2)
    railing(36,5,z,4,turn=3,lamps=((0,7),(3,7)))


def chain(x, y, z):
    for v in (z,z+2):
        rod("anchor", (x,y,v-.11), (x,y,v+.11), .115, "petrol")
    for i in range(13):
        t = (i+.5)/13
        h = y-.62*t*(1-t)
        def point(angle):
            u, v = .059*sin(angle), .112*cos(angle)
            return (x+u*(i%2), h+2*u*(1-i%2)+.31*(2*t-1)*v, z+2*t+v)
        for j in range(12):
            rod("link", point(j*pi/6), point((j+1)*pi/6), .026, "paste" if i%2 else "scarlet")


chain(36.5,7.77,44)
chain(27.5,6.73,48)

bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFF4E8",1.5,angle=radians(15))
aim(key,(10,9,3))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFD3A2",92*k,shadow_soft_size=size)
fill("A9ABB2",.5)


# The same deck and switch as equipaje.py, at their first actor origins.
def platform():
    at = (13311,5071,25087)
    with frame(at[0]/512-1,at[1]/256,at[2]/512-1):
        trim("deck", .02,0,.02,1.98,.115,1.98, mat="casting")
        for u in (.015,1.89):
            trim("flange", u,0,.015,u+.095,.183,1.985, mat="iron", bevel=.009)
            trim("flange", .11,0,u,1.89,.183,u+.095, mat="iron", bevel=.009)
        for s in (-1,1):
            def strap(h):
                return [(1+s*(u-1),h,v) for u,v in ((.08,.16),(.16,.08),(1.92,1.84),(1.84,1.92))]
            solid("strap",strap(.11),strap(.17),"iron",bevel=.008,carve=False)
        for u in (.08,1.92):
            for v in (.08,1.92):
                lathe("rivet",(u,v),[(.035,.175),(.031,.19),(0,.192)],"casting",16)
    return at, (-603,574,-499,632)


def parcel():
    at = (10464,5120,24988)
    x, y, z = at[0]/512-.5, at[1]/256, at[2]/512-.5
    carton(x,y,z)
    with frame(x,y,z):
        for u,v,w,d in ((.29,.425,.42,.15),(.425,.285,.15,.43)):
            trim("cross", u,1.993,v,u+w,2.006,v+d, mat="stencil", bevel=.001)
    return at, (-709,486,-652,548)


def lever():
    at = (15871,1792,21216)
    with frame(at[0]/512,at[1]/256,at[2]/512,1,0,0):
        rod("lever",(0,.06,.02),(0,.39,.39),.045,"iron")
        lathe("knob",(0,.39),[(.195*cos(t),.4+.39*sin(t))
              for t in (pi*(i/24-.5) for i in range(25))],"aqua",32)
        rod("dot",(0,.46,.575),(0,.46,.59),.051,"scarlet")
    return at, (-255,752,-231,772)


if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {106: platform, 108: parcel, 109: lever}[a.sprite]()
    for o in room:
        o.visible_camera = False
        # The well rim and the recessed switch must not shade a reusable sprite.
        if a.sprite in (106,109) and o.type == "MESH":
            o.hide_render = True
    bake(a, window, at=at)

# No new paintings. The carton reuses the baggage kit's optional prints:
# equipaje_shipping.png 3.25:1 - three black boxed handling signs on kraft,
# upward arrows, a wine glass and an umbrella, read from left to right.
# equipaje_monogram.png 7:6 - two thin black mirrored Bs on warm brown card.
# The red cross and both sets of Roman numerals are solid stencil strokes.
