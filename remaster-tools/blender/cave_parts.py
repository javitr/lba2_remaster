"""Rock, water and ironwork for the Citadel sewers. Coordinates are brick corners."""
import math
import random

import bmesh

from house_kit import M, Nodes, P, add, box, frame, paint, rod, scene, sheet
from sewer_parts import stone


def pool_material(name, shallow=False):
    n = Nodes(name)
    v = n.uv(1, 2.7, "Object")
    wave = n.noise(v, 1.18, 3, .56, .42)
    c = n.ramp(wave, (.24, "244854"), (.48, "5C9398"), (.59, "78B2B4"),
               (.65, "BBE8E2"), (.73, "659998"))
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
    limestone=stone("limestone", "393537", "75736B", "ACA99B", .108),
    worn=stone("worn", "56514E", "827F76", "AAA69A", .032),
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


def rock_wall(axis, x, y, z, length, height, seed, width=1):
    """A continuous broken lip, leaning folds and differently eroded feet."""
    rng = random.Random(seed)
    rand = rng.uniform
    rings = []
    s = 0
    while s < length:
        end = min(length, s + rand(.52, 1.56))
        depth, lean, drop = rand(.76, 1), rand(-.18, .18), rand(.04, .56)
        for t, bulge in ((0, 0), (.23, .66), (.53, 1), (.81, .83)):
            u = s+t*(end-s)
            if u >= length-.045:
                break
            reach = .65+(depth-.65)*bulge
            top = height - rand(.02, .22) - .29*(1-bulge)
            foot = (1-bulge)*rand(.36, .96)+drop*bulge
            section = ((.06, foot+.12), (.015, .53*height), (.04, top-.43),
                       (.27, top-.04), (.49, top), (.74, top-rand(.07,.38)),
                       (reach, .76*height), (reach-rand(.01,.17), .54*height),
                       (reach, .34*height), (.92*reach, foot), (.48, foot+.06))
            ring = []
            for d, h in section:
                a = u + min(u, length-u, .48)*2*(lean*(h/height-.5)+rand(-.047,.047))
                b = width*min(1, max(0, d+rand(-.048,.048)))
                ring.append((x+a, y+h, z+b) if axis == "x" else (x+b, y+h, z+a))
            rings.append(ring)
        s = end
    rings.append([(x+length, h, b) if axis == "x" else (a, h, z+length)
                  for a, h, b in rings[-1]])
    sweep("crag", rings, "limestone" if axis == "x" else "cave")
    # Keep the inside of a bank continuous beneath its irregular overhang.
    if axis == "x":
        box("bank", x,y,z, x+length,y+height-.64,z+.36*width, "cave", 0)
    else:
        box("bank", x,y,z, x+.36*width,y+height-.64,z+length, "cave", 0)


def rock_arch(x, y, z, width, height, seed, depth=1):
    """Horseshoe cut through rough limestone. One sweep through both jambs."""
    rng = random.Random(seed)
    rise = width*.57
    radius = (width-depth)/2
    spring = height-rise-depth
    path = [(0, spring*i/12) for i in range(12)]
    path += [(math.pi*i/32, spring) for i in range(33)]
    path += [(math.pi, spring*i/12) for i in reversed(range(12))]
    rings = []
    for t, h in path:
        ring = []
        for i in range(12):
            a = math.tau*i/12
            r = depth*rng.uniform(.39, .51)
            u = width/2-(radius+r*math.cos(a))*math.cos(t)
            v = h+(rise+2*r*math.cos(a))*math.sin(t)
            ring.append((x+u, y+v, z+depth/2+r*math.sin(a)))
        rings.append(ring)
    sweep("natural arch", rings, "limestone")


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
                    box("sett", a+.009,y-.14,b+.01, end-.009,y,b+.49,
                        tone, rng.uniform(.009,.016), carve=False)
                linked(("sett", tone, end-a, rng.randrange(4)), a,y,b, sett)
                a = end
            cursor = stop
