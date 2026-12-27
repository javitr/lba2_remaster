"""Room 13, lunar base barracks. Blender -- --out DIR [--sprite 210|236]."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, TEX, Nodes, frame, glow, lathe, paint, picture_material, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import (CORNERS, arris, bead, bend, cap, crate, drum, hose, outcrop, plate, post,
                        prism, tau, tile, tube, wall, window)

a = options()
WINDOW = (-1088, -168, 1216, 800)


def serpentine():
    n = Nodes("serpentine")
    v = n.uv(1, 1, "Object")
    cloud = n.noise(v, 1.65, 6, .68, .45)
    c = n.ramp(cloud, (.27, "072D32"), (.47, "07534D"), (.59, "197268"), (.75, "63978F"))
    veins = n.noise(v, 6, 5, .73, 1.3)
    c = n.mix(n.ramp(veins, (.54, .0), (.65, .42)), c, "8CACAD")
    return n.done(n.surface(c, .32, n.bump(veins, .16, .01), coat=.32))


M.update(stone_top=serpentine(), vinyl=paint("vinyl", "3FAE90", .32, bump=.13, coat=.55),
         welt=paint("welt", "136958", .36), duck=paint("duck", "23877B", .76, bump=.48),
         edge=paint("edge", "255559", .32, .52, coat=.28), enamel=paint("enamel", "88B6B8", .38, .2),
         warning=paint("warning", "BD9047", .63, .18, bump=.45, dirt=.62),
         beacon=paint("beacon", "80251C", .29, .1, coat=.5), pearl=paint("pearl", "CDC9B7", .24, .45),
         reflector=glow("reflector", "FFF5EB", 1.65), port=glow("port", "8BFBFF", 1.1),
         officer=picture_material("officer", "base2_officer.png", .7) if (TEX / "base2_officer.png").is_file()
         else paint("officer", "368677", .7))


# 18, 53, 60, 90, 135. Keep the odd x origin of the paving across both wings.
for z in range(2, 44, 2):
    left, right = (3, 48) if z < 14 else (9, 12) if z == 14 else (3, 18)
    plate("bedding", left, 1, z, right, 1.91, z+2, "joint", 0)
    for x in range(left, right, 2):
        if x+2 > right:
            plate("cut_tile", x+.032, 1.45, z+.032, right, 2, z+1.968, "paving")
        elif (x, z) == (3, 2):
            plate("service_tile", x, 1, z, x+2, 2, z+2, "cast")
        else:
            tile(x, z, x in (5, 9, 13) and z in (4, 8))
plate("ore", 0, 1, 40, 3, 2, 44, "basalt")
for x in (9, 11):
    plate("landing", x, 1, 0, x+1.99, 2, 2, "cast")
plate("landing", 0, 1, 7, 1, 2, 9, "cast")

# 55, 59, 65, 74, 75, 77. The high outcrop returns along the low edge.
outcrop(0, 40, 5, 1, 11.7, 13)
with frame(0, 0, 44, 3, 1, 20):
    outcrop(0, 0, 20, 0, 5, 5, .63)
    outcrop(0, 19, 1, 4, 11.35, 7, .54)
with frame(0, 0, 40, 3, 1, 2):
    outcrop(0, 0, 2, 2, 11.6, 8, .35)

# 1-6, 15, 17, 19-21, 69, 72, 79-83, 91-94, 112, 115.
# Only the exposed side of each corrugated panel carries ribs.
for x, z, h in ((9,2,10), (9,16,10), (20,5,10), (50,16,4), (20,44,6)):
    CORNERS.add((x,z))
    arris(x,z,0,h)
for face,lo,hi,h in ((3,2,6,10), (3,10,16,10), (3,16,40,4), (9,0,2,10), (9,14,16,10),
                     (20,1,5,10), (20,8,16,4), (20,16,32,4), (20,38,42,4), (20,42,44,6),
                     (50,0,3,10), (50,8,16,4)):
    wall("x",face,lo,hi,h)
for face,lo,hi,h in ((2,2,9,10), (2,13,20,10), (2,20,49,4), (2,48,49,10), (2,30,38,10),
                     (5,18,20,10), (16,2,9,10), (16,12,50,4), (44,18,20,6)):
    wall("z",face,lo,hi,h,4 if face==2 and lo in (30,48) else 0)
wall("z",10,18,19.45,4)
wall("z",40,1,2.45,4)
plate("reveal",13,2,0,13.13,10,1.1,"cast")
for x,z,u,v in ((1,0,8,1),(13,0,19,1),(1,2,2,6),(1,10,2,40),(3,14,8,15),
                (12,14,49,15),(18,2,19,5),(18,8,19,14),(18,16,19,32),
                (18,38,19,43),(48,0,49,3),(48,8,49,14)):
    plate("core",x,0,z,u,1.99,v,"joint",0)
for x in range(1,17,2):
    cap(x,10,0)
for x,z in ((18,0),(18,3),(32,0),(34,0),(1,14),(3,14),(5,14),(7,14)):
    cap(x,10,z)
for x,z,w,d in ((17,0,1,2),(18,2,2,1)):
    plate("coping",x+.008,10,z+.008,x+w-.008,11,z+d-.008,"coping",.028)
for z in range(2,14,2):
    cap(1,10,z)
for x,z in ((24,0),(42,0),(18,8),(12,14),(18,14),(24,14),(30,14),(36,14),(42,14),
            (48,14),(1,20),(1,26),(1,32),(1,38)):
    post(x,z)
for z,xs in ((0,(20,26,38,44)), (14,(14,20,26,32,38,44))):
    for x in xs:
        cap(x,4,z)
        cap(x+2,4,z)
        window(x,z+1)
for x,z in ((18,10),(1,16),(1,22),(1,28),(1,34)):
    cap(x,4,z)
    cap(x,4,z+2)
    window(x+1,z,4,1)
for x,z in ((30,0),(36,0)):
    cap(x,10,z)
for x,z in ((48,8),(48,10),(48,12),(18,16),(18,18),(18,22),(18,24),(18,28),(18,30),(18,38),(18,40)):
    cap(x,4,z,True)
for z in (20,26):
    wall("x",20,z,z+1.45,6,4)
    wall("z",z+2,18,19.45,6,4)
    arris(20,z+2,4,6)
    cap(18,6,z,True)
cap(18,6,42,True)


# 71, 80, 81, 85. Matching sliding doors, thirty bricks apart on the diagonal.
def panel(x,z,turn=0,width=2):
    with frame(x,5,z,turn,width):
        plate("flange",0,0,-.12,width,5,.02,"alloy")
        plate("seal",.11,.53,.02,width-.11,4.52,.055,"iron")
        plate("blank",.18,.64,.055,width-.18,4.4,.077,"inset")
        for u in (.1,width-.1):
            for h in (.22,4.78):
                bead((u,h,.042),.061,"blue_steel")


for x,z in ((48,3),(18,33)):
    for offset in (-1,1,3):
        cap(x,10,z+offset)
    if x == 48:
        cap(x,10,0)
    else:
        wall("x",20,32,33,10)
    plate("threshold",x,0,z,x+2,2,z+4,"cast")
    for j in range(4):
        u = x+.57+.235*j
        plate("runner",u,2,z+1,u+.11,2.025,z+3,"joint",.004)
    outline = [(x,z+1),(x,z)] + bend(x+1.5,z+.5,.5,-1,2,18)
    prism("jamb",outline,2,10,"cast")
    wall("x",x+2,z+3,z+5,10)
    plate("return",x,2,z+3,x+1.01,10,z+4.94,"cast")
    panel(x,z+5)
    for v in (z+1,z+3):
        for j in range(3):
            u = x+.75+.19*j
            plate("guide",u,2,v-.034,u+.08,10,v+.034,"joint")
    plate("stop",x+1.88,2,z+2.94,x+2.01,10,z+3.04,"alloy")

# 8. Two striped faces meet at the edge of the service hatch.
plate("sill",1,0,6,3,2,10,"cast")
for z in (6,9):
    plate("jamb",1,2,z,3,10,z+1,"tyre")
    for turn in (0,1):
        with frame(2,2,z,turn,1,1):
            for h in range(0,8,2):
                def corners(d):
                    return [(0,h,d),(1,h+1,d),(1,h+2,d),(0,h+1,d)]
                solid("chevron",corners(1),corners(1.014),"warning",bevel=.004)
    plate("track",2.46,2,z-.025,2.58,10,z+1.025,"alloy")
for x in (1.55,1.83,2.11):
    plate("runner",x,2,7,x+.13,2.024,9,"joint")

# 22, 23, 33, 37, 38, 40, 51. Three progressively shorter pipe runs.
for i in range(3):
    x,z,y = 5.5-i,2.5+i,9-i
    plate("foot",x-.49,2,z-.49,x+.49,2.15,z+.49,"black")
    plate("flange",3,y-.94,z-.49,3.09,y+.94,z+.49,"black")
    for dx in (-.39,.39):
        for dz in (-.39,.39):
            bead((x+dx,2.16,z+dz),.057,"blue_steel")
            bead((3.1,y+2*dx,z+dz),.046,"alloy")
    rod("riser",(x,2.12,z),(x,y-1,z),.405,"black")
    hose([(x-.5+.5*math.sin(t),y-1+math.cos(t),z) for t in (tau*j/48 for j in range(13))],.405,"black",32)
    if i < 2:
        rod("run",(3,y,z),(x-.5,y,z),.405,"black")
        plate("collar",x-.61,y-.93,z-.47,x-.52,y+.93,z+.47,"black")

# 10. Caged twin warning lenses.
for x,z in ((18,0),(30,0),(36,0),(7,14),(12,14)):
    for u in (.54,1.46):
        bead((x+u,11.12,z+1),.42,"beacon",.81)
    for turn in (0,1):
        with frame(x,11,z,turn,2,2):
            for i in range(4):
                b = .22+i*.52
                tube([(b,0,.05),(b,.52,.16),(b,.83,.44),(b,.83,1.56),(b,.52,1.84),(b,0,1.95)],.049,"black")
                for v in (.05,1.95):
                    bead((b,.03,v),.083,"alloy",.55)

# 146. Flush push buttons.
for x,z in ((14.5,2),(5.5,16)):
    plate("switch",x-.41,4.27,z-.06,x+.41,5.73,z+.045,"alloy")
    ring("bezel",(x,5,z+.065),.262,.048,"pearl",(math.pi/2,0,0))
    rod("button",(x,5,z+.05),(x,5,z+.12),.23,"edge")
    for u in (-.34,.34):
        for h in (4.38,5.62):
            bead((x+u,h,z+.05),.024,"black")


# 49, 113. Continuous polished tops over enamel panels and stepped metal kick plates.
def counter(plan):
    # All three footprints are orthogonal. Inset each edge towards the interior.
    def inset(d):
        points = []
        for i,(x,z) in enumerate(plan):
            a,b = plan[i-1]
            c,e = plan[(i+1)%len(plan)]
            points.append((x-math.copysign(d,e-b),z+math.copysign(d,c-a)))
        return points
    for d,lo,hi,mat in ((.015,2,2.38,"edge"),(.093,2.36,4.79,"cast"),(.065,2.92,3.05,"edge"),
                        (.057,4.66,4.82,"edge"),(.006,4.8,5,"stone_top")):
        prism("counter",inset(d),lo,hi,mat,.028)
    for x,z in inset(.095):
        plate("trim",x-.053,2.35,z-.053,x+.053,4.81,z+.053,"edge")


counter([(5,20),(7,20),(7,16),(9,16),(9,22),(5,22)])
counter([(31,2),(37,2),(37,7),(34,7),(34,5),(35,5),(35,3),(31,3)])
counter([(34,10),(37,10),(37,14),(34,14)])

# 121. The frame sits under the coping and immediately above the counter.
plate("frame",33,5,1.95,35,10,2.095,"edge",.025)
sheet("officer",lambda u,v:(33.22+1.56*u,5.35+4.3*v,2.106),2,2,"officer",thick=0)


# 127, 129-132, 141. Pressed vinyl, a piping seam and glides under the legs.
def seat(x,z,width,turn=0):
    with frame(x,2,z,turn,width,1):
        for u in (.09,width-.09):
            for v in (.11,.89):
                plate("leg",u-.052,0,v-.052,u+.052,1.9,v+.052,"alloy")
                plate("shoe",u-.06,0,v-.06,u+.06,.12,v+.06,"tyre")
            plate("bearer",u-.05,1.6,.06,u+.05,1.86,.94,"black")
        plate("pan",.01,1.73,.02,width-.01,2.06,.99,"vinyl",.09)
        plate("back",.012,1.95,.01,width-.012,3.98,.24,"vinyl",.074)
        sheet("upholstery",lambda u,v:(.02+(width-.04)*u,2.05+.08*math.sin(v*math.pi)
              -.07*math.sin(u*math.pi)**2,.18+.78*v),24,12,"vinyl",thick=.03)
        rod("seam",(.08,2.11,.25),(width-.08,2.11,.25),.016,"welt")
        for u in (.1,width-.1):
            bead((u,1.86,.98),.035,"blue_steel")


for x,z,turn in ((39,2,0),(42,2,0),(34,3,1),(12,34,0),(10,36,1),(14,36,3),(12,38,2)):
    seat(x,z,1,turn)
seat(12,22,3,1)
seat(15,22,3,3)

# 134. The same tubular underframe in two sizes.
for x,z,w in ((13,22,2),(11,35,3)):
    with frame(x,2,z):
        for u in (.09,w-.09):
            for v in (.09,2.91):
                plate("leg",u-.06,0,v-.06,u+.06,2.87,v+.06,"alloy")
                plate("foot",u-.065,0,v-.065,u+.065,.1,v+.065,"tyre")
            plate("rail",u-.04,2.6,.09,u+.04,2.87,2.91,"black")
        for v in (.09,2.91):
            plate("rail",.09,2.6,v-.04,w-.09,2.87,v+.04,"alloy")
        plate("top",0,2.82,0,w,3,3,"enamel",.037)


# 140. Two slings, with a blanket rolled up at the head of each.
def bunk(z):
    with frame(3,2,z):
        for x in (.075,3.925):
            for v in (.075,1.925):
                plate("post",x-.065,0,v-.065,x+.065,6.96,v+.065,"lid",.022)
                plate("plug",x-.072,6.9,v-.072,x+.072,7,v+.072,"black")
                plate("shoe",x-.07,0,v-.07,x+.07,.11,v+.07,"tyre")
            for h in (1.72,5.68):
                for i in range(2):
                    plate("end",x-.053,h-.64+i*.59,.12,x+.053,h-.08+i*.59,1.88,"lid")
        for v in (.075,1.925):
            rod("ladder",(3.04,1.59,v),(3.04,5.68,v),.048,"lid")
            for j in range(1,5):
                h = 1.65+j*.78
                rod("rung",(3.04,h,v),(3.94,h,v),.042,"black")
                bead((3.93,h,v+.062),.033,"alloy")
        for h in (1.72,5.68):
            for v in (.075,1.925):
                plate("rail",.1,h-.67,v-.057,3.9,h,v+.057,"lid")
                rod("binding",(.13,h,v),(3.87,h,v),.023,"welt")
            def cloth(u,v):
                sag = math.sin(math.pi*v)*math.sin(math.pi*u)
                fold = .026*math.sin(33*v+2*u)+.014*math.cos(51*v-4*u)
                return .1+3.8*u,h+.008+sag*(fold-.13),.08+1.84*v
            sheet("canvas",cloth,32,42,"duck",thick=.032)
            rod("roll",(.4,h+.39,.105),(.4,h+.39,1.895),.233,"duck")
            for v in (.099,1.901):
                def coil(t):
                    r = .021+.202*t
                    return .4+r*math.cos(t*tau*2.35),h+.39+2*r*math.sin(t*tau*2.35),v
                hose([coil(k/56) for k in range(57)],.019,"mesh",8)
            rod("hem",(.59,h+.15,.11),(.59,h+.15,1.89),.022,"welt")


for z in (26,32,38):
    bunk(z)

# 136. Inclined luggage rack on four castors.
def trolley(x,z):
    w,d,h = (3,2,1.17)
    with frame(x,2,z):
        plate("deck",.02,h-.23,.02,w-.02,h,d-.02,"rail",.035)
        plate("liner",.15,h,.16,w-.15,h+.04,d-.16,"tyre")
        for u in (.27,w-.27):
            for v in (.28,d-.28):
                rod("fork",(u,.53,v),(u,h-.2,v),.071,"alloy")
                rod("wheel",(u-.09,.52,v),(u+.09,.52,v),.26,"tyre")
                rod("hub",(u-.1,.52,v),(u+.1,.52,v),.134,"alloy")
                bead((u,h+.045,v),.043,"blue_steel")
        for y,v in ((4.85,.14),(3.36,.51)):
            tube([(.1,h,v),(.1,y-.2,v),(.19,y,v),(w-.19,y,v),(w-.1,y-.2,v),(w-.1,h,v)],.045,"rail")
            for u in (1,2):
                rod("upright",(u,h,v),(u,y,v),.036,"rail")
        for u in (.11,.98,2.02,2.89):
            tube([(u,3.33,.51),(u,h+.2,1.83),(u,h+.12,1.86),(u,h+.12,.2)],.043,"rail")


trolley(14,16)

# 137, 138. Cable drum and loose coiled leads.
def reel(x,z):
    for y in (2,3.84):
        lathe("flange",(x,z),[(0,y),(.93,y),(.96,y+.05),(.96,y+.13),(.91,y+.17),(0,y+.17)],"reel")
        for i in range(-2,3):
            u = .32*i
            d = math.sqrt(.89**2-u*u)
            rod("joint",(x+u,y+.171,z-d),(x+u,y+.171,z+d),.011,"joint")
    for j in range(5):
        ring("cable",(x,2.33+j*.33,z),.71,.086,"tyre")
    lathe("spindle",(x,z),[(.58,2.12),(.58,3.88),(.19,4.03),(.13,4.03),(.13,3.84),(0,3.84)],"black")
    for j in range(6):
        t = tau*j/6
        bead((x+.73*math.cos(t),4,z+.73*math.sin(t)),.035,"alloy")


reel(21,3)
rod("hook",(13.5,8,16),(13.5,8,16.8),.07,"alloy")
for k in range(3):
    def loop(t):
        return 13.5+.48*math.sin(t),5.87+2.25*math.cos(t),16.27+.14*k+.09*math.sin(2*t)
    hose([loop(i*tau/32) for i in range(33)],.057,"tyre")
for s in (-1,1):
    tube([(13.5,8.1,16.52),(13.5+.42*s,7.8,16.54),(13.5+.64*s,6.83,16.54)],.06,"tyre")
    rod("ferrule",(13.5+.64*s,6.83,16.54),(13.5+.7*s,6.23,16.54),.047,"brass")

# 142, 156. The short cases are cut to two courses beside the beds and the risers.
for x,z in ((8,2),(29,2),(46,2),(20,10),(6,11),(25,13),(17,17),(2,40),(2,43)):
    drum(x+.5,2,z+.5)
for x,z in ((6,2),(3,28),(3,34)):
    crate(x,2,z,2)
for x,z in ((16,2),(4.4,10),(6,12),(21,10),(23,11),(46,10),(44,12),(16,18),(1,41),(3,42),(16,42)):
    crate(x,2,z)
crate(44,2,11,4,1)
crate(3,2,12,4)
crate(3,6,12)
crate(20,2,12,2)
crate(20,4,12)
crate(2.78,2,10,2)
crate(2.78,4,10)

# 145. Tilted porcelain reflector.
plate("mount",23.51,9,2,24.64,10.94,2.11,"black")
rod("neck",(24.1,10,2.1),(24.1,9.54,2.67),.17,"alloy")
bead((24.1,9.65,2.59),.34,"pearl")
pivot = P(24.1,9.3,2.95)
for mat,profile in (("pearl",[(.12,.42),(.51,.32),(.86,.06),(.96,-.17),(.94,-.22)]),
                    ("reflector",[(.94,-.22),(.77,-.06),(.48,.16),(0,.2)])):
    shade = lathe("shade",(0,0),[(r,2*h) for r,h in profile],mat)
    shade.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(.45,4,"Z") @ Matrix.Rotation(-1.32,4,"X"))
bead((24.13,9.25,3.02),.22,"port")
LAMPS.append(((24.1,8.3,3.58),.52,.56))


# 210. The same leaf is used at both exits. Leave the holes in the mesh open.
def door_leaf():
    with frame(49.46,2,4,1,2):
        for lo,hi in ((0,4.74),(7.52,7.84)):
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
    return (25344,512,2559),(1039,491,1098,641)


def reinforced_leaf():
    with frame(2.39,2,7,1,2):
        plate("leaf",0,0,0,2,7.74,.19,"black",.062)
        plate("field",.09,.17,.18,1.91,7.57,.21,"tyre",.018)
        for u in (.077,1.85):
            plate("trim",u,.17,.20,u+.073,7.57,.235,"warning")
        for h in (.17,7.45):
            plate("trim",.1,h,.20,1.9,h+.12,.235,"warning")
        for i in range(2):
            def brace(d):
                return [(2-u if i else u,h,d) for u,h in ((.12,.28),(.46,.28),(1.88,7.46),(1.54,7.46))]
            d = .214+i*.043
            solid("cross",brace(d),brace(d+.042),"warning",bevel=.012)
            for k in range(1,10):
                if i == 0 and k == 5:
                    continue
                u,h = .29+1.42*k/10,.28+7.18*k/10
                u = 2-u if i else u
                rod("washer",(u,h,d+.04),(u,h,d+.066),.084,"black")
                bead((u,h,d+.07),.054,"alloy")
    return (1280,512,4095),(-161,-36,-102,112)


bpy.context.view_layer.update()
key = light("SUN","key",(17,34,22),"FBF1F4",1.75,angle=math.radians(21))
aim(key,(10,9,8))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFB060",125*k,shadow_soft_size=size)
fill("9FA2AE",.42)
if a.sprite is None:
    bake(a,WINDOW)
else:
    room = set(scene.objects)
    at,window_box = {210:door_leaf,236:reinforced_leaf}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if o.type != "LIGHT":
            o.hide_render = True
    bake(a,window_box,at=at)

# Painter's list. base2_officer.png, 8:11, upright, no frame. Block 121.
# A stiff little officer seen three-quarter left against flat sea green. A broad black
# hat hides the eyes, with a tiny brass badge on the crown. Pale pointed face, dark
# brown high-collared coat, two rows of brass buttons and gold cuffs. Arms straight
# at his sides, coat ending just above the lower edge. No lettering.
