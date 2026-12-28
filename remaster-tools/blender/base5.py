"""Room 53, lunar lift. Blender -- --out DIR [--sprite 159|210]."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import P, box, lathe, rod, scene, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import bead, bend, bulkhead, cap, plate, post, prism, tau, wall
from base4 import (button, door_leaf, high_wall, lift, lift_plate, outer_leaf, panel,
                   parapet, paving, tracks)

WINDOW = (-1064, 160, -248, 728)


def cross():
    """98. A single enamel cutout on short spacers, centred at (-408, 402)."""
    for x in (11.52,12.48):
        rod("stud",(x,6.86,28.91),(x,6.86,29.06),.052,"black")
    outline = [(-.8,.98),(-.49,1.52),(0,.55),(.49,1.52),(.8,.98),(.29,0),
               (.8,-.98),(.49,-1.52),(0,-.55),(-.49,-1.52),(-.8,-.98),(-.29,0)]
    def face(z):
        return [(12.07+u,6.1+h,z) for u,h in outline]
    solid("cross",face(29.025),face(29.115),"orange",bevel=.012,carve=False)


def reel(x, z):
    """137. Cable drum with a recessed axle and planked wooden cheeks."""
    for y in (2,3.83):
        lathe("flange",(x,z),[(.19,y),(.93,y),(.96,y+.04),(.96,y+.13),
              (.92,y+.17),(.19,y+.17),(.19,y)],"reel")
        for i in range(-2,3):
            u = .33*i
            d = math.sqrt(.91**2-u*u)
            for lo,hi in ((-d,d),) if i else ((-d,-.2),(.2,d)):
                rod("joint",(x+u,y+.17,z+lo),(x+u,y+.17,z+hi),.011,"joint")
    lathe("spindle",(x,z),[(.18,2),(.59,2.17),(.59,3.83),(.2,3.83),
          (.2,4),(.14,4),(.14,2),(.18,2)],"black")
    for j in range(5):
        ring("cable",(x,2.335+j*.33,z),.71,.086,"tyre")
    for j in range(6):
        t = tau*j/6
        bead((x+.73*math.cos(t),4,z+.73*math.sin(t)),.035,"alloy",.5)


def landing():
    """7, 9, 13, 16, 89, 147. The left return is one brick shorter here."""
    before = set(scene.objects)
    lift(7,30)
    # Replace just the two overhanging coping slabs with the stepped bond.
    for o in set(scene.objects)-before:
        if o.name.startswith("coping") and min(v.co.x for v in o.data.vertices) < 5:
            bpy.data.objects.remove(o, do_unlink=True)
    for x in (0,2,4):
        cap(x,10,28)
    box("coping",5.008,10,30.008,5.992,11,30.992,"coping",.028)
    wall("z",30,2,5,10,2)
    button(3.5,5,30,0)


def sliding_gate():
    """80, 81, 84, 85. The blue lights sit above the coping on this side."""
    tracks(0,35,4)
    for z in (34,39):
        plate("threshold",0,0,z,2,2,z+1,"cast")
        prism("pier",[(0,z+1),(0,z)]+bend(1.5,z+.5,.5,-1,2,18),2,10,"cast")
        box("coping",.008,10,z+.008,1.992,11,z+.992,"coping",.028)
        for name,lo,hi,r,mat in (("beacon",11,11.58,.44,"ice"),
                                 ("hood",11.57,12,.47,"coping")):
            edge = bend(1.5,z+.5,r,-1,2,0)+bend(.5,z+.5,r,1,2,0)
            prism(name,edge,lo,hi,mat,.024)
    plate("stop",1.77,2,38.96,1.97,10,39.07,"alloy")


def service_door():
    """2, 71, 81, 85, 87. The lintel bridges the two-brick opening."""
    tracks(14,34,2,4)
    for z in (33,36):
        plate("threshold",14,0,z,16,2,z+1,"cast")
        cap(14,10,z)
    box("lintel",14.008,10,35.008,15.992,11,35.992,"coping",.028)
    prism("jamb",[(14,34),(14,33),(16,33)]+bend(15.45,33.45,.55,0,1),2,10,"cast")
    plate("stop",15,2,36,16,10,36.09,"alloy")
    wall("x",16,36,38,10,2)
    wall("x",16,37,38,2)
    panel(14,38)


def room():
    # 60, 11, 12, 90. Keep the two-brick tile bond across the landing.
    paving(10,29,4,1)
    paving(2,30,12,4)
    paving(6,34,8,6)
    paving(2,40,12,2)
    lift_plate(2,34)
    reel(3,41)

    # 1-5, 15, 21, 70, 71, 91. Only the full-height run exposes its lamp.
    high_wall("x",2,30,34)
    high_wall("x",2,40,44)
    high_wall("z",29,10,16)
    wall("z",44,0,2,10)
    wall("x",16,27,29,10)
    panel(2,42,1)
    panel(14,29)
    bulkhead(2,32.5,6.65)
    landing()
    cross()
    sliding_gate()
    service_door()

    # 17, 19-21, 69, 72, 79, 83, 92. Raised pier between the drain trays.
    parapet("z",44,2,8)
    post(8,42,6,0)
    parapet("z",44,10,16,True)
    parapet("x",16,29,33)
    parapet("x",16,38,44,True)


def sprite(number):
    """Translate the room 52 leaves to the first instance of each actor."""
    build,offset,at,bounds = {
        159: (outer_leaf,(-30.08,0,-19.97),(640,512,17935),(-851,281,-806,427)),
        210: (door_leaf,(-1.79,0,-22),(7936,512,17919),(-497,443,-438,593)),
    }[number]
    background = set(scene.objects)
    build()
    for o in set(scene.objects)-background:
        o.location = P(*offset)
    for o in background:
        o.visible_camera = False
        if o.type != "LIGHT":
            o.hide_render = True
    return at,bounds


if __name__ == "__main__":
    a = options()
    room()
    bpy.context.view_layer.update()
    key = light("SUN","key",(15,34,50),"FBF1F4",1.75,angle=math.radians(21))
    aim(key,(8,9,36))
    for at,k,size in LAMPS:
        light("POINT","lamp",at,"FFAD53",125*k,shadow_soft_size=size)
    fill("9FA2AE",.42)
    if a.sprite is None:
        bake(a,WINDOW)
    else:
        at,bounds = sprite(a.sprite)
        bake(a,bounds,at=at)

# Painter's list: none. The cross, warning stripes and door arrow are geometry.
