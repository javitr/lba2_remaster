"""Tavern cellar (room 4). Run as for den.py, adding --sprite 107 for the movable crate."""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, Nodes, box, frame, lathe, paint, picture_material, rod, scene, sheet, smooth_profile, solid, wood
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from stone_parts import _sweep, display, shelf, stone_wall
from tavern_parts import railing, stair

WINDOW = (-416, -328, 744, 528)
a = options()


def flagstone():
    n = Nodes("cellar_flag")
    tone = n.new("ShaderNodeObjectInfo").outputs["Random"]
    colour = n.ramp(tone, (0,"999BA4"), (.19,"ABA7B1"), (.42,"A4A4A7"),
                    (.75,"B3B2B4"), (.9,"A1AAA6"), (1,"959D9D"))
    v = n.uv(1,1,"Object")
    grain = n.noise(v,24,5,.68)
    colour = n.mix(n.ramp(n.noise(v,4,5), (.3,.2), (.65,0)), colour, "615E66")
    return n.done(n.surface(colour, .8, n.bump(grain,.48,.022), spec=.16))


def drum_metal():
    # As on the pharmacy counter, a long soft reflection follows the curvature.
    n = Nodes("drum")
    normal = n.new("ShaderNodeSeparateXYZ")
    n.put(n.new("ShaderNodeNewGeometry").outputs["Normal"], normal.inputs[0])
    facing = n.math("ADD", n.math("MULTIPLY", .48, normal.outputs[0]),
                    n.math("MULTIPLY", -.877, normal.outputs[1]))
    colour = n.ramp(facing, (0,"625B6E"), (.72,"887E96"), (.91,"A099AE"),
                    (.975,"C5BAC5"), (.998,"F7EAE1"))
    return n.done(n.surface(colour, .24, metal=.48, coat=.5))


M.update(drum=drum_metal(), flagstone=flagstone(),
         rail_steel=paint("rail_steel", "637984", .35, .29, coat=.22),
         rail_cast=paint("rail_cast", "645F6D", .39, .32, bump=.32, coat=.24),
         rattan=paint("rattan", "514758", .77, bump=.56),
         cork=paint("cork", "A77851", .84, bump=.8),
         paper=paint("paper", "EDC587", .76, bump=.18),
         crate=wood("crate", "14242A", "284045", "445654"),
         batten=wood("batten", "0F2025", "20353A", "344D50"),
         strap=paint("strap", "23383D", .42, .62, bump=.24, dirt=.29),
         freight=picture_material("freight", "bodega_freight.png", .78)
         if (TEX / "bodega_freight.png").is_file() else paint("freight", "D6D1C9", .78))


# 1, 2, 33, 34, 38, 57, 96, 153. Square passage under a two-course lintel.
def flat_top(x, z, dx, dz, count):
    """The last course fills layer 20, including the square corner."""
    box("cap_bed", x+.04,20,z+.04, x+1+(count-1)*dx-.04,20.94,z+1+(count-1)*dz-.04, "mortar", 0)
    for i in range(count):
        u, v = x+i*dx, z+i*dz
        box("cap", u+.014,20.025,v+.014, u+.986,21,v+.986, "limestone", .016, carve=False)


flat_top(0,0,0,1,16)
flat_top(1,0,1,0,28)
flat_top(0,16,1,0,4)
stone_wall("x", .5, 0, 1, 10, 20, False)
stone_wall("x", .5, 1, 16, 10, 20, False)
stone_wall("z", 16.5, 0, 4, 1, 11, False)
for start in (0, 3):
    stone_wall("z", 16.5, start, start+1, 11, 19, False)
stone_wall("z", 16.5, 0, 4, 19, 20, False)
for h in range(1,20):
    box("passage_return", 3.96,h+.04,16, 4.012,h+.96,17, "limestone", .012, carve=False)
for h in range(11,19):
    for x in (1,3):
        box("jamb_return", x-.035,h+.04,16, x+.035,h+.96,17, "limestone", .012, carve=False)
