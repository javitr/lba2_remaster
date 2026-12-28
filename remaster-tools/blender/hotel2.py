"""Grand Hotel of Otringal, lobby and baths (81). Bake as for den.py."""
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import felt, M, TEX, Nodes, box, frame, glow, lathe, paint, rgb, rod, scene, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from otringal_parts import armchair, carpet, crest, materials, panel, return_edge, spindle, standard, stone, tree

WINDOW = (-896, -72, 1120, 1056)
a = options()
materials()


def mosaic(name, dark, light_colour):
    """Continuous courses across the two legs of the bath and around mitres."""
    n = Nodes(name)
    p = n.uv(1, 1, "Object")
    xyz = n.new("ShaderNodeSeparateXYZ")
    n.put(p, xyz.inputs[0])
    x, z = [n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", v), .5))
            for v in (xyz.outputs[0], xyz.outputs[1])]
    d = n.math("ADD", x, z)
    joint = n.math("MAXIMUM", x, z)
    mask = n.ramp(d, (0, .1), (.12, .8), (.17, .1), (.32, .15), (.38, 1), (.47, .83),
                  (.5, .04), (.55, .8), (.61, .22), (.87, .1), (1, .84))
    clay = n.mix(mask, dark, light_colour)
    glaze = n.mix(.24, clay, n.ramp(n.noise(p, 8, 5), (.31, dark), (.68, light_colour)))
    seam = n.ramp(joint, (.475, 0), (.495, 1))
    return n.done(n.surface(n.mix(seam, glaze, "243336"), .36,
                  n.bump(n.math("SUBTRACT", 1, seam), .48, .016, n.bump(mask, .28, .012)), coat=.24))


def water():
    """34. The bath is full to y = 6; the lozenges of its floor show faintly."""
    n = Nodes("bathwater")
    v = n.uv(1, 1, "Object")
    swell = n.noise(v, 1.7, 4, .56, .5)
    ripple = n.noise(v, 7, 4, .55, .4)
    c = n.ramp(n.mix(.55, swell, ripple), (.3, "2B464C"), (.5, "4F6D70"), (.68, "7C8E88"))
    body = n.surface(c, .16, n.bump(ripple, .3, .03, n.bump(swell, .4, .08)), coat=.4)
    both = n.new("ShaderNodeMixShader")
    both.inputs[0].default_value = .56
    n.put(n.new("ShaderNodeBsdfTransparent").outputs[0], both.inputs[1])
    n.put(body, both.inputs[2])
    return n.done(both.outputs[0])


def ornament(name, file):
    """Black inlay on the wall's own marble, so that its edges do not show."""
    n = Nodes(name)
    mask = n.new("ShaderNodeTexImage")
    mask.image = bpy.data.images.load(str(TEX / file), check_existing=True)
    n.put(n.uv(), mask.inputs[0])
    clear = n.new("ShaderNodeBsdfTransparent")
    both = n.new("ShaderNodeMixShader")
    n.put(n.ramp(mask.outputs[0], (.35, "000000"), (.65, "FFFFFF")), both.inputs[0])
    n.put(n.surface(rgb("241F20"), .5, spec=.3), both.inputs[1])
    n.put(clear.outputs[0], both.inputs[2])
    return n.done(both.outputs[0])


M.update(pile=felt("pile", "68412D", "996545", .2), sill=felt("sill", "4A2E1C", "70472B", .2), water=water(),
         tile=mosaic("tile", "35535C", "83A7A7"), coping=mosaic("coping", "0F1719", "2D464B"),
         frieze=paint("frieze", "466C75", .5, .2, bump=.3, dirt=.4),
         ink=paint("ink", "130F13", .42, coat=.2), salmon=paint("salmon", "D6A181", .31, .36),
         azure=paint("azure", "6FB4CE", .43, coat=.28), claret=paint("claret", "A52C20", .74),
         red=glow("red", "F82110", .72), blue=paint("blue", "066B90", .2, coat=.6),
         ruby=paint("ruby", "AD1512", .21, coat=.55), flask=paint("flask", "929184", .23, .47, coat=.6),
         towel=paint("towel", "E7B598", .84, bump=.55), oak=paint("oak", "C08D55", .49),
         pane=glow("pane", "74949C", .44))
