"""Citadel sewers (library 1). Positions are brick corners unless marked as centres."""
import math
import random

import bmesh

from house_kit import M, Nodes, P, add, box, lathe, paint, rod, sheet, solid, wood
from house_parts import LAMPS


def stone(name, dark, mid, light, relief):
    """Continuous rock across the mesh, with coarse cleavage and pinholes."""
    n = Nodes(name)
    v = n.uv(1, 1, "Object")
    strata = n.noise(v, 1.65, 6, .69, .35)
    grit = n.noise(v, 13, 5, .72)
    pits = n.ramp(grit, (.32, 0.), (.43, 1.))
    c = n.ramp(strata, (.28, dark), (.51, mid), (.73, light))
    c = n.mix(n.ramp(grit, (.38, .56), (.61, 0.)), c, dark)
    ao = n.new("ShaderNodeAmbientOcclusion", samples=6)
    ao.inputs["Distance"].default_value = .27
    c = n.mix(ao.outputs["AO"], "242024", c)
    normal = n.bump(strata, .85, relief)
    normal = n.bump(pits, .7, relief * .31, normal)
    return n.done(n.surface(c, .83, n.bump(grit, .46, .018, normal), spec=.24))


def opal():
    """Opaque luminous glass, darker towards the iron cage."""
    n = Nodes("opal")
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0, "BCFFFF"), (.45, "62DDE7"), (1, "2D6578"))
    e = n.new("ShaderNodeEmission")
    n.put(c, e.inputs[0])
    e.inputs[1].default_value = 1.45
    both = n.new("ShaderNodeAddShader")
    n.put(e.outputs[0], both.inputs[0])
    n.put(n.surface(c, .17, coat=.8), both.inputs[1])
    return n.done(both.outputs[0])


M.update(
    cave=stone("cave", "383335", "716962", "99948B", .14),
    coping=stone("coping", "524C49", "89817A", "B4B1A5", .042),
    bedrock=stone("bedrock", "453C39", "736962", "AFA999", .066),
    slate=stone("slate", "292428", "524C49", "857D73", .028),
    lapis=stone("lapis", "061028", "164064", "4299AD", .07),
    joint=paint("joint", "211C1C", .95),
    forged=paint("forged", "31292C", .43, .58, bump=.45, dirt=.5),
    opal=opal(), stave=wood("stave", "482B16", "885731", "B48551"))
for i, tone in enumerate(("776960", "766C69", "6B605B", "807772")):
    M["sett%d" % i] = stone("sett%d" % i, "493D39", tone, "9B958B", .026)


def course(axis, x, z, bottom, lengths, mat="coping"):
    """One layer of capstones along +axis, over a continuous dark joint."""
    end = sum(lengths)
    dx, dz = (1, 0) if axis == "x" else (0, 1)
    box("bed", x+.05, bottom-.045, z+.05, x+dx*end+dz-.05, bottom+.85,
        z+dz*end+dx-.05, "joint", 0)
    for length in lengths:
        box("cap", x+.006, bottom+.055, z+.006, x+dx*length+dz-.006, bottom+1,
            z+dz*length+dx-.006, mat, .026)
        x, z = x+dx*length, z+dz*length


def wall(axis, x, z, base, top, lengths):
    """Uncoursed rock with a one-layer coping ending at top."""
    end = sum(lengths)
    box("rock", x, base, z, x+(end if axis == "x" else 1), top-1,
        z+(end if axis == "z" else 1), "cave", .022)
    course(axis, x, z, top-1, lengths)


def corner(x, z, base, top, foot=False):
    """Single end return, optionally carried on an exposed foundation block."""
    if foot:
        box("foot", x, base, z, x+1, base+2, z+1, "bedrock", .025)
        base += 2
    wall("x", x, z, base, top, [1])


def low_wall(axis, x, z, base, lengths):
    """Large individual foundation stones under the cut-away wall."""
    dx, dz = (1, 0) if axis == "x" else (0, 1)
    for i in range(sum(lengths)):
        a, b = x+i*dx, z+i*dz
        box("foot", a, base, b, a+1, base+2, b+1, "bedrock", .024)
    course(axis, x, z, base+2, lengths)