box("threshold", 1,10.87,16, 3,11.01,17, "reveal", .012, carve=False)
stone_wall("z", .5, 1, 29, 17, 20, False)
for lo, hi in ((1,3), (6,10), (13,17), (20,29)):
    stone_wall("z", .5, lo, hi, 13, 17, False)
for lo, hi, bottom in ((1,4,10), (4,6,9), (6,22,6), (22,25,6), (25,29,6)):
    stone_wall("z", .5, lo, hi, bottom, 13, False)


# 28, 83. Two quarter cylinders turn the face of the wall into each recess.
def niche(x):
    box("niche_bed", x-.6,13,0, x+.6,17,.025, "mortar", 0)
    for h in range(13,17):
        box("niche_back", x-.58,h+.035,.015, x+.58,h+.965,.065, "reveal", .01, carve=False)
    for sign in (-1, 1):
        cx = x+sign*1.5
        def wedge(y, r):
            return [(cx,y,0)] + [(cx-sign*r*cos(i*pi/32),y,r*sin(i*pi/32)) for i in range(17)]
        solid("bed", wedge(13,.965), wedge(17,.965), "mortar", bevel=0)
        for h in range(13,17):
            solid("return", wedge(h+.045,1), wedge(h+.955,1), "limestone", bevel=.016, carve=False)
    box("sill", x-1.42,12.92,0, x+1.42,13.025,.99, "reveal", .012, carve=False)
    rod("case", (x,15,0), (x,15,.22), .5, "casting")
    rod("bead", (x,15,.21), (x,15,.26), .469, "nickel")

    def dome(t, v, r=.45):
        return x+r*cos(v)*sin(t), 15+2*r*cos(v)*cos(t), .26+r*sin(v)

    sheet("opal", lambda u,v: dome(2*pi*u,pi/2*v), 48,16, "opal", thick=0).visible_shadow = False
    for k in range(8):
        for i in range(8):
            rod("rib", dome(k*pi/4,i*pi/16,.454), dome(k*pi/4,(i+1)*pi/16,.454), .009, "nickel")
    LAMPS.append(((x,15,.92), .3, .3))


for x in (4.5,11.5,18.5):
    niche(x)


# 28, 30, 59. Stagger the joints in the circular courses beneath the opal caps.
def pillar(x, z, top):
    lathe("bed", (x,z), [(.958,1),(.958,top)], "mortar")
    for h in range(1,top):
        for k in range(8):
            def section(i):
                t = (k+.5*(h%2)+.024+.952*i/8)*pi/4
                return [(x+r*cos(t), y, z+r*sin(t)) for r,y in
                        ((.91,h+.04),(1,h+.04),(1,h+.96),(.91,h+.96))]
            _sweep("drum_stone", [section(i) for i in range(9)])
    lathe("bezel", (x,z), [(0,top-.08),(.98,top-.08),(1,top),(.99,top+.25),
                            (.94,top+.32),(0,top+.32)], "casting")
    y = top+.28
    lathe("dome", (x,z), [(.875*cos(i*pi/48),y+1.69*sin(i*pi/48)) for i in range(25)],
          "opal").visible_shadow = False
    for k in range(10):
        def rib(t):
            return x+.88*cos(t)*cos(k*pi/5), y+1.7*sin(t), z+.88*cos(t)*sin(k*pi/5)
        for j in range(12):
            rod("rib", rib(j*pi/24), rib((j+1)*pi/24), .016, "nickel")
    for t in (.42,.87):
        ring("latitude", (x,y+1.7*sin(t),z), .88*cos(t), .014, "nickel")
    LAMPS.append(((x,y+.77,z), .65, .82))


pillar(30,1,23)
pillar(14,13,11)
pillar(30,13,11)


# 2, 57, 58, 154. Full-cell flagstones. The crate at (21,8) straddles the pit.
def flags(x0, z0, x1, z1, y, ledge=False):
    inset = .04 if ledge else 0
    box("bedding", x0+inset,y-1,z0+inset, x1-inset,y-.055,z1-inset, "tile_joint", 0)
    for x in range(x0,x1):
        for z in range(z0,z1):
            box("flag", x+.018,y-(.97 if ledge else .22),z+.018, x+.982,y,z+.982,
                "limestone" if ledge else "flagstone", .016, carve=False)


