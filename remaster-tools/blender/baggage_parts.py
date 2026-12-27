"""Freight fittings in brick coordinates. Import after the stone interior kit."""
from math import cos, pi, sin

from stone_parts import _sweep
from house_kit import M, TEX, box, frame, lathe, paint, picture_material, rod, sheet, solid, wood


def print_stock(name, colour):
    file = "equipaje_" + name + ".png"
    return picture_material(name, file, .74) if (TEX / file).is_file() else paint(name, colour, .74)


M.update(kraft=paint("kraft", "86695A", .86, bump=.45), gum=paint("gum", "51473E", .46),
         shipping=print_stock("shipping", "AA7957"), monogram=picture_material("monogram", "carton_mark.png", .8),
         slat=wood("slat", "112328", "254044", "43605C"),
         batten=wood("batten", "0F2026", "19353A", "355257"),
         roller=paint("roller", "CEC7B9", .35, .29, dirt=.36),
         chassis=paint("chassis", "484350", .38, .52, bump=.28))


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


def conveyor(x, y, z, length, legs=(), turn=0, width=2):
    """116,131,122. Roller crowns at y+3. Legs are local cell indices (across, along)."""
    with frame(x, y, z, turn, width, length):
        for i, j in legs:
            lathe("pedestal", (i+.5, j+.5), [(0,0),(.39,0),(.4,.1),(.35,.17),
                  (.35,1.92),(.39,2),(.39,2.1),(0,2.1)], "violet", 40)
        for u in (0, width-.095):
            box("channel", u,2.01,0, u+.095,3,length, "chassis", .018, carve=False)
            box("lip", u,2,0, u+.095,2.1,length, "iron", .009, carve=False)
        for i in range(3*length):
            v = (i+.5)/3
            rod("axle", (-.012,2.65,v), (width+.012,2.65,v), .058, "iron")
            for end in (0, width):
                rod("pin", (end-.018,2.65,v), (end+.018,2.65,v), .026, "violet")
            # Alternating dark sleeves form a moving zigzag in the original.
            a, b = (.1,.1+width*.29) if i%3 == 2 else (width*.38,width*.71)
            for l, r, mat in ((.09,a,"roller"), (a,b,"violet"), (b,width-.09,"roller")):
                if r-l > .015:
                    rod("roller", (l,2.68,v), (r-.004,2.68,v), .157, mat)
        for v in (.04, length-.12):
            box("tie", .08,2,v, width-.08,2.19,v+.08, "chassis", .012, carve=False)


def crate(x, y, z, turn=0, size=2, height=3):
    """101. Recessed planks held by pairs of through battens on all four sides."""
    with frame(x, y, z, turn, size, size):
        s, h = size, height
        box("inside", .2,.04,.2, s-.2,h-.2,s-.2, "iron", .01, carve=False)
        for i in range(5):
            u = .15+i*(s-.3)/5
            box("lid", u,h-.26,.15, u+(s-.3)/5-.012,h-.15,s-.15, "slat", .009, 1)
        for swap in (False, True):
            def p(u, k, v):
                return (v,k,u) if swap else (u,k,v)
            for side in (-1, 1):
                edge = 0 if side < 0 else s-.15
                face = .15 if side < 0 else s-.235
                for i in range(4):
                    k = .04+i*(h-.2)/4
                    box("slat", *p(.15,k,face), *p(s-.15,k+(h-.2)/4-.024,face+.085),
                        "slat", .012, int(swap))
                for u in (.34,s-.52):
                    box("cleat", *p(u,0,edge), *p(u+.18,h,edge+.15), "batten", .016, 2)
                    for k in (.24,h-.39):
                        v = edge+.075+side*.075
                        rod("nail", p(u+.09,k,v), p(u+.09,k,v+side*.009), .027, "iron")
                v = .34 if side < 0 else s-.52
                box("lid_rail", *p(.15,h-.16,v), *p(s-.15,h-.012*int(swap),v+.18),
                    "batten", .012, int(swap))


def carton(x, y, z, turn=0, w=1, h=2, d=1):
    """157. Handling marks on both sides, paired B above them on the end."""
    with frame(x, y, z, turn, w, d):
        box("carton", .014,0,.014, w-.014,h-.045,d-.014, "kraft", .014, carve=False)
        for v in (.014,d/2+.009):
            box("flap", .014,h-.054,v, w-.014,h-.009,v+d/2-.024, "kraft", .006, carve=False)
        box("tape", .015,h-.01,.46*d, w-.015,h,.54*d, "gum", .002, carve=False)
        for u in (.19*w,.73*w):
            box("seal", u,h-.012,.39*d, u+.09*w,h+.004,.61*d, "gum", .003, carve=False)
        sheet("marks", lambda u,v: (.045*w+.91*w*u,.055*h+.28*h*v,d-.006),
              1,1,"shipping",thick=0)
        sheet("marks", lambda u,v: (w-.006,.055*h+.28*h*v,d*(.955-.91*u)),
              1,1,"shipping",thick=0)
        sheet("stamp", lambda u,v: (w-.006,.355*h+.6*h*v,d*(.85-.7*u)),
              1,1,"monogram",thick=0)


def floor_arrow(x, y, z, turn=0):
    """181. A three by two mosaic pointing along local +x. Replaces the floor."""
    with frame(x, y, z, turn, 3, 2):
        box("bedding", 0,-.5,0,3,-.035,2, "tile_joint", 0)
        for i in range(6):
            for j in range(4):
                u, v = i*.5, j*.5
                a, b, c, d = (u+.016,v+.016), (u+.484,v+.016), (u+.484,v+.484), (u+.016,v+.484)
                # Tip and swallowtail each split two tiles diagonally.
                if i >= 4 and j in (i-4,7-i):
                    parts = [([a,c,d],"jet"),([a,b,c],"chalk")] if j < 2 else [([a,b,d],"jet"),([b,c,d],"chalk")]
                elif i == 0 and j in (1,2):
                    parts = [([a,b,c],"jet"),([a,c,d],"chalk")] if j == 1 else [([b,c,d],"jet"),([a,b,d],"chalk")]
                else:
                    parts = [([a,b,c,d], "jet" if j in (1,2) and i < 5 else "chalk")]
                for points, mat in parts:
                    solid("arrow", *[[(p,k,q) for p,q in points] for k in (-.14,0)], mat,
                          bevel=.008, carve=False)
