"""Shop fittings for Desert Island. Positions are the low corner, or the pot centre."""
import math
import random
from contextlib import contextmanager

from mathutils import Matrix

from house_kit import M, Nodes, P, box, frame, lathe, paint, rod, scene, sheet, solid
from house_parts import ring
from desert_parts import band, mosaic, turn, urn


@contextmanager
def placement(x, y, z, facing, w, d, scale, origin=(0, 0, 0)):
    """Keep the original construction coordinates and scale about the placed foot."""
    u, h, v = origin
    dx, dz = ((u, v), (v, -u), (-u, -v), (-v, u))[facing % 4]
    if scale != 1:
        before = set(scene.objects)
    with frame(x-dx, y-h, z-dz, facing, w, d):
        yield
    if scale != 1:
        at = P(x, y, z)
        transform = Matrix.Translation(at) @ Matrix.Scale(scale, 4) @ Matrix.Translation(-at)
        for obj in set(scene.objects) - before:
            obj.data.transform(transform)


def diamonds():
    """White slip trailed over blue tiles before the last firing."""
    n = Nodes("faience")
    uv = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(), uv.inputs[0])
    m = n.math

    def stripe(op):
        t = m(op, uv.outputs[0], uv.outputs[1])
        return m("ABSOLUTE", m("SINE", m("MULTIPLY", t, math.pi / .32)))

    p, q = stripe("ADD"), stripe("SUBTRACT")
    seam = m("MINIMUM", p, q)
    c = n.ramp(seam, (0, "546D70"), (.06, "D4ECE3"), (.18, "B6D7CF"),
               (.22, "377F89"), (.85, "61A7AB"), (.97, "ACD3CA"))
    grain = n.noise(n.uv(), 38, 4)
    return n.done(n.surface(c, .29, n.bump(grain, .18, .008, n.bump(seam, .3, .012)), coat=.48))


M.update(faience=diamonds(), ink=paint("ink", "19353F", .42, coat=.25),
         till=paint("till", "329BA7", .28, .23, coat=.55),
         keycap=paint("keycap", "B22F25", .31, coat=.45),
         frond=paint("frond", "1B3A31", .46),
         new_leaf=paint("new_leaf", "2F5540", .46),
         rib=paint("rib", "617443", .51))


def column(x, z, ends, base=4, height=4):
    # 11. Seven repeats close the glaze pattern at the back of the shaft.
    band(x, base+height, z, 1, 1, ends=ends)
    x, z = x+.5, z+.5
    lathe("shaft", (x, z), [(.297, base+.36), (.29, base+height-.36)], "faience", 96, 7*.32)
    for y, sign in ((base, 1), (base+height, -1)):
        profile = [(0, 0), (.44, 0), (.48, .09), (.475, .23), (.42, .32),
                   (.35, .37), (.32, .48), (.29, .5), (0, .5)]
        if sign < 0:
            profile = [(r, -h) for r, h in reversed(profile)]
        turn("capital", x, y, z, profile, "bronze")
        for h, r in ((.14, .475), (.38, .346), (.47, .307)):
            ring("beading", (x, y+sign*h, z), r, .016, "gold")


def horseshoe(x, y, z, facing=0, scale=1):
    with placement(x, y, z, facing, 4, 1, scale, (8, 4, 12)):
        _horseshoe()


def _horseshoe():
    """7, 8, 9. Spring from the two jamb edges and return past a semicircle."""
    radius = 1.36
    start = -math.acos(1/radius)
    sweep = math.pi-2*start
    centre = 4-2.1*radius*math.sin(start)

    def arc(t, r=radius):
        angle = start+sweep*t
        return 10+r*math.cos(angle), centre+2.1*r*math.sin(angle)

    path = [(8, 4), (8, 9), (12, 9), (12, 4)] + [arc(i/112) for i in range(113)]
    solid("arch", [(x, y, 12) for x, y in path], [(x, y, 13) for x, y in path],
          "faience", bevel=.009, carve=False)
    mosaic(lambda u, v, h: (8-h, 4+2*v, 12+u), 1, 2.5)
    mosaic(lambda u, v, h: (12+h, 4+2*v, 12+u), 1, 2.5)

    def reveal(u, v, h):
        x, y = arc(u/6.25, radius-h)
        return x, y, 12+v

    mosaic(reveal, 6.25, 1, True)
    mosaic(lambda u, v, h: (8+u, 9+h, 12+v), 4, 1)
    for z in (11.99, 13.01):
        for x in (8, 11.91):
            box("quoin", x, 4, z-.025, x+.09, 9, z+.025, "slip", .008, carve=False)
        for x in (8, 11):
            box("spring", x, 4, z-.026, x+1, 4.17, z+.026, "slip", .008, carve=False)
        box("crown", 8, 8.86, z-.026, 12, 9, z+.026, "slip", .008, carve=False)

        def rim(u, v):
            x, y = arc(u, radius-.012+.15*v)
            return x, max(4, y), z+(.035 if z > 13 else -.035)*math.sin(math.pi*v)

        sheet("archivolt", rim, 112, 8, "ivory", thick=.018)


def palm(x, y, z, scale=1):
    with placement(x, y, z, 0, 0, 0, scale, (3.5, 1, 5.5)):
        _palm()


