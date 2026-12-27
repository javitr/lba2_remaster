"""Room 5, baggage claim. Blender -- --out DIR [--sprite 103|106|109|110|113]."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from game_camera import HEIGHT_STRETCH
from house_kit import M, Nodes, box, frame, glow, lathe, paint, rod, scene, sheet, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import _arc, _sweep, checked_floor, post, stone_corner, stone_wall
from tavern_parts import railing, sofa
from baggage_parts import carton, conveyor, crate, floor_arrow, portal, print_stock

M["hatch"] = paint("hatch", "2C2730", .5, .4, bump=.4)
WINDOW = (-288, 544, 960, 1536)
a = options()


def drum_metal():
    """Pale violet with the narrow vertical highlight of the shop counter."""
    n = Nodes("drum")
    normal = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Normal"], normal.inputs[0])
    facing = n.math("ADD", n.math("MULTIPLY", .64, normal.outputs[0]),
                    n.math("MULTIPLY", -.768, normal.outputs[1]))
    colour = n.ramp(facing, (0, "635B71"), (.78, "8E849E"), (.94, "ACA3B6"),
                    (.986, "D4C9CA"), (.998, "FFF4E8"))
    return n.done(n.surface(colour, .24, metal=.46, coat=.5))


M.update(drum=drum_metal(),
         chalk=paint("baggage_tile", "9D99A2", .68, dirt=.22),
         rail_steel=paint("rail_steel", "637984", .35, .29, coat=.22),
         rail_cast=paint("rail_cast", "645F6D", .39, .32, bump=.32, coat=.24),
         cork=paint("cork", "A77851", .84, bump=.8),
         packing=wood("packing", "563420", "986436", "C79352"),
         strap=paint("strap", "789193", .35, .63, bump=.38),
         tread=paint("tread", "958F88", .7, .28, bump=.8, dirt=.56),
         sash=glow("sash", "506D71", .42),
         manifest=print_stock("manifest", "C6BDA8"),
         label=print_stock("label", "CA9467"),
         fragile=print_stock("fragile", "D6CEBD"))


# 3,26,31,32. Broken borders in half-bricks, independent of the floor rectangles.
def landing(y, rects, border):
    for x,z,x1,z1 in rects:
        checked_floor(x,z,x1,z1,y,lambda i,j: border(2*x+i,2*z+j))


def upper(i,j):
    return ((j == 46 and i >= 112) or (j == 60 and i < 108)
            or (i == 98 and j < 76) or (j == 75 and i <= 106)
            or (i == 106 and 76 <= j < 86) or (i == 121 and 73 <= j <= 77)
            or (j == 92 and i < 120) or (i == 106 and 92 <= j < 102))


def middle(i,j):
    return ((j == 104 and i <= 121) or (i == 106 and j < 114)
            or (i == 122 and 96 <= j < 104) or (j == 96 and i >= 122))


def lower(i,j):
    return ((i == 106 and j >= 120) or (j == 120 and i <= 110)
            or (i == 110 and j <= 120) or (j == 116 and i <= 112)
            or (i == 112 and j < 116) or (j == 112 and i < 117)
            or (i == 125 and 118 <= j < 122))


landing(14, [(54,23,61,30), (49,30,61,38), (53,38,61,45), (53,46,60,51)], upper)
landing(8, [(61,48,63,52), (53,52,63,55), (53,55,55,57)], middle)
landing(2, [(56,56,63,58), (55,58,63,59), (55,59,58,60), (53,60,58,61),
            (61,59,63,61), (53,61,63,63)], lower)
floor_arrow(58,2,59)


def stone_end(side, c, start, end, bottom, top, course=1):
    """Face an exposed wall end, including the short returns in the lift wells."""
    for h in range(bottom,top,course):
        low, high = h+.035, min(top,h+course)-.035
        if side == "x":
            box("passage_return",c-.04,low,start,c+.012,high,end,"limestone",.01,carve=False)
        else:
            box("passage_return",start,low,c-.04,end,high,c+.012,"limestone",.01,carve=False)


def doorway(side, c, centre, floor, base, spring):
    """The D rim starts at the coping. Dress the reveals below it down to the sill."""
    origin = (c-.5,centre-2,1) if side == "x" else (centre-2,c-.5,0)
    x,z,turn = origin
    with frame(x,0,z,turn,4,1):
        box("threshold",1,floor-1,0,3,floor,1,"chalk" if floor == 2 else "limestone",.012,carve=False)
        for u in (1,3):
            for h in range(floor,base):
                box("jamb_return",u-.025,h+.035,0,u+.025,h+.965,1,"limestone",.01,carve=False)
        portal(2,.5,base,spring)


# 1,2,4,5,7,9,28,33,34,38-43,57-59. High walls and the conveyor tunnel.
stone_wall("x",53.5,23,30,14,23)
stone_corner(54,23,-1,-1,17,23)
stone_wall("x",53.5,21,22,17,22,False)
stone_wall("z",22.5,56,61,14,23)
stone_wall("z",22.5,54,56,14,16,False)
for x in (54,55):
    _sweep("coping", [[(u,23+sin(k*pi/20),22.5+.5*cos(k*pi/20))
                       for k in range(21)] for u in (x+.02,x+.98)])
stone_wall("z",29.5,49,53,14,23)
stone_end("z",30,53,54,14,23)
_sweep("end_cap", [[(53.5+.5*cos(k*pi/20),23+sin(k*pi/20),v)
                     for k in range(21)] for v in (29.95,30.01)])
stone_end("x",54,22,23,17,23)
stone_end("x",56,22,23,17,23)
stone_end("z",22.04,54,56,17,23)
stone_corner(49,30,-1,-1,14,23)
stone_wall("x",48.5,30,38,14,16,False)
for lo, hi in ((30,33),(35,38)):
    stone_wall("x",48.5,lo,hi,16,20,False)
stone_wall("x",48.5,30,38,20,23)
# 103. Recessed, four panes with a deep projecting sill.
box("sill",48.4,15.98,33,49.025,16.12,35,"worktop",.014,carve=False)
for z in (33,34):
    for y in (16,18):
        box("glass",48.45,y,z,48.5,y+2,z+1,"sash",.006,carve=False)
for z in (33.05,34,34.95):
    box("mullion",48.43,16,z-.046,48.6,20,z+.046,"violet",.009,carve=False)
for y in (16.12,18,19.92):
    box("rail",48.44,y-.075,33,48.58,y+.075,35,"violet",.009,carve=False)


def step_post(side, c, u, low, high, rise):
    stone_wall(side,c,u,u+1,low,high,False)
    post(side,c,u+.5,high,high+rise,backing=-1)


def raised_base(objects, bottom):
    """Move the limestone foot fade up to the exposed edge of this landing."""
    mat = M["limestone"].copy()
    tree = mat.node_tree
    height = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeSeparateXYZ")
    fade = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeMath" and n.operation == "DIVIDE")
    local = tree.nodes.new("ShaderNodeMath")
    local.operation = "SUBTRACT"
    tree.links.new(height.outputs[2],local.inputs[0])
    local.inputs[1].default_value = bottom*HEIGHT_STRETCH/2
    tree.links.new(local.outputs[0],fade.inputs[0])
    for o in objects:
        if o.type == "MESH" and o.active_material == M["limestone"]:
            o.active_material = mat


before = set(scene.objects)
stone_corner(49,38,-1,1,13,23)
step_post("z",38.5,49,13,17,6)
stone_wall("z",38.5,50,52,13,17)
raised_base(set(scene.objects)-before,13)
stone_corner(52,39,1,-1,13,17)
stone_wall("x",52.5,39,45,13,17)
before = set(scene.objects)
stone_corner(61,23,1,-1,10,23)
step_post("x",61.5,23,10,16,7)
stone_wall("x",61.5,24,37,10,16)
stone_wall("x",61.5,39,45,10,16)
stone_wall("x",61.5,37,39,10,13,False)
raised_base(set(scene.objects)-before,10)
doorway("x",61.5,38,14,16,21)

# 10-25,35,36,74,75,154. The cross wall and the lower street exit.
stone_wall("x",52.5,45,46,13,17,False)
post("x",52.5,45.5,17,20,backing=1)
step_post("z",45.5,53,13,17,3)
stone_wall("z",45.5,54,56,13,17)
doorway("z",45.5,57,14,17,21)
stone_wall("z",45.5,58,60,13,17)
stone_wall("z",45.5,60,61,13,19)
step_post("z",45.5,61,14,17,2)
stone_wall("z",45.5,62,63,14,17)
stone_corner(63,46,1,-1,0,17)
step_post("x",63.5,46,0,11,6)
stone_wall("x",63.5,47,56,0,11)
step_post("x",63.5,56,0,4,7)
stone_wall("x",63.5,57,59,0,4)
stone_wall("x",63.5,61,63,0,4)
stone_wall("x",63.5,59,61,0,1,False)
doorway("x",63.5,60,2,4,9)
stone_corner(63,63,1,1,0,4)
stone_wall("z",63.5,54,63,0,4)
step_post("z",63.5,53,0,4,10)
stone_corner(53,63,-1,1,0,14)
stone_wall("x",52.5,53,58,8,14)
stone_wall("x",52.5,58,63,0,14)
stone_wall("x",52.5,52,53,8,14)
post("x",52.5,52,14,22,backing=-1)
stone_wall("x",52.5,51,52,8,20,False)
post("x",52.5,51,20,22,backing=1)
stone_wall("x",52.5,46,51,13,20)

# Retaining walls. Quarter-round masonry ends in a flat landing under the rail.
def round_end(x, z, y):
    bed = [(x,z)] + _arc(x,z,.964,0,pi/2)
    solid("corner_bed", *[[(u,h,v) for u,v in bed] for h in (y-6,y)],"mortar",bevel=0)
    for k in range(y-6,y):
        edge = [(x,z)] + _arc(x,z,1,0,pi/2)
        solid("quoin", *[[(u,h,v) for u,v in edge] for h in (k+.03,k+.97)],
              "limestone", bevel=.015, carve=False)


def rail_bend(x,z,y,sign):
    for h, thick in ((y,.17),(y+2.78,.22)):
        _sweep("elbow", [[(x+sign*r*cos(t),h+b,z+sign*r*sin(t))
                           for r,b in ((.35,0),(.65,0),(.65,thick),(.35,thick))]
                          for t in (i*pi/40 for i in range(21))], "rail_steel")
    for t in (pi/12,pi/4,5*pi/12):
        lathe("spindle",(x+sign*.5*cos(t),z+sign*.5*sin(t)),
              [(.095,y+.14),(.09,y+.32),(.056,y+.48),(.056,y+2.52),
               (.09,y+2.68),(.09,y+2.85)],"rail_cast",20)


stone_wall("z",51.5,53,60,8,14,False)
stone_wall("x",60.5,46,51,8,14,False)
round_end(60,51,14)
rail_bend(60,51,14,1)
stone_wall("z",55.5,56,63,2,8,False)
stone_wall("x",55.5,55,57,2,8,False)

round_end(55,57,8)
rail_bend(56,56,8,-1)
# 123-126,145. Two returns, each with a newel carrying an opal globe.
railing(53,14,51,7)
railing(60,14,48,3,turn=3,lamps=[(0,7)])
railing(56,8,55,7)
railing(55,8,56,1,turn=3)
railing(55,8,57,1,turn=3,lamps=[(0,7)])


# 37. Fixed, riveted steel aprons, including the two pit bottoms under sprite 106.
def apron(x, y, z):
    with frame(x,y,z):
        box("apron",0,-1,0,2,-.12,2,"rail_steel",.025,carve=False)
        box("plate",0,-.17,0,2,0,2,"tread" if y == 14 else "rail_steel",.017,carve=False)
        for i in range(7):
            u = (i+.5)*2/7
            rod("rivet",(u,-.54,2),(u,-.54,2.025),.081,"iron")
            rod("rivet",(2,-.54,u),(2.025,-.54,u),.081,"iron")


apron(62,14,37)
apron(61,7,46)
apron(53,1,58)


# 136,137,141. Guide channel down the middle of the stone pier, with steel stops.
def lift(x, y, z):
    stone_wall("z",z+.5,x,x+2,y,y+5,False)
    stone_end("z",z+1,x-1,x,y,y+5,2)
    stone_end("x",x,z,z+1,y,y+5,2)
    stone_end("x",x+2,z,z+1,y,y+5,2)
    with frame(x,y,z):
        for u in (.81,1.08):
            box("guide",u,0,.98,u+.11,5.1,1.095,"rail_steel",.01,carve=False)
        box("slot",.92,0,.98,1.08,5.1,1.025,"iron",.008,carve=False)
        for k in (-1,5):
            box("stop",0,k,0,2,k+1,1,"rail_steel",.018,carve=False)
            box("rim",0,k+.63,0,2,k+1,1.02,"limestone",.018,carve=False)
            box("bead",0,k+.23,1,2,k+.31,1.02,"violet",.009,carve=False)
        box("runner",-1,-1,1,0,0,3,"rail_steel",.015,carve=False)


lift(61,8,45)
lift(53,2,57)


# 121. The lever itself is sprite 109 or 110.
def socket(x, y, z, turn):
    with frame(x,y,z,turn):
        box("escutcheon",.18,.15,-.02,.82,1.84,.045,"casting",.018,carve=False)
        box("slide",.41,.4,.042,.59,1.6,.063,"iron",.009,carve=False)
        for u in (.26,.74):
            for h in (.33,1.66):
                rod("screw",(u,h,.042),(u,h,.07),.033,"nickel")


socket(60,16,46,0)
socket(61,10,48,1)
socket(53,10,57,1)
socket(53,4,60,1)

conveyor(54,14,21,9,[(1,2),(0,8),(1,8)])
sofa(57,14,23)
sofa(50,14,30)
for x,z in ((59,31),(49,33),(59,33),(53,47)):
    crate(x,14,z)
for z,n in ((35,2),(36,3)):
    for i in range(n):
        carton(49,14+2*i,z)


# 85. Pressed drums from the shop, scaled to fit side by side in adjacent cells.
def barrel(x,y,z):
    with frame(x,y,z):
        profile = [(0,0),(.42,.02),(.45,.21),(.43,.43),(.5,1.64),(.49,2.64),
                   (.44,3.35),(.48,3.6),(.475,3.77),(.43,3.84),(.38,3.8),(.36,3.675),(0,3.67)]
        lathe("drum",(.5,.5),smooth_profile(profile,4),"drum",48)
        for h,r in ((.14,.45),(3.68,.489)):
            lathe("rolled_edge",(.5,.5),[(r-.025,h-.083),(r,h-.033),(r,h+.05),(r-.025,h+.094)],"violet")
        lathe("head",(.5,.5),[(.37,3.69),(.36,3.714),(0,3.714)],"casting")
        lathe("bung",(.3,.57),[(.11,3.71),(.113,3.76),(.085,3.83),(0,3.85)],"petrol",32)
        box("slot",.25,3.84,.56,.35,3.86,.58,"iron",.003,carve=False)
        sheet("ticket",lambda u,v:(.51+.19*u+.052*v,3.727+.021*v**6,.3+.35*v-.035*u),
              4,10,"cork",thick=.006)


barrel(53,14,46)
barrel(56,2,56)
barrel(57,2,56)

# 55,146. Steel desk, end stretchers and the clerk's open book.
with frame(56,14,39):
    for x in (.16,2.84):
        for z in (.16,1.84):
            lathe("leg",(x,z),[(0,0),(.124,0),(.124,.1),(.101,.15),(.101,2.62),
                               (.13,2.7),(.13,2.86)],"violet",32)
            lathe("foot",(x,z),[(.13,.02),(.13,.095)],"iron",32)
        rod("stretcher",(x,1,.16),(x,1,1.84),.066,"violet")
    box("edging",0,2.74,0,3,2.96,2,"violet",.024,carve=False)
    box("desk",0,2.91,0,3,3,2,"worktop",.015,carve=False)
    box("binding",1.01,3,1.11,1.99,3.075,1.9,"petrol",.012,carve=False)
    for side in (-1,1):
        def leaf(u,v):
            lift = .115*sin(pi*min(1,u*1.35+.1))**.8
            return 1.5+side*(.008+.45*u),3.16+lift,1.86-.71*v
        box("pages",1.5+.46*min(0,side),3.07,1.15,1.5+.46*max(0,side),3.155,1.86,
            "cream",.007,carve=False)
        page = sheet("leaf",leaf,24,3,"manifest",thick=.006)
        for loop in page.data.uv_layers.active.data:
            loop.uv.x = .5+side*loop.uv.x*.5


# 48. Ticket-office stool, its back towards +z.
with frame(57,14,41):
    for i in range(3):
        t = i*2*pi/3+.28
        u,v = .5+.39*cos(t),.5+.39*sin(t)
        rod("leg",(u,.05,v),(.5+.32*cos(t),1.58,.5+.32*sin(t)),.077,"violet")
        rod("shoe",(u,0,v),(u,.12,v),.08,"iron")
    lathe("seat",(.5,.5),smooth_profile([(0,1.39),(.41,1.4),(.48,1.53),
          (.47,1.87),(.37,1.97),(0,2)],4),"seat",48)
    lathe("piping",(.5,.5),[(.48,1.61),(.49,1.66),(.48,1.7)],"leather_red",48)
    for s in (-1,1):
        rod("stay",(.5+s*.31,1.43,.74),(.5+s*.36,2.63,.86),.039,"nickel")

    def pad(u,v):
        t = (u-.5)*2.34
        return .5+.49*sin(t),2.36+.57*v+.07*cos(t),.75+.14*cos(t)

    sheet("back",pad,24,6,"seat",thick=.12)
    for i in range(16):
        rod("welt",pad(i/16,1),pad((i+1)/16,1),.024,"leather_red")


# 89. Ticket-office wall light.
def dome(u,v,r=.455):
    return 53.24+r*sin(v),20+2*r*cos(v)*cos(u),51.5-r*cos(v)*sin(u)


rod("case",(53,20,51.5),(53.2,20,51.5),.5,"petrol")
rod("bead",(53.2,20,51.5),(53.24,20,51.5),.495,"nickel")
glass = sheet("opal",lambda u,v:dome(2*pi*u,pi/2*v),48,16,"opal",thick=0)
glass.visible_shadow = False
for k in range(8):
    for i in range(8):
        rod("rib",dome(k*pi/4,i*pi/16,.458),dome(k*pi/4,(i+1)*pi/16,.458),.008,"nickel")
LAMPS.append(((53.95,20,51.5),.3,.3))

bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFF4E8",1.5,angle=radians(15))
aim(key,(10,9,3))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFD3A2",92*k,shadow_soft_size=size)
passage = light("AREA","passage",(55.65,20,22.94),"E4DFDA",5,size=1.35)
aim(passage,(54,19,21.8))
hall = light("AREA","lower_hall",(58,12,61),"E8E6E7",95,size=6)
aim(hall,(55,3,59))
fill("A9ABB2",.5)


M["door_steel"] = paint("door_steel", "3C5860", .42, .3, bump=.3)


def door_leaf():
    with frame(56,14,45.43):
        box("steel",.02,0,0,1.98,6.96,.075,"door_steel",.014,carve=False)
        for u in (0,1.86):
            box("stile",u,0,0,u+.14,6.96,.14,"petrol",.014,carve=False)
        for h in (0,6.7):
            box("rail",.14,h,0,1.86,h+.26,.14,"petrol",.012,carve=False)
        for s in (-1,1):
            def brace(v):
                return [(1+s*(u-1),h,v) for u,h in ((.09,.32),(.19,.16),(1.91,6.64),(1.81,6.8))]
            solid("brace",brace(.08),brace(.145),"petrol",bevel=.012,carve=False)
        for u,h in ((.12,.24),(.12,6.72),(1.88,.24),(1.88,6.72),(1,3.48)):
            rod("bolt",(u,h,.135),(u,h,.18),.086,"door_steel")
    return (28672,3584,23296), (248,900,307,1037)


def lever(side):
    # The mounting tongue is part of the sprite. Its slot stays in the room.
    if side:
        at, window = (31231,2816,24800), (297,1136,321,1156)
    else:
        at, window = (30976,4352,23519), (332,1010,356,1030)
    x,y,z = at[0]/512,at[1]/256,at[2]/512
    with frame(x,y,z,1 if side else 0,0,0):
        rod("lever",(0,.06,.02),(0,.39,.39),.045,"iron")
        lathe("knob",(0,.39),[(.195*cos(t),.4+.39*sin(t))
              for t in (pi*(i/24-.5) for i in range(25))],"aqua",32)
        rod("dot",(0,.46,.575),(0,.46,.59),.051,"scarlet")
    return at,window


def platform():
    with frame(53,2,58):
        box("deck",.02,0,.02,1.98,.115,1.98,"hatch",.012,carve=False)
        for u in (.015,1.89):
            box("flange",u,0,.015,u+.095,.183,1.985,"iron",.009,carve=False)
            box("flange",.11,0,u,1.89,.183,u+.095,"iron",.009,carve=False)
        for s in (-1,1):
            def strap(h):
                return [(1+s*(u-1),h,v) for u,v in ((.08,.16),(.16,.08),(1.92,1.84),(1.84,1.92))]
            solid("strap",strap(.11),strap(.17),"iron",bevel=.008,carve=False)
        for u in (.08,1.92):
            for v in (.08,1.92):
                lathe("rivet",(u,v),[(.035,.175),(.031,.19),(0,.192)],"rail_cast",16)
    return (27647,512,30207), (-171,1297,-67,1355)


def parcel():
    # Packing case from the shop, shortened and strapped over the paper label.
    with frame(54.2,17,23.8875):
        for i in range(4):
            box("board",.04,.025,.04+.38*i,1.56,1.89,.414+.38*i,"packing",.007,0,carve=False)
        sheet("paper",lambda u,v:(.64+.88*u,1.9,1.5-1.37*v),1,1,"fragile",thick=0)
        sheet("ticket",lambda u,v:(1.565,.49+.67*v,1.45-.55*u),1,1,"label",thick=0)
        for swap in (False,True):
            def p(u,h,v):
                return (v,h,u) if swap else (u,h,v)
            for v in (.012,1.5):
                for h in (.01,1.81):
                    box("angle",*p(.012,h,v),*p(1.588,h+.13,v+.088),"strap",.009,carve=False)
                for u in (.012,1.5):
                    if not swap:
                        box("corner",u,.08,v,u+.088,1.85,v+.088,"strap",.008,carve=False)
                box("band",*p(.773,.01,v),*p(.827,1.95,v+.088),"nickel",.005,carve=False)
            h = 1.916+.034*swap
            box("band",*p(.773,h,.025),*p(.827,h+.033,1.575),"nickel",.005,carve=False)
    return (28160,4352,12640), (685,650,771,725)


if a.sprite is None:
    bake(a,WINDOW)
else:
    room = set(scene.objects)
    at,window = {103:door_leaf,106:platform,109:lambda:lever(True),
                 110:lambda:lever(False),113:parcel}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite == 103 and o.type != "LIGHT":
            o.hide_render = True
    bake(a,window,at=at)

# Painter's list, unprojected width:height, upright, no hardware.
# equipaje_shipping.png 3.25:1 (157) - Three black boxed handling marks in a row
# on ochre kraft, up arrows, fragile wine glass and umbrella, as in the ticket office.
# equipaje_monogram.png 7:6 (157) - Two large thin black mirrored Bs sharing a
# vertical stroke on muted brown card. Leave a small margin around the mark.
# equipaje_manifest.png 13:10 (146) - Open ivory register, two facing pages,
# faint ruled columns, short handwritten entries, smoky grey shading near the gutter.
# equipaje_fragile.png 2:3 (sprite 113) - Off-white shipping paper, large tipped
# black wine glass with two vermilion splashes. A metal band crosses the centre.
# equipaje_label.png 5:3 (sprite 113) - Small buff address slip, dark red upper
# rule, two dark lines of tiny handwritten lettering, reddish cancellation stamp.
