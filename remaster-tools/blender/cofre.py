"""Room 18, the treasure chamber. Bake with --sprite 137 for the separate lid."""
import math
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, box, lathe, paint, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from sewer_parts import barrel, corner, crystals, doorway, floor, low_wall, pillar_lamp, plinth, spikes, wall

WINDOW = (-344, -176, 256, 280)
a = options()
M.update(
    midnight=paint("midnight", "082E31", .32, .19, coat=.55),
    lining=paint("lining", "37454A", .73, bump=.45),
    gilt=paint("gilt", "FFCF78", .29, .52, bump=.14, coat=.25),
    silver=paint("silver", "C5E6E6", .27, .57, bump=.13),
    sea=paint("sea", "40C5C9", .24, .38, coat=.5),
    pewter=paint("pewter", "77716F", .37, .62),
    jade=paint("jade", "187E72", .24, .38, coat=.6))


def star(at, r, points=5, mat="gilt", inner=.42, phase=0):
    """Repousse star. at(u,v,depth) maps its plane onto the mounting surface."""
    def outline(scale, depth):
        pts = []
        for i in range(2*points):
            t = math.pi*i/points+phase
            q = scale*r*(inner if i%2 else 1)
            pts.append(at(q*math.sin(t), q*math.cos(t), depth))
        return pts
    solid("star", outline(1, -.005), outline(.91, .024), mat, bevel=0)


def shield():
    """98. A convex sea-green boss with a folded twelve-ray star."""
    def at(u, v, d):
        return 1+d, 6.32+2*v, 6.56-u
    def disc(r, depth):
        return [at(r*math.cos(k*math.tau/64), r*math.sin(k*math.tau/64), depth) for k in range(64)]
    solid("rim", disc(.98, -.015), disc(.977, .092), "forged", bevel=.018, carve=False)
    solid("bezel", disc(.946, .09), disc(.918, .13), "pewter", bevel=.009, carve=False)
    solid("shield", disc(.902, .12), disc(.83, .175), "midnight", bevel=.012, carve=False)
    for k in range(24):
        def ray(i, d):
            t = i*math.pi/12+.08
            r = .34 if i%2 else (.81 if i%4 == 0 else .7)
            return at(r*math.sin(t), r*math.cos(t), d)
        solid("ray", [at(0,0,.166),ray(k,.166),ray(k+1,.166)],
              [at(0,0,.316),ray(k,.195),ray(k+1,.195)], "sea" if k%2 else "silver", bevel=0)


def emblem():
    """7. Rolled S ribbon over an oval of blackened metal, with a green return."""
    def at(u, v, d):
        return 5.045+u, 7.02+2*v, 1+d
    def oval(r, d):
        return [at(.72*r*math.cos(k*math.tau/64), .88*r*math.sin(k*math.tau/64), d) for k in range(64)]
    solid("seal", oval(1,.0), oval(1,.057), "pewter", bevel=.012, carve=False)
    solid("ground", oval(.95,.054), oval(.93,.083), "iron", bevel=.011, carve=False)
    for sign in (-1, 1):
        def curl(u, v):
            t = .16+2.55*u
            r = 1-.34*v
            return at(sign*.63*r*math.cos(t), sign*(.17+.52*r*math.sin(t)), .1+.023*v)
        sheet("glint", curl, 30, 4, "jade" if sign == 1 else "forged", thick=.019)
    path = smooth_profile([(.68,.27),(.59,.68),(.29,.83),(-.32,.82),(-.69,.55),
                           (-.56,.26),(0,0),(.57,-.27),(.69,-.55),(.32,-.82),
                           (-.3,-.81),(-.6,-.63),(-.69,-.25)], 7)
    def ribbon(u, v):
        i = round(u*(len(path)-1))
        x, y = path[i]
        p, q = path[max(0,i-1)], path[min(len(path)-1,i+1)]
        t = math.atan2(q[1]-p[1], q[0]-p[0])
        w = (.035+.069*math.sin(math.pi*u))*(2*v-1)
        return at(x-w*math.sin(t), y+w*math.cos(t), .145+.047*math.sin(math.pi*v))
    sheet("scroll", ribbon, len(path)-1, 8, "pewter", thick=.035)


def votive(x, y, z):
    """123. Black saucer, puddled wax and a short exposed wick."""
    c = x+.5, z+.5
    def turn(name, profile, mat):
        lathe(name, c, [(r,y+h) for r,h in profile], mat, 40)
    turn("dish", [(0,0),(.32,0),(.47,.13),(.485,.18),(.46,.19),(.35,.105),(0,.084)], "iron")
    turn("wax", [(0,.085),(.18,.09),(.185,.16),(.148,.28),(.15,1.97),
                 (.17,2.095),(.154,2.15),(.1,2.085),(0,2.06)], "wax")
    for dx, dz, h in ((.14,.045,1.32),(.06,.14,1.74),(-.1,.11,1.52)):
        lathe("drip", (c[0]+dx,c[1]+dz), [(0,y+h),(.028,y+h+.06),(.02,y+2.09)], "wax", 12)
    rod("wick", (c[0],y+2.05,c[1]), (c[0]+.012,y+2.22,c[1]), .013, "iron")
    turn("flame", [(0,2.15),(.038,2.22),(.041,2.3),(0,2.56)], "flame")
    LAMPS.append(((c[0],y+2.36,c[1]), .067, .06))