for name in ("plume", "sprout", "scroll", "wave"):
    file = f"hotel2_{name}.png"
    M[name] = ornament(name, file) if (TEX / file).is_file() else paint(name, "65878E")


def turn(name, x, y, z, profile, mat, steps=40):
    lathe(name, (x, z), [(r, y+h) for r, h in smooth_profile(profile, 4)], mat, steps)


def bead(x, y, z, r, mat, flat=1):
    lathe("bead", (x, z), [(r*sin(i*pi/16), y-2*r*flat*cos(i*pi/16)) for i in range(17)], mat, 24)


# 24-26, 37, 88, 89, 98. Rectangles meet at grid lines. The darker patches
# beneath seats in the old carpet are shadows, supplied here by the furniture.
def terrace(x, z, w, d):
    box("foundation", x, 7.98, z, x+w, 11.84, z+d, "basalt", .006, carve=False)
    carpet(x, 12, z, w, d)


for rect in ((27, 4, 21, 5), (27, 9, 7, 1), (17, 10, 17, 2), (17, 12, 15, 5),
             (13, 17, 19, 3), (13, 20, 10, 10), (7, 30, 16, 12)):
    terrace(*rect)
for x, z, w, d in ((18, 9, 4, 1), (16, 11, 1, 4), *((x, 3, 2, 1) for x in (31, 37, 43))):
    carpet(x, 12, z, w, d, "sill")
for x, z, w, d in ((34, 9, 14, 3), (32, 12, 16, 3), (32, 15, 5, 5), (23, 20, 14, 7),
                   (23, 27, 8, 12), (46, 15, 2, 24), (23, 39, 25, 3)):
    carpet(x, 8, z, w, d)

# 32-34, 38. The dither of 34 tints the lozenges of 38. Keep the floor at 2.
for x, z, w, d in ((37, 15, 9, 12), (31, 27, 15, 12)):
    box("bath", x, 1, z, x+w, 2, z+d, "tile", .004, carve=False)
    sheet("water", lambda u, v: (x+w*u, 6, z+d*(1-v)), 1, 1, "water", thick=0)
for side, c, lo, hi in (("x", 37, 15, 27), ("z", 15, 37, 46), ("x", 31, 27, 39), ("z", 27, 31, 37)):
    stone(side, c-.015, lo, hi, 2, 7.82)
    before = set(scene.objects)
    panel(side, c, lo, hi, 2)
    # Omit the bedroom's upper marble course above the lip of the bath.
    for obj in set(scene.objects) - before:
        if obj.name.startswith("wall_marble"):
            obj.hide_render = True
stone("x", 47, 15, 39, 2, 7.83, "dado")
stone("z", 40, 31, 46, 2, 7.83, "dado")

# 27, 35-36. Two coved bands around the exposed edges of the terrace.
def fascia(side, c, lo, hi, base=8, height=4):
    with frame(c-1, base, lo, 1, hi-lo) if side == "x" else frame(lo, base, c-1):
        for h, thickness, mat, lip in ((0, .8, "band", .012), (.16, .08, "fret", .026),
                                      (.67, .1, "fret", .032), (.81, .11, "band", .035),
                                      (height-.92, .74, "band", .014), (height-.33, .09, "fret", .032),
                                      (height-.21, .08, "slate", .023)):
            if h >= 0:
                box("string", 0, h, .95, hi-lo, h+thickness, 1+lip, mat, .006, carve=False)


for edge in (("z", 9, 34, 48), ("z", 12, 32, 34), ("x", 32, 12, 20),
             ("z", 20, 23, 32), ("x", 23, 20, 42)):
    fascia(*edge)