flags(1,1,3,16,11)
flags(3,1,4,3,11)
flags(8,1,14,3,7)
flags(14,1,29,6,7)
flags(14,6,21,8,7)
flags(23,6,29,8,7)
flags(14,8,29,12,7)
stone_wall("z", 5.5, 21,23,3,6,False)
stone_wall("x", 20.5, 6,8,3,6,False)
box("pit_lining", 21,6,5.04, 23,6.94,5.99, "reveal", .01)
box("pit_lining", 20.04,6,6, 20.99,6.94,8, "reveal", .01)

# 70, 74, 75. Steps and their separate depth proxy, as in the tavern.
steps, proxy = stair(4,11,1,4,2)
# Block 70: eight treads from 10.5 to 7. Leave the depth ramp in place.
for step in steps:
    step.location.z -= .125
    if step.name.startswith("riser"):
        step.data.materials[0] = M["flagstone"]
steps.append(box("landing_riser", 3.95,10.43,1, 4,11,3, "flagstone", .009, carve=False))
stone_wall("x", 3.5, 4,16,1,10,False)
stone_wall("z", 3.5, 4,14,1,6,False)
stone_wall("z", 12.5, 15,29,1,6,False)
stone_wall("x", 29.5, 2,12,1,6,False)
for x in range(4,8):
    # A full stone covers both the exposed end and the top under the rail.
    stone_wall("z", 3.5, x,x+1,6,14-x,False)
    flags(x,3,x+1,4,15-x,True)
flags(3,3,4,16,11,True)
flags(8,3,14,4,7,True)
flags(15,12,29,13,7,True)
flags(29,2,30,12,7,True)

# 123, 124, 125, 128, 147. Round elbows meet the straight strips tangentially.
railing(3,11,4,12,turn=1)
railing(4,11,3,10,drop=4)
railing(14,7,4,8,turn=1)
railing(15,7,12,14)
railing(29,7,2,10,turn=1)
for x, y, sign in ((4,11,-1),(14,7,1)):
    def bend(t, r, h):
        return x+sign*r*sin(t), y+h, 4-r*cos(t)
    for h, thickness in ((0,.17),(2.78,.22)):
        _sweep("elbow", [[bend(i*pi/32,r,h+d) for r,d in
                           ((.35,0),(.65,0),(.65,thickness),(.35,thickness))]
                          for i in range(17)], "rail_steel", .016)
    for t in (pi/12,pi/4,5*pi/12):
        rod("baluster", bend(t,.5,.1), bend(t,.5,2.88), .065, "rail_cast")

# 76, 78, 88. The tavern's blue decanters, here without their cups.
display(27.5,7,1.5,red=True)
for y in (8,11,14,17):
    shelf(22,y,1,jars=False)
    for x in (22.5,23.5,24.5):
        with frame(x,y,1.5):
            lathe("decanter", (0,0), smooth_profile([(0,0),(.21,.02),(.25,.21),(.25,.94),
                  (.21,1.24),(.105,1.54),(.11,1.89),(.18,2.21),(.16,2.27),(.12,2.23),
                  (.07,1.95),(0,1.93)],4), "rim", 40)
            ring("lip", (0,2.23,0), .154,.024, "band")
            sheet("label", lambda u,v: (.254*sin(1.34*u-.67),.38+.51*v,.254*cos(1.34*u-.67)),
                  20,3, "paper", thick=.006)


