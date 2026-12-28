"""Sanctuary, library 10, room 93.

blender -b --factory-startup -P santuario.py -- --out DIR [--samples N] [--crop X0 Y0 X1 Y1] [--light]
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, Nodes, P, add, box, glow, lathe, paint, picture_material, rod, sheet, smooth_profile, solid
from house_parts import LAMPS, aim, bake, fill, light, options
from base_parts import bead, hose, plate
from mine_parts import spike
from sewer_parts import stone
from stone_parts import _arc, _slab, _sweep

WINDOW = (-680, -240, 592, 656)
a = options()
sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
rng = random.Random(93)


def bronze():
    n = Nodes("black bronze")
    v = n.uv(1, 1, "Object")
    oxide = n.noise(v, 3.8, 6, .69)
    c = n.ramp(oxide, (.27, "343B3F"), (.47, "535E63"), (.62, "6E8286"), (.76, "98B6B5"))
    return n.done(n.surface(c, .39, n.bump(n.noise(v, 31, 4), .45, .012), metal=.2, coat=.12))


def glass():
    n = Nodes("smoked blue glass")
    c = n.ramp(n.new("ShaderNodeLayerWeight").outputs["Facing"],
               (0, "4C6C76"), (.56, "34505B"), (1, "1A3038"))
    emit = n.new("ShaderNodeEmission")
    n.put(c, emit.inputs[0])
    emit.inputs[1].default_value = .1
    both = n.new("ShaderNodeAddShader")
    n.put(n.surface(c, .17, coat=.65), both.inputs[0])
    n.put(emit.outputs[0], both.inputs[1])
    return n.done(both.outputs[0])


M.update(
    ash=stone("ashlar", "434B4A", "768078", "A3AEA6", .044),
    basalt=stone("basalt", "262C2C", "4A5452", "6E7A75", .025),
    flags=stone("flags", "3B4040", "616862", "868E86", .022),
    urn=stone("urn", "3A4244", "65706F", "929C98", .032),
    shaft=stone("shaft", "41393A", "735F5C", "978380", .023),
    intaglio=stone("intaglio", "232026", "37323A", "4A424C", .009),
    tracery=paint("tracery", "433B48", .73, dirt=.22),
    effigy=bronze(), glass93=glass(), gilt=paint("gilt", "CD963C", .29, .64, coat=.22),
    binding=paint("binding", "27222C", .46, .55), cloth93=paint("cloth93", "2C2430", .92, bump=.55),
    seal=glow("seal", "53D7DD", .74), enamel=paint("enamel", "194052", .3, .46),
    cinder=glow("cinder", "930B05", .63), coal=glow("coal", "C41D0C", .55),
    fissure=glow("fissure", "FF7A50", .95), ruby=glow("ruby", "E41908", .63),
    night=glow("night", "000000", 0), moon=glow("moon", "E4EBFF", 2.7))
M["edict"] = (picture_material("edict", "santuario_edict.png", .86)
              if (TEX / "santuario_edict.png").is_file() else paint("edict", "CDBCAA", .86))


# 9, 13. The tall walls end abruptly over the low parapets. Keep the two-brick
# cut surfaces dark, with a round arris and a narrow carved shadow line.
def masonry(side, start, end, depth, bottom, top, joints):
    def p(u, y, d):
        return (u, y, depth+d) if side == "z" else (depth+d, y, u)

    box("bed", *p(start+.02, bottom+.01, .025), *p(end-.02, top-.04, 1.97), "pit", 0)
    for lo, hi in zip([bottom]+joints, joints+[top]):
        for u in range(start, end, 2):
            v = min(end, u+2)
            box("ashlar", *p(u+.008, lo+.014, 0), *p(v-.008, hi-.014, 2), "ash", .019)
    top += .68
    profile = [(0, -.68), (2, -.68), (2, -.56), (1.96, -.5), (1.96, -.43),
               (2, -.39), (2, -.18), (1.98, -.075), (1.92, 0), (.08, 0),
               (.02, -.075), (0, -.18), (0, -.39), (.04, -.43), (.04, -.5), (0, -.56)]
    _sweep("coping", [[p(u, top+h, d) for d, h in profile] for u in (start, end)], "basalt", .009)


masonry("z", 0, 26, 2, 0, 16.32, [1, 4, 7, 10, 13])
masonry("x", 4, 14, 0, 0, 16.32, [2, 5, 8, 11, 14])
masonry("x", 18, 28, 0, 0, 16.32, [1, 4, 7, 10, 13])
masonry("x", 14, 18, 0, 14, 16.32, [])
masonry("x", 4, 26, 24, 0, 3.32, [1])
masonry("z", 2, 26, 26, 0, 3.32, [1])

# 84. The sill at x=1 is four layers up. Substitute the continuous collision
# slope for the six half-brick treads in the depth pass, as in the house.
box("throat", 0, 3.95, 14, .025, 14.1, 18, "night", 0)
box("threshold", 0, 0, 14, 1, 4, 18, "basalt", .015)
steps = []
for i in range(6):
    x = 1+i*.5
    steps.append(box("step", x, 0, 14, x+.5, 3.75-i*.5, 18, "basalt", .018))
proxy = [solid("slope", *[[(1, 0, z), (4, 0, z), (4, .55, z), (1, 3.55, z)]
                          for z in (14, 18)], "pit", bevel=0)]
for x0, x1, z, y in ((2, 6, 6, 4), (6, 10, 5, 3), (10, 18, 6, 4),
                     (18, 22, 5, 3), (22, 24, 6, 4)):
    for x in range(x0, x1, 2):
        box("bench", x, .94, 4, x+2, y-.18, z, "ash", .023)
        plate("tread", x, y-.2, 4, x+2, y, z, "basalt", .017)

box("floor bed", 4, 0, 4, 24, .966, 26, "pit", 0)
for z0,z1 in ((4,14), (18,26)):
    box("floor bed", 2, 0, z0, 4, .966, z1, "pit", 0)
for x in range(2, 24, 2):
    for z in range(4, 26, 2):
        if x != 2 or z not in (14, 16):
            plate("flag", x+.004, .95, z+.004, x+1.996, 1, z+1.996, "flags", .006)


def pavement(x, z):
    """10, 11, 12. Four three-quarter wheels joined by a smaller central flower."""
    def ribbon(bm, path, width, y):
        last = None
        for i, (u, v) in enumerate(path):
            p, q = path[max(0, i-1)], path[min(len(path)-1, i+1)]
            dx, dz = q[0]-p[0], q[1]-p[1]
            f = width*.5/math.hypot(dx, dz)
            pair = [bm.verts.new(P(u-s*dz*f, y, v+s*dx*f)) for s in (-1, 1)]
            if last:
                bm.faces.new(last+pair[::-1])
            last = pair

    # Under the altar each block 10 loses its last row and column. Trim the
    # actual circles at the two joins rather than scaling the engraving.
    pitch = 1 if (x,z) == (14,16) else 2
    plate("inlay ground", x-pitch, 1, z-pitch, x+pitch, 1.002, z+pitch, "intaglio", 0)
    for k in range(4 if pitch == 1 else 5):
        dark, lines = bmesh.new(), bmesh.new()
        t = k*pi/2
        u, v = (x, z) if k == 4 else (x+pitch*round(cos(t)-sin(t)), z+pitch*round(sin(t)+cos(t)))
        start, span = (0, tau) if k == 4 else (t+1.5*pi, 1.5*pi)
        radius = 2 if k < 4 else 1.99
        rim = _arc(u, v, radius, start, start+span, 120)
        centre = dark.verts.new(P(u, 1.003, v))
        pts = [dark.verts.new(P(i, 1.003, j)) for i, j in rim]
        for b, c in zip(pts, pts[1:]):
            dark.faces.new((centre, b, c))
        for r, w in ((.23, .035), (.49, .08), (1.36, .038), (1.48, .024), (1.82, .045), (1.94, .022)):
            ribbon(lines, _arc(u, v, r, start, start+span, 120), w, 1.008)
        for i in range(12 if k < 4 else 16):
            theta = start+(i+.5)*pi/8
            path = [(u+r*cos(theta+d), v+r*sin(theta+d)) for d, r in
                    ((-.196, .67), (-.09, .85), (-.16, 1.08), (-.12, 1.22),
                     (0, 1.3), (.12, 1.22), (.16, 1.08), (.09, .85), (.196, .67))]
            ribbon(lines, path, .035, 1.009)
        if pitch == 1:
            for bm in (dark, lines):
                for normal in ((x-u,0,0), (0,v-z,0)):
                    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                           plane_co=P(x,1,z), plane_no=normal, clear_outer=True, dist=.00001)
        add("wheel", dark, "intaglio")
        add("arabesque", lines, "tracery")


for centre in ((9, 11), (19, 11), (9, 21), (19, 21), (14, 16)):
    pavement(*centre)


def plinth(x, z, bottom, top):
    # 2. Battered core between two three-stage square mouldings.
    def square(r, y):
        return [(x+i*r, y, z+j*r) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
    if top-bottom > 1:
        box("socle", x-1, bottom, z-1, x+1, bottom+.65, z+1, "urn", .025)
        solid("batter", square(.95, bottom+.61), square(.82, top-.72), "flags", bevel=.026)
        plate("fillet", x-.98, bottom+.64, z-.98, x+.98, bottom+.79, z+.98, "urn")
    solid("cavetto", square(.8, top-.98), square(.99, top-.74), "basalt", bevel=.02)
    box("plinth", x-1, top-.75, z-1, x+1, top, z+1, "urn", .026)
    plate("lip", x-.99, top-.21, z-.99, x+.99, top-.12, z+.99, "flags")


def column(x, z, plain=False):
    # 6, 3/4, 7. Globe centres are one brick along each cardinal axis.
    plinth(x, z, 2 if plain else 4, 5)
    if plain:
        box("footing", x-1, 1, z-1, x+1, 2, z+1, "ash")
    plate("abacus", x-.76, 5, z-.76, x+.76, 5.26, z+.76, "basalt", .021)
    c = x, z
    lathe("foot", c, smooth_profile([(.6,5.24), (.61,5.37), (.48,5.49), (.46,5.7),
          (.53,5.81), (.46,5.97), (.43,6.27), (.57,6.78), (.66,7.63), (.62,8.06),
          (.54,8.25), (.69,8.47), (.7,8.68), (.57,8.88), (.52,9)], 5), "urn", cap=True)
    for y in (5.49, 6.05, 8.13, 8.9, 15.06, 15.49):
        r = .5 if y < 7 else .615
        lathe("astragal", c, [(r-.055, y-.09), (r, y-.045), (r, y+.04), (r-.06, y+.1)], "effigy")
    for y in (9, 10.5, 12, 13.5):
        o = lathe("drum", c, [(.44,y), (.482,y+.065), (.49,y+.75), (.482,y+1.44), (.448,y+1.5)],
                  "shaft", 144, cap=True)
        if plain:
            for v in o.data.vertices:
                d = v.co-P(x, 2*v.co.z, z)
                v.co -= d*(.052*(1+cos(18*math.atan2(d.y, d.x))))
    lathe("echinus", c, smooth_profile([(.49,15), (.64,15.17), (.66,15.45), (.76,15.6),
          (.8,16), (.93,16.33), (.94,16.55)], 5), "urn")
    lathe("cap", c, [(.92,16.5), (.99,16.62), (1,16.9), (.96,17)], "basalt", cap=True)
    if plain:
        return
    lathe("collar", c, [(.48,10.64), (.55,10.72), (.55,10.95), (.48,11.02)], "gilt")
    for dx, dz in ((1,0), (0,1), (-1,0), (0,-1)):
        p = x+dx, 12.7, z+dz
        rod("socket", (x,12.7,z), p, .16, "gilt")
        bead(p, .455, "glass93")
        bead((x+.77*dx,10.81,z+.77*dz), .19, "gilt", 1.27)
        rod("arm", (x+.43*dx,10.8,z+.43*dz), (x+.77*dx,10.8,z+.77*dz), .087, "gilt")
        spike(x+.77*dx, 10.74, z+.77*dz, -1.12, .17, "gilt")
        LAMPS.append(((x+dx*1.08,11.84,z+dz*1.08), .036, .38, "65B8EC"))


for centre in ((3,5), (14,5), (25,5), (25,16), (3,27), (14,27)):
    column(*centre)
for z in (13,19):
    column(3, z, True)


def edict(x):
    """15. Dark torn backing, chased iron rails and a separate enamel seal."""
    for y in (6.88, 12.27):
        rod("roller", (x-1.72,y,4.14), (x+1.72,y,4.14), .061, "binding")
        for s in (-1,1):
            bead((x+s*1.69,y,4.14), .097, "effigy")
            hose([(x+s*(1.55+.33*t), y+(1 if y>9 else -1)*.84*t*t, 4.13)
                  for t in (0,.25,.5,.75,1)], .046, "binding")
            hose([(x+s*(.49+.43*cos(t)), y+(.84 if y>9 else -.84)*sin(t), 4.12)
                  for t in [i*pi/24 for i in range(25)]], .045, "binding")
    for s in (-1,1):
        rod("rail", (x+s*1.51,6.67,4.11), (x+s*1.51,12.5,4.11), .043, "binding")
        for j in range(7):
            y = 6.92+j*.76
            hose([(x+s*(1.53+d),y+h,4.1) for d,h in ((0,0),(.18,.48),(.035,.38),(0,.76))], .028, "effigy")

    def backing(u, v):
        rag = .28+.46*abs(sin(17*u))+.42*abs(2*u-1)**6+.17*sin(65*u)
        return x+3.2*(u-.5), 6.89+5.33*v+(2*v-1)*rag, 4.067+.034*sin(44*u)
    sheet("tatters", backing, 112, 14, "cloth93", thick=.023)
    sheet("edict", lambda u,v: (x+2.68*(u-.5), 6.96+5.22*v+.045*sin(19*u)*(1-v),
          4.145+.035*sin(11*u)+.033*cos(8*v)), 52, 48, "edict", thick=.015)
    cx, cy = x-.57, 7.63
    rod("bezel", (cx,cy,4.16), (cx,cy,4.36), .715, "binding")
    rod("enamel", (cx,cy,4.35), (cx,cy,4.39), .575, "seal")
    for r, w, mat in ((.632,.041,"gilt"),(.55,.024,"enamel"),(.29,.023,"enamel")):
        hose([(cx+r*cos(t), cy+2*r*sin(t), 4.4) for t in [i*tau/56 for i in range(57)]], w, mat)
    for s in (-1,1):
        for j in (-1,1):
            hose([(cx+s*u,cy+2*j*v,4.404) for u,v in
                  ((0,.29),(.21,.41),(.42,.25),(.44,.07),(.29,0))], .021, "enamel")


for x in (8,20):
    edict(x)


class Carving:
    """Closed solids in a common mesh. All radii are horizontal brick units."""
    def __init__(self):
        self.bm = bmesh.new()

    def oval(self, at, rx, ry, rz, tilt=0):
        m = Matrix.Translation(P(*at)) @ Matrix.Rotation(tilt, 4, 'Y')
        bmesh.ops.create_uvsphere(self.bm, u_segments=24, v_segments=16, radius=1,
                                  matrix=m @ Matrix.Diagonal((rx,rz,ry,1)))

    def sweep(self, path):
        # Carry the normal around bends so a horn never twists through itself.
        points = [P(*p) for p,r in path]
        side = (points[1]-points[0]).orthogonal().normalized()
        rows = []
        for i, (p, (_,r)) in enumerate(zip(points,path)):
            t = (points[min(i+1,len(path)-1)]-points[max(0,i-1)]).normalized()
            side = (side-t*side.dot(t)).normalized()
            other = t.cross(side)
            rows.append([self.bm.verts.new(p+r*(side*cos(j*pi/10)+other*sin(j*pi/10))) for j in range(20)])
        self.bm.faces.new(rows[0][::-1])
        for a,b in zip(rows,rows[1:]):
            for j in range(20):
                self.bm.faces.new((a[j-1],a[j],b[j],b[j-1]))
        self.bm.faces.new(rows[-1])

    def finish(self, name, mat="effigy", voxel=.022):
        o = add(name, self.bm, mat)
        union = o.modifiers.new("carve from one block", "REMESH")
        union.mode, union.voxel_size, union.use_smooth_shade = "VOXEL", voxel, True
        polish = o.modifiers.new("polish", "SMOOTH")
        polish.factor, polish.iterations = .63, 4
        return o


def demon(z):
    """14. A swept-back crest, hollow between the jaws and hooked cheek tusks."""
    face, horns = Carving(), Carving()
    face.oval((1.99,9.12,z), .55,.97,.94)
    face.oval((2.34,8.52,z), .54,.53,.73,.36)
    face.oval((2.67,8.05,z), .46,.32,.49,.43)
    face.oval((2.48,6.1,z), .47,.18,.65,.25)
    face.oval((2.04,7.23,z), .23,.66,.72)
    for s in (-1,1):
        def p(x,y,d):
            return x,y,z+s*d
        face.sweep([(p(2.16,7.8,.65),.23), (p(2.24,6.78,.65),.15),
                    (p(2.6,6.12,.51),.135), (p(2.87,6.03,.12),.11)])
        face.sweep([(p(2.13,10,.89),.16), (p(2.41,9.86,.68),.16),
                    (p(2.64,9.33,.27),.11), (p(2.72,8.77,.15),.067)])
        face.sweep([(p(2.13,8.34,.83),.17), (p(2.42,8.46,.65),.15),
                    (p(2.82,8.15,.42),.095)])
        bead(p(2.5,9.17,.48), .191, "ruby", .84)
        bead(p(2.62,9.25,.55), .042, "fissure")
        bead(p(3.045,8.02,.185), .086, "pit", 1.24)
        horns.sweep([(p(2.04,9.95,.58),.245), (p(2.12,10.06,1.04),.19),
                     (p(2.13,10.14,1.46),.139), (p(2.1,10.39,1.7),.093),
                     (p(2.06,10.91,1.85),.046), (p(2,11.66,1.91),.006)])
        for k in range(4):
            d = .19+.19*k
            face.sweep([(p(2.36,9.92,d),.16), (p(2.26,10.48,d+.13),.154),
                        (p(2.07,10.92,d+.34),.091), (p(1.99,11.15,d+.56),.009)])
        for k in range(4):
            d = .105+.128*k
            x = 2.98-.87*d*d
            face.sweep([(p(x,7.92,d),.086), (p(x+.078,7.54,d),.056),
                        (p(x+.06,7.22-.22*(k==2),d),.008)])
            face.sweep([(p(x-.15,6.14,d),.065), (p(x-.06,6.55,d),.009)])
    face.finish("gargoyle", voxel=.017)
    horns.finish("gold horns", "gilt", .014)
    fire = Carving()
    fire.oval((2.29,7.17,z), .15,.56,.67)
    fire.oval((2.53,6.57,z), .36,.102,.55,.16)
    fire.finish("maw", "ruby")
    hose([(2.69+.07*sin(i*1.6),6.79+.092*cos(i*2),z-.48+i*.096) for i in range(11)], .043, "fissure")
    LAMPS.append(((2.9,7.04,z),.023,.21,"FF480E"))


def coals(z):
    # 20. Rounded rectangular trough, with three diminishing stone courses.
    for y,h,r,mat in ((1,.24,1,"basalt"), (1.22,.28,.93,"urn"), (1.48,.24,.87,"effigy"),
                      (1.7,.26,.81,"urn"), (1.93,.066,.72,"cinder")):
        outline = _arc(3,z+1,r,0,pi)+_arc(3,z-1,r,pi,tau)
        _slab("brazier", outline, y, h, mat, .021)
    for i in range(116):
        dx,dz = rng.uniform(-.66,.66),rng.uniform(-1.65,1.65)
        if dx*dx+max(0,abs(dz)-1)**2 > .43:
            continue
        r = rng.uniform(.066,.14)
        p = 3+dx,1.99+rng.uniform(-.02,.025),z+dz
        bead(p, r, rng.choice(("ruby","cinder","cinder","coal","coal","fissure")), .47)
    for d in (-.81,.81):
        LAMPS.append(((3,2.52,z+d), .105, .52, "FF3C11"))


for z in (9,23):
    demon(z)
    coals(z)


def statue(block, x, z):
    """16-19. Lay out the gesture in projected pixels from the plinth centre.
    d gives depth towards the viewer in bricks, independent of the silhouette.
    """
    plinth(x,z,1,4)
    body = Carving()

    def p(u,h,d=0):
        return x+u/48+d/2**.5, 4+(h+12*2**.5*d)/15, z-u/48+d/2**.5

    def limb(*rows):
        body.sweep([(p(u,h,d),r) for u,h,d,r in rows])

    def ball(u,h,d,r,stretch=1):
        body.oval(p(u,h,d), r,r*stretch,r)

    if block == 16:
        # The long sinuous figure holds up an open five-fingered hand.
        limb((-4,37,0,.19), (3,44,0,.29), (5,60,0,.29), (2,76,0,.27),
             (-5,93,0,.23), (-3,108,0,.29), (1,123,0,.32), (3,134,0,.28))
        ball(3,134,0,.28,1.15)
        ball(0,44,0,.27)
        limb((-2,42,.02,.113), (-18,34,.21,.094), (-24,25,.32,.085), (-7,-2,.34,.072))
        limb((5,45,-.04,.12), (16,26,-.36,.083), (31,10,-.36,.067))
        for u,d in ((-9,.34),(29,-.36)):
            limb((u+3,4-17*d,d,.068), (u-6,4-17*d,d,.126), (u-14,3-17*d,d,.073))
        limb((-6,95,0,.09), (-30,89,.06,.062), (-33,108,.14,.069))
        ball(-33,110,.14,.132,1.16)
        for i in range(5):
            limb((-33+(i-2)*1.45,111,.15,.043), (-33+(i-2)*2.9,117-abs(2-i),.18,.036),
                 (-33+(i-2)*3.65,122-abs(2-i)*2,.14,.023))
        limb((0,98,-.1,.092), (18,99,-.22,.07), (21,96,-.24,.063), (15,86,-.29,.072))
        ball(15,86,-.29,.107)
    elif block == 17:
        # Winged trumpeter. The fine spiral and bell are separate castings.
        limb((5,32,0,.2), (1,39,0,.43), (-6,53,0,.49), (-12,65,0,.34), (-14,74,0,.2))
        ball(-12,75,0,.39,.87)
        for s in (-1,1):
            d = s*.34
            limb((-7,62,d,.18), (6,53,d,.205), (23,39,d,.15), (35,30,d,.015))
            limb((s*11,36,d,.127), (s*13,23,d,.145), (s*16,13,d,.072), (s*17,4-17*d,d,.073))
            limb((s*17,4-17*d,d,.085), (s*17-8,5-17*d,d,.16), (s*17-15,4-17*d,d,.086))
            ball(-21+s*6,79,d,.173)
            ball(-21+s*6,79,d+.11,.091)
        limb((-21,74,.15,.115), (-28,66,.23,.062), (-32,51,.31,.05),
             (-34,45,.32,.095), (-35,41,.32,.23))
        hose([p(-26+(.4+.116*i)*cos(t),97+(.4+.116*i)*sin(t),.02)
              for i in range(85) for t in [(84-i)*.126]]+[p(-15,82,.02)], .025, "effigy", 10)
        limb((-12,83,0,.067), (-7,94,0,.08), (-2,99,0,.012))
    elif block == 18:
        # Tall split robe, head bowed towards the staff.
        for s in (-1,1):
            d = s*.19
            ball(-7+s*9,4-17*d,d,.145,.83)
            limb((-10+s*9,9,d,.22), (-8+s*8,36,d,.23), (-7+s*7,64,d,.21),
                 (-7+s*4,84,d,.18), (-6,91,d,.154))
            for j in range(3):
                u = -10+s*9+(j-1)*4
                limb((u,10,d+.17,.041), (u+2,46,d+.18,.056), (-7+s*6,82,d+.11,.025))
        limb((-8,82,0,.24), (-6,100,0,.21), (0,114,0,.32))
        ball(-3,116,0,.43,1.13)
        ball(3,107,.13,.255,1.32)
        ball(9,110,.1,.132,1.36)
        limb((-13,85,0,.162), (-23,73,.04,.16), (-35,64,.1,.193),
             (-31,61,.12,.08), (-32,44,.12,.064), (-41,39,.2,.08))
        limb((-2,87,0,.16), (12,95,.1,.174), (22,106,.12,.21), (26,108,.12,.131))
        for i in range(3):
            ball(23+i,105+3*i,.28,.073)
        limb((25,108,.15,.055), (30,128,.16,.054), (35,134,.14,.081), (39,137,.12,.17))
    else:
        # Stocky, hooded worshipper with a long drooping muzzle and broad cuffs.
        limb((-4,11,0,.69), (-6,25,0,.68), (-5,47,0,.6), (-3,68,0,.52), (0,77,0,.37))
        for s in (-1,1):
            d = s*.41
            ball(8+s*14,6-17*d,d,.31,.62)
            limb((-8,70,d,.23), (-11,59,d,.283), (-6,49,d,.24),
                 (5,45,d,.295), (10,47,d,.19))
            ball(11,46,d,.212,.9)
            for i in range(3):
                ball(12+i*2,43+i*2,d+.11,.072)
            limb((-18,11,d,.083), (-16,25,d,.094), (-14,44,d,.045))
        limb((-4,90,0,.42), (3,87,0,.545), (16,77,.06,.51), (22,70,.09,.43))
        ball(-2,88,0,.437)
        ball(22,70,.09,.431,.95)
        for s in (-1,1):
            limb((8,88,.42*s,.1), (18,83,.43*s,.096), (27,71,.34*s,.1), (28,65,.27*s,.065))
        limb((17,78,.39,.07), (21,71,.51,.092), (25,70,.47,.06))
    body.finish("statue %d" % block, voxel=.017)


for spec in ((16,19,16), (17,14,11), (18,14,21), (19,9,16)):
    statue(*spec)


def altar():
    """21. Four scalloped skirts under a circular, fire-filled table."""
    for sx in (-1,1):
        for sz in (-1,1):
            c = 14+.73*sx, 16+.73*sz
            lathe("skirt", c, [ (1.245,1), (1.245,1.14), (1.21,1.22), (1.13,1.24),
                  (1.13,1.39), (1.08,1.47), (1.01,1.5), (1.01,1.66), (.96,1.74),
                  (.89,1.76), (.89,1.92), (.84,2), (.77,2.02), (.77,2.17), (.72,2.25),
                  (.65,2.28), (.65,2.46), (.56,2.54)], "effigy", cap=True)
    c = 14,16
    lathe("table", c, [(1.74,1), (1.74,1.38), (1.59,2.37), (1.52,2.49),
          (1.52,2.65), (1.57,2.71), (1.57,2.92), (1.52,3), (1.43,3), (1.4,2.85)], "effigy", 96)
    lathe("well", c, [(1.43,2.74), (1.43,2.86)], "cinder", 96, cap=True)
    for i in range(165):
        t, r = rng.random()*tau, 1.33*rng.random()**.5
        bead((14+r*cos(t),2.86,16+r*sin(t)), rng.uniform(.033,.107),
             rng.choice(("ruby","cinder","coal","cinder")), .46)
    for r,mat,w in ((1.44,"copper",.027), (1.56,"effigy",.037)):
        hose([(x,2.98,z) for x,z in _arc(14,16,r,0,tau,96)], w, mat)
    for s in (-1,1):
        for r,w,mat in ((.695,.16,"binding"), (.695,.066,"copper"), (.43,.049,"effigy")):
            y = 2.98 if mat == "binding" else 3.06
            plate("sigil", 14+s*r-w/2,y-.13,16-r-w/2,14+s*r+w/2,y,16+r+w/2,mat)
            plate("sigil", 14-r+w/2,y-.13,16+s*r-w/2,14+r-w/2,y,16+s*r+w/2,mat)
        for dx,dz in ((s,0),(0,s)):
            rod("spoke", (14+.72*dx,2.97,16+.72*dz), (14+1.53*dx,2.97,16+1.53*dz), .06, "effigy")
    lathe("boss", c, [(.16,2.85), (.17,3.04), (.1,3.15), (.092,3.44), (.015,3.58)], "effigy", 32)
    for dx,dz in ((1,0),(0,1),(-1,0),(0,-1)):
        def at(r,y,d=0):
            return 14+dx*r-dz*d, y, 16+dz*r+dx*d
        mount = Carving()
        for s in (-1,1):
            mount.sweep([(at(1.33,2.61,s*.2),.129), (at(1.51,3.01,s*.29),.085),
                         (at(1.56,3.37,s*.39),.046), (at(1.55,3.72,s*.49),.007)])
        if dx+dz < 0:
            mount.oval(at(1.48,2.88),.34,.16,.34)
            bead(at(1.48,3.42),.246,"moon",1.14)
            LAMPS.append((at(1.48,3.96),.029,.21,"E0E7FF"))
        else:
            mount.oval(at(1.48,2.62),.305,.31,.305)
            mount.oval(at(1.77,2.48),.227,.159,.227)
            mount.oval(at(1.56,2.23),.153,.17,.153)
            mount.oval(at(1.72,2.05),.228,.069,.228)
            for s in (-1,1):
                bead(at(1.698,2.75,.163*s),.052,"ruby")
                bead(at(1.948,2.48,.074*s),.034,"pit")
        mount.finish("altar finial",voxel=.014)
    LAMPS.append(((14,3.63,16),.078,.63,"FF4215"))


altar()
bpy.context.view_layer.update()
key = light("SUN", "key", (18,30,30), "FFE9D2", 1.32, angle=math.radians(20))
aim(key, (14,6,14))
for at,power,size,colour in LAMPS:
    light("POINT", "lamp", at, colour, 125*power, shadow_soft_size=size)
fill("9AA8AE", .62)
bake(a, WINDOW, steps, proxy)

# Painting brief: santuario_edict.png, 1.03:1 width to height, used twice.
# A close crop of the pale grey-ivory parchment alone, faintly foxed and
# rubbed at the edges. A short centred heading in faded charcoal, then about
# twelve uneven, closely spaced lines of tiny angular black script, in three
# groups, with a shorter last line. Leave the lower left quiet for the seal.
# The seal, ironwork, backing and curled edges are modelled separately.
