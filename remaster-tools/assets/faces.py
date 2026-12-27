"""Faces in rest coordinates. X across, Y up, Z towards the viewer."""
from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class Face:
    group: int
    skin: int                   # original ramp entry, before people.tint
    remove: tuple               # loose marks
    eye: tuple                  # half spacing, height, radius
    mouth: tuple                # height, half width, corner rise, lip thickness
    nose: tuple = ()            # height, half width, projection, or keep the sculpt
    iris: tuple = (.38, .22, .13)
    lid: float = .32            # height above centre, in radii
    tilt: float = 0             # rise towards the ear
    brow: bool = False
    rouge: bool = False
    repaint: tuple = ()         # marks sewn into the head
    glasses: bool = False
    bridge: bool = False
    lash: float = 0
    lower: float = .62
    folds: bool = False


@dataclass(frozen=True)
class Tube(Face):
    # Marks cross animation groups and share colours with props. For tubes
    # remove and repaint name original polygon indices, not palette entries.
    iris: tuple = (.12, .43, .68)
    lid: float = .61
    stretch: float = 2.45
    mouth_group: int = None
    child: "Tube" = None


TALL = Face(17, 28, (16,), (35, 1276, 23), (1218, 48, -7, 5), (1243, 13, 16), bridge=True)
OLD = Face(6, 32, (201,), (62, 1196, 31), (1070, 30, -7, 5),
           iris=(.15, .53, .66), lid=.22, tilt=.23, brow=True, folds=True)
MUSICIAN = Tube(3, 84, (0, 1, 2, 3, 4), (44, 874, 36), (625, 78, 4, 10), (760, 23, 24),
                repaint=(27, 28))
CHILD = Tube(8, 86, (5, 6), (26, 388, 21), (292, 23, 4, 6), (325, 11, 12),
             repaint=(1, 2, 7, 8, 9, 10), mouth_group=7, lid=.69)
FACES = {
    186: replace(MUSICIAN, eye=(44, 890, 36), stretch=2.2, repaint=(9, 10)),
    187: MUSICIAN,
    191: Tube(3, 82, (3, 4), (47, 915, 38), (640, 84, 27, 12), (790, 24, 25),
              repaint=(0, 1, 2, 5, 6, 7, 8, 13, 14), lid=.72, lower=.5, tilt=-.06),
    205: Tube(4, 85, (3, 4), (40, 870, 33), (652, 32, 3, 19), (758, 18, 19),
              repaint=(0, 11, 12, 13, 14, 371, 372, 373), lash=.11, rouge=True,
              tilt=.09, lid=.68, child=CHILD),
    206: Tube(2, 86, (6, 7), (26, 351, 21), (259, 42, -10, 7), (290, 12, 13),
              repaint=(0, 1, 2, 3, 4, 5, 8, 9, 10, 11), lid=.35, tilt=.22),
    37: replace(TALL, tilt=.16, brow=True, repaint=(16,), lower=.51),
    44: replace(TALL, skin=24, remove=(176, 67), eye=(39, 1300, 25), lid=.26, tilt=.12,
                mouth=(1216, 27, -2, 8), nose=(1254, 14, 17), rouge=True, lash=.065),
    61: replace(TALL, eye=(32, 1274, 21), tilt=-.16, brow=True,
                mouth=(1213, 22, 1, 4), nose=(1241, 12, 14)),
    170: replace(TALL, eye=(39, 1242, 24), tilt=-.2, brow=True,
                 mouth=(1166, 32, -6, 5), nose=(1202, 15, 17)),
    180: replace(TALL, eye=(38, 1320, 25), tilt=.23, brow=True, lower=.51,
                 mouth=(1250, 21, -2, 5), nose=(1287, 15, 18)),
    189: Face(6, 32, (200, 71), (29, 1164, 19), (1110, 14, -2, 8),
              nose=(1137, 10, 8), iris=(.14, .47, .59), lid=.24, rouge=True, repaint=(30,), lash=.13),
    201: Face(14, 32, (), (41, 1161, 24), (1082, 23, 1, 4),
              nose=(1113, 13, 10), iris=(.11, .3, .46), repaint=(197, 218), bridge=True),
    46: replace(OLD, skin=30, remove=(), eye=(66, 1180, 21), glasses=True, brow=False, folds=False),
    84: replace(OLD, remove=(73,), iris=(.7, .17, .15)),
    153: OLD,
    155: replace(OLD, skin=34),
}
for alias, source in {45: 44, 47: 46, 48: 46, 85: 84, 154: 153}.items():
    FACES[alias] = FACES[source]