# 41, 87. As in house.py, use the continuous collision slope for depth.
steps, proxy = [], []
for x, z, width, rotation in ((32, 12, 2, 0), (23, 34, 4, 1)):
    with frame(x, 0, z, rotation, width, 4):
        for i in range(8):
            h, s = 11.75-i*.5, i*.5
            steps.append(box("runner", 0, h-.14, s, width, h, s+.5, "pile", .013, carve=False))
            steps.append(box("nose", 0, h-.21, s, width, h-.13, s+.51, "band", .009, carve=False))
            steps.append(box("rise", 0, 7.99, s, width, h-.2, s+.475, "sill", .006, carve=False))
        proxy.append(solid("slope", *[[(u, 11.55, 0), (u, 7.55, 4), (u, 7, 4), (u, 11, 0)]
                                     for u in (0, width)], "slate", bevel=0))


# 1-4, 7, 11-19, 22, 71-72. The two open passages meet at a barley-sugar post.
def mural(side, c, lo, hi, bottom, top, mat, flip=False):
    def at(u, v):
        s, h = lo+(hi-lo)*(1-u if flip else u), bottom+(top-bottom)*v
        return (c+.006, h, s) if side == "x" else (s, h, c+.006)
    sheet(mat, at, 1, 1, mat, thick=0)


for side, c, lo, hi in (("x", 27, 5, 9), ("z", 10, 22, 26), ("z", 17, 12, 16),
                        ("x", 17, 15, 16), ("x", 17, 10, 11), ("z", 10, 17, 18)):
    stone(side, c, lo, hi, 12, 14)
    stone(side, c, lo, hi, 14, 24, "marble")
stone("x", 27, 3, 5, 12, 24)
mural("x", 27, 5, 9, 14, 17, "wave", True)
for side, c, lo, hi in (("x", 17, 11, 15), ("z", 10, 18, 22)):
    stone(side, c, lo, hi, 21, 24, "marble")
    for i in (lo, lo+2):
        mural(side, c, i, i+2, 22, 24, "scroll", side == "x")
    for i in (lo, hi-.075):
        stone(side, c, i, i+.075, 12, 21, "band")
for side, c, lo, flip in (("z", 10, 22, False), ("z", 10, 25, True), ("z", 17, 13, False),
                           ("z", 17, 15, True), ("x", 17, 15, False)):
    mural(side, c, lo, lo+1, 14, 24, "plume", flip)

for x, z in ((26, 9), (17, 10), (16, 16)):
    stone("x", x+1, z, z+1, 12, 14)
    for h in (14, 23):
        box("capital", x, h, z, x+1, h+1, z+1, "jet", .035)
    for k in range(4):
        def twist(u, v):
            t = (k+u)*pi/2+v*1.35*tau
            r = .45+.075*sin(pi*u)
            return x+.5+r*cos(t), 14.45+9.1*v, z+.5+r*sin(t)
        sheet("twist", twist, 10, 88, "wood", 1, 6, .035)

stone("z", 4, 27, 48, 21, 24, "marble")
for start, end in ((27, 30), (34, 36), (40, 42), (46, 48)):
    stone("z", 4, start, end, 12, 14)
    stone("z", 4, start, end, 14, 21, "marble")
    mural("z", 4, end-2, end, 14, 22, "sprout", end == 48)
for x in (31, 37, 43):
    stone("z", 4, x-1, x, 12, 20)
    stone("z", 4, x+2, x+3, 12, 20)
    stone("z", 4, x-1, x+3, 20, 21)
    for s in (x, x+2):
        rod("reveal", (s, 12, 3.38), (s, 20, 3.38), .028, "band")
for x in (28, 31, 34, 37, 40, 43, 46):
    mural("z", 4, x, x+2, 22, 24, "scroll")

# 31, 46, 85-86. Deep bottle niches and double lights in oak frames.
stone("x", 12, 17, 29, 12, 21, "marble")
stone("x", 13, 17, 29, 12, 14)
stone("x", 13, 17, 29, 21, 24)
stone("z", 30, 7, 13, 12, 24)
stone("x", 7, 30, 42, 12, 24)
for z in (17, 21, 25):
    stone("x", 13, z, z+1, 14, 21)
    stone("x", 13, z+1, z+4, 14, 15, "ink")
    box("shelf_edge", 13, 14.85, z+1, 13.04, 15, z+4, "salmon", .012)
    for k, (r, h) in enumerate(((.31, 2.45), (.13, 1.75), (.19, 3.56), (.32, 2.93), (.21, 2.18))):
        u = z+1.39+.55*(4-k if z == 21 else k)
        x = 12.52+.09*cos(k*4)
        turn("decanter", x, 15, u, [(0, 0), (r*.68, .01), (r, .51), (r*.76, h*.41),
             (.069, h*.68), (.057, h-.12), (.079, h-.06), (.079, h)], "flask")
        rod("stopper", (x, 15+h, u), (x, 15.15+h, u), .076, "ruby")
