"""Rock, water and ironwork for the Citadel sewers. Coordinates are brick corners."""
import math
import random

import bmesh
from mathutils import Vector, noise

from house_kit import M, Nodes, P, add, box, frame, glow, lathe, paint, rod, scene, sheet
from sewer_parts import stone
from cave_relief import SHAPES, eyes, folds, sculpt


def pool_material(name, shallow=False):
    n = Nodes(name)
    v = n.uv(1, 2.7, "Object")
    wave = n.noise(v, 1.18, 3, .56, .42)
    c = n.ramp(wave, (.24, "3B5F6B"), (.48, "65989D"), (.59, "7DB0B4"),
               (.65, "ADD3D6"), (.73, "689A9F"))
    ao = n.new("ShaderNodeAmbientOcclusion", samples=8)
    ao.inputs["Distance"].default_value = .46
    bank = n.ramp(ao.outputs["AO"], (.54, 0.), (.91, 1.))
    c = n.mix(bank, "18333F", c)
    if shallow:
        patches = n.noise(n.uv(1,1,"Object"), 1.25, 4, .65, .34)
        bed = n.ramp(patches, (.29, "4D4844"), (.55, "89877F"))
        c = n.mix(n.ramp(patches, (.51, 0.), (.54, 1.)), bed, c)
    return n.done(n.surface(c, .26, n.bump(wave, .47, .06), coat=.42))


M.update(
    backwater=pool_material("backwater"),
    shallows=pool_material("shallows", True),
    limestone=stone("limestone", "2E2B28", "69645A", "A09989", .065),
    worn=stone("worn", "47443E", "706D66", "92908A", .032),
    cleft=paint("cleft", "262C29", .94, bump=.6),
    damp=stone("damp", "223139", "425D62", "889891", .022),
    blued=paint("blued", "1D3445", .36, .58, bump=.36, coat=.18),
    edge=paint("edge", "58737B", .35, .68),
    weed=paint("weed", "172229", .87))


# Build each repetitive piece once, including its modifiers. Copies keep the
# GameWorld parent, so displacements here are in unstretched Blender units.
_templates = {}


def linked(key, x, y, z, build):
    if key not in _templates:
        before = set(scene.objects)
        build()
        _templates[key] = (P(x, y, z), tuple(set(scene.objects) - before))
    else:
        origin, objects = _templates[key]
        for source in objects:
            o = source.copy()
            o.location += P(x, y, z) - origin
            scene.collection.objects.link(o)


def sweep(name, rings, mat):
    """Closed sections through a rock rib. Triangulate the twisted facets."""
    bm = bmesh.new()
    last = None
    for ring in rings:
        row = [bm.verts.new(P(*p)) for p in ring]
        if last is None:
            bm.faces.new(row)
        else:
            for k in range(len(row)):
                bm.faces.new((last[k-1], last[k], row[k], row[k-1]))
        last = row
    bm.faces.new(last[::-1])
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    o = add(name, bm, mat)
    o.data.polygons.foreach_set("use_smooth", [True]*len(o.data.polygons))
    o.data.set_sharp_from_angle(angle=math.radians(46))
    return o


def crag_material(tones=("2A2A29", "555350", "76736D", "9D9A93"), hollow="1B1A18"):
    """Grey rock, black in the clefts and pale along the folds; the mesh carries how deep each point lies."""
    n = Nodes("crag")
    v = n.uv(1, 1, "Object")
    # Shear before stretching the grain so the striae follow both walls.
    xyz = n.new("ShaderNodeSeparateXYZ")
    n.put(v, xyz.inputs[0])
    grain = n.new("ShaderNodeCombineXYZ")
    tilt = n.math("MULTIPLY", xyz.outputs[2], .34)
    for i in (0, 1):
        n.put(n.math("ADD", xyz.outputs[i], tilt), grain.inputs[i])
    n.put(n.math("MULTIPLY", xyz.outputs[2], .28), grain.inputs[2])
    vein = n.noise(grain.outputs[0], 8.4, 2.5, .52, .31)
    ridge = n.ramp(vein, (.30, .68), (.43, .95), (.49, .04), (.55, .81), (.72, .46))
    grit = n.noise(v, 32, 4, .64)
    depth = n.new("ShaderNodeAttribute", attribute_name="fold")
    c = n.ramp(depth.outputs["Color"], *zip((.08, .31, .56, .87), tones))
    c = n.mix(n.ramp(ridge, (.08, .46), (.65, 0.)), c, hollow)
    ao = n.new("ShaderNodeAmbientOcclusion", samples=6)
    ao.inputs["Distance"].default_value = .16
    normal = n.bump(ridge, .39, .027, n.bump(grit, .31, .009))
    return n.done(n.surface(n.mix(ao.outputs["AO"], hollow, c), .86, normal, spec=.22))


