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
    limestone=stone("limestone", "303632", "62695F", "969E90", .065),
    worn=stone("worn", "3D4641", "696F65", "969E90", .032),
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


# Shared, chipped blocks centred on the origin. Local Z follows the course
# normal, so the very same stones can turn through the crown of the arch.
_rocks = {}


def _boulder(rng, x, y, z, w, h, d, angle=0):
    variant = rng.randrange(20)
    if variant in _rocks:
        o = _rocks[variant].copy()
        scene.collection.objects.link(o)
    else:
        cut = random.Random(731+variant)
        bm = bmesh.new()
        # Split each corner into three fracture points. The convex envelope
        # leaves broad planes between the breaks rather than rounded pebbles.
        for i in (-1,1):
            for j in (-1,1):
                for k in (-1,1):
                    chip = cut.uniform(.13,.36)
                    for axis in range(3):
                        p = [s*(.5-cut.uniform(0,.055)) for s in (i,j,k)]
                        p[axis] *= 1-chip*cut.uniform(1,2.1)
                        bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=list(bm.verts))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        o = add("rubble", bm, "limestone", .009, carve=False, segments=1)
        _rocks[variant] = o
    # The parent stretches height for the game camera. Rotate before that
    # stretch, in physical brick units, and respect the caller's local frame.
    origin = P(x,y,z)
    across = P(x+1,y,z)-origin
    o.location = origin
    o.rotation_euler = (0, angle, math.atan2(across.y, across.x))
    o.scale = (w, d, h*.5)


def rock_wall(axis, x, y, z, length, height, seed, width=1):
    """Staggered rubble with a recessed dark core behind the open joints."""
    rng = random.Random(seed)
    rand = rng.uniform
    rows = max(1, round(height/1.8))
    pitch = height/rows
    along_x = axis == "x"
    dx, dz = (length, .61*width) if along_x else (.61*width, length)
    box("bank", x,y+.16,z, x+dx,y+height-.37,z+dz, "cleft", 0)
    phases = [rand(0,math.tau) for _ in range(rows+1)]

    def seam(i, u):
        return y+i*pitch+.14*pitch*math.sin(1.86*u+phases[i])

    for row in range(rows):
        u = 0
        while u < length:
            remaining = length-u
            span = rand(.46,.79) if not u and row%2 else rand(.65,1.08)
            if remaining <= 1.15:
                span = remaining
            else:
                span = min(span, remaining-.42)
            centre = u+span/2
            bottom = seam(row,centre)-.19 if row else y+rand(-.08,.24)
            if not row and rng.random() < .18:
                bottom = y-rand(.21,.38)
            top = seam(row+1,centre)+.19 if row+1 < rows else y+height-rand(-.07,.26)
            # Width varies independently of the course above. Leave some
            # exposed shoulders for highlights, especially near the water.
            reach = width*rand(.80,1.02)
            depth = reach-width*rand(0,.12)
            offset = reach-depth/2
            span3d = min(1.2,span+.115)
            a,b = (centre,offset) if along_x else (offset,centre)
            w,d = (span3d,depth) if along_x else (depth,span3d)
            _boulder(rng,x+a,(bottom+top)/2,z+b,w,top-bottom,d)
            u += span


def rock_arch(x, y, z, width, height, seed, depth=1):
    """Broken jambs and radial stones following the original elliptical opening."""
    rng = random.Random(seed)
    rise = width*.57
    radius = (width-depth)/2
    spring = height-rise-depth
    cx, cz = x+width/2, z+depth/2
    # Mortar stays well inside the ring and never crosses the opening.
    rings = []
    path = [(0,0)] + [(math.pi*i/24,spring) for i in range(25)] + [(math.pi,0)]
    for t,h in path:
        rings.append([(cx-(radius+r*depth)*math.cos(t),
                       y+h+(rise+2*r*depth)*math.sin(t), cz+b*depth)
                      for r,b in ((-.29,-.29),(.29,-.29),(.29,.29),(-.29,.29))])
    sweep("arch joints", rings, "cleft")
    for sign in (-1,1):
        count = max(1,round(spring/1.65))
        lo = 0
        for i in range(count):
            hi = spring if i == count-1 else spring*(i+1)/count+rng.uniform(-.18,.18)
            _boulder(rng,cx+sign*radius,y+(lo+hi)/2,cz,
                     depth*rng.uniform(.91,1.02),hi-lo+.22,depth*rng.uniform(.86,1))
            lo = hi
    count = max(5,round(math.pi*(radius+rise/2)/1.44))
    left = 0
    for i in range(count):
        right = math.pi if i == count-1 else (i+1+rng.uniform(-.12,.12))*math.pi/count
        t = (left+right)/2
        tangent = math.hypot(radius*math.sin(t), rise*.5*math.cos(t))
        angle = math.atan2(radius*math.sin(t), rise*.5*math.cos(t))
        _boulder(rng,cx-radius*math.cos(t),y+spring+rise*math.sin(t),cz,
                 depth*rng.uniform(.88,1.01),2*(right-left)*(tangent+.36*depth),
                 depth*rng.uniform(.89,1),angle)
        left = right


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