def prepare(face, body, rest, tri, uv, tag):
    """Remove only detached patches. Give integral marks a neighbouring skin tag."""
    keep = np.ones(len(body.faces), bool)
    source = np.arange(len(keep))
    skin = []
    x, y, r = face.eye
    if isinstance(face, Tube):
        keep[list(face.remove)] = False
        source[list(face.repaint)] = -1
    for i, (points, colour, _, _) in enumerate(body.faces):
        ids = list(points)
        if not np.all(body.point_group[ids] == face.group):
            continue
        a, b, z = rest[ids].mean(0)
        if z <= 0:
            continue
        if colour == face.skin:
            skin.append(((abs(a) - x)**2 + (b - y)**2, i))
        if isinstance(face, Tube):
            continue
        if colour in face.repaint and (colour not in face.remove or b < y - r):
            source[i] = -1
        elif colour in face.remove:
            keep[i] = False
    skin_tag = min(skin)[1]
    source[source < 0] = skin_tag
    good = keep[tag]
    return tri[good], uv[good], source[tag[good]], skin_tag


def tube_surface(face, body, tag):
    """Include skin next to the sewn panels, even inside 205's Cupid's bow."""
    groups = {face.group}
    for i in face.repaint:
        groups.update(body.point_group[list(body.faces[i][0])])
    return np.array([colour == face.skin and any(g in groups for g in body.point_group[list(pts)])
                     for pts, colour, _, _ in body.faces])[tag]


def tube_groups(face, tri, slots, count):
    groups = np.full(count, face.group)
    if face.mouth_group is not None:
        groups[tri[(slots == LIP) | (slots == LINE)]] = face.mouth_group
    return groups


def cast(surface, x, y):
    """Frontmost barycentric hit at each sample. Work one scanline at a time."""
    a, b, c = surface.transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    det = np.where(abs(det) < 1e-8, np.nan, det)
    out = []
    for xx, yy in zip(x, y):
        dx, dy = xx[:, None] - a[:, 0], yy[:, None] - a[:, 1]
        s = (dx * v[:, 1] - dy * v[:, 0]) / det
        t = (dy * u[:, 0] - dx * u[:, 1]) / det
        hit = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1.000001)
        out.append(np.where(hit, a[:, 2] + s * u[:, 2] + t * v[:, 2], -np.inf).max(1))
    return np.array(out)


def nose_height(face, x, y):
    """Smooth rise from the brow, a rounded tip, paired alae and a short underside."""
    tip, width, reach = face.nose
    u, v = abs(x)/width, (y-tip)/width
    t = np.clip((face.eye[1]-y)/(face.eye[1]-tip), 0, 1)
    bridge = t*t*(3-2*t) * np.exp(-(u/(.55 + .22*t))**2)
    bulb = np.exp(-((u/.68)**2 + (v/.65)**2))
    wings = np.exp(-(((u-.78)/.38)**2 + ((v+.22)/.38)**2))
    base = np.clip(1 + v/.86, 0, 1)
    return reach * base**2*(3-2*base) * (.44*bridge + .37*bulb + .22*wings)


def shape_nose(face, v, tri, uv, tag, w, hard):
    """Bisect long edges locally before lifting the skin itself. The split decision
    belongs to the edge, so both incident triangles always use the same midpoint."""
    tip, width, _ = face.nose
    top = face.eye[1]
    step = width / 3.5
    while True:
        # Edges touching the working area, including coarse edges crossing it.
        edges = np.stack([tri, tri[:, [1, 2, 0]]], -1)
        p, q = v[tri], v[tri[:, [1, 2, 0]]]
        x, y = np.moveaxis((p[..., :2]+q[..., :2])/2, -1, 0)
        length = np.linalg.norm(q-p, axis=2)
        pad = length/2
        near = ((abs(x) < 1.4*width + pad) & (y > tip-width-pad) &
                (y < top+pad) & (np.minimum(p[..., 2], q[..., 2]) > 0) &
                (length > step) & (w[edges, face.group] > .999).all(-1))
        if not near.any():
            break
        # Pick the longest eligible edge per triangle. Defer any edge whose
        # neighbour picked another one. The edge index breaks equal-length ties.
        pairs, index = np.unique(np.sort(edges[near], axis=1), axis=0, return_inverse=True)
        rank = np.full(tri.shape, -1)
        rank[near] = index.ravel()
        longest = np.where(near, length, -1).max(1)
        choice = np.where(length == longest[:, None], rank, -1).max(1)
        defer = np.unique(rank[near & (rank != choice[:, None])])
        rows, a = np.where(near & (rank == choice[:, None]) & ~np.isin(rank, defer))
        selected, inverse = np.unique(rank[rows, a], return_inverse=True)
        ends = pairs[selected]
        m = len(v) + inverse.ravel()
        for i, pair in enumerate(ends, len(v)):
            if tuple(pair) in hard:
                hard.update((end, i) for end in pair)
        extra = np.zeros((len(ends), w.shape[1]))
        extra[:, face.group] = 1
        w = np.vstack([w, extra])
        v = np.vstack([v, v[ends].mean(1)])
        b = (a+1)%3
        right = tri[rows].copy()
        right[np.arange(len(rows)), a] = m
        tri[rows, b] = m
        tri = np.vstack([tri, right])
        other = uv[rows].copy()
        half = (uv[rows, a] + uv[rows, b])/2
        other[np.arange(len(rows)), a] = half
        uv[rows, b] = half
        uv = np.concatenate([uv, other])
        tag = np.concatenate([tag, tag[rows]])
    at = (w[:, face.group] > .999) & (v[:, 2] > 0)
    v[at, 2] += nose_height(face, v[at, 0], v[at, 1])
    return v, tri, uv, tag, w