def doorway(x, y, z, top, width=2):
    """Passage facing +x, y at the threshold. Jambs included in the run."""
    for b in (z, z+width+1):
        low_wall("z", x, b, y-1, [1])
        box("jamb", x, y+2, b, x+1, top-1, b+1, "cave", .019)
    box("threshold", x, y-1, z+1, x+1, y, z+width+1, "slate", .02)
    course("z", x, z, top-1, [1+width//2, 1+width-width//2])


def floor(x, y, z, w, d, worn=(), seed=18):
    """Stagger half-brick courses. Worn rectangles (x0,z0,x1,z1) expose bedrock."""
    rng = random.Random(seed)
    box("mortar", x, y-.85, z, x+w, y-.065, z+d, "grout", 0)
    for a, b, c, e in worn:
        box("scuff", a, y-.17, b, c, y, e, "bedrock", .013, carve=False)
    for j in range(2*d):
        b = z+j*.5
        a = x
        while a < x+w:
            end = min(x+w, a+(.5 if j%2 and a == x else 1))
            for u, v, s, t in worn:
                if v <= b < t:
                    if a < u < end:
                        end = u
                    if u <= a < s:
                        a = min(s, end)
                        break
            else:
                box("sett", a+.009, y-.15, b+.01, end-.009, y, b+.49,
                    "sett%d" % rng.randrange(4), rng.uniform(.009, .017), carve=False)
                a = end


def plinth(x, y, z, w, d, inset=.17):
    """Raised flag with a pale rim, dark score and a half-height front tread."""
    box("dais", x, y, z, x+w, y+.91, z+d, "bedrock", .028)
    box("score", x+.04, y+.9, z+.04, x+w-.04, y+.97, z+d-.04, "joint", .009, carve=False)
    box("flag", x+inset, y+.94, z+inset, x+w-inset, y+1, z+d-inset, "slate", .009, carve=False)
    for a in (x, x+w-inset+.035):
        box("edging", a, y+.84, z, a+inset-.035, y+1, z+d, "coping", .013, carve=False)
    for b in (z, z+d-inset+.035):
        box("edging", x+inset-.035, y+.84, b, x+w-inset+.035, y+1, b+inset-.035, "coping", .013, carve=False)
    box("tread", x+.46, y, z+d, x+w-.46, y+.5, z+d+.5, "coping", .024, carve=False)


def spikes(x, y, z, count=8):
    """A crown of hammered pointed teeth on a single brick."""
    c = x+.5, z+.5
    lathe("band", c, [(.41,y), (.45,y+.04), (.45,y+.29), (.43,y+.32),
                      (.395,y+.31), (.395,y), (.41,y)], "forged", 48)
    for k in range(count):
        t = math.tau*k/count
        def tooth(r, w, h):
            return (c[0]+r*math.cos(t)-w*math.sin(t), y+h, c[1]+r*math.sin(t)+w*math.cos(t))
        solid("tooth", [tooth(r,w,.24) for r,w in ((.39,0),(.425,.105),(.47,0),(.425,-.105))],
              [tooth(r,w,1) for r,w in ((.453,0),(.46,.005),(.465,0),(.46,-.005))], "forged", bevel=0)


def pillar_lamp(x, y, z, power=.32):
    """Stone shaft, scalloped capital and four ribs clasping the globe."""
    c = x+.5, z+.5
    def turn(name, profile, mat):
        return lathe(name, c, [(r,y+h) for r,h in profile], mat, 48)
    turn("shaft", [(.46,0),(.47,.1),(.438,.34),(.41,4.52),(.445,4.89)], "cave")
    turn("shoe", [(.465,0),(.47,.08),(.46,.14),(.45,.16)], "forged")
    turn("capital", [(.41,4.53),(.47,4.61),(.48,4.73),(.46,4.79),(.47,4.86),
                      (.43,5.08),(.32,5.31),(.26,5.36),(.26,5.45),(0,5.46)], "forged")
    for k in range(8):
        t = k*math.tau/8
        def edge(a, h, r):
            return c[0]+r*math.cos(t+a), y+h, c[1]+r*math.sin(t+a)
        solid("leaf", [edge(-.23,4.7,.42), edge(.23,4.7,.42), edge(0,3.98,.41)],
              [edge(-.23,4.7,.48), edge(.23,4.7,.48), edge(0,3.98,.438)], "forged", bevel=0)
    globe = turn("globe", [(.431*math.sin(i*math.pi/32),6.22-.862*math.cos(i*math.pi/32))
                           for i in range(33)], "opal")
    globe.visible_shadow = False
    for k in range(4):
        def rib(u, v):
            t, a = k*math.pi/2+.24+.082*v, .25+2.8*u
            return c[0]+.442*math.sin(a)*math.cos(t), y+6.22-.884*math.cos(a), c[1]+.442*math.sin(a)*math.sin(t)
        sheet("claw", rib, 28, 2, "forged", thick=.023)
    turn("finial", [(.115,7.035),(.11,7.11),(.048,7.17),(.055,7.26),(0,7.45)], "forged")
    LAMPS.append(((c[0], y+6.22, c[1]), power, .39))


def crystals(x, y, z, large=False, seed=0):
    """Blue mineral nodules on a one-brick or two-brick footprint along z."""
    rng = random.Random(seed)
    lumps = [(.37,.53,0,.37,1.81),(.7,.44,0,.275,1.04)]
    if large:
        # Two adjoining groups in block 85, the taller spire behind the low pile.
        lumps = [(.65,.31,0,.31,1.33),(.55,.78,0,.415,2.09),(.39,1.21,.38,.395,3.65),
                 (.72,1.19,0,.32,1.37),(.39,1.65,0,.37,1.81),(.62,1.82,0,.2,.77)]
    for a,b,h,r,height in lumps:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for v in bm.verts:
            u, w, t = v.co * rng.uniform(.91,1.075)
            v.co = P(x+a+r*u, y+h+height*max(0,.47+.51*t), z+b-r*w)
        add("geode", bm, "lapis")


def barrel(x, y, z, r=.955, h=3.98):
    """Bowed oak staves with two broad hoops and a recessed plank head."""
    cx, cz = x+1, z+1
    def belly(u):
        return r*(.76+.24*math.sin(math.pi*u)**.73)
    for k in range(18):
        def stave(u, v):
            t = math.tau*(k+.026+.948*v)/18
            q = belly(u)+.009*math.sin(math.pi*v)
            return cx+q*math.cos(t), y+h*u, cz+q*math.sin(t)
        o = sheet("stave", stave, 24, 4, "stave", 1.75, .14, .055)
        for loop in o.data.uv_layers.active.data:
            loop.uv.x += k*2.83
    lathe("inside", (cx,cz), [(belly(i/24)-.045,y+h*i/24) for i in range(25)], "door", 64)
    for t in (.22,.78):
        lathe("hoop", (cx,cz), [(belly(t+u)+dr,y+h*(t+u)) for u,dr in
              ((-.061,0),(-.057,.029),(-.05,.037),(.05,.037),(.057,.029),(.061,0))], "forged")
    q = belly(.95)-.045
    for i in range(6):
        span = [q*((i+.02+.96*j/8)/3-1) for j in range(9)]
        pts = [(cx+s,cz+sign*math.sqrt(q*q-s*s)) for sign in (1,-1) for s in (span if sign>0 else span[::-1])]
        solid("head", [(a,y+h-.29,b) for a,b in pts], [(a,y+h-.18,b) for a,b in pts], "stave", 1, .007, carve=False)


def ball_switch(x, y, z, on):
    """The floor switch of the Citadel, sprites 127 (off) and 128 (on): one ball with a slot along z over its top, and
    a lever with a flat round head that swings in it, 37 degrees to each side. (x, y, z) is its foot; 1997's colours
    are the light on the ball, green from the left and orange from the right."""
    if "switch_ball" not in M:
        n = Nodes("switch_ball")
        side = n.new("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        n.put(n.new("ShaderNodeNewGeometry").outputs["Normal"], side.inputs[0])
        side.inputs[1].default_value = (P(1, 0, 0)-P(0, 0, 0)-P(0, 0, 1)+P(0, 0, 0)).normalized()
        grain = n.noise(n.uv(1, 1, "Object"), 9, 4)
        f = n.math("ADD", n.math("MULTIPLY", side.outputs["Value"], .5), n.math("ADD", n.math("MULTIPLY", grain, .22), .39))
        c = n.ramp(f, (.06, "2E8A70"), (.27, "2C6F62"), (.45, "42575E"), (.62, "4A4640"), (.8, "86583A"), (.98, "B4523A"))
        n.done(n.surface(c, .5, n.bump(grain, .3, .012), .3, .1))
        M["switch_ball"] = n.m
        M["switch_dark"] = paint("switch_dark", "15151A", .45, .5)
        M["switch_blue"] = paint("switch_blue", "0E4356", .34, .6, coat=.2)
        M["switch_brass"] = paint("switch_brass", "9A5A2A", .36, .7)
    r, h = .485, y+1.31
    lathe("switch_foot", (x, z), [(.385, y), (.395, y+.05), (.395, y+.44), (.38, y+.5), (.2, y+.52)], "switch_dark", 48)

    def skin(u, v, k=1.0):
        t, b = 2*math.pi*u, math.pi*(v-.5)
        return x+k*r*math.cos(b)*math.cos(t), h+2*k*r*math.sin(b), z+k*r*math.cos(b)*math.sin(t)
    sheet("switch_ball", skin, 64, 32, "switch_ball", thick=0)
    for w, k, mat in ((.062, 1.012, "switch_ball"), (.048, 1.016, "switch_dark")):          # the slot and its lips
        def band(u, v):
            t, s = math.radians(-50+280*u), w*(2*v-1)
            q = math.sqrt(max(0, k*k*r*r-s*s))
            return x+s, h+2*q*math.sin(t), z-q*math.cos(t)
        sheet("switch_slot", band, 72, 4, mat, thick=0)
    a = math.radians(-37 if on else 37)

    def along(d, side=0.0, up=0.0):
        """d along the lever, then a turn round it."""
        return x+side, h+2*(d*math.cos(a)-up*math.sin(a)), z+d*math.sin(a)+up*math.cos(a)
    rod("switch_lever", along(.4), along(.8), .048, "switch_blue")
    rod("switch_lever", along(.46), along(.53), .075, "switch_brass")

    profile = [(0, .765), (.12, .77), (.195, .785), (.212, .805), (.212, .825), (.195, .845), (.12, .857), (0, .86)]
    for part, mat in ((profile[:4], "switch_brass"), (profile[3:], "switch_blue")):
        def head(u, v):
            i = min(int(v*(len(part)-1)), len(part)-2)
            f = v*(len(part)-1)-i
            q, d = (part[i][j]+f*(part[i+1][j]-part[i][j]) for j in (0, 1))
            return along(d, q*math.cos(2*math.pi*u), q*math.sin(2*math.pi*u))
        sheet("switch_head", head, 40, len(part)-1, mat, thick=0)