# 85. Pressed violet drums with rolled rims, bung, ticket and side plug.
def barrel(x,z):
    with frame(x,7,z):
        lathe("drum", (0,0), smooth_profile([(0,0),(.49,.02),(.515,.21),(.504,.43),(.586,1.64),
              (.564,2.64),(.515,3.35),(.57,3.6),(.56,3.77),(.505,3.84),
              (.447,3.8),(.427,3.675),(0,3.67)],4), "drum", 40)
        for h, r in ((.14,.522), (3.68,.575)):
            lathe("rolled_edge", (0,0), [(r-.025,h-.083),(r,h-.033),(r,h+.05),(r-.025,h+.094)], "violet")
        lathe("head", (0,0), [(.433,3.69),(.427,3.714),(0,3.714)], "rattan")
        lathe("bung", (-.23,.092), [(.129,3.71),(.135,3.765),(.107,3.831),(.068,3.845),(0,3.85)], "petrol", 32)
        box("slot", -.29,3.84,.077, -.17,3.855,.103, "iron", .003, carve=False)
        rod("plug", (.55,1.7,-.05), (.61,1.7,-.05), .086, "petrol")
        sheet("ticket", lambda u,v: (.009+.224*u+.063*v,3.727+.021*v**6,-.266+.393*v-.035*u),
              4,10, "cork", thick=.006)


for x,z in ((20,1),(21,1),(19,4),(25,6),(16,8),(23,9),(15,11)):
    barrel(x+.5,z+.5)


# 101 and sprite 107. The loose boxes have a slightly larger silhouette and a freight slip.
def crate(x,y,z,marked=False):
    s = 1 if marked else .91
    h = 3.08 if marked else 3
    with frame(x,y,z):
        box("shadow", -.76*s,.08,-.76*s, .76*s,h-.21,.76*s, "batten", 0)
        for i in range(5):
            v = (-.8+.32*i)*s
            box("lid", -.794*s,h-.23,v+.006, .794*s,h-.12,v+.32*s-.006, "crate", .008, 0, carve=False)
    for turn in range(4):
        with frame(x,y,z,turn,0,0):
            def plank(name, u, low, v, end, high, back, mat, axis):
                box(name, u*s,low,v*s, end*s,high,back*s, mat, .011, axis, carve=False)
            for i in range(5):
                low = .05+(h-.19)*i/5
                plank("slat", -.794,low,.75, .794,low+(h-.19)/5-.016,.802, "crate", 0)
            for c in (-.545,.545):
                plank("brace", c-.102,0,.796, c+.102,h,.967, "batten", 2)
                plank("binding", c-.048,.014,.96, c+.048,h-.012,.98, "strap", 2)
                for level in (.24,h-.32):
                    rod("rivet", (c*s,level,.977*s), (c*s,level,.996*s), .032, "casting")
            # Four overhanging cleats, halved at the crossings.
            spans = ((-.95,-.647),(-.443,.443),(.647,.95)) if turn%2 else ((-.95,.95),)
            for lo,hi in spans:
                plank("cleat", lo,h-.132,.443, hi,h,.647, "batten", 0)
            plank("binding", -.96,h-.009,.497, .96,h+.015+.009*(turn%2),.593, "strap", 0)
            if marked and turn == 0:
                sheet("freight", lambda u,v: (-.392+.784*u,.54+.59*v-.025*u,.811+.006*v**4),
                      4,5, "freight", thick=.005)


for x,z in ((20,3),(18,5),(26,5),(17,7),(21,8),(24,8)):
    crate(x,7,z)


def loose_crate():
    at = (9656,1792,3512)
    crate(at[0]/512,at[1]/256,at[2]/512,True)
    return at, (243,135,334,225)


bpy.context.view_layer.update()
key = light("SUN", "key", (13,30,17), "FFF4E8", 1.5, angle=radians(15))
aim(key, (10,9,3))
for at, k, size in LAMPS:
    light("POINT", "lamp", at, "FFD3A2", 92*k, shadow_soft_size=size)
fill("A9ABB2", .5)

if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {107: loose_crate}[a.sprite]()
    for o in room:
        o.visible_camera = False
    for o in proxy:
        o.hide_render = True
    bake(a, window, at=at)

# Painter's list, upright, width:height.
# bodega_freight.png 8:3 (sprite 107) - warm grey-white paper, slightly worn corners,
# a single line of sparse, uneven dark brown shipping marks, heavier at the left,
# two thin upright strokes at the right. No border. The other tickets are plain.