# Material slots after the original faces and extras.
WHITE, LID, BROW, NOSE, LIP, LINE = range(6)


def sculpt(face, surface, glasses=None):
    """Continuous grids from bottom to top. The outer rows tuck into the skin."""
    vertices, triangles, tags = [], [], []

    def patch(x, y, height, material):
        z = cast(surface, x, y)
        if not np.isfinite(z).all():
            raise ValueError(f"face outside head at {x[~np.isfinite(z)][0]}, {y[~np.isfinite(z)][0]}")
        z += height
        if glasses is not None and WHITE in np.atleast_1d(material):
            cover = cast(glasses, x, y)
            z = np.where(np.isfinite(cover), np.minimum(z, cover - 4), z)
        start = sum(map(len, vertices))
        vertices.append(np.stack([x, y, z], -1).reshape(-1, 3))
        i = np.arange(x.size).reshape(x.shape)[:-1, :-1] + start
        n = x.shape[1]
        triangles.append((i[..., None] + [0, 1, n+1, 0, n+1, n]).reshape(-1, 3))
        tags.append(np.repeat(np.broadcast_to(material, (len(i),)), 2 * (n - 1)))

    cx, cy, r = face.eye
    for side in (-1, 1):
        u = np.linspace(-1, 1, 17)
        span = np.sqrt(1.01 - u*u)
        slope = side * face.tilt * u
        low = slope - face.lower * span
        high = slope + face.lid * span
        if isinstance(face, Tube):
            # Stretch the opening without pushing the cornea farther out.
            rows = np.vstack([slope-span, low-.22*span, low-.10*span, low-.04*span,
                              np.linspace(low, high, 9), high+.04*span, high+.09*span,
                              high+.19*span, slope+span])
            roll = np.array([-.12, .02, .10, .09, *([0]*9), .10, .12, .04, -.12])
            dome = np.sqrt(np.maximum(0, 1.01-u*u-(rows-slope)**2))
            depth = r * (.58*dome - .12 + roll[:, None]*span)
            patch(side*cx + r*np.broadcast_to(u, rows.shape), cy + r*face.stretch*rows,
                  depth, [LID]*4 + [WHITE]*8 + [LID]*4)
            continue
        # The white ends at the lid margins. A rolled edge, then a shallow crease.
        rows = np.vstack([slope - span, low - .24*span, low - .1*span, low - .04*span,
                          np.linspace(low, high, 7), high + .05*span, high + .16*span,
                          high + .46*span, slope + .97*span])
        roll = np.array([-.12, .02, .09, .09, *([0]*7), .11, .12, .05, -.12])
        if face.folds:
            roll[1:4] = (.085, .16, .12)
        dome = np.sqrt(np.maximum(0, 1.01 - u*u - (rows - slope)**2))
        depth = r * (.68 * dome - .15 + roll[:, None] * span)
        patch(side*cx + r*np.broadcast_to(u, rows.shape), cy + r*rows, depth,
              [LID]*4 + [WHITE]*6 + [LID]*4)
        if face.brow:
            u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 5))
            arch = .87 + side*face.tilt*1.6*u + .14*(1-u*u)
            patch(side*cx + r*u, cy + r*(arch + .13*v*(1-.65*u*u)),
                  r*(.24*(1-v*v)*(1-u*u) - .035), BROW)

    if face.nose and not face.bridge:
        y, width, reach = face.nose
        u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, 11))
        radius = u*u + v*v
        rise = v if isinstance(face, Tube) else 1.38*v + .32*v*v
        patch(width*u, y + width*rise,
              reach*(np.sqrt(np.maximum(0, 1-radius)) - .13), NOSE)

    y, width, bend, thick = face.mouth
    u, v = np.meshgrid(np.linspace(-1, 1, 17), [-1, -.76, -.48, -.21, -.16, .16, .21, .5, .76, 1])
    taper = np.sqrt(1.015 - u*u)
    if isinstance(face, Tube) and face.rouge:
        # Cupid's bow above the seam, a point below.
        taper *= np.where(v > 0, .54 + .65*np.exp(-((abs(u)-.48)/.32)**2),
                          1.22 - .75*abs(u))
    profile = np.array([-.24, .38, .78, .65, .4, .4, .72, .87, .4, -.24])
    patch(width*u, y + bend*u*u + thick*v*taper, thick*(profile[:, None]*taper - .08*u*u),
          [LIP]*4 + [LINE] + [LIP]*4)
    return np.vstack(vertices), np.vstack(triangles), np.concatenate(tags)