for z in (31, 34, 37, 40):
    box("glass", 7, 15, z, 7.014, 21, z+2, "pane", 0)
    for s in (z+.09, z+1.91):
        box("stile", 7, 15, s-.09, 7.11, 21, s+.09, "wood", .014, 2)
        for h in (15.22, 18, 20.78):
            rod("pin", (7.1, h, s), (7.13, h, s), .048, "brass")
    for h in (15.13, 18, 20.87):
        box("rail", 7, h-.13, z+.16, 7.095, h+.13, z+1.84, "wood", .014)
        rod("beading", (7.1, h+.1, z+.16), (7.1, h+.1, z+1.84), .018, "brass")

# 35-40. Tile caps with a fine, dark lip and a pierced diamond frieze.
for side, c, lo, hi in (("z", 4, 26, 49), ("x", 27, 4, 10), ("z", 10, 17, 26),
                        ("z", 11, 16, 18), ("x", 17, 11, 16), ("z", 17, 12, 17),
                        ("x", 13, 17, 29), ("z", 30, 6, 13), ("x", 7, 30, 43)):
    stone(side, c, lo, hi, 24, 24.79, "band")
    stone(side, c, lo, hi, 24.79, 25, "coping")
    if c in (7, 13, 30):
        with frame(c, 0, lo, 1, hi-lo) if side == "x" else frame(lo, 0, c):
            for h in (14, 21, 23.88):
                box("filet", 0, h, 0, hi-lo, h+.13, .065, "band", .009, carve=False)
            box("frieze", 0, 21.16, 0, hi-lo, 23.86, .012, "frieze", 0)
            for i in range(hi-lo):
                for sign in (-1, 1):
                    for j in range(4):
                        s = i+.5+sign*j*.11
                        rod("fan", (s, 21.38+j*.25, .038), (i+.5+sign*.46, 22.5+j*.25, .038), .024, "fret")
                    rod("chevron", (i+.5, 23.63, .04), (i+.46*sign+.5, 22.5, .04), .038, "fret")

# 47-54. Both broken lips are visible over the flat slate cut.
def parapet(side, c, start, stop, high):
    # Separate two-layer ashlar courses below the chipped cut.
    for y in range(4, high, 2):
        u = start
        while u < stop:
            end = min(stop, int(u)+1)
            stone(side, c, u, end, y, min(y+2, high-.07))
            u = end
    stone(side, c, start, stop, high-.07, high, "slate")
    fascia(side, c, start, stop, 8, 4 if high >= 14 else 0)
    if high < 24:
        for face, direction in ((c, -1), (c-1, 1)):
            path = [(start+i/4, .58+.25*sin(2.42*i+direction)+.15*cos(1.7*i))
                    for i in range(round(4*(stop-start))+1)]
            crest(side, face, high, path, direction)


for side, c, start, p, q, stop, h in (("z", 43, 6, 7.5, 25.5, 47, 14),
                                      ("x", 49, 3, 4.5, 11.5, 41, 15)):
    parapet(side, c, start, p, 25)
    parapet(side, c, p, q, h)
    parapet(side, c, q, stop, 9)
    return_edge(side, c, p, h, 25, 1)
    return_edge(side, c, q, 9, h, 1)
box("corner", 47, 4, 41, 49, 8, 43, "basalt", .012, carve=False)


