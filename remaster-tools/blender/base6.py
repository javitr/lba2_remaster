"""Room 54, lunar base dormitory and stores. Blender -- --out DIR [--sprite 211|236|237]."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, P, Nodes, add, frame, lathe, paint, rod, scene, sheet, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from base_parts import (CORNERS, arris, bead, bend, bulkhead, cap, crate, drum, hose, outcrop,
                        plate, post, prism, railing, tau, tile, tube, wall, window)

a = options()
WINDOW = (-728, 288, 592, 1496)


def ore(name, lilac, dark, shade=0):
    """Emerald rock in curling streaks, black in the clefts, with patches of the lilac stone. dark: how far down the lilac starts."""
    n = Nodes(name)
    v = n.uv(1,1,"Object")
    streak = n.noise(v,3.1,7,.66,1.9)
    c = n.ramp(streak,(.35,"01171A"),(.47,"06423F"),(.57,"0F6A5F"),(.7,"3A9F8B"))
    c = n.mix(n.ramp(n.noise(v,1.7,8,.7,2.3),(dark,0.),(dark+.13,lilac)),c,"A29CB0")
    c = n.mix(shade,c,"01171A")
    return n.done(n.surface(c,.6,n.bump(streak,.6,.05),spec=.25))


M.update(floor_ore=ore("floor_ore",.2,.62,.45), incline=ore("incline",.75,.5), basalt=ore("ore",.8,.52),
         vinyl=paint("vinyl","3FAE90",.32,bump=.13,coat=.55), welt=paint("welt","136958",.36),
         duck=paint("duck","23877B",.76,bump=.48), enamel=paint("enamel","88B6B8",.38,.2),
         yellow=paint("yellow","FFC45E",.36,.2,coat=.3),
         warning=paint("warning","BD9047",.63,.18,bump=.45,dirt=.62),
         beacon=paint("beacon","76221D",.29,.1,coat=.5),
         gunmetal=paint("gunmetal","394044",.35,.39,coat=.4))


# 60, 135. Preserve the bond under the furniture, including the half slabs by the mesh.
for y,z,left,right in ((8,18,30,39),(8,20,30,39),(8,22,30,39),(8,24,32,39),
                       (8,26,32,39),(8,28,36,39),(2,51,43,61),(2,53,39,61),
                       (2,55,35,61),(2,57,35,61)):
    plate("bed",left,y-1,z,right,y-.09,z+2,"joint",0)
    for x in range(left,right,2):
        if x+2 <= right:
            with frame(x,y-2,z):
                tile(0,0)
        else:
            plate("cut_tile",x+.032,y-.55,z+.032,right-.032,y,z+1.968,"paving",.016)

# 53. Straight edges where the excavated floor meets the concrete.
for x,z,u,v,y in ((30,24,32,25,8),(31,27,32,28,8),(31,28,36,30,8),(31,30,39,35,8),
                  (35,35,40,44,8),(35,50,40,53,2),(40,52,43,53,2),(32,53,39,55,2),
                  (31,55,35,59,2)):
    plate("ore",x,y-1,z,u,y,v,"floor_ore",0)

# 122-125. One continuous plane, y = 52 - z, including the depth pass.
solid("incline",[(35,8,44),(39,8,44),(39,2,50),(35,2,50)],
      [(35,7,44),(39,7,44),(39,1,50),(35,1,50)],"incline",bevel=0,carve=False)

# 54, 55, 58, 59, 64, 65, 67, 74, 75, 77, 102-107. High faces and their returns.
outcrop(30,27,9,7,16.95,54)
outcrop(34,36,8,7,16.95,55)
outcrop(34,50,3,1,11.3,56)
outcrop(30,55,5,1,11.0,57)
with frame(30,0,35,3,1,5):
    outcrop(0,0,5,7,15.6,58)
with frame(39,0,51,3,1,5):
    outcrop(0,0,5,1,10.9,59)
with frame(30,0,59,3,1,8):
    outcrop(0,0,8,0,4.92,60)
with frame(39,0,36,3,1,4):
    outcrop(0,0,4,7,11.85,61)


def ridge(x,z,length,foot,crest,seed):
    """Closed cross section over the cut edge. Break up both sides and the crown."""
    bm = bmesh.new()
    rows = []
    for i in range(length*16+1):
        s = z+i/16
        lo,hi = foot(s),crest(s)
        row = []
        for j in range(64):
            t = tau*j/64
            def rounded(v):
                return math.copysign(abs(v)**.42,v)
            u = rounded(math.cos(t))
            v = (1+rounded(math.sin(t)))/2
            y = lo+(hi-lo)*v
            broad = noise.noise(Vector((s*1.45,y*.47,seed+u)))
            cleft = noise.noise(Vector((s*4.7+y*.34,y*1.3,seed+u*2)))
            grit = noise.noise(Vector((s*11,y*3,seed+u*5)))
            relief = .22*broad+.16*cleft+.095*grit
            row.append(bm.verts.new(P(x+.5+u*(.46+relief),y+v**4*relief*2.1,s)))
        rows.append(row)
    for p,q in zip(rows,rows[1:]):
        for j in range(64):
            bm.faces.new((p[j-1],p[j],q[j],q[j-1]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    add("ridge",bm,"basalt")


ridge(34,44,6,lambda s:51-s,lambda s:61.1-s,63)
ridge(40,36,16,lambda s:7,lambda s:11.86,64)
ridge(39,44,6,lambda s:51-s,lambda s:9.1,65)
ridge(39,51,1,lambda s:1,lambda s:10.85,71)
ridge(33,52,2,lambda s:1,lambda s:11.1,66)
ridge(31,27,1,lambda s:7,lambda s:16.8,67)
ridge(31,55,1,lambda s:1,lambda s:10.9,68)
ridge(39,35,1,lambda s:7,lambda s:15.8,69)
ridge(35,36,1,lambda s:7,lambda s:16.8,70)

# 50, a small striped marker, stands behind the near bank: 1997 never shows it.

# Dormitory. 1-6, 15, 18, 19, 21, 69, 83, 86-88, 91-93, 115, 126.
wall("z",18,30,39,16,7)
wall("x",30,17,25,16,7)
for z in range(17,25,2):
    plate("coping",29,16,z+.01,30,17,z+1.99,"coping",.024)
for x in (30,31,33,35,37):
    plate("coping",x+.01,16,17,x+(1 if x==30 else 2)-.01,17,18,"coping",.024)
for z in (19,27):
    wall("x",40,z,z+6,9,6)
    with frame(40,9,z,1,6):
        railing(6,5.5)
        for u in (0,5.89):
            plate("stile",u,0,-.065,u+.11,6,.065,"alloy")
        for low,high in ((0,.45),(5,6)):
            plate("rail",0,low,-.072,6,high,.072,"coping")
for z in (17,25,33):
    h = 15 if z == 25 else 16
    wall("x",41,z,z+1.45,h,6)
    wall("z",z+2,39,40.45,h,6)
    arris(41,z+2,6,h)
    plate("core",39,6,z,40.1,h,z+1.1,"cast")
    cap(39,h,z,z!=25)
wall("x",32,25,27,16,7)
plate("pier",30,7,25,31.05,16,26.1,"cast")
wall("z",27,30,31,16,7)
cap(30,16,25,True)
bulkhead(30,21.5,12.85)

# The barred leaf slides between the two exposed one-brick jambs.
for x in (35,38):
    wall("z",36,x,x+1,16,8)
    wall("x",x+1,35,35.94,16,8,.18)
for x in (35,37):
    plate("lintel",x+.01,16,35,x+1.99,17,36,"coping",.025)

# Stores. 1-5, 15, 17-19, 69, 72, 79, 83, 89, 91, 92, 94, 112.
CORNERS.add((63,61))
wall("z",51,43,63,4)
wall("z",61,37,63,4)
wall("x",63,49,53,4)
wall("x",63,53,54,2)
wall("x",63,56,57,2)
wall("x",63,57,61,4)
arris(63,61,0,4)
for x in (43,49,55,61):
    post(x,49)
    if x < 61:
        cap(x+2,4,49)
        cap(x+4,4,49)
        window(x+2,50)
post(31,53,10,2)
for x in range(37,63,2):
    high = x in (37,43,49,55)
    if high:
        wall("x",x+2,59,60.45,6,4)
        wall("z",61,x,x+1.45,6,4)
        arris(x+2,61,4,6)
    if x != 61:
        cap(x,6 if high else 4,59,True)
for z in (51,57):
    cap(61,4,z,True)
for x,z,u,v in ((43,49,62,50),(37,59,62,60),(61,51,62,54),(61,56,62,59)):
    plate("backing",x,0,z,u,4,v,"cast",.01)
for z in (53,56):
    plate("tray",61,4,z,62,4.3,z+1,"cast")
    for x in (61,61.91):
        plate("lip",x,4.29,z,x+.09,5,z+1,"coping")

# The last tray follows the rounding of the wall below.
outer = [(61,59),(63,59)]+bend(62.45,60.45,.55,0,1,0)+[(61,61)]
inner = [(61.1,59.1),(62.9,59.1)]+bend(62.45,60.45,.45,0,1,0)+[(61.1,60.9)]
prism("tray",outer,4,4.3,"cast")
for i in range(len(outer)):
    prism("lip",[outer[i-1],outer[i],inner[i],inner[i-1]],4.29,5,"coping",.005)

# 8, 151, 158. Clip diagonal enamel strips to the plate before extrusion.
def stripes(w, h, pitch, slope, point):
    for k in range(-10,11,2):
        pts = [(0,0),(w,0),(w,h),(0,h)]
        for sign,edge in ((1,k*pitch),(-1,(k+1)*pitch)):
            cut = []
            for p,q in zip(pts,pts[1:]+pts[:1]):
                b,c = [sign*(v+slope*u-edge) for u,v in (p,q)]
                if b >= 0:
                    cut.append(p)
                if b*c < 0:
                    cut.append(tuple(i+(j-i)*b/(b-c) for i,j in zip(p,q)))
            pts = cut
        if len(pts) >= 3:
            solid("stripe",[point(u,v,0) for u,v in pts],[point(u,v,.005) for u,v in pts],
                  "warning",bevel=0,carve=False)

# 8, 18, 89, 158. Outside face, striped return and recessed runner.
plate("sill",61,0,54,62,2,56,"paving")
plate("threshold",62,0,54,63,2,56,"coping")
for z in (53,56):
    wall("z",z+1,62,63,10,2)
    plate("paint",62.94,2,z,63.01,10,z+1,"tyre")
    stripes(1,8,1.35,1.65,lambda u,v,d:(63.01+d,2+v,z+u))
plate("return",62,2,53.99,63,10,54.015,"tyre")
stripes(1,8,1.35,1.65,lambda u,v,d:(63-u,2+v,54.015+d))
for x in (62.39,62.61):
    rod("guide",(x,2,54.025),(x,10,54.025),.046,"alloy")
for z in (53,55):
    plate("lintel",62,10,z+.01,63,11,z+1.99,"coping",.024)

# 151. A rounded fluted nose, with the blue lip showing around the moving valve.
edge = [(31,56),(33,56)]+bend(32.54,57.54,.46,0,1)+[(31,58)]
prism("plinth",edge,2,4.23,"cast",.018)
prism("rim",edge,4.22,4.39,"mesh",.019)
plate("seat",31.24,4.38,56.24,32.76,4.54,57.76,"enamel",.035)
for turn in (0,1):
    with frame(31,2,56,turn,2,2):
        start = .46 if turn else 0
        plate("field",start,.01,1.975,start+1.54,2.2,2.01,"tyre")
        stripes(1.54,2.19,1.35,1.5 if not turn else -1.5,lambda u,v,d:(start+u,.01+v,2.01+d))

# 10. Caged twin warning lenses.
for x,y,z in ((30,17,25),(31,11,53)):
    plate("mount",x+.09,y-.73,z+.09,x+1.91,y+.01,z+1.91,"lid",.025)
    for u in (.54,1.46):
        bead((x+u,y+.12,z+1),.42,"beacon",.81)
    for turn in (0,1):
        with frame(x,y,z,turn,2,2):
            for i in range(4):
                b = .22+i*.52
                tube([(b,0,.05),(b,.52,.16),(b,.83,.44),(b,.83,1.56),(b,.52,1.84),(b,0,1.95)],.049,"black")
                for v in (.05,1.95):
                    bead((b,.03,v),.083,"alloy",.55)

# 129, 130. Pressed vinyl, a piping seam and glides under the legs.
def seat(x,z,turn):
    width = 1
    with frame(x,8,z,turn,width,1):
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


seat(36,18,0)
seat(30,22,1)

# 134. Only the two-by-two centre of the mess table survives here.
with frame(33,8,25):
    for u in (.09,1.91):
        for v in (.09,1.91):
            plate("leg",u-.06,0,v-.06,u+.06,2.87,v+.06,"alloy")
            plate("foot",u-.065,0,v-.065,u+.065,.1,v+.065,"tyre")
        plate("rail",u-.04,2.6,.09,u+.04,2.87,1.91,"black")
        plate("rail",.09,2.6,u-.04,1.91,2.87,u+.04,"alloy")
    plate("top",0,2.82,0,2,3,2,"enamel",.037)

# 140. Two slings, with a blanket rolled up at the head of each.
def bunk():
    with frame(30,8,18):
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


bunk()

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


trolley(50,51)
# 142, 156
for x in (53.5,56.5):
    drum(x,2,51.5)
crate(54,2,51)

# 138. Hanging cable, both brass ends free of the coil.
rod("hook",(32.5,8,55),(32.5,8,55.8),.07,"alloy")
for k in range(3):
    def loop(t):
        return 32.5+.48*math.sin(t),5.87+2.25*math.cos(t),55.27+.14*k+.09*math.sin(2*t)
    hose([loop(i*tau/32) for i in range(33)],.057,"tyre")
for s in (-1,1):
    tube([(32.5,8.1,55.52),(32.5+.42*s,7.8,55.54),(32.5+.64*s,6.83,55.54)],.06,"tyre")
    rod("ferrule",(32.5+.64*s,6.83,55.54),(32.5+.7*s,6.23,55.54),.047,"brass")

# 76. Wall-mounted pressure bottles, clips, valve and lever.
with frame(44,4,51):
    lathe("cylinder",(.5,.4),[(0,0),(.25,0),(.32,.09),(.32,2.49),(.29,2.7),(.2,2.87),
                             (.1,2.94),(.1,3.21),(0,3.21)],"yellow")
    for h in (.18,1.96):
        ring("strap",(.5,h,.4),.324,.035,"black")
        plate("clip",.22,h-.07,0,.78,h+.07,.25,"alloy")
    rod("valve",(.5,3,.4),(.5,3.42,.4),.115,"alloy")
    rod("lever",(.31,3.42,.46),(.73,3.6,.11),.063,"black")
    hose([(.38,3.28,.4),(.15,3.1,.42),(.1,1,.46),(.18,.53,.53)],.036,"tyre")


# Sprite 211. The square foot covers the seat but leaves the curved rim exposed.
def wheel():
    x,z = 32,57
    prism("foot",[(31.26,56.26),(32.74,56.26),(32.74,57.74),(31.26,57.74)],4.54,4.6,"enamel")
    lathe("boss",(x,z),[(0,4.6),(.82,4.6),(.75,4.67),(.47,4.73),(.23,4.89),
                        (.22,5.25),(.13,5.38),(0,5.38)],"blue_steel")
    ring("wheel",(x,5.19,z),1.01,.077,"black")
    for j in range(6):
        t = tau*j/6+.22
        p = x+math.cos(t),5.19,z+math.sin(t)
        rod("spoke",(x,5.12,z),p,.061,"black")
        bead(p,.105,"alloy")
    bead((x,5.19,z),.27,"gunmetal",.78)
    return (16640,1264,29440),(-641,967,-558,1021)


# Sprite 236. Cross straps on two planes with a single shared centre rivet.
def reinforced_leaf():
    with frame(62.43,2,54,1,2):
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
    return (32000,512,28159),(151,1248,210,1396)


# Sprite 237. The five bars leave clear holes through the upper half.
def cell_leaf():
    with frame(36.03,8,35.34):
        plate("leaf",0,.02,0,2,4.24,.17,"gunmetal",.045)
        plate("head",0,7.18,0,2,7.77,.17,"gunmetal",.055)
        for u in (0,1.79):
            plate("stile",u,4.14,0,u+.21,7.31,.17,"gunmetal",.032)
        for i in range(1,6):
            u = .21+1.58*i/6
            rod("bar",(u,4.19,.084),(u,7.23,.084),.051,"black")
        plate("sill",.2,4.17,.026,1.8,4.26,.17,"alloy")
        plate("recess",.19,.49,.167,1.81,3.91,.191,"black")
        plate("panel",.22,.54,.19,1.78,3.86,.215,"lid",.018)
        plate("lock",.23,3.15,.21,.38,3.75,.24,"black")
        rod("keyhole",(.305,3.52,.238),(.305,3.52,.25),.044,"tyre")
        for h in (1,5.75):
            rod("hinge",(1.96,h,.1),(1.96,h+.71,.1),.061,"black")
    return (18448,2048,18144),(10,617,69,766)


bpy.context.view_layer.update()
key = light("SUN","key",(52,38,38),"FBF1F4",1.75,angle=math.radians(21))
aim(key,(45,13,24))
for at,k,size in LAMPS:
    light("POINT","lamp",at,"FFAD53",125*k,shadow_soft_size=size)
fill("9FA2AE",.42)
if a.sprite is None:
    bake(a,WINDOW)
else:
    room = set(scene.objects)
    at,bounds = {211:wheel,236:reinforced_leaf,237:cell_leaf}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite in (236,237) and o.type != "LIGHT":
            o.hide_render = True
    bake(a,bounds,at=at)

# Painter's list: none. Safety bands, perforations and the door hardware are geometry.