# The box and the actor share the spring line of the lid.
X0, X1, Z0, Z1, RIM = 4.18, 5.87, 1.21, 2.85, 4.69


def casket():
    """174. Open down to its lining, with gilt shoes, hinge barrels and escutcheon."""
    box("bottom", X0,3,Z0, X1,3.18,Z1, "midnight", .018)
    box("lining", X0+.05,3.16,Z0+.05, X1-.05,3.23,Z1-.05, "lining", .014)
    for x in (X0,X1-.086):
        box("end", x,3.09,Z0, x+.086,RIM,Z1, "midnight", .011, carve=False)
        box("shoe", x-.01,3,Z0, x+.096,3.15,Z1, "gilt", .01, carve=False)
        for z in (Z0,Z1-.07):
            box("post", x-.02,3,z-.02, x+.106,RIM,z+.09, "gilt", .011, carve=False)
    for z in (Z0,Z1-.086):
        box("panel", X0+.08,3.09,z, X1-.08,RIM,z+.086, "midnight", .012, carve=False)
    for x in (4.49,5.55):
        rod("hinge", (x-.12,RIM-.04,Z0), (x+.12,RIM-.04,Z0), .043, "brass")
    for x, y, r in ((4.57,3.94,.235),(5.46,3.92,.26),(5.02,3.57,.14)):
        star(lambda u,v,d: (x+u,y+2*v,Z1+d), r)
    for z,r in ((1.73,.26),(2.44,.175)):
        star(lambda u,v,d: (X1+d,3.93+2*v,z-u), r)
    box("lock", 4.88,4.16,Z1, 5.16,RIM,Z1+.05, "gilt", .018, carve=False)
    rod("keyhole", (5.02,4.48,Z1+.046), (5.02,4.48,Z1+.064), .036, "iron")
    box("slot", 5.003,4.33,Z1+.05, 5.037,4.45,Z1+.063, "iron", 0)


def lid():
    """137. Elliptical vault, with stars following the curve of the leather."""
    cz, radius = (Z0+Z1)/2, (Z1-Z0)/2
    def arch(x, t, d=0):
        return x, RIM+(1.065+2*d)*math.sin(t), cz+(radius+d)*math.cos(t)
    def vault(left, right, d, mat):
        def end(x):
            return [arch(x, math.pi*i/48, d) for i in range(49)]
        solid("vault", end(left), end(right), mat, bevel=.006, carve=False)
    vault(X0,X1,0,"midnight")
    for x in (X0,X1-.16):
        sheet("strap", lambda u,v: arch(x+.16*u,math.pi*v,.027), 3, 48, "gilt", thick=.033)
    for z in (1.8,2.36):
        star(lambda u,v,d: (X1+d,RIM+.42+2*v,z-u), .164)
    for x,t,r in ((4.58,.69,.22),(5.39,1.31,.21),(5.46,.38,.14),(4.52,1.92,.16)):
        star(lambda u,v,d: arch(x+u,t+v/.71,d+.009), r)
    return (3088,1248,1488), (28,-20,117,39)


# The exposed end blocks support the tall returns at either end of the cut.
corner(0,0,1,11)
wall("x",1,0,1,11,[2,1,2,2,1])
corner(9,0,1,11,foot=True)
wall("z",0,1,1,11,[1,1,2,2,1,2,2,1])
corner(0,13,1,11,foot=True)
low_wall("x",1,13,1,[2,2,2,2])
low_wall("z",9,1,1,[2,1,2,1,1,2])
doorway(9,2,10,10)
for z in (1,2,4,5,6,8):
    spikes(9,4,z)
for x in (2,3,4,5,7):
    spikes(x,4,13)
for z in (10,13):
    votive(9,10,z)

floor(1,2,1,8,12,[(1,1,9,2),(1,2,2,13),(7,2,8,5),(3,5,7,6)])
plinth(3,2,1,4,3)
barrel(1,2,11)
crystals(1,2,3)
crystals(1,2,8,True,85)
shield()
emblem()
casket()
warm = len(LAMPS)
for x in (1,8):
    pillar_lamp(x,2,1)
bpy.context.view_layer.update()

key = light("SUN", "key", (13,30,17), "FFE9D2", 2.0, angle=math.radians(20))
aim(key, (8,9,4))
for i,(at,k,size) in enumerate(LAMPS):
    light("POINT", "lamp", at, "FFB060" if i < warm else "76E5F4", 125*k, shadow_soft_size=size)
fill("9CAAB8", .68)
if a.sprite is None:
    bake(a, WINDOW)
else:
    room = set(scene.objects)
    at, window = {137: lid}[a.sprite]()
    for o in room:
        o.visible_camera = False
    bake(a, window, at=at)

# Painter's list: none. Both wall ornaments and the gilt stars are reliefs.