# 43, 59, 74, 83. One family of stepped opal shades in three sizes.
def opaline(x, y, z, scale):
    def globe(points, mat):
        turn("globe", x, y, z, [(scale*r, scale*h) for r, h in points], mat)

    globe([(0, 0), (.35, .02), (.54, .52), (.46, .96), (.26, 1.3), (.16, 2.74), (0, 2.82)], "opal")
    for h, r in ((.74, .56), (1.55, 1), (2.42, .8), (3.2, .56)):
        globe([(.12, h-.62), (r*.5, h-.56), (r*.86, h-.34), (r, h-.06), (r*.985, h), (r*.93, h-.03),
               (r*.7, h-.2), (.12, h-.3)], "bone")
        ring("light_band", (x, y+scale*(h-.02), z), scale*r*.97, scale*.03, "opal")
    bead(x, y+scale*3.3, z, scale*.096, "pewter")
    LAMPS.append(((x+.51*scale, y+scale*1.1, z+.51*scale), scale*1.12, scale*.52))


for x, z in ((35, 11), (47, 11), (24, 21), (33, 21), (23, 31), (24, 41), (48, 42)):
    box("pier", x-1, 8, z-1, x+1, 11.96, z+1, "basalt", .019, carve=False)
    for side, c, u in (("x", x+1, z), ("z", z+1, x)):
        fascia(side, c, u-1, u+1)
    for h, r, mat in ((11.9, .99, "salmon"), (12, .98, "jet"), (12.18, .92, "ebony")):
        box("base", x-r, h, z-r, x+r, h+.12, z+r, mat, .016, carve=False)
    def square(r, y):
        return [(x+i*r, y, z+j*r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    solid("pyramid", square(.92, 12.3), square(.32, 13.95), "ebony", bevel=.035, carve=False)
    for p, q in zip(square(.91, 12.3), square(.32, 13.95)):
        rod("rib", p, q, .034, "pewter")
    opaline(x, 13.75, z, 1)
for x, z in ((22.5, 10.5), (17.5, 15.5), (12.5, 30.5)):
    standard(x, 12, z)
for x, z, dx, dz in ([(13, z+.5, .52, 0) for z in (17, 21, 25, 29)] +
                      [(x+.5, 4, 0, .48) for x in (33, 39, 45)]):
    rod("rose", (x, 18.88, z), (x+.18*dx, 18.88, z+.18*dz), .24, "brass")
    rod("bracket", (x, 18.88, z), (x+dx, 18.43, z+dz), .084, "gold")
    bead(x+dx, 18.44, z+dz, .155, "brass")
    opaline(x+dx, 18.52, z+dz, .49)

# 99-101. The chain is a separate actor between the two brass eyes.
for x, z in ([(24, z) for z in range(10, 20)] + [(22, z) for z in range(21, 30)]
             + [(x, 30) for x in (13, 14, 15, 16, 19, 20, 21)]):
    x, z = x+.5, z+.5
    turn("post", x, 12, z, [(0, 0), (.22, .02), (.21, .16), (.14, .26), (.136, 2.33),
         (.19, 2.42), (.13, 2.58), (0, 2.63)], "dado")
    for h, r in ((12.13, .188), (14.33, .152)):
        ring("collar", (x, h, z), r, .038, "jet")
    bead(x, 14.8, z, .345, "jet", .44)
    bead(x, 15.1, z, .112, "urn")
    if z == 30.5 and x in (16.5, 19.5):
        ring("eye", (x+(.17 if x < 18 else -.17), 14.12, z), .088, .025, "gold", (pi/2, 0, 0))

# 20, 29, 103. Pedestal seats, fluted circular tops, centre lights.
def seat(x, z, tall=False):
    height = 1.95 if tall else 1.29
    turn("pedestal", x, 12, z, [(0, 0), (.23, .02), (.25, .14), (.12, .27), (.065, .41),
         (.067, height-.6), (.19, height-.39), (.15, height-.31), (.4, height-.22),
         (.49, height-.15), (.48, height-.09), (0, height-.08)], "jet")
    ring("piping", (x, 12+height-.1, z), .47, .018, "pewter")
    turn("cushion", x, 12+height, z, [(.43, -.12), (.42, -.025), (.34, .028), (0, .059)],
         "azure" if tall else "suede")


seat(13.5, 17.5)
for x, z in ((17, 17), (17, 20), (17, 24), (16, 26)):
    seat(x+.5, z+.5, True)
for x, z in ((11.5, 33.5), (17.5, 34.5), (9.5, 38.5), (16.5, 39.5)):
    for i in range(4):
        t = i*pi/2
        seat(x+1.39*cos(t+.785), z+1.39*sin(t+.785))
        u, v = x+.95*cos(t), z+.95*sin(t)
        spindle(u, 12, v, 2.37, (1.84,), .59)
    turn("top", x, 14, z, [(0, -.26), (1.26, -.21), (1.45, -.09), (1.48, .06),
         (1.43, .14), (.55, .19), (0, .24)], "ebony", 96)
    ring("rim", (x, 14.09, z), 1.457, .024, "pewter")
    for i in range(40):
        t = i*tau/40
        rod("inlay", (x+.76*cos(t), 14.18, z+.76*sin(t)),
            (x+1.4*cos(t), 14.145, z+1.4*sin(t)), .012, "jet")
        if i % 10 == 0:
            bead(x+1.12*cos(t), 14.16, z+1.12*sin(t), .079, "pewter", .55)
    turn("stem", x, 14.18, z, [(0, 0), (.24, .02), (.17, .19), (.05, .34), (.05, 1.08)], "jet")
    turn("shade", x, 15.18, z, [(0, 0), (.38, .02), (.35, .22), (.18, .5), (0, .53)], "opal")
    bead(x, 15.73, z, .081, "jet")
    LAMPS.append(((x, 15, z), .18, .19))

# 66, 78-79, 84. Low two-seat settee with a divided back and rolled ends.
for z in (23, 27):
    armchair(23, 8, z, 1)
for x in (26, 29):
    armchair(x, 8, 20, 0)
for x in (27.29, 28.71):
    for z in (5.27, 8.73):
        spindle(x, 12, z, .69, (), .55)
box("settee", 27.1, 12.29, 5.09, 28.9, 12.78, 8.91, "ebony", .06)
for z in (5.38, 7):
    box("seat", 27.35, 12.54, z, 28.98, 13.25, z+1.62, "hide", .13, carve=False, segments=8)
    box("back", 27.03, 12.45, z, 27.64, 13.84, z+1.62, "hide", .16, carve=False, segments=8)
    rod("seam", (28.968, 12.93, z+.13), (28.968, 12.93, z+1.49), .014, "welt")
for z in (5, 8.58):
    box("arm", 27.03, 12.36, z, 28.97, 14, z+.42, "hide", .129, carve=False, segments=8)
for i, (x, y, z) in enumerate(((26, 12, 11), (37, 8, 11), (45, 8, 11), (8, 12, 31),
                                (14, 12, 31), (24, 8, 39), (8, 12, 41))):
    before = set(scene.objects)
    tree(x, y, z, 81+i)
    pot = set(scene.objects)
    tree(x, y, z, 141+i)  # As bushy as the old picture: a second crown in the same pot.
    for obj in set(scene.objects) - pot:
        if not obj.name.startswith(("branch", "silver_leaves")):
            bpy.data.objects.remove(obj)
    if y == 12:
        # Full-height specimens in the lobby, shorter ones on the pool deck.
        for obj in set(scene.objects) - before:
            if obj.name.startswith(("branch", "silver_leaves")):
                obj.scale.z = 1.4
                obj.location.z = -.4*(y+2.1)/2


# 80-82. A continuous scroll in plan, with the two ends curling opposite ways.
def counter(x, z, length):
    path = [(1, length)]
    def arc(cx, cz, r, angle, sweep):
        for i in range(1, 37):
            t = angle+sweep*i/36
            path.append((cx+r*cos(t), cz+r*sin(t)))
    arc(0, length, 1, 0, pi)
    arc(-.5, length, .5, pi, pi)
    path.append((0, .85))
    arc(.85, .85, .85, pi, pi)
    arc(1.35, .85, .35, 0, pi)
    for y, h, mat, lip in ((12, .39, "band", 0), (12.36, .12, "salmon", .016),
                           (12.48, 2.26, "marble", 0), (14.74, .21, "salmon", .024)):
        def edge(level):
            return [(x+u*(1+lip), level, z+v*(1+lip*.22)) for u, v in path]
        solid("counter", edge(y), edge(y+h), mat, bevel=.012, carve=False)
    # The black top in convex pieces, inside the bright edge.
    def half(cx, cz, r, start):
        return [(cx+r*cos(start+pi*i/24), cz+r*sin(start+pi*i/24)) for i in range(25)]
    for piece in ([(.03, .84), (.97, .84), (.97, length+.01), (.03, length+.01)], half(0, length, .97, 0),
                  half(-.5, length+.01, .47, pi), half(.85, .85, .82, pi), half(1.35, .84, .32, 0)):
        solid("top", [(x+u, 14.9, z+v) for u, v in piece], [(x+u, 15.04, z+v) for u, v in piece], "ink", bevel=0, carve=False)


counter(16, 18, 3)
counter(15, 24, 4)
for x, z in ((16.5, 18.5), (15.5, 25.5)):
    turn("jug", x, 15.04, z, [(0, 0), (.17, .01), (.24, .33), (.18, .64), (.09, .82),
         (.125, 1), (.085, 1.04), (.068, .89), (0, .76)], "pearl")
    ring("handle", (x+.13, 15.76, z), .119, .034, "silver", (pi/2, 0, 0))
for x, z, mat in ((15.5, 27.5, "ruby"), (16.5, 20.5, "blue")):
    turn("dish", x, 15.04, z, [(0, 0), (.22, .02), (.32, .33), (.32, .49),
         (.28, .5), (.22, .16), (0, .12)], "pearl")
    for i in range(6):
        u, v = x+.196*cos(tau*i/6), z+.196*sin(tau*i/6)
        bead(u, 15.57+.04*sin(i*2), v, .103, mat, 1.17)
    bead(x, 15.69, z, .118, mat)

# 64-65. The deck chairs share a serpentine side rail and a taut striped sling.
for x in (38, 42):
    def sling(u, v):
        h = 9.05+2.81*(1-v)**6+.36*sin(pi*(v-.2))**4-.13*sin(pi*u)*sin(pi*v)+.019*sin(61*u)
        return x+.135+1.73*u, h, 10.1+2.8*v
    for i in range(9):
        sheet("canvas", lambda u, v: sling((i+u)/9, v), 6, 48, "bone" if i%2 == 0 else "claret", thick=.025)
    for u in (0, 1):
        for j in range(24):
            rod("side", sling(u, j/24), sling(u, (j+1)/24), .043, "jet")
        s = x+.135+1.73*u
        rod("brace", (s, 8.67, 10.28), (s, 8.67, 12.74), .05, "jet")
        for v in (.067, .943):
            _, h, z = sling(u, v)
            turn("foot", s, 8, z, [(0, 0), (.262, .03), (.23, .21), (.092, .33), (.072, h-8)], "jet")
            bead(s, h, z, .087, "pewter")
    for v in (0, 1):
        _, h, z = sling(0, v)
        rod("crossbar", (x+.04, h, z), (x+1.96, h, z), .059, "pewter")
        for s in (x+.06, x+1.94):
            bead(s, h, z, .094, "jet")

# 75, 77. Folded towels around brass bars.
for x, z, rotation in ((40, 10, 0), (32, 22, 0), (24, 30, 1)):
    with frame(x, 8, z, rotation, 2, 1):
        for u in (.32, 1.68):
            rod("mount", (u, 2.34, 0), (u, 2.34, .12), .17, "urn")
            rod("arm", (u, 2.34, .12), (u, 2.34, .49), .057, "gold")
            bead(u, 2.34, .49, .095, "brass")
        rod("bar", (.29, 2.34, .49), (1.71, 2.34, .49), .049, "brass")
        def linen(u, v):
            t = min(pi, max(0, (v-.45)*10*pi))
            return (.41+1.18*u, 2.34+.19*sin(t)-4.21*max(0, abs(v-.5)-.05)+.032*sin(11*u),
                    .49-.095*cos(t)+.018*sin(9*pi*u))
        for i in range(11):
            sheet("linen", lambda u, v: linen((i+u)/11, v), 5, 40,
                  "bone" if i in (1, 5, 9) else "towel", thick=.014)


def door_leaf(last):
    """268 and 417. The third leaf has no peephole."""
    x = 43 if last else 31
    with frame(x, 12, 3.5):
        box("leaf", 0, 0, -.048, 2, 7.84, .023, "wood", .012, 2, carve=False)
        for low, high in ((.56, 2.68), (3.08, 7.32)):
            box("field", .34, low, .024, 1.66, high, .04, "oak", .006, 2, carve=False)
            for u in (.31, 1.69):
                rod("reed", (u, low, .05), (u, high, .05), .036, "door")
            for h in (low, high):
                rod("reed", (.3, h, .05), (1.7, h, .05), .036, "door")
        for u in (.06, .2, 1.8, 1.94):
            box("stile", u-.043, .03, .025, u+.043, 7.81, .078, "wood", .01, 2, carve=False)
        for h in (.28, 2.88, 7.58):
            box("rail", .08, h-.122, .025, 1.92, h+.122, .082, "wood", .012, 0, carve=False)
            for u in (.22, 1.78):
                box("boss", u-.088, h-.139, .081, u+.088, h+.139, .096, "door", .005, carve=False)
                rod("stud", (u, h, .095), (u, h, .108), .034, "brass")
        for h in (1.2, 6.4):
            rod("hinge", (1.985, h, .012), (1.985, h+.47, .012), .032, "brass")
        if not last:
            rod("peephole", (1, 5.37, .04), (1, 5.37, .1), .147, "ink")
            ring("rim", (1, 5.37, .1), .148, .023, "brass", (pi/2, 0, 0))
    if last:
        return (22016, 3072, 1792), (942, 256, 1001, 407)
    return (15872, 3072, 1792), (654, 112, 713, 263)


def chain():
    # 333. Alternate the planes of the links. A dark inset key slot is solid.
    for i in range(19):
        u = i/18
        ring("link", (16.88+2.24*u, 14.07-.52*sin(pi*u), 30.46),
             .091, .022, "gold", (pi/2 if i%2 else .35, 0, 0))
    rod("lock", (18, 13.5, 30.33), (18, 13.5, 30.55), .32, "urn")
    ring("lip", (18, 13.5, 30.55), .292, .022, "gold", (pi/2, 0, 0))
    rod("keyhole", (18, 13.63, 30.55), (18, 13.63, 30.57), .091, "ink")
    solid("slot", *[[(17.98, 13.61, z), (18.02, 13.61, z), (18.09, 13.14, z),
                     (17.91, 13.14, z)] for z in (30.55, 30.57)], "ink", bevel=.003, carve=False)
    return (9264, 3344, 15600), (-331, 350, -262, 398)


bpy.context.view_layer.update()
key = light("SUN", "key", (33, 37, 36), "FFE9D2", 1.3, angle=radians(20))
aim(key, (28, 16, 23))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("9AAAB4", .55)
if a.sprite is None:
    bake(a, WINDOW, steps, proxy)
else:
    room = set(scene.objects)
    at, window = {268: lambda: door_leaf(False), 417: lambda: door_leaf(True), 333: chain}[a.sprite]()
    for obj in room:
        obj.visible_camera = False
        if a.sprite in (268, 417) and obj.type != "LIGHT":
            obj.hide_render = True
    for obj in proxy:
        obj.hide_render = True
    bake(a, window, at=at)

# Painter's list. All upright, full bleed on mottled blue-grey marble #65878E.
# hotel2_plume.png 1:5 (3, 4, 18, 22). A charcoal fern rising at the left
# edge, curling right at the tip, with two nested comma leaves and fine veins.
# hotel2_sprout.png 1:2 (16, 17). Twin black stems rising together from the
# foot, curling outwards into fiddleheads, each with a smaller heart-shaped shoot.
# hotel2_scroll.png 2:1 (11, 12). A horizontal black wave with two opposed
# leaf scrolls, like a curled moustache, centred with clear margins on all sides.
# hotel2_wave.png 8:3 (7). Black swept fin over a long tapering wake, a second
# low arc behind, fine turquoise negative line between them. High end at right.
