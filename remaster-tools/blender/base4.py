"""Room 52, lunar lift. Blender -- --out DIR [--sprite 159|210|226]."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, frame, glow, lathe, paint, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import arris, bead, bend, cap, hose, plate, post, prism, tau, tile, wall

WINDOW = (-1160, 592, -368, 1160)
M.update(yellow=paint("yellow", "FFC45E", .36, .2, coat=.3),
         warning=paint("warning", "B48439", .78, bump=.5, dirt=.72),
         port=glow("port", "8BFBFF", 1.1), cut=paint("cut", "286484", .55),
         pearl=paint("pearl", "CDC9B7", .24, .45))


def paving(x, z, width, depth):
    """60. Rectangular runs, including the cut tiles against the parapet."""
    plate("bed", x,1,z,x+width,1.91,z+depth,"joint",0)
    for u in range(x,x+width,2):
        for v in range(z,z+depth,2):
            end, far = min(u+2,x+width), min(v+2,z+depth)
            if end == u+2 and far == v+2:
                tile(u,v)
            else:
                plate("tile",u+.032,1.45,v+.032,end-.032,2,far-.032,"paving",.016)


def lift_plate(x, z):
    """11, 12, 90. One continuous diagonal pattern around both grilles."""
    plate("bed",x,1,z,x+4,1.91,z+6,"joint",0)
    for u,v,w,d in ((0,0,4,1),(0,5,4,1),(0,1,1,4),(3,1,1,4)):
        plate("apron",x+u,1.91,z+v,x+u+w,1.997,z+v+d,"tyre",0)
        for k in range(0,10,2):
            pts = [(u,v),(u+w,v),(u+w,v+d),(u,v+d)]
            for sign,edge in ((1,k),(-1,k+1)):
                cut = []
                for p,q in zip(pts,pts[1:]+pts[:1]):
                    a,b = sign*(sum(p)-edge),sign*(sum(q)-edge)
                    if a >= 0:
                        cut.append(p)
                    if a*b < 0:
                        cut.append(tuple(i+(j-i)*a/(a-b) for i,j in zip(p,q)))
                pts = cut
            if len(pts) >= 3:
                prism("stripe",[(x+i,z+j) for i,j in pts],1.997,2,"warning")
    for v in (1,3):
        tile(x+1,z+v,True)


def panel(x, z, turn=0, width=2):
    """70, 71, 73. Blind inspection panel with four captive screws."""
    with frame(x,5,z,turn,width):
        plate("flange",0,0,-.12,width,5,.02,"alloy")
        plate("seal",.11,.53,.02,width-.11,4.52,.055,"iron")
        plate("blank",.18,.64,.055,width-.18,4.4,.077,"inset")
        for u in (.1,width-.1):
            for h in (.22,4.78):
                bead((u,h,.042),.061,"blue_steel")


def parapet(way, face, start, end, corner=False):
    """17, 19, 20, 69, 72, 92. Include the corner tray on the z run only."""
    wall(way,face,start,end-(.55 if corner else 0),4)
    for s in range(start,end,2):
        if way == "z":
            x,z = s,face-2
        else:
            x,z = face-2,s
        if corner and s == end-2 and way == "x":
            continue
        plate("backing",x,1,z,x+1,4,z+1,"cast")
        cap(x,4,z,True)
    if corner and way == "z":
        arris(end,face,0,4)


def high_wall(way, face, start, end, bottom=2):
    """2-5, 15. Two bricks deep including the coping."""
    wall(way,face,start,end,10,bottom)
    for s in range(start,end,2):
        x,z = (face-2,s) if way == "x" else (s,face-2)
        cap(x,10,z)


def tracks(x, z, length, count=3):
    """85. The recessed guide channels run up the far jamb."""
    plate("sill",x,0,z,x+2,2,z+length,"cast")
    for i in range(count):
        u = x+1+(i-(count-1)/2)*.25
        plate("track",u-.07,2,z,u+.07,2.018,z+length,"joint",.004)
        plate("guide",u-.07,2,z-.04,u+.07,10,z+.025,"joint",.006)


def gate_pillar(x, z, near=False):
    """73, 81-84. Fluted concrete under a continuous band of blue glass."""
    def outline(grow, flutes=0):
        return [(x-grow,z+1+grow),(x-grow,z-grow)] + bend(x+1.5,z+.5,.5+grow,-1,2,flutes)
    prism("gate_pier",outline(-.012,18),2,10,"cast")
    prism("collar",outline(.005),9.9,10.06,"lid",.012)
    prism("gate_light",outline(-.025),10.06,10.62,"ice",.014)
    prism("hood",outline(.022),10.61,11,"coping",.03)
    if near:
        panel(x,z+1,0,1.45)


def lift(x, z):
    """6, 7, 9, 13, 15, 16, 147. x,z is the left foot of the sloping sill."""
    plate("landing",x-2,1,z-3,x+2,2,z,"blue_steel",0)
    sheet("airlock",lambda u,v:(x-1.03-.85*math.sin(math.pi*u),2+7*v,z-3+3*u),
          40,2,"port",thick=.05)
    plate("backlight",x-2,2,z-3,x+2,10,z-2.96,"port",0)
    for v in (z-3,z-1):
        cap(x-3,10,v)
    wall("x",x-1,z-3,z,10,9)
    wall("x",x-1,z,z+1,10,2)
    for v in (z-2.9,z-.1):
        rod("roller",(x-1.1,2,v),(x-1.1,9,v),.14,"rail")
    for u in (x-1,x+1):
        for v in (z-3,z-1):
            cap(u,10,v)
    wall("x",x+3,z-3,z+.45,10,2)
    wall("z",z+1,x-1,x-.46,10,2)
    wall("z",z+1,x+2,x+2.45,10,2)
    arris(x+3,z+1,2,10)
    for side in (0,2):
        u = x+side
        left,right = (-.5,0) if not side else (0,.12)
        plate("jamb",u+left,2,z,u+right,10,z+1,"cast",.036)
        plate("reveal",u-.06,2,z,u+.06,10,z+1,"blue_steel")
        plate("strip_light",u-.078,2.5,z+.31,u+.078,10,z+.74,"neon",.032)
        for i in range(12):
            bead((u+(.062 if not side else -.062),2.85+.59*i,z+.88),.026,"alloy")
    for lo,hi,mat in ((0,.31,"blue_steel"),(.31,.74,"neon"),(.74,1,"blue_steel")):
        def section(u):
            return [(u,1.98,z+lo),(u,3-lo,z+lo),(u,3-hi,z+hi),(u,1.98,z+hi)]
        solid("sill",section(x),section(x+2),mat,bevel=.008,carve=False)
    light("POINT","lock",(x+1,5.5,z+.28),"89F5FF",9,shadow_soft_size=.76)


def button(x, y, z, turn=1):
    """146. Centre of the call switch on the exposed wall."""
    with frame(x,y,z,turn,0):
        plate("switch",-.37,-.7,-.06,.37,.7,.045,"alloy",.028)
        ring("bezel",(0,0,.068),.244,.053,"pearl",(0,tau/4,0) if turn else (tau/4,0,0))
        bead((0,0,.057),.218,"inset")
        for u in (-.295,.295):
            for h in (-.55,.55):
                bead((u,h,.047),.025,"black")


def extinguisher(x, y, z):
    # 76. Spun shoulder, two clips and a hose ending in a flared nozzle.
    with frame(x,y,z):
        lathe("bottle",(.5,.4),[(0,0),(.23,0),(.295,.07),(.31,.16),(.31,2.37),
              (.302,2.52),(.26,2.69),(.18,2.81),(.1,2.87),(.1,3.14),(0,3.14)],"yellow")
        for h in (.14,1.94):
            ring("strap",(.5,h,.4),.313,.028,"black")
            plate("clip",.22,h-.07,-.04,.78,h+.07,.25,"alloy")
        rod("valve",(.5,2.85,.4),(.5,3.37,.4),.113,"alloy")
        rod("lever",(.3,3.35,.46),(.79,3.59,.13),.067,"black")
        rod("grip",(.5,3.27,.4),(.8,3.34,.14),.049,"black")
        hose([(.41,3.22,.4),(.24,3.16,.41),(.14,2.97,.45),(.12,2.66,.48),
              (.12,1.16,.52),(.16,.76,.58)],.041,"tyre")
        lathe("nozzle",(.16,.58),[(.11,.38),(.13,.41),(.05,.74),(.05,.82)],"lid")


def badge(x, y, z):
    # 96. Turn the flat annular section, keeping the ribs visible through it.
    profile = [(.59,0),(.88,0),(.9,.02),(.9,.076),(.88,.095),(.59,.095),
               (.575,.08),(.575,.015),(.59,0)]
    sign = lathe("badge",(0,0),[(r,2*h) for r,h in profile],"orange",96)
    sign.data.transform(Matrix.Translation(P(x,y,z+.016)) @ Matrix.Rotation(tau/4,4,"X"))


def pipe(x, z):
    # 37, 38, 40. Leave three layers open for the sliding collars.
    plate("foot",x-.475,2,z-.475,x+.475,2.13,z+.475,"black")
    for u in (-.38,.38):
        for v in (-.38,.38):
            bead((x+u,2.14,z+v),.064,"blue_steel",.74)
            bead((x-.423,9+.74*u/.38,z+v),.047,"alloy")
    rod("drum",(x,2.12,z),(x,4,z),.41,"black")
    rod("cut",(x,3.997,z),(x,4.005,z),.405,"cut")
    plate("socket",x-.57,8.1,z-.47,x-.43,9.91,z+.47,"black")
    path = [(x-.58,9,z)]
    for i in range(17):
        t = i*tau/64
        path.append((x-.5+.5*math.sin(t),8+math.cos(t),z))
    hose(path+[(x,7,z)],.41,"black",32)


def outer_leaf():
    # 159. The first of three overlapping leaves.
    plate("leaf",31.21,2,55,31.31,9.96,56.4,"inset",.02)
    for i in range(9):
        z = 55.07+.154*i
        plate("rib",31.31,2.07,z,31.33,9.89,z+.054,"joint",.005)
    for z in (55.01,56.35):
        plate("rim",31.3,2,z,31.35,9.96,z+.04,"black")
    rod("glass",(31.32,8,55.7),(31.37,8,55.7),.476,"blue_steel")
    ring("seal",(31.38,8,55.7),.49,.045,"black",(0,tau/4,0))
    return (16016,512,28160),(-609,881,-564,1027)


def door_leaf():
    # 210. Open mesh above the latch.
    with frame(17.25,2,56,1,2):
        for lo,hi in ((0,4.74),(7.52,7.76)):
            plate("leaf",0,lo,0,2,hi,.108,"alloy")
        for u in (0,1.74):
            plate("stile",u,4.74,0,u+.26,7.52,.108,"alloy")
        for h in (4.72,7.46):
            plate("seal",.21,h,.08,1.79,h+.094,.147,"black")
        for u in (.21,1.71):
            plate("seal",u,4.72,.08,u+.08,7.54,.147,"black")
        for i in range(1,4):
            u,h = .26+.37*i,4.76+.68*i
            plate("wire",u-.027,4.76,.04,u+.027,7.5,.1,"mesh")
            plate("wire",.26,h-.05,.04,1.74,h+.05,.1,"mesh")
        for h in (1.42,5.53):
            rod("hinge",(.034,h,.109),(.034,h+.88,.109),.066,"black")
        plate("seam",.04,2,.108,1.96,2.047,.12,"inset",0)
        bead((1.62,2.07,.15),.17,"black")
        plate("arrow",1.24,3.37,.11,1.88,3.56,.14,"black")
        solid("arrow",[(1.03,3.46,.11),(1.32,3.16,.11),(1.32,3.76,.11)],
              [(1.03,3.46,.14),(1.32,3.16,.14),(1.32,3.76,.14)],"black",bevel=.005)
    return (8832,512,29168),(-982,728,-923,878)


def collar():
    # 226. Only the near half of the pipe is present in the sprite.
    def arc(u,v):
        t = math.pi*(.75-u)
        return 18.5+.41*math.cos(t),4+v,59.5+.41*math.sin(t)
    sheet("collar",arc,40,2,"black",thick=.018)
    rod("plug",(18.87,4.5,59.5),(18.99,4.5,59.5),.155,"alloy")
    bead((18.99,4.5,59.5),.106,"joint")
    return (9504,1024,30496),(-1001,858,-963,887)


if __name__ == "__main__":
    a = options()
    paving(22,50,9,4)
    paving(18,54,8,6)
    paving(18,60,13,3)
    lift_plate(26,54)
    plate("under_jamb",21,1,53,22,2,54,"paving")
    # 105 is buried under intact paving and grilles.
    for x,z in ((27,55),(19,57),(27,57)):
        plate("ore",x,0,z,x+1,1,z+1,"basalt",0)

    high_wall("z",50,16,32)
    wall("x",18,54,55,10,2)
    cap(16,10,54)
    high_wall("x",18,58,64)
    lift(19,53)
    button(22,5,52.5)
    extinguisher(22,4,50)
    badge(26,6,50)
    pipe(18.5,59.5)

    # 80, 81, 85. Two-brick service opening underneath an unbroken cap.
    cap(16,10,56)
    tracks(16,56,2,4)
    prism("jamb",[(16,56),(16,55),(18,55)]+bend(17.45,55.45,.55,0,1),2,10,"cast")
    plate("stop",17,2,58,18,10,58.09,"alloy")
    # Cropped remnants of 12 and 18 behind the wall.
    plate("apron",16,1,54,17,2,55,"tyre")
    plate("coping",16,1,60,17,2,61,"coping")
    plate("return",16,1,55,18,2,56,"cast")
    plate("return",16,1,58,18,2,59,"cast")

    # 1-3, 70, 71, 91. Ribbed end returns behind the blind panels.
    wall("z",64,16,18,10)
    wall("x",32,48,50,10)
    panel(18,62,1)
    panel(30,50)
    parapet("z",64,18,24)
    post(24,62,6,0)
    parapet("z",64,26,32,True)
    parapet("x",32,50,54)
    parapet("x",32,60,64,True)
    tracks(30,55,4)
    for z in (54,59):
        plate("threshold",30,0,z,32,2,z+1,"cast")
        gate_pillar(30,z,z == 59)

    bpy.context.view_layer.update()
    key = light("SUN","key",(31,34,70),"FBF1F4",1.75,angle=math.radians(21))
    aim(key,(24,9,56))
    for at,k,size in LAMPS:
        light("POINT","lamp",at,"FFAD53",125*k,shadow_soft_size=size)
    fill("9FA2AE",.42)
    if a.sprite is None:
        bake(a,WINDOW)
    else:
        room = set(scene.objects)
        at,bounds = {159:outer_leaf,210:door_leaf,226:collar}[a.sprite]()
        for o in room:
            o.visible_camera = False
            if a.sprite in (159,210) and o.type != "LIGHT":
                o.hide_render = True
        bake(a,bounds,at=at)

# Painter's list: none. The enamel ring, arrow, warning bands and grilles are geometry.