def grooved(name, tone):
    """A dull polish that goes black wherever something stands close."""
    n = Nodes(name)
    ao = n.new("ShaderNodeAmbientOcclusion", samples=12)
    ao.inputs["Distance"].default_value = .2
    c = n.ramp(ao.outputs["AO"], (.42, "0D0C0E"), (.72, "4F4D4B"), (.95, tone))
    grain = n.noise(n.uv(1, 1, "Object"), 30, 4)
    return n.done(n.surface(c, .42, n.bump(grain, .12, .01), metal=.2, coat=.2))


M["crag"] = crag_material()


def _fold(p, strength=1):
    # Noise turns the current every brick or so: crumpled cloth, not stripes.
    q = p*1.15
    p = p + Vector([noise.noise(q+Vector((31*i, 7*i, 3)))*.62 for i in range(3)])
    lump = noise.noise(q*.8+Vector((4, 14, 4)))
    return max(0, min(1, folds(p.x, p.y, p.z*1.5, strength*(.72+.5*lump)) + .16*lump))


def soft_fold(p, strength=.86):
    return _fold(p, strength)


FOLD = [_fold]


def _orb(name, at, u, h, d, w, b, r, mat, steps=16):
    rings = []
    half = 3 if steps <= 10 else 5
    for i in range(2*half+1):
        t = (i-half)*1.565/half
        rings.append([at(u+w*math.cos(t)*math.cos(a), h+b*math.sin(t),
                         d+r*math.cos(t)*math.sin(a))
                      for a in (math.tau*j/steps for j in range(steps))])
    sweep(name, rings, mat)


M.update(socket_stone=paint("wet stone", "100F13", .17, .18, .04, .6),
         eye_light=glow("ice in stone", "A6DFFF", 1.15))


def rock_wall(axis, x, y, z, length, height, seed, width=1, fine=18, faces=()):
    """Faces are (absolute distance along the bank, elevation, block number)."""
    over = .30
    start = (x if axis == "x" else z)-over

    def at(u, h, d):
        return (u, h, z+d) if axis == "x" else (x+d, h, u)

    group = []
    for a, b, kind in faces:
        if kind == 164:
            group.extend(((a-.41,b+.85,164), (a+.40,b-.64,164)))
        elif kind == 165:
            group.extend(((a-.88,b-.49,165), (a+.62,b+.66,164), (a+1.35,b-.78,166)))
        else:
            group.append((a,b,kind))
    return _bank(at, start, y, length+2*over, height, width, fine,
                 [(a,b,kind,0) for a,b,kind in group], seed)