def _palm():
    """26. Folded fan blades on separate arching stems, all in one open urn."""
    urn(3.5, 1, 5.5)
    lathe("soil", (3.5, 5.5), [(.335, 2.91), (.16, 2.97), (0, 2.98)], "pitch")
    rng = random.Random(26)
    # Centre of each fan, reach, inclination and rotation of its pleated plane.
    fans = ((2.67, 6.17, 5.92, 1.02, .54, -.28),
            (3.38, 6.46, 5.02, .83, .67, .42),
            (4.22, 5.95, 4.75, .88, .9, -.32),
            (4.24, 4.27, 5.07, .85, .44, .7),
            (3.05, 3.58, 6.38, .68, 1.05, -.8),
            (3.77, 5.12, 5.88, .78, .82, .17),
            (4.35, 5.33, 5.22, .76, .97, .35))
    for i, (x, y, z, reach, tilt, spin) in enumerate(fans):
        reach, tilt, spin = 1.12*reach, -tilt, .45*spin  # broad fans that face the viewer
        last = (3.5+.09*math.cos(i), 2.9, 5.5+.09*math.sin(i))
        for j in range(1, 11):
            t = j/10
            pt = (3.5+(x-3.5)*t**1.5, 2.92+(y-2.92)*t+.36*math.sin(t*math.pi),
                  5.5+(z-5.5)*t**1.5)
            rod("stem", last, pt, .027-.012*t, "frond")
            last = pt
        for k in range(13):
            angle = math.tau*(k+rng.uniform(-.11, .11))/15-1.17
            length = reach*rng.uniform(.84, 1.08)
            bend = rng.uniform(.1, .26)
            twist = rng.uniform(-.05, .05)

            def blade(u, v):
                s = 2*v-1
                t = angle+twist*u+.142*s
                r = length*(.012+u*(1-.07*abs(s)**3*u**4))
                p, q = r*math.cos(t), r*math.sin(t)
                ridge = (.055*abs(s)-.018)*math.sin(math.pi*u)
                rise = q*math.sin(tilt)+bend*u*(1-u)-.14*u**3+ridge
                q *= math.cos(tilt)
                return (x+.707*(p*(math.cos(spin)+math.sin(spin))+q*(math.cos(spin)-math.sin(spin))),
                        y+2*rise,
                        z+.707*(p*(math.sin(spin)-math.cos(spin))+q*(math.cos(spin)+math.sin(spin))))

            sheet("fan", blade, 16, 6, "new_leaf" if rng.random() < .27 else "frond", thick=.006)
            sheet("vein", lambda u, v: blade(.93*u, .484+.032*v), 14, 1, "rib", thick=.009)


# 69, 70. Dark open shelves let into the two walls behind the clerk.
def shelves(x, y, z, h=3, facing=0, width=2):
    with frame(x, y, z, facing, width):
        _shelves(h, width)


def _shelves(h, width):
    box("lining", 0, 0, 0, width, h, .18, "door", .014)
    for x in (0, width-.08):
        box("cheek", x, 0, .15, x+.08, h, 1, "wood", .012, 2)
    for i in range(4):
        y = (h-.12)*i/3
        box("board", .07, y, .17, width-.07, y+.12, 1, "wood", .012, 0)
        box("lip", .07, y, .975, width-.07, y+.09, 1.008, "arm", .009, carve=False)
    box("coping", 0, h-.04, 0, width, h+.018, 1, "bronze", .009, carve=False)


def register(x, y, z, facing=0, scale=1):
    with placement(x, y, z, facing, 1, 1, scale):
        _register()


def _register():
    """71. The keys face the clerk, the customer's side shows the counting drums."""
    box("foot", .01, 0, .01, .99, .14, .99, "iron", .022, carve=False)
    profile = [(.04, .12), (.04, .61), (.14, .82), (.5, .99), (.54, 1.46),
               (.61, 1.68), (.72, 1.77), (.83, 1.73), (.94, 1.51), (.96, 1.23), (.96, .12)]
    solid("register", [(.04, y, z) for z, y in profile], [(.96, y, z) for z, y in profile],
          "till", bevel=.024, carve=False)
    rod("roller", (.025, 1.42, .74), (.975, 1.42, .74), .205, "iron")
    for x in (.12, .26, .4):
        rod("drum", (x, 1.42, .74), (x+.112, 1.42, .74), .224, "ink")
        for y, z in ((1.61, .948), (1.45, .965)):
            box("digit", x+.03, y, z, x+.076, y+.048, z+.009, "milk", .002, carve=False)
    sheet("receipt", lambda u, v: (.1+.4*u, 1.66+.32*v, .665-.12*v*v),
          2, 10, "paste", thick=.008)
    for i in range(6):
        x = .16+.133*i
        for j in range(3):
            y, z = .85+.053*j, .165+.112*j
            rod("button", (x, y-.05, z), (x, y+.083, z), .041,
                "keycap" if i == 5 else "ivory")
    box("drawer", .09, .22, .017, .91, .57, .055, "ink", .012, carve=False)
    rod("pull", (.34, .41, .016), (.66, .41, .016), .029, "gold")
    box("plate", .56, .28, .953, .9, .8, .97, "pewter", .01, carve=False)
    for x in (.6, .86):
        rod("rivet", (x, .68, .96), (x, .68, .985), .017, "iron")