def paint(face, c, slot, p, skin):
    c[slot == LID] = skin * (.98, .92, .9)
    c[slot == BROW] = skin * (.45, .36, .32)
    c[slot == NOSE] = skin * (1.05, .98, .95)
    c[slot == LIP] = (.63, .12, .14) if face.rouge else skin * (.99, .66, .64)
    c[slot == LINE] = (.13, .055, .05)
    eye = slot == WHITE
    x, y, r = face.eye
    q = p[eye, :2].copy()
    q[:, 0] = (abs(q[:, 0]) - x) / r
    if isinstance(face, Tube):
        q[:, 1] = (q[:, 1] - y) / (r*face.stretch) - face.tilt*q[:, 0]
    else:
        q[:, 1] = (q[:, 1] - y) / r - face.tilt*q[:, 0]
    if face.lash:
        span = np.sqrt(np.maximum(0, 1.01 - q[:, 0]**2))
        gap = face.lid*span - q[:, 1]
        ink = np.clip((face.lash*span*(1 + .3*q[:, 0]) - gap)/.035 + .5, 0, 1)
    if isinstance(face, Tube):
        q = (q + (.13, .045)) / (.56, .31)
    else:
        q = (q + (.09, .035)) / (.41, .47)
    radius = np.linalg.norm(q, axis=1, keepdims=True)
    iris = np.array(face.iris) * (1.12 - .38*np.clip(q[:, 1:], -1, 1))
    iris *= 1 - .5*np.clip((radius-.73)*4, 0, 1)
    iris = .035 + (iris-.035)*np.clip((radius-.4)*9, 0, 1)
    white = np.array([.95, .94, .91]) * (1 - .12*np.clip(q[:, 1:], 0, 1))
    colour = iris + (white-iris)*np.clip((radius-.93)*9, 0, 1)
    glint = np.linalg.norm(q - (-.29, .29), axis=1, keepdims=True)
    c[eye] = colour + (1-colour)*np.clip((.26-glint)*11, 0, 1)
    if face.lash:
        c[eye] += ink[:, None] * (np.array([.095, .055, .045]) - c[eye])
        if isinstance(face, Tube):
            lid = slot == LID
            u = (abs(p[lid, 0])-x)/r
            v = (p[lid, 1]-y)/(r*face.stretch) - face.tilt*u
            h = v - face.lid*np.sqrt(np.maximum(0, 1.01-u*u))
            # Three tapered lashes swept out from the eye liner.
            dist = np.min(abs(u[:, None] - .65*h[:, None] - [.02, .32, .61]), axis=1)
            ink = np.clip((.09 - .35*h - dist)/.035, 0, 1) * (h >= -.01)
            c[lid] += ink[:, None] * (np.array([.095, .055, .045]) - c[lid])

    # Work in the skin's existing paint, preserving grain and lighting.
    if face.bridge or face.folds:
        front = (slot < 0) & (p[:, 2] > 0) & (abs(p[:, 0]) < 65) & (abs(p[:, 1] - y) < 150)
        a, b = abs(p[front, 0]), p[front, 1]
        if face.bridge:
            tip, width, _ = face.nose
            warmth = np.exp(-((a/width)**2 + ((b-tip)/width)**2)*2)
            c[front] *= 1 + warmth[:, None] * (.035, -.012, -.025)
        if face.folds:
            t = np.clip((1154 - b)/65, 0, 1)
            d = a - (25 + 23*t + 5*np.sin(np.pi*t))
            crease = .17*np.exp(-(d/3.5)**2) - .065*np.exp(-((d-6)/5)**2)
            c[front] *= (1 - crease*np.sin(np.pi*t))[:, None]