def _bank(at, start, bottom, length, height, width, fine, faces, seed, closed=False):
    # Local axes along the run, up and towards the viewer. Only the front
    # gets three subdivisions per coarse interval, including its shared rim.
    size = length, height/2, width
    skin = min(.32, width*.34, length*.34, height*.23)
    deep = skin*.92
    cells = [3*max(2, round(s*fine*k/3)) for s,k in zip(size, (1, .72, 1))]
    bm = bmesh.new()
    layer = bm.loops.layers.color.new("fold")
    points, depth = {}, {}

    offset = Vector((seed % 17, seed % 23, 0))

    def field(u, h, d, front):
        p = P(*at(u, h, d))
        f = FOLD[0](p + offset)
        if front:
            for a, b, kind, turn in faces:
                if abs(a-u) < 1.8 and abs(b-h) < 3:
                    dx, dy = u-a, (h-b)/2
                    if turn:
                        dx, dy = -turn*dy, turn*dx
                    f = sculpt(f, dx, dy, kind)
        return f

    def point(key):
        if key in points:
            return points[key]
        pos = [s*i/n for s,i,n in zip(size, key, cells)]
        core = [min(max(v, skin if closed or i != 1 else 0), size[i]-skin) for i,v in enumerate(pos)]
        out = (Vector(pos)-Vector(core)).normalized()
        s = Vector(core)+skin*out
        f = field(start+s.x, bottom+2*s.y, s.z, out.z > .5)
        # Both ends of the bent strip stand on the floor.
        floor = min(s.x, length-s.x) if closed else s.y
        s -= out*(deep*(1-f)*min(1, floor*2))
        points[key] = bm.verts.new(P(*at(start+s.x, bottom+2*s.y, s.z)))
        depth[points[key]] = f
        return points[key]

    def polygon(*keys):
        face = bm.faces.new([point(k) for k in keys])
        for loop in face.loops:
            f = depth[loop.vert]
            loop[layer] = (f, f, f, 1)

    sides = [(0, 0), (0, 1), (1, 1), (2, 0), (2, 1)]
    if closed:
        sides.append((1, 0))
    for i, side in sides:
        u, v = [k for k in range(3) if k != i]
        step = 1 if i == 2 and side else 3

        def key(a, b):
            k = [0, 0, 0]
            k[i], k[u], k[v] = side*cells[i], a, b
            return tuple(k)

        for a in range(0, cells[u], step):
            for b in range(0, cells[v], step):
                left, right = key(a,b), key(a+step,b)
                if v == 2 and b+step == cells[v]:
                    # Stitch the three front edges to one coarse edge.
                    rim = [key(a+j,b+step) for j in range(4)]
                    polygon(left, right, rim[2], rim[1])
                    polygon(left, rim[1], rim[0])
                    polygon(right, rim[3], rim[2])
                else:
                    polygon(left, right, key(a+step,b+step), key(a,b+step))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bank = add("bank", bm, "crag", smooth=True, carve=False)
    for a, b, kind, turn in faces:
        for dx, dy, blue in eyes(kind):
            if turn:
                dx, dy = turn*dy, -turn*dx
            u, h = a+dx, b+2*dy
            r = min(.079, SHAPES[kind][0]*.115)
            # A socket may fall between samples. Seat the eye at the
            # average of the surrounding stone, with just the cap exposed.
            f = sum(field(u+i,h+j,width,True) for i in (-.03,.03) for j in (-.08,.08))/4
            d = min(width-1.16*r, width-deep*(1-f)+.016)
            _orb("socket", at, u,h,d, r,1.76*r,r, "socket_stone", 10)
            if blue:
                _orb("glint", at, u-.15*r,h+.3*r,d+.87*r, .45*r,.84*r,.23*r, "eye_light", 8)
    return bank


def rock_arch(x, y, z, width, height, seed, depth=1, jamb=71):
    """Unroll the two jambs and elliptical crown into one continuous bank."""
    radius = (width-depth)/2
    rise = width*.57
    spring = height-rise-depth
    half = spring/2
    arc = math.pi*radius

    def bend(u, h, d):
        if u < half:
            return x+depth/2-h/2, y+2*u, z+d
        if u > half+arc:
            return x+width-depth/2+h/2, y+2*(spring+arc-u), z+d
        t = (u-half)/radius
        return (x+width/2-(radius+h/2)*math.cos(t),
                y+spring+(rise+h)*math.sin(t), z+d)

    # The unrolled strip runs up the left jamb and down the right.
    faces = [(half*.48, 0, jamb, 1), (half+arc+half*.51, 0, 70, -1),
             (half+arc*.64, 0, 72, 0), (half+arc*.86, 0, 72, 0)]
    _bank(bend, 0, -depth, spring+arc, 2*depth, depth, 18, faces, seed, closed=True)


