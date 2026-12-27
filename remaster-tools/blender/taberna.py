"""Room 3, the tavern. Bake the room or pass --sprite 104 or --sprite 147."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, frame, glow, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from stone_parts import (_arc, _slab, _sweep, checked_floor, display, potted_plant, post,
                         stone_corner, stone_wall)
from tavern_parts import railing, sofa, stair

WINDOW = (-744, -344, 504, 632)
a = options()
FLOOR = 4
M.update(poster=picture_material("poster", "taberna_poster.png", .74)
         if (TEX / "taberna_poster.png").is_file() else paint("poster", "10454A", .74),
         blind=paint("blind", "AB1917", .72, bump=.38),
         chalk=paint("tavern_tile", "9D99A2", .68, dirt=.22),
         pane=glow("pane", "506D71", .42),
         rail_steel=paint("rail_steel", "637984", .35, .29, coat=.22),
         rail_cast=paint("rail_cast", "645F6D", .39, .32, bump=.32, coat=.24),
         goblet=paint("goblet", "89949B", .17, .54, coat=.64),
         rattan=paint("rattan", "514758", .77, bump=.56),
         cork=paint("cork", "A77851", .84, bump=.8),
         drum=paint("drum", "897994", .29, .55, coat=.42),
         enamel=paint("enamel", "A4151B", .22, .27, coat=.72, dirt=.12),
         chrome=paint("chrome", "DAE1EC", .18, .77, coat=.64, dirt=.06),
         dial=paint("dial", "42878C", .16, .32, coat=.83),
         mint=glow("mint", "43DDD4", .85), ruby=glow("ruby", "FF4936", .95),
         amber=glow("amber", "FFD98F", 1.15))


# 3,26,29,31,32. Indices below are half-bricks from the grid origin.
def floor(x, z, end_x, end_z, y, dark):
    checked_floor(x, z, end_x, end_z, y, lambda i,j: dark(i+2*x, j+2*z))


def upper(i, j):
    return i == 2 or j == 2 or (j == 17 and i >= 8) or (i == 7 and j >= 18)


def lower(i, j):
    return (i == 2 or (j == 28 and i < 28) or (i == 28 and j < 28)
            or (j == 20 and i >= 28) or (i,j) in ((28,28),(29,29),(30,22)))


floor(1,1,20,9,14,upper)
floor(1,9,4,13,14,upper)
floor(1,14,20,30,4,lower)
floor(14,10,20,14,4,lower)
floor(16,7,18,9,4,lambda i,j: False)


def portal(x, z, base, spring):
    """Block 20 has a half-round rim flush with the two-cell opening.
    The same D section runs down the jambs to the low wall coping.
    """
    def section(t, h, radius=.5):
        # Recess the mortar from the flat intrados as well as the curved face.
        inner = 1 + (.5-radius)/2
        return [(x+(inner+radius*sin(a))*cos(t), h+2*(inner+radius*sin(a))*sin(t),
                 z-radius*cos(a)) for a in (pi*k/20 for k in range(21))]

    for t in (0,pi):
        _sweep("jamb_bed", [section(t,h,.47) for h in (base,spring)], "mortar", 0)
        for low in range(base,spring,2):
            high = min(low+2,spring)
            _sweep("jamb", [section(t,h) for h in (low+.025,high-.025)])
    _sweep("arch_bed", [section(pi*j/54,spring,.47) for j in range(55)], "mortar", 0)
    for i in range(9):
        _sweep("voussoir", [section(pi*(i+.034+.932*j/6)/9,spring) for j in range(7)])

    def fan(d):
        return [(x+cos(t),spring-.04+2*sin(t),z+d) for t in (pi*k/32 for k in range(33))]
    solid("head", fan(-.44), fan(.16), "limestone", bevel=.013, carve=False)
    rod("lintel", (x-1,spring,z+.25), (x+1,spring,z+.25), .052, "nickel")


# 1,2,4,5,7,28,33,34,38,39,41-43,59. Lower and upper returns.
for x,z,sx,sz,h in ((1,1,-1,-1,22),(1,30,-1,1,22),(20,1,1,-1,22),(20,30,1,1,6)):
    stone_corner(x,z,sx,sz,0,h)
stone_wall("x", .5, 1, 30, 3, 16, False)
for start,end in ((1,17),(19,21),(23,25),(27,30)):
    stone_wall("x", .5, start, end, 16, 20, False)
stone_wall("x", .5, 1, 30, 20, 22)
stone_wall("x", 20.5, 1, 2, 0, 16, False)
post("x", 20.5, 1.5, 16, 22, backing=-1)
stone_wall("x", 20.5, 10, 11, 0, 6, False)
stone_wall("x", 20.5, 2, 10, 0, 16)
stone_wall("x", 20.5, 11, 30, 0, 6)
post("x", 20.5, 10.5, 6, 16, backing=-1)
stone_wall("z", 30.5, 1, 2, 0, 6, False)
post("z", 30.5, 1.5, 6, 22, backing=-1)
for start,end in ((2,13),(15,20)):
    stone_wall("z", 30.5, start, end, 0, 6)
stone_wall("z", 30.5, 13, 15, 0, 3, False)
box("threshold", 13,3,30, 15,4,31, "reveal", .012, carve=False)
for h in (4,5):
    box("jamb_return", 12.96,h+.035,30, 13.01,h+.965,31, "limestone", .01, carve=False)
portal(14,30.5,6,11)

# 10-12,15-20,23,25,35,72. The two crenellated bays use the entrance arch.
stone_wall("z", .5, 1, 20, 13, 16, False)
for x,end in ((1,3),(9,12),(18,20)):
    stone_wall("z", .5, x, end, 16, 22)
for x in (3,9,12,18):
    post("z", .5, x, 18, 22)
for x in (6,15):
    for start in (x-3,x+1):
        stone_wall("z", .5, start, start+2, 16, 18)
    portal(x,.5,18,20)


def window(x):
    """72. A half-drawn roller blind, weighted hem and ring pull."""
    with frame(x, 16, 0):
        box("glass", 0, 0, .45, 2, 4, .49, "pane", 0)
        box("sill", 0, -.04, .42, 2, .09, 1.02, "worktop", .015, carve=False)
        for u in (0, 1.91):
            box("sash", u, .06, .46, u + .09, 4, .59, "violet", .012, carve=False)
            box("bracket", u, 3.52, .51, u + .09, 4, .86, "iron", .012, carve=False)
        box("rail", .08, .08, .48, 1.92, .19, .58, "nickel", .01, carve=False)
        rod("roller", (.04, 3.79, .71), (1.96, 3.79, .71), .105, "leather_red")
        sheet("blind", lambda u, v: (.06 + 1.88*u, 2.26 + 1.54*v,
                                      .606 + .009*sin(23*u + v)*((1-v)**2)), 36, 10, "blind", thick=.016)
        rod("hem", (.05, 2.26, .62), (1.95, 2.26, .62), .034, "leather_red")
        rod("pull", (1.08, 2.25, .63), (1.08, 1.28, .63), .014, "iron")
    ring("pull_ring", (x + 1.08, 17.18, .63), .068, .014, "nickel", (pi/2, 0, 0))


for x in (5,14):
    window(x)

# 103. Recessed cross lights on the long wall.
for z in (17,21,25):
    with frame(0,16,z,1,2,1):
        box("glass", 0,0,.44, 2,4,.48, "pane", 0)
        box("sill", 0,-.04,.42, 2,.08,1.01, "limestone", .014)
        for u in (0,.95,1.9):
            box("mullion", u,0,.48, u+.1,4,.57, "violet", .009, carve=False)
        for h in (.06,1.91,3.84):
            box("rail", 0,h,.48, 2,h+.16,.56, "violet", .009, carve=False)

# 69. Face +x, with the print just proud of the rough stone.
with frame(1.02,16,10,1,2):
    box("backing", 0,0,0, 2,4,.05, "reveal", .01, carve=False)
    for u in (0,1.94):
        box("trim", u,0,.045, u+.06,4,.095, "nickel", .009, carve=False)
    for h in (0,3.88):
        box("trim", .06,h,.045, 1.94,h+.12,.095, "nickel", .009, carve=False)
    sheet("print", lambda u,v: (.05+1.9*u,.1+3.8*v,.061), 1,1, "poster", thick=0)

# 83. Ticket office wall globe, turned towards +z.
def wall_globe():
    rod("case", (10.5,21,1), (10.5,21,1.25), .51, "petrol")
    rod("bead", (10.5,21,1.25), (10.5,21,1.29), .495, "nickel")

    def dome(u, v, r=.455):
        return 10.5+r*cos(v)*sin(u), 21+2*r*cos(v)*cos(u), 1.29+r*sin(v)

    glass = sheet("opal", lambda u,v: dome(2*pi*u,pi/2*v), 48,16, "opal", thick=0)
    glass.visible_shadow = False
    for k in range(8):
        for i in range(8):
            rod("rib", dome(k*pi/4,i*pi/16,.458), dome(k*pi/4,(i+1)*pi/16,.458), .008, "nickel")
    LAMPS.append(((10.5,21,1.98), .3, .3))


wall_globe()

# 1,38,58,153. The passage continues in shadow under the gallery.
for start,end,bottom in ((4,16,3),(16,18,12),(18,20,3)):
    stone_wall("z", 9.5, start, end, bottom, 13, False)
stone_wall("x", 15.5, 7, 9, 3, 12, False)
# Return the cut stones across the exposed mortar end of the left jamb.
for h in range(4,12,2):
    box("passage_return", 15.96,h+.04,9, 16.012,h+1.96,10, "limestone", .012, carve=False)
box("threshold", 16,3,9, 18,4,10, "reveal", .015, carve=False)
box("soffit", 16,11.98,9, 18,12.07,10, "reveal", .006, carve=False)
box("ledge_bed", 4,13,9.05, 20,13.95,9.95, "mortar", 0)
for x in range(4,20):
    box("ledge", x+.012,13,9, x+.988,14,10, "limestone", .016, carve=False)

# 70,74,123,145,147. Three cells clear between the two parapets.
steps, proxy = stair(4,14,10,10,3)
# Block 70 starts with a half-layer drop. Its tread tops run from 13.5
# down to 4, a quarter layer below the ramp midpoints. Keep the
# ramp at its original elevation in the depth pass.
for step in steps:
    step.location.z -= .125
    if step.name.startswith("riser"):
        step.data.materials[0] = M["chalk"]
steps.append(box("landing_riser", 3.95,13.43,10, 4,14,13, "chalk", .009, carve=False))
box("footing", 13,3,13, 14,4,14, "mortar", 0)
for start in range(1,14,2):
    top = 14-max(0,start-4)
    if start < 5:
        stone_wall("z", 13.5, start, start+2, 3, top-1, False)
    elif start < 13:
        stone_wall("z", 13.5, start, start+2, 3, top-2, False)
        stone_wall("z", 13.5, start, start+1, top-2, top-1, False)
    for x in range(start,min(14,start+2)):
        h = 14-max(0,x-4)
        box("coping", x+.012,h-1,13, x+.988,h,14, "limestone", .019)
railing(4,14,9,16,lamps=((0,7),(15,7)))
railing(1,14,13,3)
railing(4,14,13,10,drop=9,lamps=((0,7),(9,8)))
sofa(4,4,14)
for x,y,z in ((1,14,1),(1,4,14),(18,4,28)):
    potted_plant(x,y,z,x+z)


# 46-52. The ticket office stools also come on a taller swivel pedestal.
def stool(x, y, z, turn=None, tall=False):
    with frame(x, y, z, turn or 0):
        if tall:
            lathe("column", (.5,.5), [(0,0),(.19,.02),(.2,.14),(.16,.27),(.16,2.1),
                  (.21,2.22),(.27,2.43),(0,2.5)], "violet", 40)
            ring("footrest", (.5,1.16,.5), .414,.035, "nickel")
            for i in range(3):
                t = 2*pi*i/3
                rod("spoke", (.5,1.16,.5), (.5+.41*cos(t),1.16,.5+.41*sin(t)), .023, "nickel")
        else:
            for i in range(3):
                t = i*2*pi/3 + .28
                u, v = .5 + .39*cos(t), .5 + .39*sin(t)
                rod("leg", (u, .05, v), (.5 + .32*cos(t), 1.58, .5 + .32*sin(t)), .077, "nickel")
                rod("shoe", (u, 0, v), (u, .12, v), .08, "iron")
    with frame(x, y+int(tall), z, turn or 0):
        lathe("seat", (.5, .5), smooth_profile([(0, 1.39), (.41, 1.4), (.48, 1.53),
              (.47, 1.87), (.37, 1.97), (0, 2)], 4), "seat", 48)
        lathe("piping", (.5, .5), [(.48, 1.61), (.49, 1.66), (.48, 1.7)], "leather_red", 48)
        if turn is not None:
            for s in (-1, 1):
                rod("stay", (.5+s*.31, 1.43, .74), (.5+s*.36, 2.63, .86), .039, "nickel")

            def pad(u, v):
                t = (u-.5)*2.34
                return .5+.49*sin(t), 2.36+.57*v+.07*cos(t), .75+.14*cos(t)

            sheet("back", pad, 24, 6, "seat", thick=.12)
            for i in range(16):
                rod("welt", pad(i/16, 1), pad((i+1)/16, 1), .024, "leather_red")


for x,z,turn in ((14,23,3),(14,25,3),(16,18,1),(17,23,1),(17,25,1),(15,20,0),(13,18,None)):
    stool(x,4,z,turn)
for x,z,turn in ((5,6,0),(16,6,0),(11,3,1),(17,4,1),(9,2,None),(4,3,None),
                 (15,3,None),(6,4,None),(10,5,None)):
    stool(x,14,z,turn,True)
for x,z,turn in ((3,29,0),(7,20,1),(7,22,1),(7,24,None),(7,26,1)):
    stool(x,4,z,turn,True)


# 53-55. Foot rings and turned collars below the pale table tops.
for x,z in ((5,5),(10,4),(16,5)):
    lathe("pillar", (x,z), [(0,14),(.375,14),(.394,14.14),(.35,14.24),(.35,17.42),
          (.44,17.55),(.64,17.68),(0,17.7)], "violet")
    ring("footrest", (x,15.28,z), .61,.036, "nickel")
    for k in range(4):
        t = pi*k/2
        rod("support", (x,15.2,z), (x+.61*cos(t),15.28,z+.61*sin(t)), .025, "violet")
    lathe("edge", (x,z), [(0,17.63),(.94,17.63),(.99,17.7),(1,17.9),(0,17.9)], "violet")
    lathe("top", (x,z), [(.996,17.87),(1,17.95),(.97,18),(0,18)], "worktop")
for x,z,d in ((14,18,2),(15,23,3)):
    box("edge", x,6.65,z, x+2,6.92,z+d, "violet", .022, carve=False)
    box("top", x,6.89,z, x+2,7,z+d, "worktop", .017, carve=False)
    for v in (z+.18,z+d-.18):
        rod("brace", (x+.18,5.2,v), (x+1.82,5.2,v), .059, "violet")
        for u in (x+.18,x+1.82):
            lathe("leg", (u,v), [(.105,4),(.11,4.14),(.094,4.23),(.094,6.5),
                  (.119,6.61),(.12,6.71)], "violet", 32)
            ring("ferrule", (u,4.17,v), .098,.013, "nickel")

# 60-67. The same five counter layers, with a narrow waist between two returns.
def bar():
    for r,h,t,mat in ((.983,0,.22,"iron"),(.952,.21,2.46,"counter_metal"),(.964,2.65,.07,"nickel"),
                      (1,2.71,.12,"iron"),(.998,2.82,.18,"worktop")):
        path = (_arc(2,27,r,pi/2,1.5*pi) + [(6-r,27-r),(6-r,19+r)]
                + _arc(4,19,r,pi/2,1.5*pi) + _arc(5,19,r,1.5*pi,2*pi)
                + _arc(5,27,r,0,pi/2))
        _slab("counter", path, 4+h, t, mat)


bar()
display(5.5,7,19.5,red=True)
display(5.5,7,27.5)


def turn(name, x, z, profile, mat, base=7):
    lathe(name, (x,z), smooth_profile([(r,base+h) for r,h in profile],4), mat, 40)


# 79,81,82. Hollow cups and the flared necks of the blue decanters.
def cup(x, y, z):
    turn("cup", x,z, [(0,0),(.13,.01),(.12,.06),(.035,.13),(.028,.39),
         (.104,.52),(.137,.82),(.129,1.04),(.107,1.04),(.109,.76),(.077,.57),(0,.5)], "goblet", y)
    ring("lip", (x,y+1.04,z), .12,.012, "nickel")


for x,y,z in ((10.5,18,4.5),(5.5,7,24.5),(3.5,7,27.5)):
    cup(x-.12,y,z+.25)
    x, z = x+.1, z-.12
    turn("decanter", x,z, [(0,0),(.21,.02),(.25,.21),(.25,.94),(.21,1.24),
         (.105,1.54),(.11,1.89),(.18,2.21),(.16,2.27),(.12,2.23),(.07,1.95)], "rim", y)
    ring("lip", (x,y+2.23,z), .154,.024, "band")
    sheet("label", lambda u,v: (x+.254*cos(1.48*u),y+.38+.55*v,z+.254*sin(1.48*u)),
          20,3, "cork", thick=.006)
for x,z in ((15.5,19.5),(4.35,26.36),(4.47,27.02),(4.61,27.65)):
    cup(x,7,z)


# 85. Pressed violet drums, recessed heads with a bung and a buff ticket.
def barrel(x, z):
    turn("drum", x, z, [(0,0),(.49,.02),(.515,.21),(.504,.43),(.586,1.64),
                         (.564,2.64),(.515,3.35),(.57,3.6),(.56,3.77),(.505,3.84),
                         (.447,3.8),(.427,3.675),(0,3.67)], "drum", FLOOR)
    for h, r in ((4.14,.522), (7.68,.575)):
        lathe("rolled_edge", (x,z), [(r-.025,h-.083),(r,h-.033),(r,h+.05),(r-.025,h+.094)], "violet")
    lathe("head", (x,z), [(.433,7.69),(.427,7.714),(0,7.714)], "rattan")
    turn("bung", x-.23, z+.092, [(.129,0),(.135,.055),(.107,.121),(.068,.135),(0,.14)], "petrol", 7.71)
    box("slot", x-.29,7.84,z+.077, x-.17,7.855,z+.103, "iron", .003, carve=False)

    def ticket(u, v):
        return x+.009+.224*u+.063*v, 7.727+.021*v**6, z-.266+.393*v-.035*u
    sheet("ticket", ticket, 4, 10, "cork", thick=.006)



barrel(1.5,23.5)

# 86. Horizontal cask with a dished head, a painted ticket and a lever tap.
def keg():
    c = (1,8,22)
    for start,end,r,mat in ((0,.7,.95,"drum"),(.07,.14,.98,"violet"),(.61,.74,.98,"violet"),
                            (.73,.78,.92,"nickel"),(.77,.8,.82,"rattan")):
        rod("keg", (c[0]+start,8,22), (c[0]+end,8,22), r, mat)
    ring("chime", (1.76,8,22), .866,.061, "drum", (0,pi/2,0))
    sheet("ticket", lambda u,v: (1.812,8.15+.56*v+.13*u,22.43-.84*u+.08*v),
          6,4, "cork", thick=.006)
    rod("socket", (1.78,7.05,22), (1.92,7.05,22), .16, "iron")
    rod("tap", (1.9,7.05,22), (2.18,7.05,22), .085, "nickel")
    rod("spout", (2.15,7.09,22), (2.15,6.76,22), .078, "nickel")
    rod("valve", (2,7.05,22), (2,7.43,22), .035, "chrome")
    rod("lever", (2,7.43,21.8), (2,7.43,22.2), .052, "iron")


keg()


# 84. Rolled chrome, enamel and illuminated mouldings around a vaulted cabinet.
def jukebox():
    with frame(8,4,14):
        def crown(r, depth):
            return [(1-r,0,depth),(1+r,0,depth)] + [
                (1+r*cos(i*pi/48),4+2*r*sin(i*pi/48),depth) for i in range(49)]

        solid("cabinet", crown(.957,.055), crown(.957,.914), "enamel", bevel=.041, carve=False)
        box("plinth", .005,.02,.025, 1.995,.24,.975, "casting", .033, carve=False)
        box("kick", .035,.18,.04, 1.965,.26,.981, "chrome", .011, carve=False)
        for z,r,thick,mat in ((.17,.878,.122,"chrome"),(.47,.895,.096,"enamel"),
                              (.76,.85,.138,"dial"),(.89,.811,.045,"mint"),
                              (.948,.742,.025,"chrome")):
            for s in (-1,1):
                u = 1+s*r
                rod("pilaster", (u,.22,z), (u,4,z), thick, mat)
                for h in (.28,3.94):
                    rod("cuff", (u,h-.065,z), (u,h+.065,z), thick+.012, "chrome")
            ring("bow", (1,4,z), r,thick,mat,(pi/2,0,0),.5)

        def fan(z,r):
            return [(1+r*cos(t),4+2*r*sin(t),z) for t in (pi*i/40 for i in range(41))]
        solid("selector", fan(.911,.715), fan(.95,.715), "dial", bevel=.009, carve=False)
        ring("scale", (1,4,.956), .586,.024, "iron", (pi/2,0,0),.5)
        for i in range(19):
            t = (.05+.05*i)*pi
            def tick(r):
                return 1+r*cos(t), 4+2*r*sin(t), .963
            rod("mark", tick(.48 if i%3 else .4), tick(.55), .012, "amber" if i%3 else "ruby")
        rod("pointer", (1,4,.974), (1.26,4.72,.974), .021, "chrome")
        box("console", .26,3.68,.892, 1.74,4.04,.99, "violet", .022, carve=False)
        for i in range(12):
            u = .352+.11*i
            box("keycap", u,3.81,.983, u+.086,3.99,1, "cream" if i%4 else "ruby", .005, carve=False)
        for i in range(5):
            box("crest", .85+.06*i,5.63,.65, .905+.06*i,5.93-.035*abs(i-2),.923,
                "chrome", .015, carve=False)
        for r,z,mat in ((.597,.935,"iron"),(.55,.949,"chrome"),(.512,.959,"dial")):
            rod("speaker", (1,1.98,.91), (1,1.98,z), r, mat)
        for i in range(-5,6):
            w = (.49**2-(i*.085)**2)**.5
            rod("grille", (1-w,1.98+i*.17,.963), (1+w,1.98+i*.17,.963), .008, "rim")
        for u,h in ((.799,1.67),(1.15,1.95)):
            rod("note", (u,h,.966), (u,h,.995), .091, "iron")
            rod("stem", (u+.07,h,.975), (u+.07,h+.79,.975), .023, "iron")
        for h in (2.32,2.52):
            rod("beam", (.87,h,.975), (1.22,h+.28,.975), .031, "iron")
        box("coin_plate", .31,3.03,.91, .49,3.59,.945, "chrome", .012, carve=False)
        box("slot", .38,3.13,.944, .42,3.49,.959, "iron", .005, carve=False)
        rod("knob", (1.54,3.3,.91), (1.54,3.3,.992), .101, "chrome")
        for s in (-1,1):
            for i,mat in enumerate(("ruby","amber","mint","amber","ruby")):
                h = .71+i*.68
                rod("jewel", (1+s*.85,h,.87), (1+s*.85,h,.916), .039, mat)


jukebox()
bpy.context.view_layer.update()
key = light("SUN", "key", (13,30,17), "FFF4E8", 1.5, angle=radians(15))
aim(key, (10,9,3))
for at,k,size in LAMPS:
    light("POINT", "lamp", at, "FFD3A2", 92*k, shadow_soft_size=size)
# Soft reflected light inside the passage, aimed away from the bar floor.
bounce = light("AREA", "passage", (17.52,8.4,9.12), "E4DFDA", 6, size=1.6)
aim(bounce, (16,7.8,9.42))
fill("A9ABB2", .5)


def door_leaf():
    """104. Upholstery drawn into a staggered pattern of deep button tufts."""
    box("leaf", 16,4,9.34, 18,10.94,9.53, "iron", .025, carve=False)
    for x in (16,17.92):
        box("stile", x,4,9.52, x+.08,10.94,9.6, "casting", .013, carve=False)
    for h in (4,10.78):
        box("rail", 16.06,h,9.52, 17.94,h+.16,9.6, "casting", .013, carve=False)

    def quilt(u,v):
        x,y = 4*u,5*v
        puff = abs(sin(pi*(x+y))*sin(pi*(x-y)))**.44
        return 16.075+1.85*u, 4.14+6.66*v, 9.537+.109*puff

    sheet("quilt", quilt, 112,140, "seat", thick=.009)
    for j in range(1,10):
        for i in range(1,8):
            if (i+j)%2 == 0:
                x,h,z = quilt(i/8,j/10)
                rod("button", (x,h,z), (x,h,z+.033), .027, "leather_red")
    for h in (4.72,9.76):
        rod("hinge", (17.95,h,9.56), (17.95,h+.48,9.56), .046, "iron")
    for h,r in ((7.12,.113),(7.65,.116),(7.38,.085)):
        rod("escutcheon", (16.48,h,9.6), (16.48,h,9.675), r, "brass")
    rod("lock", (16.48,7.53,9.674), (16.48,7.53,9.69), .058, "iron")
    box("keyhole", 16.451,7.16,9.673, 16.509,7.53,9.692, "iron", .005, carve=False)
    return (8192,1024,4864), (152,138,213,274)


def cord():
    """147. Three twisted strands and black sockets at the bar entrance."""
    def point(u,phase,r):
        t = 14*pi*u+phase
        return 1.59+1.91*u, 5.61-.39*sin(pi*u)+2*r*cos(t), 18.49+r*sin(t)

    def strand(u,v,k):
        x,h,z = point(u,k*2*pi/3,.036)
        return x, h+.078*cos(2*pi*v), z-.039*sin(2*pi*v)

    for x in (1.59,3.5):
        rod("socket", (x-.063,5.61,18.49), (x+.063,5.61,18.49), .118, "iron")
    for k,mat in enumerate(("scarlet","paste","paste")):
        sheet("twist", lambda u,v: strand(u,v,k), 168,12,mat,thick=0)
    return (768,1504,9472), (-412,148,-349,189)


if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {104: door_leaf, 147: cord}[a.sprite]()
    for o in room:
        o.visible_camera = False
        if a.sprite == 104 and o.type != "LIGHT":
            o.hide_render = True
    for o in proxy:
        o.hide_render = True
    bake(a, window, at=at)

# Painter's list, upright, without the metal frame.
# taberna_poster.png 1:1 (69). Nearly black nightclub print. A low turquoise-lit
# performer in profile at lower left, a bright round highlight by the face,
# angular cyan instrument across the bottom and a tall teal silhouette at right.
# Leave the upper left in deep shadow. No legible lettering.
