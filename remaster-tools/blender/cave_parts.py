"""Rock, water and ironwork for the Citadel sewers. Coordinates are brick corners."""
import math
import random

import bmesh
from mathutils import Vector, noise

from house_kit import M, Nodes, P, add, box, frame, paint, rod, scene, sheet
from sewer_parts import stone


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


def crag_material(tones=("191716", "504D47", "7E7B73", "B2AFA6"), hollow="141212"):
    """Grey rock, black in the clefts and pale along the folds; the mesh carries how deep each point lies."""
    n = Nodes("crag")
    v = n.uv(1, 1, "Object")
    grit = n.noise(v, 11, 5, .7)
    depth = n.new("ShaderNodeAttribute", attribute_name="fold")
    c = n.ramp(depth.outputs["Color"], *zip((.04, .24, .50, .80), tones))
    c = n.mix(n.ramp(grit, (.36, .5), (.62, 0.)), c, "2E2B29")
    ao = n.new("ShaderNodeAmbientOcclusion", samples=6)
    ao.inputs["Distance"].default_value = .16
    return n.done(n.surface(n.mix(ao.outputs["AO"], hollow, c), .86, n.bump(grit, .5, .03), spec=.22))


def grooved(name, tone):
    """A dull polish that goes black wherever something stands close."""
    n = Nodes(name)
    ao = n.new("ShaderNodeAmbientOcclusion", samples=12)
    ao.inputs["Distance"].default_value = .2
    c = n.ramp(ao.outputs["AO"], (.42, "0D0C0E"), (.72, "4F4D4B"), (.95, tone))
    grain = n.noise(n.uv(1, 1, "Object"), 30, 4)
    return n.done(n.surface(c, .42, n.bump(grain, .12, .01), metal=.2, coat=.2))


M["crag"] = crag_material()


def _fold(p):
    """Broken slanting folds, 0 in a cleft and 1 on a crest."""
    a = noise.noise(p*.9)*.55
    b = noise.noise(p*.9+Vector((31, 7, 3)))*.55
    q = Vector((p.x+.42*p.z+a, p.y-.42*p.z+b, p.z*.56+a))
    big = 1-min(1, abs(noise.noise(q*1.75))*2.7)
    small = 1-min(1, abs(noise.noise(q*3.9+Vector((9, 2, 5))))*2.4)
    lump = .5+.5*noise.noise(p*1.15+Vector((4, 4, 4)))
    return max(0, min(1, .56*big+.26*small+.40*lump-.02))


def soft_fold(p):
    """Broad worn lumps with a few thin clefts. A room uses it with `cave_parts.FOLD[0] = soft_fold`."""
    q = p+Vector((noise.noise(p*1.1), noise.noise(p*1.1+Vector((31, 7, 3))), noise.noise(p*1.1+Vector((5, 40, 8)))))*.45
    q = Vector((q.x, q.y, q.z*1.7))
    lump = .5+.5*noise.noise(q*1.25)
    knob = .5+.5*noise.noise(q*3.1+Vector((9, 2, 5)))
    cleft = max(0, 1-abs(noise.noise(q*1.05+Vector((4, 14, 4))))*11)
    return max(0, min(1, .16+.62*lump+.38*knob-.42*cleft))


FOLD = [_fold]


def rock_wall(axis, x, y, z, length, height, seed, width=1, fine=13):
    """One craggy bank: a rounded box whose skin is folded inwards, so that it never leaves its cells."""
    over = .30                              # runs into the next bank, so that no gap shows between two
    x, z = (x-over, z) if axis == "x" else (x, z-over)
    w, d = (length+2*over, width) if axis == "x" else (width, length+2*over)
    size = (w, height/2, d)
    skin, deep = min(.34, .34*width), .30
    cells = [max(2, round(s*fine)) for s in size]
    bm = bmesh.new()
    layer = bm.loops.layers.color.new("fold")
    points, depth = {}, {}

    def point(key):
        if key in points:
            return points[key]
        at = [size[i]*key[i]/cells[i] for i in range(3)]
        core = [min(max(at[i], skin if i != 1 else 0), size[i]-skin) for i in range(3)]
        out = Vector([at[i]-core[i] for i in range(3)])
        if out.length < 1e-6:
            out = Vector((0, 1, 0))
        out.normalize()
        s = [core[i]+out[i]*skin for i in range(3)]
        f = FOLD[0](P(x+s[0], y+2*s[1], z+s[2]))
        # The foot stands on the edge of its cells: no dark gap over the floor.
        foot = min(1, .15+s[1]*2)
        s = [s[i]+out[i]*(deep*(f-1)*foot+.03) for i in range(3)]
        points[key] = bm.verts.new(P(x+s[0], y+2*s[1], z+s[2]))
        depth[points[key]] = f
        return points[key]

    for i, side in ((0, 0), (0, 1), (2, 0), (2, 1), (1, 1)):
        u, v = [k for k in range(3) if k != i]
        for a in range(cells[u]):
            for b in range(cells[v]):
                quad = []
                for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    key = [0, 0, 0]
                    key[i], key[u], key[v] = side*cells[i], a+da, b+db
                    quad.append(point(tuple(key)))
                face = bm.faces.new(quad)
                for loop in face.loops:
                    f = depth[loop.vert]
                    loop[layer] = (f, f, f, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add("bank", bm, "crag", smooth=True, carve=False)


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
                    box("sett", a+.016,y-.14,b+.018, end-.016,y,b+.482,
                        tone, rng.uniform(.009,.016), carve=False)
                linked(("sett", tone, end-a, rng.randrange(4)), a,y,b, sett)
                a = end
            cursor = stop