def horned_head(x, y, z, turn, post, scale=(1, 1, 1)):
    """124/144. Turn in radians from +z. The wizard's pair is narrower."""
    c = x+.5, z+.5
    if post:
        lathe("post", c, [(.47,y),(.48,y+.08),(.44,y+.19),(.43,y+2.04),
                          (.48,y+2.12),(.47,y+2.24),(0,y+2.24)], "cave", 36)
        lathe("collar", c, [(.45,y+1.93),(.49,y+2),(.48,y+2.19),(.42,y+2.28)], "forged", 36)
    if "skull_metal" not in M:
        M.update(skull_metal=paint("black violet steel", "514C5E", .26, .72, .12, .38),
                 lip_metal=paint("burnished ridges", "736B80", .29, .64, .13, .32),
                 maw=paint("throat", "0C0911", .49, bump=.05),
                 iris_metal=paint("iris", "52406B", .21, .46, .06, .48),
                 enamel=paint("old ivory", "D6D1C9", .30, .19, .09, .25, .12))
    co, sn = math.cos(turn), math.sin(turn)

    def at(u, h, d):
        u, d = u*scale[0], d*scale[2]
        return c[0]+co*u+sn*d, y+3.03+(h-3.03)*scale[1], c[1]-sn*u+co*d

    def oval(name, u, h, d, w, b, r, mat="skull_metal"):
        _orb(name, at, u,h,d,w,b,r,mat,16 if w < .25 else 20)

    oval("cranium", 0,3.09,-.058, .571,.96,.49)
    oval("mandible", 0,2.41,.148, .484,.397,.341)
    oval("throat", 0,2.72,.34, .508,.486,.166, "maw")
    for s in (-1, 1):
        rings = []
        for i in range(41):
            t = i/40
            r = .169*(1-t)**.81*(1+.085*math.cos(18*math.pi*t))+.003
            u = s*(.429+.177*t+.036*math.sin(4*t))+.057*t*t
            h = 3.18+(1.77+.07*s)*t
            d = -.018-.22*t*t+.052*s*t
            rings.append([at(u+r*math.cos(a), h, d+r*math.sin(a))
                          for a in (math.tau*j/14 for j in range(14))])
        sweep("fluted horn", rings, "skull_metal")
        oval("jowl", s*.421,2.95,.158,.155,.507,.206)
        u = s*.231
        oval("orbit", u,3.57,.304,.217,.383,.201)
        oval("eye", u,3.55,.411,.153,.285,.153,"enamel")
        oval("iris", u-s*.023,3.54,.547,.077,.148,.029,"iris_metal")
        oval("pupil", u-s*.023,3.54,.571,.037,.086,.016,"maw")
        rings = []
        for i in range(17):
            t = math.pi*i/16
            r = .026+.047*math.sin(t)
            rings.append([at(u+s*(.174+r*math.cos(a))*math.cos(t),
                             3.53+(.265+2*r*math.cos(a))*math.sin(t)+.064*math.cos(t),
                             .452+r*math.sin(a))
                          for a in (math.tau*j/10 for j in range(10))])
        sweep("hooded lid", rings, "skull_metal")
        oval("muzzle", s*.105,3.217,.439,.163,.185,.127)
        oval("nostril rim", s*.105,3.247,.549,.077,.099,.037,"lip_metal")
        oval("nostril", s*.105,3.25,.573,.052,.066,.023,"maw")

    # Follow the curve of the jaw with two corrugated lip rolls.
    for sign in (-1, 1):
        rings = []
        for i in range(41):
            t = math.pi*i/40
            u = .468*math.cos(t)
            h = 2.715+sign*.423*math.sin(t)
            r = .066+.009*math.cos(26*t)+.006*math.cos(17*t)
            rings.append([at(u+r*math.cos(a)*math.cos(t),
                             h+sign*2*r*math.cos(a)*math.sin(t),
                             .532-.96*u*u+r*math.sin(a))
                          for a in (math.tau*j/12 for j in range(12))])
        sweep("lip", rings, "skull_metal")
    for sign, lengths in ((1, (.36,.68,.44,.51,.73,.32)), (-1, (.31,.24,.39,.27,.34))):
        for i, size in enumerate(lengths):
            u = (i-(len(lengths)-1)/2)*.143
            h = 2.715+sign*.403*math.sqrt(1-(u/.468)**2)
            rings = []
            for t in (0,.16,.37,.59,.78,.92,1):
                r = (.075 if sign > 0 else .058)*(1-t**1.5)+.003
                rings.append([at(u*(1-.18*t*t)+r*math.cos(a), h-sign*size*t,
                                 .541-.82*u*u+.035*math.sin(math.pi*t)+r*math.sin(a))
                              for a in (math.tau*j/10 for j in range(10))])
            sweep("tusk", rings, "enamel")


def water(x, y, z, w, d, seed):
    """Opaque surface. A shallow undulation breaks up the reflected lamps."""
    phase = random.Random(seed).uniform(0, math.tau)

    def surface(u, v):
        a, b = x+w*u, z+d*(1-v)
        return a, y+.012*math.sin(13*b+phase+math.sin(5*a)), b
    sheet("pool", surface, math.ceil(4*w), math.ceil(8*d), "backwater", thick=0)


