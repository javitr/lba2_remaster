"""Library 7. Prefabricated spaceport walls, glazing and fittings."""
import math

from mathutils import Vector

from base_parts import bead, plate
from house_kit import M, Nodes, frame, glow, lathe, paint, rgb, rod, sheet, smooth_profile, solid
from house_parts import LAMPS


def deck_material():
    """Three rows of punched holes per brick. Rolled lips over dark wells."""
    n = Nodes("deck")
    p = n.uv(3, 3, "Object")
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(p, xy.inputs[0])
    a, b = [n.math("SUBTRACT", n.math("FRACT", xy.outputs[i]), .5) for i in range(2)]
    rr = n.math("ADD", n.math("MULTIPLY", a, a), n.math("MULTIPLY", b, b))
    grain = n.noise(p, 7, 4)
    blue = n.ramp(grain, (.25, "3B626C"), (.76, "5E8C96"))
    lip = n.ramp(rr, (.065, 0.), (.092, 1.), (.115, .82))
    colour = n.mix(n.ramp(rr, (.060, 0.), (.080, 1.)), "0A1119", blue)
    return n.done(n.surface(colour, .52, n.bump(lip, .85, .038, n.bump(grain, .18, .008)), metal=.22))


def wired_glass(name, colour, opacity, mesh=10):
    """One optical surface, with a fine square wire screen embedded in it."""
    n = Nodes(name)
    xy = n.new("ShaderNodeSeparateXYZ")
    n.put(n.uv(mesh, mesh), xy.inputs[0])
    u, v = [n.math("FRACT", xy.outputs[i]) for i in range(2)]
    wire = n.ramp(n.math("MINIMUM", u, v), (.025 if mesh > 4 else .06, .24), (.085, 0.))
    facing = n.new("ShaderNodeLayerWeight").outputs["Facing"]
    mix = n.new("ShaderNodeMixShader")
    n.put(n.math("ADD", wire, n.ramp(facing, (0, opacity), (1, opacity + .19))), mix.inputs[0])
    n.put(n.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    n.put(n.surface(rgb(colour), .26, coat=.35), mix.inputs[2])
    return n.done(mix.outputs[0])


M.update(deck=deck_material(), pane=wired_glass("pane", "D4C9BB", .19),
         aqua=wired_glass("aqua", "7FB0B8", .27, 2),
         casing=paint("casing", "9A988E", .49, .26, bump=.14, dirt=.36),
         crown=paint("crown", "C4B9AE", .32, .48, bump=.09, coat=.2),
         worktop=paint("worktop", "8A857F", .46, .22, bump=.24, dirt=.45),
         sill=paint("sill", "61534F", .54, .32),
         enamel=paint("enamel", "FFF8EB", .27, .14, coat=.5),
         tangerine=paint("tangerine", "F26A3D", .34, bump=.08, coat=.48),
         petrol=paint("petrol", "135463", .31, .48, coat=.48),
         turquoise=paint("turquoise", "42C8D4", .24, .38, coat=.5),
         lens=paint("lens", "104340", .16, .4, coat=.8),
         ruby=paint("ruby", "CA2419", .2, coat=.8), strip=glow("strip", "FF773D", 1.1),
         diffuser=glow("diffuser", "FFF1C8", 2.2))


def floor_plates(x, z, width, depth, y=1, pitch=2):
    plate("well", x, y - .14, z, x + width, y - .04, z + depth, "inset", 0)
    for i in range(x, x + width, pitch):
        for j in range(z, z + depth, pitch):
            plate("deck", i, y - .07, j, min(i + pitch, x + width), y,
                  min(j + pitch, z + depth), "deck", .006)


def barrel_cap(x, y, z, depth=1, turn=0, bolts=True):
    with frame(x, y, z, turn, 2, depth):
        arc = [(1 + .998 * math.cos(t), 2 * math.sin(t))
               for t in (math.pi * k / 40 for k in range(41))]
        solid("vault", [(u, h, .002) for u, h in arc], [(u, h, depth - .002) for u, h in arc],
              "crown", bevel=.014, carve=False)
        if bolts:
            for t in ((math.pi - .4, math.pi - 1.63) if turn % 2 else (.4, 1.63)):
                bead((1 + math.cos(t), 2 * math.sin(t), depth / 2), .108, "crown")


def wall_bay(x, z, turn=0, bottom=1, top=9, width=2):
    with frame(x, bottom, z, turn, width):
        h = top - bottom
        plate("wall", .003, 0, 0, width - .003, h, 1, "casing", .022)
        plate("fold", .012, .04, .988, .047, h - .04, 1.01, "crown", .007)


def jamb(x, z, turn=0):
    with frame(x, 1, z, turn):
        for a, b in ((0, .45), (.55, 1)):
            plate("jamb", 0, 0, a, 1, 8, b, "casing", .022)
        plate("runner", .055, 0, .44, .945, 8, .56, "sill")
        bead((.5, 7.13, 1), .11, "crown")


def lintel(x, z, turn=0):
    with frame(x, 8, z, turn, 2):
        plate("head", 0, 0, 0, 2, 1, 1, "casing", .023)
        plate("recess", .14, .26, .99, 1.86, .73, 1.033, "sill")
        plate("indicator", .21, .35, 1.03, 1.79, .64, 1.06, "strip", .026)


def button(x, y, z, turn=0, small=False):
    with frame(x, y, z, turn, 0, 0):
        if small:
            rod("socket", (0, 0, 0), (0, 0, .13), .22, "enamel")
            bead((0, 0, .13), .158, "enamel")
            rod("push", (0, 0, .24), (0, 0, .32), .085, "ruby")
            return
        plate("switch", -.345, -.73, 0, .345, .73, .045, "worktop")
        for u in (-.28, .28):
            for h in (-.6, .6):
                bead((u, h, .05), .022, "crown")
        rod("bezel", (0, 0, .035), (0, 0, .113), .265, "crown")
        bead((0, 0, .06), .212, "lens")


def post(x, z, bottom=1, top=9, switches=False):
    wall_bay(x, z, bottom=bottom, top=top, width=1)
    if switches:
        for h in (2, 4, 6):
            button(x + 1, bottom + h, z + .5, 1, True)
    c = (x + .5, z + .5)
    plate("cap", x, top - .08, z, x + 1, top, z + 1, "crown")
    lathe("socket", c, [(.22, top), (.25, top + .42), (.32, top + .51)], "sill")
    lathe("finial", c, [(.32, top + .5), (.33, top + .61), (.31, top + .71),
                        (.055, top + 2.84), (.055, top + 2.94)], "tangerine")
    lathe("collar", c, [(.11, top + 2.76), (.12, top + 2.9)], "petrol")
    bead((c[0], top + 3.08, c[1]), .186, "turquoise")


def screen(x, z, length, turn=0, bottom=1, top=9, striped=False):
    """Near wall, running from local left to right. The outer face carries the studs."""
    with frame(x, bottom, z, turn, length):
        h = top - bottom
        sheet("glass_cap", lambda u, v: (length * u, h, 1 - v), 1, 1, "pane", length, 1, 0)
        for i in range(length):
            stud = i % 3 == 0
            sheet("glass", lambda u, v: (i + u, h * v, 1), 1, 1,
                  "aqua" if striped and not stud else "pane", 1, h / 2, 0)
            if stud and striped:
                for y in (.49, h - .49):
                    bead((i + .5, y, 1), .081, "crown")


def console(x, z, width, depth, y=1, top=4, feet=()):
    for u, v in feet:
        lathe("foot", (x + u, z + v), [(.31, y), (.32, y + .14), (.26, y + .23),
                                       (.2, y + .27), (.2, y + .91)], "alloy")
    plate("desk", x + .02, y + .82, z + .02, x + width - .02, top - .16, z + depth - .02,
          "casing", .035)
    plate("edging", x, top - .24, z, x + width, top - .12, z + depth, "alloy")
    plate("counter", x, top - .13, z, x + width, top, z + depth, "worktop", .024)


def dish(x, y, z, power=.86):
    """Wall shoe, swivel and a spun shade tilted down into the room (+z)."""
    plate("shoe", x - .42, y - .82, z, x + .42, y + .82, z + .085, "black")
    rod("neck", (x, y, z + .06), (x, y - .7, z + .59), .235, "alloy")
    bead((x, y - .7, z + .6), .293, "blue_steel")
    profile = smooth_profile([(0, .35), (.3, .29), (.65, -.07), (.86, -.5),
                              (.9, -.61), (.88, -.67), (.84, -.65)], 5)

    # The shade looks out of the wall, down and a little towards the camera; y counts half bricks.
    out = Vector((.25, -.35, .9)).normalized()
    side = out.cross(Vector((0, 1, 0))).normalized()
    rise = side.cross(out)

    def point(r, h, t):
        p = side * r * math.cos(t) + rise * r * math.sin(t) - out * h
        return x + p.x, y - .84 + 2 * p.y, z + .69 + p.z

    sheet("shade", lambda u, v: point(*profile[round(v * (len(profile) - 1))], math.tau * u),
          64, len(profile) - 1, "enamel", thick=.025)
    bead(point(0, .16, 0), .27, "turquoise")
    LAMPS.append((point(0, -.99, 0), power, .48))
