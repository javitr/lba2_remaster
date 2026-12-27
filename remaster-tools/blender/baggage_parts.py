"""Freight fittings in brick coordinates. Import after the stone interior kit."""
from house_kit import M, TEX, box, frame, lathe, paint, picture_material, rod, sheet, solid, wood


def print_stock(name, colour):
    file = "equipaje_" + name + ".png"
    return picture_material(name, file, .74) if (TEX / file).is_file() else paint(name, colour, .74)


M.update(kraft=paint("kraft", "AE815F", .86, bump=.45), gum=paint("gum", "938C6D", .46),
         shipping=print_stock("shipping", "AA7957"), monogram=print_stock("monogram", "946D56"),
         slat=wood("slat", "112328", "254044", "43605C"),
         batten=wood("batten", "0F2026", "19353A", "355257"),
         roller=paint("roller", "CEC7B9", .35, .29, dirt=.36),
         chassis=paint("chassis", "484350", .38, .52, bump=.28))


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
    """157. The shipping marks face +z and the paired B stamp faces +x."""
    with frame(x, y, z, turn, w, d):
        box("carton", .014,0,.014, w-.014,h-.045,d-.014, "kraft", .014, carve=False)
        for v in (.014,d/2+.009):
            box("flap", .014,h-.054,v, w-.014,h-.009,v+d/2-.024, "kraft", .006, carve=False)
        for u in (.19*w,.73*w):
            box("seal", u,h-.012,.39*d, u+.09*w,h,.61*d, "gum", .003, carve=False)
        sheet("marks", lambda u,v: (.045*w+.91*w*u,.12*h+.14*h*v,d-.011),
              1,1,"shipping",thick=0)
        sheet("stamp", lambda u,v: (w-.011,.14*h+.73*h*v,d*(.925-.85*u)),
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