def railing(x, y, z, length, height, seed, turn=0, locked=False):
    """Five square pickets per two bricks, riveted to a pair of rolled flats."""
    rng = random.Random(seed)
    with frame(x, y, z, turn, length, 1):
        for h in (.18*height, .61*height):
            box("rail", -.065, h-.115, .49, length+.065, h+.115, .61,
                "blued", .012, carve=False)
        count = round(2.5*length)
        for i in range(count):
            u = (i+.5)*length/count
            top = height-rng.uniform(0, .055)
            box("picket", u-.069, 0, .396, u+.069, top, .513, "blued", .012, carve=False)
            for h in (.18*height, .61*height):
                rod("rivet", (u,h,.596), (u,h,.648), .042, "edge")
        if locked:
            u, h = length/2, .61*height
            rod("lock", (u,h,.61), (u,h,.73), .16, "brass")
            box("escutcheon", u-.115,h-.52,.61, u+.115,h,.73, "brass", .018, carve=False)
            rod("keyhole", (u,h,.727), (u,h,.745), .065, "iron")
            box("slot", u-.035,h-.38,.726, u+.035,h,.749, "iron", .003, carve=False)


def barred_window(x, y, z, width, height, seed):
    """Recess in the long +X facing wall, black beyond the grille."""
    box("dark", x, y, z, x+.08, y+height, z+width, "weed", 0)
    for b in (z-.15, z+width):
        for i in range(3):
            box("reveal", x+.04, y+i*height/3, b, x+1, y+(i+1)*height/3,
                b+.15, "coping", .017, carve=False)
    box("sill", x, y-.16, z-.15, x+1, y+.02, z+width+.15, "coping", .02)
    railing(x+.39, y, z, width, height, seed, turn=1)


def cluster(x, y, z, w, d, height, seed):
    """A vein of blue nodules, squat outer stones around the main outcrop."""
    rng = random.Random(seed)
    for i in range(7):
        a = i*math.tau/6
        r = min(.43, d*.41)*rng.uniform(.7,1)
        cx = x+w/2 + ((w/2-r)*math.cos(a) if i else 0)
        cz = z+d/2 + ((d/2-r)*math.sin(a) if i else 0)
        h = height*(rng.uniform(.34,.81) if i else 1)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for v in bm.verts:
            u, b, t = v.co*rng.uniform(.92,1.065)
            v.co = P(cx+r*u, y+h*max(0,.47+.51*t), cz-r*b)
        add("nodule", bm, "lapis")


def slab(x, y, z, w, d, seed, inset=.16):
    """Block 92. The inset surface and its pale border finish at y."""
    def build():
        box("flag bed", x,y-1,z, x+w,y-.075,z+d, "bedrock", .025, carve=False)
        box("score", x+.035,y-.11,z+.035, x+w-.035,y-.024,z+d-.035, "joint", 0)
        box("flag", x+inset,y-.09,z+inset, x+w-inset,y,z+d-inset,
            "slate", .009, carve=False)
        b = inset-.028
        for a in (x,x+w-b):
            box("rim", a,y-.14,z, a+b,y,z+d, "coping", .012, carve=False)
        for a in (z,z+d-b):
            box("rim", x+b,y-.14,a, x+w-b,y,a+b, "coping", .012, carve=False)
    linked(("flag", w, d, inset, seed%3), x, y, z, build)


def worn_floor(x, y, z, w, d, rows, seed):
    """Half-brick paving runs over continuous exposed stone. Rows are indexed
    by world z and contain pairs of x limits. Stagger and clip at each scar."""
    rng = random.Random(seed)
    box("floor", x,y-.8,z, x+w,y-.045,z+d, "damp", 0)
    for j in range(2*d):
        b = z+j*.5
        spans = rows.get(int(b), ())
        cursor = x
        for start, stop in [*zip(spans[::2], spans[1::2]), (x+w, x+w)]:
            if start > cursor:
                box("scuff", cursor,y-.06,b, start,y,b+.5, "worn", 0)
            a = start
            while a < stop:
                end = min(stop, math.floor(a+j%2*.5)+1-j%2*.5)
                tone = "sett%d" % rng.randrange(4)
                def sett():
                    box("sett", a+.016,y-.14,b+.018, end-.016,y,b+.482,
                        tone, rng.uniform(.009,.016), carve=False)
                linked(("sett", tone, end-a, rng.randrange(4)), a,y,b, sett)
                a = end
            cursor = stop
