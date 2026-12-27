"""Stone stairs, cast railings and upholstered benches for the port interiors."""
from math import cos, pi, sin

from house_kit import M, box, frame, lathe, paint, rod, sheet, solid
from stone_parts import globe_lamp

M.update(seat=paint("seat", "98231F", .32, bump=.22, coat=.48),
         casting=paint("casting", "45404C", .34, .54, bump=.32, coat=.24))


def stair(x, y, z, run, width, turn=0):
    """Descend one layer per cell from y along local +x, width along +z.
    Return the visible half-cell steps and the lowered depth ramp for bake().
    """
    steps = []
    with frame(x, y, z, turn, run, width):
        for i in range(2*run):
            u, h = i/2, -i/2-.25
            steps.append(box("riser", u, h-.62, 0, u+.5, h-.18, width,
                             "reveal", .012, carve=False))
            steps.append(box("tread", u, h-.23, 0, min(run, u+.53), h, width,
                             "limestone", .016, carve=False))
            steps.append(box("nose", u+.465, h-.19, .01, min(run, u+.542), h-.08, width-.01,
                             "chalk", .009, carve=False))
        slope = [(0, -.45), (run, -run-.45), (run, -run-1), (0, -1)]
        ramp = solid("slope", *[[(u, h, v) for u, h in slope] for v in (0, width)],
                     "mortar", bevel=0)
    return steps, [ramp]


# A room can recolour the rails independently of lamp hardware and upholstery.
M.setdefault("rail_steel", M["petrol"])
M.setdefault("rail_cast", M["casting"])


def railing(x, y, z, length, drop=0, turn=0, lamps=()):
    """A one-cell strip along local +x. Drop one layer per cell after the
    first post for 'drop' cells. Lamps are (cell index, total height) pairs.
    The foot follows the ledges while the handrail follows the pitch.
    """
    with frame(x, y, z, turn, length, 1):
        for i in range(length):
            low = -min(i, drop)
            high = -min(max(0, i-1), drop)
            box("rail_foot", i, low, .35, i+1, low+.17, .65, "rail_steel", .018, carve=False)
            def end(u, h):
                return [(u, h+k, v) for k,v in ((2.78,.355),(2.78,.645),(3,.645),(3,.355))]
            solid("handrail", end(i, high), end(i+1, low), "rail_steel", bevel=.024, carve=False)
            for s in (1/6, .5, 5/6):
                top = high + (low-high)*s + 2.85
                c = (i+s, .5)
                lathe("baluster", c, [(.093,low+.1),(.1,low+.24),(.069,low+.34),
                      (.059,low+.51),(.072,low+.58),(.058,low+.66),(.055,top-.46),
                      (.075,top-.37),(.064,top-.29),(.098,top-.15),(.092,top)], "rail_cast", 20)
        for i, height in lamps:
            h = -min(i, drop)
            for k in (0, 2.8):
                box("cross", i+.35,h+k,.03, i+.65,h+k+.2,.97, "rail_steel", .015, carve=False)
            for v in (.18,.82):
                lathe("newel", (i+.5,v), [(.1,h+.14),(.112,h+.32),(.074,h+.44),
                      (.074,h+2.55),(.106,h+2.67),(.1,h+2.84)], "rail_cast", 24)
            # globe_lamp records its point light in world coordinates.
            u, v = ((i,0),(0,length-1-i),(length-1-i,0),(0,i))[turn % 4]
            with frame(0, 0, 0):
                globe_lamp(x+u, y+h+2.84, z+v, height-2.84)


def sofa(x, y, z, width=3, turn=0):
    """One cell deep, facing local +z, with a sprung seat and a separate back."""
    with frame(x, y, z, turn, width, 1):
        for u in (.38, width/2, width-.38):
            for v in (.2, .8):
                lathe("bench_leg", (u,v), [(.085,0),(.103,.09),(.084,.22),
                      (.068,1.27),(.106,1.39),(.103,1.53)], "violet", 24)
            rod("stay", (u,1.4,.2), (u,3.35,.105), .045, "nickel")

        def pad(back):
            def surface(u, v):
                t, p = 2*pi*u, pi*(v-.5) if back else pi*(.5-v)
                def soft(a):
                    return (-1 if a < 0 else 1)*abs(a)**.53
                r = soft(cos(p))
                a = width/2+(width/2-.017)*soft(cos(t))*r
                b = soft(sin(t))*r
                c = soft(sin(p))
                if back:
                    return a, 3.17+.59*b, .148+.12*c-.036*b
                tuck = .014*sin(43*a+2*b)*max(0, -c)*abs(b)**4
                return a, 1.72+.41*c+tuck, .54+(.448-tuck)*b
            sheet("backrest" if back else "seat_pad", surface, 96, 24, "seat", thick=0)
            for i in range(64):
                rod("welt", surface(i/64,.58), surface((i+1)/64,.58), .012, "leather_red")
        pad(False)
        pad(True)
