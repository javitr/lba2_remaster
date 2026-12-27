"""Room 6, the freight halls. Blender -- --out DIR [--sprite N] [--light]."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from game_camera import HEIGHT_STRETCH
from house_kit import M, TEX, Nodes, glow, picture_material, box, frame, lathe, paint, rod, scene, sheet, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options
from stone_parts import _arc, _sweep, checked_floor, post, stone_corner, stone_wall
from tavern_parts import railing
from baggage_parts import carton, crate, floor_arrow, portal, print_stock

WINDOW = (-1536, -240, 1224, 1472)
a = options()


def artwork(name, colour):
    file = "equipajes_" + name + ".png"
    return picture_material(name, file, .74) if (TEX / file).is_file() else paint(name, colour, .74)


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
         kraft=paint("kraft", "8D6A50", .86, bump=.45),
         gum=paint("gum", "274448", .46),
         roller=paint("roller", "8E8B86", .76, .12),
         sleeve=paint("sleeve", "4C4356", .74, .11),
         chassis=paint("chassis", "3E3640", .48, .37),
         cork=paint("cork", "A77851", .84, bump=.8),
         packing=wood("packing", "49352B", "75543B", "997451"),
         strap=paint("strap", "789193", .35, .63, bump=.38),
         tread=paint("tread", "958F88", .7, .28, bump=.8, dirt=.56),
         pane=glow("pane", "506D71", .42),
         sash=paint("sash", "53747B", .23, .36, coat=.58),
         exit_sign=artwork("exit", "998883"),
         label=print_stock("label", "CA9467"),
         fragile=print_stock("fragile", "D6CEBD"))


# 3/26/31/32. The dark edge is half a cell wide. Keep it continuous where
# runs meet, but break it at the conveyor curbs and the five lift wells.
# 180-183. Several arrows are cropped by a second, perpendicular arrow.
ARROWS = [(18,12,9,1), (17,12,35,1),
          (29,6,6,3), (29,6,14,3), (29,6,24,3),
          (43,6,11,1), (43,6,31,1), (40,6,33,0),
          (3,8,43,1), (11,4,43,1), (48,2,18,3), (46,2,46,2), (42,2,49,3), (42,2,56,1)]


def landing(y, rects):
    cells = {(x,z) for a,b,c,d in rects for x in range(a,c) for z in range(b,d)}
    arrows = [(x,z,t) for x,h,z,t in ARROWS if h == y]
    mosaic = set()
    for x,z,t in arrows:
        area = {(x+i,z+j) for i in range(3-t%2) for j in range(2+t%2)}
        floor_arrow(x,y,z,t)
        mosaic.update(area)
    # A thin black trail joins the arrows in the narrow side passages.
    def dark(i,j):
        x,z = i//2,j//2
        if y == 8 and ((i == 7 and 92 <= j < 108) or
                       (j == 95 and 8 <= i < 14)):
            return True
        if y == 6 and ((i == 60 and 18 <= j < 60) or
                       (i in (59,60) and 60 <= j <= 66) or
                       (i in (87,88) and 20 <= j < 26) or
                       (j in (19,20) and 87 <= i <= 94) or
                       (i in (93,94) and 20 <= j < 24)):
            return True
        if y == 6 and x in (29,30,31) and 9 <= z < 22 and (z < 13 or z >= 18):
            return (i+j)%2 == 0
        if y == 6 and 60 <= i < 64 and j in (65,66):
            return True
        if y == 12 and 30 <= i <= 36 and j in (75,76):
            return True
        if y == 2 and ((i in (97,98) and 88 <= j <= 94) or
                       (93 <= i <= 99 and j in (93,94))):
            return True
        return (x-1+2*(i%2),z) not in cells or (x,z-1+2*(j%2)) not in cells
    # Merge each remaining row so bedding does not cross a hole.
    for z in sorted({v for _,v in cells}):
        row = sorted(u for u,v in cells-mosaic if v == z)
        while row:
            x = end = row[0]
            while row and row[0] == end:
                end += 1
                row.pop(0)
            checked_floor(x,z,end,z+1,y,lambda i,j: dark(2*x+i,2*z+j))


landing(12, [(14,1,24,4),(14,8,24,14),(13,13,14,14),(13,18,24,38),(14,38,24,41),
             (1,36,8,41),(8,36,11,38),(8,38,10,41)])
landing(8, [(1,42,7,49),(1,49,5,63)])
landing(6, [(25,1,31,4),(28,4,32,9),(29,9,32,13),(25,8,28,9),(28,9,29,11),(28,12,29,13),
            (25,13,32,18),(29,18,32,22),(28,18,29,20),(28,21,29,22),(25,22,32,41),
            (36,29,46,37),(32,29,36,37),(42,8,57,13),(42,13,46,28),(41,41,46,44)])
landing(4, [(11,41,13,42),(8,42,24,48),(10,48,11,49),(11,48,24,55),(10,54,11,55),(6,55,24,63)])
landing(2, [(49,14,57,16),(47,16,57,38),(47,38,49,40),(52,38,57,40),
            (47,40,57,45),(41,45,57,53),(41,53,43,55),(46,53,57,55),(41,55,57,63)])


def stone_end(side, c, start, end, bottom, top, course=1):
    """Face an exposed wall end, including the short returns in the lift wells."""
    for h in range(bottom,top,course):
        low, high = h+.035, min(top,h+course)-.035
        if side == "x":
            box("passage_return",c-.04,low,start,c+.012,high,end,"limestone",.01,carve=False)
        else:
            box("passage_return",start,low,c-.04,end,high,c+.012,"limestone",.01,carve=False)


def doorway(side, c, centre, floor, base, spring):
    """Continue the D rim into the low wall and line the two inner faces."""
    x,z,t = (c-.5,centre-2,1) if side == "x" else (centre-2,c-.5,0)
    with frame(x,0,z,t,4,1):
        box("threshold",1,floor-1,0,3,floor,1,"limestone",.012,carve=False)
        for start in (0,3):
            stone_wall("z",.5,start,start+1,floor,base,False)
            u = 1 if start == 0 else 3
            _sweep("coping", [[(v,base+sin(k*pi/20),.5+.5*cos(k*pi/20))
                                for k in range(21)] for v in (start+.012,start+.988)])
            for h in range(floor,base):
                box("jamb_return",u-.025,h+.035,0,u+.025,h+.965,1,"limestone",.01,carve=False)
        portal(2,.5,base,spring)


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


def round_end(x, z, y, depth=4):
    bed = [(x,z)] + _arc(x,z,.964,0,pi/2)
    solid("corner_bed", *[[(u,h,v) for u,v in bed] for h in (y-depth,y)],"mortar",bevel=0)
    for k in range(y-depth,y):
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


# 1/2,4-19,22-25,28,33-43,57-59,74/75,96. Runs stop at the
# tangent of a rounded corner. Flat runs carry rails, bands or a belt.
def walls(side, rows, cap=True):
    for line, start, end, bottom, top in rows:
        stone_wall(side,line+.5,start,end,bottom,top,cap)


def corners(rows):
    for args in rows:
        stone_corner(*args)


# Back wall with recessed four-light windows (102) and the lighthouse pier.
walls("z", [(0,11,24,20,22),(0,26,36,20,22)])
walls("z", [(0,14,19,12,20),(0,13,14,19,20),(0,19,21,12,14),(0,19,21,18,20),(0,21,24,12,20),
            (0,26,31,6,20),(0,31,33,12,20),(0,33,35,12,16),(0,35,36,12,20)],False)
for x,y in ((19,14),(33,16)):
    with frame(x,y,0):
        box("sill",0,-.04,.38,2,.12,1.035,"worktop",.015,carve=False)
        for i in range(2):
            for j in range(2):
                box("pane",i,2*j,.43,i+1,2*j+2,.49,"pane",.009,carve=False)
        for u in (.045,1,1.955):
            box("mullion",u-.045,0,.42,u+.045,4,.57,"violet",.009,carve=False)
        for h in (.1,2,3.92):
            box("rail",0,h-.075,.42,2,h+.075,.56,"violet",.009,carve=False)

lathe("pier_bed",(25,1),[(.95,6),(.95,24)],"mortar")
for y in range(6,24):
    for j in range(6):
        edge = _arc(25,1,1,(j+.014+.5*(y%2))*pi/3,(j+.986+.5*(y%2))*pi/3,10)
        solid("pier", *[[(25,h,1)]+[(u,h,v) for u,v in edge] for h in (y+.03,y+.97)],
              "limestone",bevel=.014,carve=False)
lathe("bezel",(25,1),[(0,23.89),(1,23.9),(1,24.14),(.91,24.21)],"iron")
lathe("beacon",(25,1),[(.91*cos(i*pi/40),24.14+1.23*sin(i*pi/40))
                        for i in range(21)],"opal").visible_shadow = False
for i in range(10):
    t = i*pi/5
    def rib(v):
        return 25+.915*cos(t)*cos(v),24.14+1.24*sin(v),1+.915*sin(t)*cos(v)
    for j in range(8):
        rod("leading",rib(j*pi/16),rib((j+1)*pi/16),.012,"nickel")
LAMPS.append(((25,24.9,1),.7,.85))

# Transfer galleries. The first belt passes through the upper gallery.
walls("x", [(10,1,35,16,22),(13,1,13,16,20),(31,1,3,6,14),(36,2,3,4,14),
            (35,4,28,4,6)])
walls("z", [(13,11,13,12,20),(3,32,36,10,14),(35,8,10,12,22)])
walls("x", [(10,14,15,12,15),(10,17,18,12,15),(10,18,35,12,16),(13,1,4,12,16),
            (13,8,13,12,16),(12,18,35,12,15),(32,1,3,6,10),(35,1,3,6,10),
            (24,2,5,6,12),(24,7,41,6,12),(32,4,28,4,5)],False)
walls("z", [(4,11,13,12,16),(3,32,33,6,10),(3,35,36,6,10)],False)
corners([(11,1,-1,-1,19,22),(13,13,1,1,12,20),(10,35,1,1,12,22),
         (36,1,1,-1,4,22),(36,3,1,1,4,14),(32,3,-1,1,6,14)])
step_post("x",36.5,1,4,14,8)
stone_wall("z",35.5,7,8,16,22)
# The deep wall behind the exposed rollers and the lower transfer bypass.
box("support",11,12,18,12.05,15,35,"mortar",0)
box("tunnel",32,10,1,36,12,3,"mortar",0)
box("lintel",11,16,4,13,19,7,"reveal",0)
box("gallery",11,12,1,13,19,4,"mortar",0)
box("gallery",11,12,8,13,19,13,"mortar",0)
stone_wall("z",7.5,11,13,12,16,False)
round_end(13,4,16)
with frame(13,12,7,1):
    round_end(0,0,4)

# Lower receiving hall, its tall intake, stepped returns and outer faces.
walls("x", [(41,8,28,6,9),(57,8,14,0,10),
            (57,15,63,0,4),(46,16,28,2,8),(37,51,63,9,16),(40,47,50,2,16)])
walls("z", [(7,42,46,6,9),(7,46,47,6,10),(7,51,57,0,10),(13,49,54,2,8),(13,56,57,2,8),
            (28,36,42,6,10),(41,36,40,4,8),(50,38,40,13,16),(63,37,41,15,16),
            (63,42,57,0,4)])
walls("x", [(46,13,14,5,6),(46,14,16,2,5),(46,28,44,2,5),(40,45,47,2,8),(40,50,53,2,9),(40,53,55,2,5),(40,55,63,2,9),
            (37,49,51,9,14),(51,38,40,2,6),(45,53,55,2,8)],False)
walls("z", [(13,54,56,2,6),(7,47,51,6,10),(44,41,46,2,5),(39,49,51,2,6),
            (54,43,45,2,8),(63,37,38,0,15),(63,38,40,0,8),(63,40,41,0,15),(50,40,41,9,15)],False)
corners([(42,8,-1,-1,6,9),
         (57,8,1,-1,0,10),(46,28,1,1,2,8),(40,42,1,-1,4,8),
         (38,50,-1,1,14,16),(57,63,1,1,0,4)])
step_post("x",57.5,14,0,4,6)
step_post("z",63.5,41,0,4,12)
# Intake. The outer half of each front post stands on the adjoining low wall.
# The stone turns into the side copings, leaving the central steel lintel clear.
for x,sign in ((47,-1),(50,1)):
    stone_wall("x",x+.5,5,7,10,18)
    post("x",x+.5,4.5,10,18,backing=1)
    stone_corner(x+1 if sign < 0 else x,7,sign,1,10,18)
    post("z",7.5,x if sign < 0 else x+1,10,18)
    stone_end("x",48 if sign < 0 else 50,7,8,11,17)
    u = 48 if sign < 0 else 50
    _sweep("coping_end", [[(u+d,18+.99*sin(k*pi/20),7.5+.495*cos(k*pi/20))
                            for k in range(21)] for d in (-.02,.02)])
# The narrower rear coping sits along the back half of the first lintel slab.
for i in range(3):
    _sweep("rear_coping", [[(u,18+.5*sin(k*pi/20),4.25+.25*cos(k*pi/20))
                             for k in range(21)] for u in (47.52+i,48.48+i)])

for z in range(43,47):
    h = 10+2*(z-43)
    stone_wall("x",40.5,z,z+1,8,h)
walls("x", [(40,42,43,4,8)])
walls("x", [(40,43,45,2,8)],False)

stone_wall("z",50.5,40,41,15,16)
stone_end("x",37,63,64,0,16)
stone_end("x",38,63,64,8,15)
stone_end("x",40,63,64,8,15)


# 20/21. The bridge rollers pass between continuous jambs, without a sill.
for z in (28,37):
    portal(34,z+.5,6,20)
stone_wall("z",28.5,33,35,6,13,False)
stone_wall("z",28.5,35,36,6,10)
stone_end("x",33,28,29,6,13)
stone_end("x",35,28,29,6,13)
doorway("z",28.5,44,6,9,13)
doorway("x",7.5,39,12,16,19)
doorway("x",.5,59,8,12,15)

# Upper side hall and stepped cutaway round the west storage floor.
walls("x", [(0,36,42,12,16),(0,42,56,8,16),(0,62,63,6,16),(7,41,42,4,16),(7,45,46,4,10),
            (7,47,49,4,12)])
walls("z", [(35,1,7,12,16)])
corners([(1,36,-1,-1,12,16),(7,36,1,-1,12,16)])
step_post("x",7.5,36,12,16,6)
for z,h in ((42,16),(43,14),(44,12),(46,12)):
    step_post("x",7.5,z,4,h-2,2)
for z,back in ((56,-1),(61,1)):
    stone_wall("x",.5,z,z+1,8,12,False)
    post("x",.5,z+.5,12,16,backing=back)
walls("x", [(5,55,63,4,8),(10,49,54,4,8),(10,39,41,3,12),
            (13,39,41,11,12)],False)
walls("z", [(41,1,7,8,12),(41,8,11,4,12),(41,11,13,11,12),
            (41,13,24,4,12),(54,6,10,4,8),(48,8,10,4,8)],False)
for x,z,y in ((10,54,8),(24,41,12)):
    round_end(x,z,y,6 if x==24 else 4)
    rail_bend(x,z,y,1)
with frame(10,4,48,1):
    round_end(0,0,4)
stone_wall("x",5.5,54,55,4,8,False)
rail_bend(6,55,8,-1)

before = set(scene.objects)
walls("z", [(41,25,32,4,8),(41,33,35,4,18),(63,2,6,4,10),(63,7,24,4,6)])
walls("x", [(24,42,44,4,8),(24,45,63,4,6)])
corners([(1,63,-1,1,4,16),(24,63,1,1,4,6),(25,42,1,1,4,8)])
for x,h,k in ((1,10,16),(6,6,10)):
    step_post("z",63.5,x,4,h,k-h)
for x in (32,35):
    stone_wall("z",41.5,x,x+1,4,8,False)
    post("z",41.5,x+.5,8,18,backing=1 if x==32 else -1)
step_post("x",24.5,44,4,6,2)
raised_base(set(scene.objects)-before,4)


# 104/108/112/116 and their shaded ends 131/132/134.
def conveyor(x,y,z,length,turn):
    """Nine slim rollers per cell. The coloured sleeves travel across the bed and back."""
    with frame(x,y,z,turn,2,length):
        for u in (0,1.905):
            box("channel",u,2.01,0,u+.095,3,length,"chassis",.016,carve=False)
            box("lip",u,2,0,u+.095,2.11,length,"iron",.009,carve=False)
        box("bed",.085,2.12,0,1.915,2.73,length,"chassis",.012,carve=False)
        for i in range(9*length):
            v = (i+.5)/9
            # One full chevron every two cells. Keep the sleeve width constant.
            a = .095+1.23*abs((v%2)-1)
            for left,right,mat in ((.09,a,"roller"),(a,a+.58,"sleeve"),(a+.58,1.91,"roller")):
                if right-left > .003:
                    rod("roller",(left,2.892,v),(right,2.892,v),.054,mat)
            if i%3 == 1:
                for end in (0,2):
                    rod("pin",(end-.018,2.56,v),(end+.018,2.56,v),.043,"rail_cast")


# The paths and roller crown heights are unchanged.
for x,h,z,n,t in ((9,12,5,16,1),(13,12,15,11,1),(11,16,18,18,0),
                  (33,6,0,28,2),(33,14,28,10,2),(35,6,38,11,1),(38,9,47,17,0)):
    conveyor(x,h-3,z,n,turn=t)


def strip(x,y,z,w,d,metal=False):
    with frame(x,y,z):
        box("curb",0,-1,0,w,-.25,d,"rail_steel" if metal else "mortar",.01,carve=False)
        if metal:
            box("bead",-.01,-.74,-.01,w+.01,-.65,d+.01,"rail_cast",.009,carve=False)
        nx,nz = max(1,w//2),max(1,d//2)
        for i in range(nx):
            for j in range(nz):
                box("paver",w*i/nx+.012,-.32,d*j/nz+.012,w*(i+1)/nx-.012,0,
                    d*(j+1)/nz-.012,"limestone",.015,carve=False)


for z in (4,7,14,17):
    strip(14 if z<10 else 13,12,z,10 if z<10 else 11,1)
strip(32,6,4,1,24)
strip(32,6,37,1,1)
for z in (37,40):
    strip(35,6,z,11,1)
strip(32,6,40,3,1)
strip(32,6,38,1,2,True)
strip(10,12,38,1,1)
strip(13,12,38,1,1)
strip(11,12,36,2,2,True)
for z in range(4,8):
    strip(48,18,z,2,1,True)
strip(48,11,4,2,4,True)
strip(41,6,44,5,1,True)
with frame(46,5,44):
    round_end(0,0,1,1)
strip(46,6,14,1,30,True)
strip(40,6,45,1,10,True)
strip(40,2,53,1,2,True)
strip(46,2,14,1,2,True)
for z in (4,7):
    strip(25,6,z,2,1,True)
strip(27,6,4,1,4,True)
for z in (14,17):
    strip(11,12,z,2,1,True)
strip(10,16,14,1,4,True)

# 136/137 and 141/142. Vertical guides on the five stationary lift piers.
def guide(x,y,z,height,turn):
    with frame(x,y,z,turn,2,0):
        box("groove",.8,0,-.02,1.2,height,.025,"iron",.01,carve=False)
        for u in (.81,1.08):
            box("guide",u,0,0,u+.11,height,.087,"rail_steel",.012,carve=False)


guide(25,6,5,6,1)
guide(11,12,15,4,1)
guide(11,10,39,2,0)
guide(11,12,36,3,0)
guide(33,6,38,8,0)
guide(47,2,14,4,0)
guide(41,6,53,3,1)
stone_wall("x",40.5,53,55,6,9,False)
walls("x", [(10,15,17,12,15),(24,5,7,6,12)],False)
walls("z", [(35,11,13,11,15),(38,11,13,8,11),(37,33,35,6,13),
            (13,47,49,2,5)],False)
for x,h,z in ((47,2,13),(47,6,13),(33,6,37),(11,12,38)):
    strip(x,h,z,2,1,True)

# Return the ashlar across exposed end grain in the tunnels, wells, ladder
# piers and stepped wall. The opening widths and lift travel stay unchanged.
for side,ends in (
    ("x", ((11,38,39,11,12),(13,38,39,8,12),
           (13,41,42,4,11),(33,3,4,6,10),(35,3,4,6,10),(33,37,38,6,13),
           (35,37,38,6,13),(38,50,51,13,16),(40,50,51,13,16),
           (47,13,14,2,6),(49,13,14,2,6),
           (54,13,14,6,8),(56,13,14,6,8))),
    ("z", ((14,10,11,12,16),
           (18,10,11,12,16),(35,11,13,12,15),
           (39,10,11,3,11),(41,10,11,4,11),(49,7,8,4,12),
           (40,51,52,2,6),(55,45,46,2,8),(16,46,47,5,8),
           (28,41,42,6,9),(50,40,41,9,16)))):
    for end,start,stop,low,high in ends:
        stone_end(side,end,start,stop,low,high)
for z in range(44,47):
    stone_end("z",z,40,41,8+2*(z-43),10+2*(z-43))

# 37. Riveted steel aprons above the galleries and in the wells.
def apron(x,y,z,w=2,d=2):
    with frame(x,y,z):
        box("apron",0,-1,0,w,-.12,d,"rail_steel",.025,carve=False)
        box("plate",0,-.17,0,w,0,d,"tread" if y >= 13 else "rail_steel",.017,carve=False)
        for i in range(3*w):
            u = (i+.5)/3
            rod("rivet",(u,-.54,d),(u,-.54,d+.025),.067,"iron")
        for i in range(3*d):
            v = (i+.5)/3
            rod("rivet",(w,-.54,v),(w+.025,-.54,v),.067,"iron")


for args in ((11,20,1,2,12),(32,13,1,4,2),(25,5,5),(11,11,15),(33,5,38),
             (47,1,14),(49,7,38,3,2),(43,9,53,3,2),(5,8,49),(8,8,49),(5,8,52),(8,8,52)):
    apron(*args)


# 138-140/169. The bolted panels, recessed twin ports and louvred back.
def panel(x,y,z,t=0,vent=False):
    with frame(x,y,z,t,2,0):
        box("back",0,0,-.14,2,4,.02,"casting",.027,carve=False)
        for u in (.12,1.88):
            for h in (.24,3.76):
                rod("fastener",(u,h,.01),(u,h,.075),.049,"nickel")
        if vent:
            for i in range(6):
                h = 1+i*.36
                box("slit",.23,h,.015,1.77,h+.16,.035,"iron",.01,carve=False)
                box("louvre",.21,h+.1,.02,1.79,h+.24,.105,"violet",.016,carve=False)
        else:
            box("gasket",.19,.86,.018,1.81,3.14,.055,"iron",.025,carve=False)
            box("inset",.26,.98,.05,1.74,3.02,.066,"petrol",.015,carve=False)
            for u in (.67,1.33):
                rod("port",(u,2,.056),(u,2,.093),.136,"iron")


def hatch(x,y,z,w,d):
    for i in range(w):
        for j in range(d):
            with frame(x+i,y,z+j):
                box("hatch",.003,-1,.003,.997,0,.997,"rail_steel",.018,carve=False)
                for u in (.11,.89):
                    for v in (.11,.89):
                        lathe("bolt",(u,v),[(.045,0),(.04,.04),(0,.055)],"nickel",12)


for z in (9,18):
    for v in (z,z+3):
        stone_wall("z",v+.5,25,28,6,10)
    stone_corner(28,z+1,1,-1,6,10)
    stone_corner(28,z+3,1,1,6,10)
    stone_wall("x",28.5,z+1,z+3,6,10)
    hatch(25,10,z+1,3,2)
    panel(29,6,z+1,1)
panel(11,15,14)
panel(33,14,42,vent=True)
hatch(11,3,39,2,2)

# 121/133. Only the handles move.
for x,y,z,t,vertical in ((25,8,3,1,True),(52,4,14,0,True),(41,5,56,1,True),
                         (50,4,14,0,False),(50,4,40,0,False),(44,4,55,0,False)):
    with frame(x,y,z,t,1,0):
        box("escutcheon",.1,.19,0,.9,1.81,.056,"casting",.022,carve=False)
        w,h = (.075,.55) if vertical else (.29,.15)
        box("slide",.5-w,1-h,.055,.5+w,1+h,.075,"iron",.01,carve=False)
        for u in (.19,.81):
            for k in (.37,1.63):
                rod("screw",(u,k,.05),(u,k,.085),.036,"nickel")


# 123-128,145,147. Lamps are indexed from the first cell of each run.
for x,y,z,n,t,lights in ((24,12,2,3,3,[2]),(24,12,8,23,3,[0,22]),(24,12,33,8,3,[0]),
                         (32,6,4,5,3,[4]),(32,6,13,5,3,[0,4]),(32,6,22,6,3,[0]),
                         (46,6,29,9,3,[8]),(46,6,40,4,3,[0]),(41,6,44,5,0,[]),
                         (1,12,41,2,0,[1]),(5,12,41,2,0,[0]),(9,12,41,15,0,[]),
                         (9,8,48,1,0,[]),(10,8,49,5,3,[]),(6,8,54,4,0,[]),
                         (5,8,55,8,3,[]),(40,9,51,2,3,[1]),(40,9,55,8,3,[0])):
    # Close the exposed tops of the retaining walls up to the iron foot.
    with frame(x,y,z,t,n,1):
        for i in range(n):
            box("rail_coping",i+.014,-.12,.012,i+.986,.033,.988,"limestone",.012,carve=False)
    railing(x,y,z,n,turn=t,lamps=[(i,7) for i in lights])
for x,y,z in ((8,12,41),(8,8,48)):
    with frame(x,y,z):
        box("rail_coping",.014,-.12,.012,.986,.033,.988,"limestone",.012,carve=False)
        box("foot",0,0,.35,1,.17,.65,"rail_steel",.013,carve=False)
        for u in (.16,.5,.84):
            rod("baluster",(u,.12,.5),(u,3.9-u,.5),.067,"rail_cast")
        rod("rail",(0,3.9,.5),(1,2.9,.5),.138,"rail_steel")
round_end(46,44,5,3)
rail_bend(46,44,6,1)
# The small return turns the other way.
with frame(10,8,48,1):
    rail_bend(0,0,0,1)

# 129/130/143/144. The ladder rails curl over the parapet.
def ladder(x,y,z,h,t):
    with frame(x,y,z,t,2,1):
        path = [(.62,0)] + [(.12+.5*cos(i*pi/20),h-1+sin(i*pi/20)) for i in range(21)]
        for u in (.17,1.83):
            for (v,k),(w,l) in zip(path,path[1:]):
                rod("cheek",(u,k,v),(u,l,w),.083,"rail_steel")
        for i in range(2*h-2):
            k = .32+.5*i
            rod("rung",(.15,k,.62),(1.85,k,.62),.068,"rail_steel")
            for u in (.17,1.83):
                rod("pin",(u,k,.69),(u,k,.72),.034,"nickel")
        for v,k in path[3:17:4]:
            rod("rung",(.15,k,v),(1.85,k,v),.068,"rail_steel")


for args in ((54,2,14,6,0),(3,8,42,6,0),(25,6,31,8,1),(52,2,38,5,1),(46,2,53,7,1)):
    ladder(*args)

# 161. Alternating red and porcelain links hanging between the last two lamps.
def chain(t):
    return 46.5,8.93-.42*sin(pi*t),37.85+2.3*t


for i in range(16):
    def link(u,v):
        x,y,z = chain((i+.5+.66*cos(u))/16)
        r = .046+.019*cos(v)
        z += .019*cos(u)*cos(v)
        return (x+r*sin(u),y+.038*sin(v),z) if i%2 else (x+.019*sin(v),y+2*r*sin(u),z)
    sheet("link",lambda u,v:link(2*pi*u,2*pi*v),20,8,"scarlet" if i%2 else "paste",thick=0)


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


# 101. Some stacks were cut short by an intersecting crate or a package.
for x,y,z,h in (
    (11,20,1,3),(14,12,1,3),(26,6,1,3),(42,6,8,3),(48,6,8,3),(25,6,13,3),
    (20,12,21,3),(17,12,22,3),(54,2,22,3),(19,12,23,3),(19,15,23,2),
    (53,2,24,3),(19,12,25,3),(16,12,26,3),(20,12,26,4),(18,12,27,3),
    (37,6,29,3),(37,9,29,3),(39,6,29,3),(52,2,31,3),(13,12,32,3),
    (13,12,34,3),(20,12,35,3),(22,12,36,3),(22,12,38,3),(14,4,42,3),
    (16,4,42,2),(21,4,42,3),(21,7,42,2),(1,8,46,3),(16,4,54,3),
    (22,4,58,3),(51,2,58,3),(53,2,58,3),(6,4,59,3),(54,2,60,3)):
    crate(x,y,z,height=h)
# The crate at the edge of the hatch has only its last cell left.
with frame(44,6,8):
    for i in range(4):
        box("slat",.04,.74*i,.08,.96,.74*i+.72,1.92,"slat",.012,1)
    for z in (.27,1.55):
        box("batten",0,0,z,1,3,z+.18,"batten",.016,2)
for at in (
    (54,6,8), (56,6,8), (14,12,9), (25,6,15), (25,6,16), (25,6,17),
    (19,12,21), (19,12,22), (25,6,22), (26,6,22), (21,12,23), (18,12,24),
    (25,6,24), (55,2,24), (56,2,24), (18,12,25), (21,12,25), (55,2,25),
    (18,12,26), (17,12,28), (19,12,29), (15,12,34), (22,12,40), (23,12,40),
    (23,4,42), (23,4,43), (23,4,44), (8,4,45), (6,4,56), (52,2,57),
    (23,4,60), (52,2,60), (53,2,60), (23,4,62),
):
    barrel(*at)
for at in (
    (18,12,1), (14,12,12), (27,6,13), (42,6,13), (25,6,23), (25,8,23),
    (25,6,25), (47,2,26), (8,4,42), (8,6,42), (13,4,42), (15,7,42),
    (23,8,42), (23,8,43), (1,8,53), (17,4,56), (6,7,60),
):
    carton(*at)


# 135. Packing cases. Sprite 113 uses the same joinery and carries two labels.
def packing_case(x,y,z,s=2,marked=False):
    with frame(x,y,z):
        for i in range(4):
            box("board",.04,.025,.04+(s-.08)*i/4,s-.04,1.89,.034+(s-.08)*(i+1)/4,
                "packing",.007,0,carve=False)
        if marked:
            sheet("paper",lambda u,v:(.64+.88*u,1.9,1.5-1.37*v),1,1,"fragile",thick=0)
            sheet("ticket",lambda u,v:(s-.035,.49+.67*v,1.45-.55*u),1,1,"label",thick=0)
        for swap in (False,True):
            def p(u,h,v):
                return (v,h,u) if swap else (u,h,v)
            for v in (.012,s-.1):
                for h in (.01,1.81):
                    box("angle",*p(.012,h,v),*p(s-.012,h+.13,v+.088),"strap",.009,carve=False)
                if not swap:
                    for u in (.012,s-.1):
                        box("corner",u,.08,v,u+.088,1.85,v+.088,"strap",.008,carve=False)
                box("band",*p(s/2-.027,.01,v),*p(s/2+.027,1.95,v+.088),"nickel",.005,carve=False)
            h = 1.916+.034*swap
            box("band",*p(s/2-.027,h,.025),*p(s/2+.027,h+.033,s-.025),"nickel",.005,carve=False)


for at in (
    (11,23,1), (16,12,1), (47,2,24), (9,4,42), (16,6,42), (19,4,42),
    (18,4,51), (16,4,52), (16,6,52), (6,4,57), (6,4,61), (6,6,61),
):
    packing_case(*at)

# 98. Pressed fuel can with a hollow handle and diagonal reinforcing ribs.
with frame(8,4,44):
    box("can",.23,.02,.07,.77,2.44,.93,"band",.085,carve=False)
    for u in (.39,.61):
        rod("grip",(u,2.81,.25),(u,2.81,.75),.057,"band")
        for v in (.25,.75):
            rod("ear",(u,2.37,v),(u,2.81,v),.057,"band")
    for v in (.17,.83):
        rod("pressing",(.77,.36,v),(.77,2.1,1-v),.032,"rim")
    lathe("cap",(.5,.18),[(.11,2.38),(.12,2.57),(0,2.57)],"petrol",24)

# 184. Exit arrow on the inside of the long belt tunnel.
sheet("exit",lambda u,v:(38.014,10+4*v,58-3*u),1,1,"exit_sign",thick=0)


# 83/89. Domed bulkhead lights.
def bulkhead(x,y,z,t):
    with frame(x,y,z,t,0,0):
        def dome(u,v,r=.455):
            return r*cos(v)*sin(u),2*r*cos(v)*cos(u),.24+r*sin(v)
        rod("case",(0,0,0),(0,0,.2),.5,"petrol")
        rod("bead",(0,0,.2),(0,0,.24),.495,"nickel")
        glass = sheet("opal",lambda u,v:dome(2*pi*u,pi/2*v),48,16,"opal",thick=0)
        glass.visible_shadow = False
        for k in range(8):
            for i in range(8):
                rod("rib",dome(k*pi/4,i*pi/16,.458),dome(k*pi/4,(i+1)*pi/16,.458),.008,"nickel")
    LAMPS.append(((x+.95*t,y,z+.95*(1-t)),.3,.3))


bulkhead(28.5,19,1,0)
bulkhead(41,15,48.5,1)


# 148-152. The engine draws a bright detent over each of the four arrows.
def direction(x,y,z,t,active=False):
    with frame(x,y,z,t,2,1):
        # The switch sprite includes only the face. The deep bed stays in the room.
        box("pad",.005,-.045 if active else -.96,.005,1.995,-.012,.995,"petrol",.006,carve=False)
        path = [(.06,.5),(1.91,.083),(1.57,.5),(1.91,.917)]
        solid("arrow",*[[ (u,k,v) for u,v in path] for k in (-.02,.006)],
              "band" if active else "sash",bevel=.004,carve=False)
        if active:
            rod("detent",(1.57,.022,.5),(1.91,.022,.917),.021,"opal")


PADS = {118:(5,8,51,0),116:(7,8,49,3),119:(8,8,51,2),117:(7,8,52,1)}
for pad in PADS.values():
    direction(*pad)
box("hub",7,7,51,8,8,52,"sash",.012,carve=False)
for x in (7.1,7.9):
    for z in (51.1,51.9):
        lathe("bolt",(x,z),[(.065,8),(.051,8.05),(0,8.06)],"casting",16)

bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFF4E8",1.5,angle=radians(15))
aim(key,(10,9,3))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFD3A2",92*k,shadow_soft_size=size)
fill("A9ABB2",.5)


# Each sprite is lit at its first occurrence. Windows include a four-pixel guard.
SPRITES = {
    105: ((4512, 1024, 28928), (-1175, 678, -1112, 739)),
    106: ((6143, 3072, 20479), (-723, 415, -619, 473)),
    108: ((19488, 3072, 15312), (168, 591, 225, 653)),
    109: ((12799, 2304, 1760), (513, 194, 537, 214)),
    110: ((25936, 1280, 7135), (863, 688, 887, 708)),
    111: ((21023, 1536, 28928), (-376, 1076, -351, 1102)),
    112: ((26880, 1264, 7135), (908, 718, 932, 744)),
    113: ((9663, 1024, 27600), (-884, 762, -798, 837)),
    116: ((3584, 2048, 25056), (-1058, 548, -978, 591)),
    117: ((3584, 2048, 26592), (-1130, 584, -1050, 627)),
    118: ((2560, 2048, 26080), (-1130, 548, -1050, 591)),
    119: ((4096, 2048, 26080), (-1058, 584, -978, 627)),
    161: ((3840, 3072, 19456), (-786, 258, -727, 395)),
    182: ((22016, 1536, 14592), (344, 660, 403, 797)),
}


def door_leaf(side):
    placement = (7.43,12,38,1,2,.14) if side else (43,6,28.43)
    with frame(*placement):
        box("steel",.02,0,0,1.98,6.96,.075,"casting",.014,carve=False)
        for u in (0,1.86):
            box("stile",u,0,0,u+.14,6.96,.14,"petrol",.014,carve=False)
        for h in (0,6.7):
            box("rail",.14,h,0,1.86,h+.26,.14,"petrol",.012,carve=False)
        for s in (-1,1):
            def brace(v):
                return [(1+s*(u-1),h,v) for u,h in ((.09,.32),(.19,.16),(1.91,6.64),(1.81,6.8))]
            solid("brace",brace(.08),brace(.145),"petrol",bevel=.012,carve=False)
        for u,h in ((.12,.24),(.12,6.72),(1.88,.24),(1.88,6.72),(1,3.48)):
            rod("bolt",(u,h,.135),(u,h,.18),.086,"violet")
        for h in (1,5.6):
            rod("hinge",(1.93,h,.07),(1.93,h+.49,.07),.063,"iron")
        rod("lock",(.26,2.95,.145),(.26,2.95,.184),.077,"iron")
        box("keyhole",.225,2.64,.144,.295,2.95,.18,"iron",.006,carve=False)


def platform():
    with frame(11,12,39):
        box("deck",.02,0,.02,1.98,.115,1.98,"casting",.012,carve=False)
        for u in (.015,1.89):
            box("flange",u,0,.015,u+.095,.183,1.985,"iron",.009,carve=False)
            box("flange",.11,0,u,1.89,.183,u+.095,"iron",.009,carve=False)
        for s in (-1,1):
            def strap(h):
                return [(1+s*(u-1),h,v) for u,v in ((.08,.16),(.16,.08),(1.92,1.84),(1.84,1.92))]
            solid("strap",strap(.11),strap(.17),"iron",bevel=.008,carve=False)
        for u in (.08,1.92):
            for v in (.08,1.92):
                lathe("rivet",(u,v),[(.035,.175),(.031,.19),(0,.192)],"casting",16)


def lever(x,y,z,side,down):
    with frame(x,y,z,int(side),0,0):
        k = -.36 if down else .42
        rod("lever",(0,0,.01),(0,k,.385),.045,"iron")
        lathe("knob",(0,.385),[(.195*cos(t),k+.39*sin(t))
              for t in (pi*(i/24-.5) for i in range(25))],"band",32)
        rod("dot",(0,k+.04,.565),(0,k+.04,.59),.051,"scarlet")


def rotor(x,y,z):
    with frame(x,y,z):
        lathe("foot",(0,0),[(0,.02),(.73,.02),(.785,.12),(.78,.24),(.69,.31)],"iron")
        lathe("shell",(0,0),smooth_profile([(.71,.22),(.67,.54),(.49,.92),
              (.26,1.19),(.17,1.25),(0,1.26)],4),"strap")
        lathe("hub",(0,0),[(.28,1.11),(.28,1.29),(.14,1.5),(.1,1.98),(0,2.07)],"petrol")
        for i in range(6):
            t = i*pi/3
            def vane(u,v):
                r = .09+.59*u
                w = (.04+.06*u)*(2*v-1)
                return r*cos(t)-w*sin(t),1.78+.17*w-.06*u,r*sin(t)+w*cos(t)
            sheet("blade",vane,6,2,"band",thick=.024)
        lathe("stud",(0,0),[(.12,1.78),(.11,1.98),(0,2.11)],"nickel",32)


def sprite(n):
    at,window = SPRITES[n]
    x,y,z = at[0]/512,at[1]/256,at[2]/512
    if n in PADS:
        u,h,v,t = PADS[n]
        direction(u+.045,h+.035,v-.045,t,True)
    elif n in (161,182):
        door_leaf(n == 161)
    elif n in (109,110,111,112):
        lever(x,y,z,n in (109,111),n in (111,112))
    elif n == 105:
        rotor(x,y,z)
    elif n == 106:
        platform()
    elif n == 108:
        carton(x-.5,y,z-.5)
        for t in (0,1):
            with frame(x-.5,y,z-.5,t):
                box("cross",.17,2,.43,.83,2.012+.004*t,.57,"berry",.004,carve=False)
    elif n == 113:
        packing_case(x-.8,y,z-.8,1.6,True)
    return at,window


if a.sprite is None:
    bake(a,WINDOW)
else:
    room = set(scene.objects)
    at,window = sprite(a.sprite)
    for o in room:
        o.visible_camera = False
        if a.sprite in (161,182) and o.type != "LIGHT":
            o.hide_render = True
    bake(a,window,at=at)

# Painter's list, upright, width:height, without hardware.
# equipajes_exit.png 3:2 (184) - Weathered red EXIT with a solid left arrow,
# tall narrow stencil capitals across three courses of grey limestone.
# Reuse equipaje_shipping.png, equipaje_monogram.png, equipaje_fragile.png and equipaje_label.png.
