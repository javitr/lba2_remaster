"""Room 51. Bake the mushrooms separately with --sprite 176 and --sprite 179."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, Nodes, frame, lathe, paint, scene, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from sewer_parts import crystals, stone
from cave_parts import cluster, crag_material, rock_arch, rock_wall, sweep, worn_floor

WINDOW = (-1136, -96, 272, 728)
a = options()

# 5. The exposed stone spans the whole passage, with no surviving setts.
M["crag"] = crag_material(("29292B", "535356", "737377", "9A9A9D"), "19191B")
M["worn"] = stone("grey cave floor", "454348", "706E6D", "989795", .032)
for y, stretches in (
        (10, [(6,6,16,9), (6,9,17,17), (3,17,17,20), (0,20,17,22),
              (0,22,13,25), (0,25,10,28), (0,28,8,29), (0,29,6,32)]),
        (7, [(1,35,5,40)]),
        (5, [(11,32,17,33), (6,33,16,36), (7,36,16,37), (7,37,17,40),
             (5,40,17,41), (5,41,12.45,42), (1,42,12.45,44), (1,44,12,45),
             (1,45,11,47)])):
    for x,z,end,stop in stretches:
        worn_floor(x,y,z,end-x,stop-z,{},51+z)


def slope(x,y,z,w,d,drop_x,drop_z):
    """193, 194, 202. The visible slope is also the depth surface."""
    rim = [(x+u*w,y-u*drop_x-v*drop_z,z+v*d) for u,v in ((0,0),(1,0),(1,1),(0,1))]
    solid("incline", [(u,h-.8,v) for u,h,v in rim], rim, "worn", bevel=0)


slope(1,10,32,5,1,0,1)
slope(1,9,33,4,2,0,2)
slope(1,7,40,4,2,0,2)
slope(5,7,35,1,5,1,0)
slope(6,6,36,1,4,1,0)


def bank(axis,x,y,z,length,top,*faces,width=1,skirt=False):
    # Keep the kit's overlapping ends at turns. Give the hanging lower rim
    # of 47-50 an uneven break without disturbing the upper lip or the sill.
    o = rock_wall(axis,x,y,z,length,top-y,x*71+z+top,width=width,faces=faces)
    if skirt:
        for vert in o.data.vertices:
            p = vert.co
            u = p.x if axis == "x" else -p.y
            weight = max(0,1-(2*p.z-y)/1.6)
            p.z += weight*(.16+.13*math.sin(5*u)+.057*math.cos(13*u+z))
        o.data.update()


# 31-35, 42-46, 51-54, 165, 166. Carry the rock through the foot courses.
# The two long inner banks have the same pair of stepped returns, three
# bricks apart. Each projecting nose has a broad face towards +z.
bank("x",7,10,6,10,16,(10,13,32),(13.2,13,32),(15.5,13,51))
bank("z",16,10,6,4,16,(6.6,13,53))
bank("z",6,10,7,10,16,(14,13,165))
bank("z",0,10,21,12,16,(30,13,165),(32.5,13,166))
for x,z in ((6,7),(3,18),(0,21),(9,25),(6,34)):
    base = 5 if z == 34 else 10
    # 34 and 35 touch at a single grid corner. Turn one continuous rib
    # across their centres, with its ends buried in the adjoining banks.
    diagonal = rock_wall("x",0,base,0,1.9,7,x*71+z,width=.90)
    for vert in diagonal.data.vertices:
        p = vert.co
        along, out = (p.x-.95)/math.sqrt(2), (-p.y-.45)/math.sqrt(2)
        p.x, p.y = x+1+along+out, -(z-along+out)
    diagonal.data.update()
for x,z in ((5,16),(2,19),(11,23),(8,26)):
    bank("x",x,10,z,2,16,(x+1,13,33),width=2)
bank("x",12,10,21,5,16,(14,13,32),(16.5,13,51))
bank("z",16,10,20,2,16,(20.5,13,53))
bank("z",12,10,21,3,16,(22.5,13,53))
bank("z",7,10,27,2,16,(28.5,14,51))
bank("z",6,9,28,6,16,(33.5,13.4,51))

# The wall drops in two stages beside the descending path.
bank("z",0,7,32,8,13)
bank("z",0,5,38,9,11,(46.5,8,51))
for z,base in ((33,13),(40,11)):
    bank("z",0,base-.5,z,1,base+3)
for z,top in ((33,13),(34,12),(35,11)):
    bank("x",5,5,z,1,top,(5.5,top-2.7,54))
bank("z",6,5,33,3,11,(35.5,8,51))
bank("x",7,5,33,5,11,(9.5,8,32),(11.5,8,51))
bank("x",11,5,32,6,11,(14,8,32),(16.5,8,51))
bank("z",16,5,31,2,11,(31.5,8,53))
bank("z",6,5,40,2,11,(40.5,8,53))
bank("x",5,5,41,2,11,(5.5,8,54),(6.5,8,51))
bank("x",1,4,47,12,10,(3,7,32),(7,7,32),(10.5,7,32),(12.5,7,51))
bank("z",13,2,46,1,8,(46.5,5,53))

# 67-69 and 192. The sill is flush with the floor inside both arches.
for x,y,z in ((17,10,10),(16,5,33)):
    with frame(x,y,z,1,4,1):
        rock_arch(0,0,0,4,9,z,jamb=68)
    bank("z",x,y-3,z,4,y-.06,skirt=True)
    slope(x,y,z,1,4,0,0)

# 47-50. Long runs along the cut edges, with short returns at the bends.
for axis,x,y,z,length,top in (
        ("z",17,9,7,3,12), ("z",17,9,14,9,12), ("x",13,9,22,5,12),
        ("z",13,9,22,4,12), ("x",10,9,25,4,12), ("z",10,9,26,5,12),
        ("x",8,9,28,5,12), ("x",8,9,29,2,12), ("z",7,9,28,5,12),
        ("z",6,8,32,1,11), ("x",8,10,28,2,13), ("x",10,9,26,2,12),
        ("z",10,11.5,26,1,15), ("z",16,10,19,1,13),
        ("z",18,9,10,1,12), ("z",18,9,14,1,12),
        ("z",17,5,32,1,8), ("z",17,4,33,1,7), ("z",17,4,37,5,7),
        ("x",12,4,41,6,7), ("z",12,4,41,6,7), ("z",11,4,45,2,5),
        ("x",13,3,47,1,6), ("x",2,3,48,13,6)):
    bank(axis,x,y,z,length,top,skirt=True)


# The pale thorns are the calcite growths of gruta.py (which bakes on
# import). sewer_parts.spikes is the iron crown of a sewer column.
def calcite():
    n = Nodes("banded calcite")
    grain = n.noise(n.uv(1,1,"Object"),7,4)
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0,"C0A692"),(.35,"857164"),(.75,"49473F"),(1,"233033"))
    return n.done(n.surface(c,.66,n.bump(grain,.4,.024),spec=.25))


M["calcite"] = calcite()


def spikes(kind,x,y,z):
    points = {
        77: [(.24+.49*i,.27+.45*j,4,.238) for i in range(4) for j in range(2)],
        78: [(.28,.29,4,.255),(.71,.55,4,.25),(.34,.74,3.55,.235)],
        79: [(.29,.48,5,.29),(.71,.56,4.52,.265)],
        84: [(.29,.36,3,.215),(.64,.42,2.7,.206),(.42,.74,2.36,.202)]}
    for k,(u,v,h,r) in enumerate(points[kind]):
        lean = -.32 if kind == 84 else .05*math.sin(k+kind)
        rings = []
        for i in range(33):
            t = i/32
            phase = k*2.39+t*math.tau*4.4
            radius = r*(1-t)**.9
            cx = x+u+.15*radius*math.cos(phase)+lean*t*t
            cz = z+v+.15*radius*math.sin(phase)-abs(lean)*.44*t*t
            root = max(0,1-3*t)**2
            cy = y+h*t-(.68 if kind == 84 else .04)*root
            if (x,z) == (5,40):
                # The two overlapping growths emerge from the return at z=41.
                cz += (1.35-v)*root
            ring = []
            for j in range(12):
                b = math.tau*j/12
                q = .003+radius*(.79+.18*math.sin(phase-b)+.09*math.sin(1.7*phase))
                ring.append((cx+q*math.cos(b),cy,cz+q*math.sin(b)))
            rings.append(ring)
        sweep("spire",rings,"calcite")


spikes(77,8,10,7)
spikes(78,4,10,18)
spikes(78,5,7,40)
spikes(78,5,9,40)
spikes(79,7,5,40)
spikes(84,13,12,22)

# 85-88, 90. Keep the mineral's grain visible through the weak blue glow.
for node in M["lapis"].node_tree.nodes:
    if node.type == "BSDF_PRINCIPLED":
        node.inputs["Emission Color"].default_value = (.012,.092,.18,1)
        node.inputs["Emission Strength"].default_value = .10
for x,y,z in ((1,10,24),(7,5,35)):
    crystals(x,y,z,large=True,seed=85)
cluster(5,5,42,3,1,3,86)
for x,z in ((12,33),(1,42)):
    lathe("nodule",(x+.5,z+.5),[(.35,5),(.44,5.28),(.46,5.84),
          (.41,6.48),(.26,6.86),(0,7)],"lapis",16)
for x,y,z in ((1,7,37),(7,5,41)):
    crystals(x,y,z,seed=88)

# 90 sits on the last sloping brick. Extend only the roots down to the rock.
before = set(scene.objects)
crystals(1,6,41,seed=90)
for o in set(scene.objects)-before:
    for vert in o.data.vertices:
        p = vert.co
        p.z -= .5*(-p.y-41)*max(0,1-(2*p.z-6)/.75)
    o.data.update()


def mushroom(x,y,z,r,h):
    """Chestnut cap, rolled edge and a short cream stem with a torn veil."""
    def turn(name,profile,mat):
        lathe(name,(x,z),smooth_profile([(r*u,y+h*v) for u,v in profile],4),mat,36)
    turn("stem",[(0,0),(.34,0),(.41,.1),(.29,.43),(.34,.61),(0,.64)],"stipe")
    turn("veil",[(.29,.35),(.46,.29),(.41,.38),(.29,.45)],"gill")
    turn("gills",[(0,.54),(.48,.52),(.93,.56),(.97,.64),(0,.73)],"gill")
    turn("cap",[(0,.6),(.88,.55),(1,.61),(.91,.76),(.61,.93),(.27,.99),(0,1)],"cap")


def trio():
    mushroom(9.25,5,42.17,.23,.85)
    mushroom(9.28,5,42.53,.174,.72)
    mushroom(9.86,5,42.69,.23,.90)
    return (4864,1280,21760),(-808,524,-776,561)


def single():
    mushroom(1720/512+.03,7,39.53,.23,.90)
    return (1720,1792,20224),(-879,391,-855,416)


bpy.context.view_layer.update()
key = light("SUN","key",(13,30,17),"FFF4EA",1.55,angle=math.radians(26))
aim(key,(8,9,4))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFB060",125*k,shadow_soft_size=size)
fill("B4B7B6",.9)
if a.sprite is None:
    bake(a,WINDOW)
else:
    M.update(cap=stone("chestnut","351C17","774427","AF7240",.004),
             stipe=paint("stem","D4BA88",.68,bump=.18),
             gill=paint("gills","AA7950",.76,bump=.28))
    room = set(scene.objects)
    at,window = {176:trio,179:single}[a.sprite]()
    for o in room:
        o.visible_camera = False
    bake(a,window,at=at)

# Painter's list: none.
