"""Refine the 1997 bodies: their own polygons subdivided, coloured and shaded into HD models.

  py people.py --all | N...  [--jobs 8] [--out DIR] [--pack DIR]

Reads the player's own BODY.HQR. Each mesh is split into clean sheets and solids, smoothed by
Catmull-Clark steps that still pass through the original points, unwrapped and
measured for shade by blender/people.py, and painted from its own palette colours and
texture page. Joints, groups and positions are the original's. Output is private: it holds the game's art.
"""
import argparse
import io
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import faces as portraits
import lba2data as L, models as M

ROOT = Path(__file__).resolve().parents[2]
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
sys.path.insert(0, str(ROOT / "remaster-tools/blender"))
from twinsen_paint import clouds, noise  # noqa: E402

# 156 and 174 are only see-through faces: they stay 1997's.  26, 27, 203 and 204, Zoé, are made by hand in zoe.py.
FIRST = [34, 37, 39, 46, 47, 48, 49, 51, 52, 54, 59, 61, 63, 84, 104, 114, 117, 134, 135, 136, 137, 148, 151, 160, 161, 162,
         165, 169, 170, 171, 172, 173, 176, 177, 208, 209, 210, 32, 123, 113, 40]
REST = [25, 44, 45, 50, 53, 60, 64, 70, 85, 108, 110, 111, 115, 116, 118, 139, 149, 150, 152, 153, 154, 155, 157, 158, 159, 163, 164,
        178, 179, 180, 181, 182, 183, 184, 185, 186, 187, *range(189, 203), *range(205, 208), 109, 119, 127,
        30, 31, 33, 35, 36, 38, 41, 42, 43, 56, 62, 69, 71, 79, 80, 81, 82, 83, 99, 100, 101, 102, 103, 105, 107, 112, 120, 121, 122, 124,
        126, 128, 129, 131, 132, 133, 138, 140, 142, 143, 144, 145, 146, 147]
ELEPHANT = {39, 54, 59, 60, 104, 136, 139, 151, 152, 169, 185, 190, 208}
RABBIT = {32, 40, 63, 64, 111, 113, 117, 118, 134, 135, 148, 149, 150, 160, 161, 172, 183, 184, 199}
HARD = {70, 71, 72, 73, 157, 158, 159, 165, 181, 182, 209, 210}         # built things: every edge stays
SIZE = 1024


# ---------------------------------------------------------------- topology
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def newell(p):
    return sum(np.cross(p[i - 1], p[i]) for i in range(len(p)))


class Mesh:
    """Loops: vertex, edge and face of each corner. Edges join at most two faces."""

    def __init__(self, faces, tag, uv, pair=None):
        self.faces, self.tag, self.uv = faces, tag, uv
        self.start = np.cumsum([0] + [len(f) for f in faces])
        self.vert = np.concatenate(faces)
        self.face = np.repeat(np.arange(len(faces)), np.diff(self.start))
        n = np.diff(self.start)[self.face]
        at = np.arange(len(self.vert))
        self.next = np.where(at + 1 == self.start[self.face] + n, self.start[self.face], at + 1)
        self.prev = np.empty_like(at)
        self.prev[self.next] = at
        a, b = self.vert, self.vert[self.next]
        if pair is None:
            _, self.edge = np.unique(np.stack([np.minimum(a, b), np.maximum(a, b)], 1), axis=0, return_inverse=True)
            self.edge = self.edge.ravel()
        else:
            self.edge = pair
        self.ne = self.edge.max() + 1
        self.uses = np.bincount(self.edge, minlength=self.ne)
        self.ends = np.zeros((self.ne, 2), int)
        self.ends[self.edge] = np.stack([a, b], 1)


def pairs(points, faces):
    """An edge number for each corner. Where more than two faces meet, those that bend least go together,
    never the two sides of one sheet."""
    corner = [(f, i) for f in range(len(faces)) for i in range(len(faces[f]))]
    normal = unit(np.array([newell(points[f]) for f in faces]))
    sets = [frozenset(f) for f in faces]
    by = defaultdict(list)
    for c, (f, i) in enumerate(corner):
        a, b = faces[f][i], faces[f][(i + 1) % len(faces[f])]
        by[min(a, b), max(a, b)].append((c, f, a < b))
    out, number = np.zeros(len(corner), int), 0
    for uses in by.values():
        options = sorted(((normal[f] @ normal[g] - 9 * (sets[f] == sets[g]), c, d) for c, f, s in uses for d, g, t in uses if s and not t), reverse=True)
        used = set()
        for _, c, d in options:
            if c not in used and d not in used:
                used |= {c, d}
                out[c] = out[d] = number
                number += 1
        for c, _, _ in uses:
            if c not in used:
                out[c] = number
                number += 1
    return out


def fans(m, count):
    """Vertices split so that each belongs to one fan of faces. Returns corner vertices and their old numbers."""
    order = np.argsort(m.edge, kind="stable")
    e = m.edge[order]
    k = np.flatnonzero(e[1:] == e[:-1])
    c, d = order[k], order[k + 1]                   # opposite directions: the start of one is the end of the other
    same = m.vert[c] == m.vert[d]
    j = np.concatenate([np.where(same, d, m.next[d]), np.where(same, m.next[d], d)])
    i = np.concatenate([c, m.next[c]])
    n = len(m.vert)
    _, label = connected_components(sp.coo_matrix((np.ones(len(i)), (i, j)), (n, n)), directed=False)
    old = np.zeros(label.max() + 1, int)
    old[label] = m.vert
    return label, old


def divide(m, nv, sharp, pinned=0):
    """One Catmull-Clark step: the matrix from old to new vertices, the new mesh and its sharp edges."""
    nf, ne, size = len(m.faces), m.ne, np.diff(m.start)
    crease = (sharp > 0) | (m.uses == 1)
    loops = np.arange(len(m.vert))
    fp = sp.csr_matrix((1 / size[m.face], (m.face, m.vert)), (nf, nv))
    mid = sp.csr_matrix((np.full(2 * ne, .5), (np.repeat(np.arange(ne), 2), m.ends.ravel())), (ne, nv))
    ef = sp.csr_matrix((np.ones(len(loops)) / m.uses[m.edge], (m.edge, m.face)), (ne, nf)) @ fp
    ep = sp.diags(np.where(crease, 1, .5)) @ mid + sp.diags(np.where(crease, 0, .5)) @ ef
    # vertices
    val = np.bincount(m.vert, minlength=nv)
    q = sp.csr_matrix((1 / val[m.vert], (m.vert, m.face)), (nv, nf)) @ fp
    ve = sp.csr_matrix((np.ones(2 * ne), (m.ends.ravel(), np.repeat(np.arange(ne), 2))), (nv, ne))
    deg = np.asarray(ve.sum(1)).ravel()
    r = sp.diags(1 / np.maximum(deg, 1)) @ ve @ mid
    eye = sp.identity(nv, format="csr")
    n = np.maximum(val, 1)
    soft = sp.diags(1 / n) @ q + sp.diags(2 / n) @ r + sp.diags((n - 3) / n) @ eye
    cr = ve @ sp.diags(crease.astype(float))
    count = np.asarray(cr.sum(1)).ravel()
    line = .5 * eye + sp.diags(.5 / np.maximum(count, 1)) @ cr @ mid
    pick = lambda c: sp.diags(c.astype(float))
    fixed = (count > 2) | ((count == 2) & (np.arange(nv) < pinned))
    vp = pick((count < 2) & ~fixed) @ soft + pick((count == 2) & ~fixed) @ line + pick(fixed) @ eye
    s = sp.vstack([vp, ep, fp]).tocsr()
    quads = np.stack([m.vert, nv + m.edge, nv + ne + m.face, nv + m.edge[m.prev]], 1)
    uv = None
    if m.uv is not None:
        centre = np.stack([np.bincount(m.face, m.uv[:, k], nf) / size for k in (0, 1)], 1)[m.face]
        uv = np.stack([m.uv, (m.uv + m.uv[m.next]) / 2, centre, (m.uv + m.uv[m.prev]) / 2], 1).reshape(-1, 2)
    new = Mesh(quads, m.tag[m.face], uv)
    a = np.zeros(new.ne)
    a[new.edge.reshape(-1, 4)[:, 0]] = np.maximum(sharp[m.edge] - 1, 0)
    a[new.edge.reshape(-1, 4)[:, 3]] = np.maximum(sharp[m.edge[m.prev]] - 1, 0)
    flat = sp.vstack([eye, mid, fp]).tocsr()
    return s, new, a, flat


# ---------------------------------------------------------------- shape
MIDDLE = .5                     # where in its range of light a colour is taken
LEVEL = {1: .56, 2: .74, 3: .58, 5: .4, 6: .54, 8: .58, 9: .58, 10: .55, 14: .54}      # fitted to captures of the game, 1997 beside new


def tint(body, i):
    """A 1997 surface runs up its ramp from its own colour, as far as its normals are long.
    The game's light now does that, so the paint is a colour inside that run."""
    pts, colour, _, kind = body.faces[i]
    if kind == 0:
        return colour
    ramp, low = colour >> 4, colour & 15
    long = [np.linalg.norm(body.normals[p]) for p in pts if p < len(body.normals)]
    # Ramps 1 and 2 are one long ramp of skin, brown to pale: the light goes on from one to the other.
    end = 32 if ramp == 1 else 16
    run = min(16 * np.median(long) / 16384 if long else 16, end - low)
    return ramp * 16 + min(int(round(low + LEVEL.get(ramp, MIDDLE) * run)), end - 2)


def shape(number, body):
    rest, _ = body.pose()
    faces, tag, uv = [], [], []
    for i, (pts, *_), window in zip(range(len(body.faces)), body.faces, body.windows):
        keep = [k for k in range(len(pts)) if pts[k] != pts[k - 1]]
        f = [pts[k] for k in keep]
        if len(set(f)) != len(f) or len(f) < 3 or not newell(rest[f]).any():
            continue
        faces.append(np.array(f))
        tag.append(i)
        uv.append(window[1][keep] if window else np.zeros((len(f), 2)))
    first = Mesh(faces, np.array(tag), np.concatenate(uv), pairs(rest, faces))
    vert, old = fans(first, len(rest))
    faces = [vert[a:b] for a, b in zip(first.start, first.start[1:])]
    m = Mesh(faces, first.tag, first.uv, first.edge)
    p0 = rest[old]
    kinds = np.array([f[3] for f in body.faces])
    normal = unit(np.array([newell(p0[f]) for f in faces]))
    flat = np.isin(kinds[m.tag], (1, 9, 17))
    # How sharp: flat-shaded pieces keep their edges, the rest only rounds its corners less.
    order = np.argsort(m.edge, kind="stable")
    k = np.flatnonzero(m.edge[order][1:] == m.edge[order][:-1])
    f, g = m.face[order[k]], m.face[order[k + 1]]
    bend = (normal[f] * normal[g]).sum(1)
    twin = np.array([set(old[faces[i]]) == set(old[faces[j]]) for i, j in zip(f, g)], bool)
    sharp = np.zeros(m.ne)
    hard = (flat[f] & flat[g]) & (bend < .85)
    if number in HARD:
        shade = np.array([label_of(body, i) for i in range(len(body.faces))])[m.tag]
        hard = ~twin & ((bend < .8) | (shade[f] != shade[g]))
    sharp[m.edge[order[k]]] = np.where(hard, 9, np.where(twin, 9, np.where(bend < .3, 1, 0)))
    corners = len(m.vert)
    levels = 3 if corners * 32 <= 13000 else 2 if corners * 8 <= 22000 else 1
    total, mesh = sp.identity(len(p0), format="csr"), m
    plain = total
    for _ in range(levels):
        s, mesh, sharp, flat_step = divide(mesh, total.shape[0], sharp, len(p0) if number in HARD else 0)
        total, plain = s @ total, flat_step @ plain
    # The control points move until the smooth surface passes near the originals.
    p, own = p0.copy(), total[:len(p0)]
    long = np.linalg.norm(p0[m.ends[:, 0]] - p0[m.ends[:, 1]], axis=1)
    reach = np.bincount(m.ends.ravel(), np.repeat(long, 2), len(p0)) / np.maximum(np.bincount(m.ends.ravel(), minlength=len(p0)), 1)
    for _ in range(6):
        p += .8 * (p0 - own @ p)
        off = p - p0                # few points and long edges would throw it far out
        p = p0 + off * np.minimum(1, .3 * reach / np.maximum(np.linalg.norm(off, axis=1), 1e-9))[:, None]
    v = total @ p
    w = np.asarray((total @ sp.csr_matrix((np.ones(len(old)), (np.arange(len(old)), body.point_group[old])), (len(old), len(body.groups)))).todense())
    tri = mesh.vert.reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    tuv = mesh.uv.reshape(-1, 4, 2)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2)
    ttag = np.repeat(mesh.tag, 2)
    # Sheets: both sides lie on each other, so each goes out a little.
    fn = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    vn = np.zeros_like(v)
    for c in range(3):
        np.add.at(vn, tri[:, c], fn)
    vn = unit(vn)
    near = cKDTree(v).query_pairs(.05, output_type="ndarray")
    if len(near):
        near = near[(vn[near[:, 0]] * vn[near[:, 1]]).sum(1) < -.5]
        lift = np.zeros(len(v))
        lift[near.ravel()] = 5
        ends = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
        link = sp.coo_matrix((np.ones(len(ends)), ends.T), (len(v), len(v))).tocsr()
        most = np.asarray(link.sum(1)).ravel()
        for _ in range(4):              # thin at the rim, so it does not crimp
            lift = np.where(lift > 0, (lift + link @ lift / np.maximum(most, 1)) / 2, 0)
        v += vn * lift[:, None]
    v = sink(v, plain @ p0, tri)
    hard_edges = {tuple(sorted(e)) for e in mesh.ends[sharp > 3].tolist()}
    return v, tri, tuv, ttag, w, hard_edges


def surface(v, tri):
    fn = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    vn = np.zeros_like(v)
    for c in range(3):
        np.add.at(vn, tri[:, c], fn)
    return unit(vn), np.linalg.norm(fn, axis=1) / 2


def sink(v, old, tri):
    """What lay inside another part in 1997 stays inside it: rounding must not bring a torso out through a sleeve."""
    ends = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]])
    count, part = connected_components(sp.coo_matrix((np.ones(len(ends)), ends.T), (len(v), len(v))), directed=False)
    of = part[tri[:, 0]]
    push = np.zeros_like(v)

    def height(points, places, mesh):
        up = unit(np.cross(places[mesh[:, 1]] - places[mesh[:, 0]], places[mesh[:, 2]] - places[mesh[:, 0]]))
        spots = places[mesh].mean(1)
        far, at = cKDTree(spots).query(points, k=min(4, len(mesh)))
        h = ((points[:, None] - spots[at]) * up[at]).sum(2)
        return h, up[at[:, 0]], far[:, 0]

    for b in range(count):
        mesh = tri[of == b]
        if len(mesh) < 60:
            continue
        lo, hi = v[mesh].min((0, 1)) - 20, v[mesh].max((0, 1)) + 20
        mine = np.flatnonzero((part != b) & ((v > lo) & (v < hi)).all(1))
        if not len(mine):
            continue
        before, _, _ = height(old[mine], old, mesh)
        now, up, far = height(v[mine], v, mesh)
        out = (before.max(1) < -.5) & (now.max(1) > -8) & (far < 60) & (now.max(1) < 40)
        push[mine[out]] = -up[out] * (now[out].max(1) + 8)[:, None]
    return v + push


def raise_patches(v, tri):
    """Eyes, buttons and the like are loose patches laid on a face. The rounder face must not swallow them."""
    ends = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]])
    count, part = connected_components(sp.coo_matrix((np.ones(len(ends)), ends.T), (len(v), len(v))), directed=False)
    normal, area = surface(v, tri)
    size = np.bincount(part[tri[:, 0]], area, count)
    v = v.copy()
    for k in np.flatnonzero((size > 0) & (size < .02 * size.sum())):
        mine = part == k
        other = tri[size[part[tri[:, 0]]] > 3 * size[k]]
        if not len(other):
            continue
        spots = v[other].mean(1)
        up = unit(np.cross(v[other[:, 1]] - v[other[:, 0]], v[other[:, 2]] - v[other[:, 0]]))
        _, at = cKDTree(spots).query(v[mine])
        height = ((v[mine] - spots[at]) * up[at]).sum(1)
        faces = (normal[mine] * up[at]).sum(1) > .3
        if faces.mean() > .6 and np.median(np.abs(height)) < 15 and height.min() < 3:
            v[mine] += unit(up[at][faces].mean(0)) * min(3 - height[faces].min(), 18)
    return v


def seen_through(body):
    """Bodies made only of glass, or of pictures with holes: the engine's HD skins are solid, so these stay 1997's."""
    return all(f[3] == 2 or f[3] in (12, 13, 14, 15, 20, 21, 22, 23) for f in body.faces)


def label_of(body, i):
    pts, colour, uv, kind = body.faces[i]
    return -1 if uv is not None else tint(body, i)


NATURAL = (1, 2, 13)            # ramps of skin, fur and hide


def lips(v, tri, tag, w, body):
    """Cloth stands a little off the skin where they meet."""
    labels = np.array([label_of(body, i) for i in range(len(body.faces))])
    cloth = ~np.isin(labels >> 4, NATURAL) & (labels >= 0)
    c = cloth[tag]
    area = np.zeros(len(body.faces))
    e = v[tri]
    fn = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    np.add.at(area, tag, np.linalg.norm(fn, axis=1) / 2)
    by = np.bincount(np.maximum(labels, 0), area, 256)
    c &= by[np.maximum(labels, 0)][tag] > .03 * area.sum()      # not eyes and buttons
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, tri[c][:, k], fn[c])
    on, off = np.zeros(len(v), bool), np.zeros(len(v), bool)
    on[tri[c]], off[tri[~c]] = True, True
    both = np.flatnonzero(on & off)
    if not len(both):
        return v, tri, w, np.zeros((0, 3), int), np.zeros(0, int)
    new = np.full(len(v), -1)
    new[both] = len(v) + np.arange(len(both))
    a = tri[:, [0, 1, 2]].ravel()
    b = tri[:, [1, 2, 0]].ravel()
    f = np.repeat(np.arange(len(tri)), 3)
    other = {(x, y): t for x, y, t in zip(a.tolist(), b.tolist(), f.tolist())}
    strip, stag = [], []
    for x, y, t in zip(a.tolist(), b.tolist(), f.tolist()):
        o = other.get((y, x))
        if c[t] and o is not None and not c[o]:
            strip += [(x, y, new[y]), (x, new[y], new[x])][::1]
            stag += [tag[t]] * 2
    tri = tri.copy()
    t = tri[c]
    tri[c] = np.where(new[t] >= 0, new[t], t)
    return np.vstack([v, v[both] + 4.5 * unit(vn[both])]), tri, np.vstack([w, w[both]]), np.array(strip, int).reshape(-1, 3), np.array(stag, int)


def extras(body, rest):
    """Spheres as balls and lines as round rods."""
    out = []
    n = len(body.groups)

    def sweep(rows, rings, groups, colour, ball):
        """rows: centres; rings: unit vectors."""
        cols = len(rings[0])
        v = np.concatenate([np.array(c) + r for c, r in zip(rows, rings)])
        t = []
        for i in range(len(rows) - 1):
            for k in range(cols):
                a, b, c, d = i * cols + k, (i + 1) * cols + k, (i + 1) * cols + (k + 1) % cols, i * cols + (k + 1) % cols
                t += [(a, b, c), (a, c, d)]
        w = np.zeros((len(v), n))
        w[np.arange(len(v)), np.repeat(groups, cols)] = 1
        out.append((v, np.array(t), w, colour, ball))

    for _, colour, p, radius in body.spheres:
        r = max((radius * 34 >> 9) * 512 / 34, 7)
        c, a = (16, 10) if r < 60 else (24, 14)
        turn = np.arange(c) * 2 * np.pi / c
        rings = [r * np.stack([np.sin(t) * np.sin(turn), np.full(c, np.cos(t)), np.sin(t) * np.cos(turn)], 1) for t in np.linspace(.02, np.pi - .02, a)]
        sweep([rest[p]] * a, rings, [body.point_group[p]] * a, colour & 255, (rest[p], r))
    for _, colour, p, q in body.lines:
        way = rest[p] - rest[q]
        if not way.any():
            continue
        way = unit(way)
        side = unit(np.cross(way, (0, 0, 1) if abs(way[2]) < .9 else (1, 0, 0)))
        turn = np.arange(8) * np.pi / 4
        ring = np.stack([np.cos(t) * side + np.sin(t) * np.cross(way, side) for t in turn])
        g, h = body.point_group[p], body.point_group[q]
        sweep([rest[p] + 5 * way, rest[p], rest[q], rest[q] - 5 * way], [ring * .5, ring * 6, ring * 6, ring * .5], [g, g, h, h], colour & 255, None)
    return out


def corner_normals(v, tri, hard, tag):
    fn = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    a, b = tri[:, [0, 1, 2]].ravel(), tri[:, [1, 2, 0]].ravel()
    ids = np.arange(len(a))
    nxt = ids - ids % 3 + (ids + 1) % 3
    key = {}
    i, j = [], []
    for c, (x, y) in enumerate(zip(a.tolist(), b.tolist())):
        key[x, y] = c
    for (x, y), c in key.items():
        d = key.get((y, x))
        if d is not None and x < y and (x, y) not in hard:
            i += [c, nxt[c]]
            j += [nxt[d], d]
    n = len(a)
    _, part = connected_components(sp.coo_matrix((np.ones(len(i)), (i, j)), (n, n)), directed=False)
    total = np.zeros((part.max() + 1, 3))
    np.add.at(total, part, np.repeat(fn, 3, 0))
    return unit(total)[part].reshape(-1, 3, 3)


def build(number):
    """Everything the unwrapping needs, and what the painting asks for."""
    body = M.Body(L.hqr("BODY.HQR").entry(number))
    v, tri, uv, tag, w, hard = shape(number, body)
    v = raise_patches(v, tri)
    rest, _ = body.pose()
    face = portraits.FACES.get(number)
    child = face.child if isinstance(face, portraits.Tube) else None
    if face:
        tri, uv, tag, skin = portraits.prepare(face, body, rest, tri, uv, tag)
        if child:
            tri, uv, tag, child_skin = portraits.prepare(child, body, rest, tri, uv, tag)
    v, tri, w, strip, stag = lips(v, tri, tag, w, body)
    tri, tag = np.vstack([tri, strip]), np.concatenate([tag, stag])
    uv = np.concatenate([uv, np.zeros((len(strip), 3, 2))])
    more = extras(body, rest)
    first = len(body.faces) + len(more)
    for portrait in (face, child):
        if portrait is None:
            break
        if portrait.bridge:
            v, tri, uv, tag, w = portraits.shape_nose(portrait, v, tri, uv, tag, w, hard)
        if isinstance(portrait, portraits.Tube):
            original = tag < len(body.faces)
            head = portraits.tube_surface(portrait, body, tag[original])
            fv, ft, slots = portraits.sculpt(portrait, v[tri[original][head]])
        else:
            head = np.array([face.group in body.point_group[list(f[0])] for f in body.faces])[tag]
            glass = head & (np.array([f[1] for f in body.faces])[tag] == 16) if face.glasses else np.zeros(len(tag), bool)
            fv, ft, slots = portraits.sculpt(face, v[tri[head & ~glass]], v[tri[glass]] if glass.any() else None)
        fw = np.zeros((len(fv), len(body.groups)))
        if isinstance(portrait, portraits.Tube):
            fw[np.arange(len(fv)), portraits.tube_groups(portrait, ft, slots, len(fv))] = 1
        else:
            fw[:, face.group] = 1
        tri = np.vstack([tri, ft + len(v)])
        v, w = np.vstack([v, fv]), np.vstack([w, fw])
        offset = portraits.LINE + 1 if portrait is child else 0
        tag = np.concatenate([tag, first + offset + slots])
        uv = np.concatenate([uv, np.zeros((len(ft), 3, 2))])
    for k, (ev, et, ew, _, _) in enumerate(more):
        if number == 205:           # all eight rods were lashes on the old rectangles
            continue
        if number == 189 and ev[:, 2].mean() > 90 and abs(ev[:, 1].mean() - 1164) < 22:
            continue                # old lashes and eye dots
        tri = np.vstack([tri, et + len(v)])
        v, w = np.vstack([v, ev]), np.vstack([w, ew])
        tag = np.concatenate([tag, np.full(len(et), len(body.faces) + k)])
        uv = np.concatenate([uv, np.zeros((len(et), 3, 2))])
    keep = np.linalg.norm(np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]), axis=1) > 1e-3
    tri, tag, uv = tri[keep], tag[keep], uv[keep]
    # four groups at most
    if w.shape[1] > 4:              # taken off evenly, so neighbours never jump
        w = np.maximum(w - np.sort(w, 1)[:, -5][:, None], 0)
    w /= w.sum(1, keepdims=True)
    normals = corner_normals(v, tri, hard, tag)
    if face:
        # Detached patches left unused vertices with no normal for Blender's AO rays.
        used, index = np.unique(tri.ravel(), return_inverse=True)
        result = dict(v=v[used], tri=index.reshape(-1, 3), tag=tag, src=uv, w=w[used],
                      n=normals, first=first, skin=skin)
        if child:
            result["child_skin"] = child_skin
        return result
    return dict(v=v, tri=tri, tag=tag, src=uv, w=w, n=normals)


# ---------------------------------------------------------------- paint
def raster(uv, *values):
    """Corner values spread over the sheet, and which triangle each texel shows (-1: none)."""
    size = SIZE * 2
    owner = np.full((size, size), -1)
    out = [np.zeros((size, size, x.shape[-1]), "f") for x in values]
    px = uv * size - .5
    for t, p in enumerate(px):
        lo, hi = np.maximum(np.floor(p.min(0)).astype(int), 0), np.minimum(np.ceil(p.max(0)).astype(int) + 1, size)
        d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(d) < 1e-9 or (hi <= lo).any():
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        b = ((x - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (y - p[0, 1])) / d
        c = ((p[1, 0] - p[0, 0]) * (y - p[0, 1]) - (x - p[0, 0]) * (p[1, 1] - p[0, 1])) / d
        inside = (b >= -.001) & (c >= -.001) & (b + c <= 1.001)
        yy, xx, k = y[inside], x[inside], np.stack([1 - b - c, b, c], -1)[inside]
        owner[yy, xx] = t
        for o, value in zip(out, values):
            o[yy, xx] = k @ value[t]
    return owner, out


def enlarge(window):
    """A window of the texture page four times as large: edges followed, not blurred."""
    from scipy.ndimage import gaussian_filter
    (x, y, w, h) = window
    a = np.pad(L.texture_page()[y:y + h, x:x + w], 1, mode="wrap")       # it repeats, so its neighbours on the page stay out
    for _ in range(enlarge.steps(window)):              # Scale2x
        p = np.pad(a, 1, mode="edge")
        c, up, down, left, right = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
        ok = (up != down) & (left != right)
        big = np.empty((a.shape[0] * 2, a.shape[1] * 2), a.dtype)
        big[::2, ::2] = np.where(ok & (left == up), left, c)
        big[::2, 1::2] = np.where(ok & (up == right), right, c)
        big[1::2, ::2] = np.where(ok & (left == down), left, c)
        big[1::2, 1::2] = np.where(ok & (down == right), right, c)
        a = big
    rgb = L.palette()[a].astype(float) / 255
    soft = .35 * 2 ** enlarge.steps(window)
    return gaussian_filter(rgb, (soft, soft, 0))


enlarge.steps = lambda window: 4 if window[2] <= 64 else 2


def clear(ao, tri):
    """Points sunk in another part are black; they take their neighbours' shade, which is what shows."""
    ends = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    link = sp.coo_matrix((np.ones(len(ends)), ends.T), (len(ao), len(ao))).tocsr()
    link = link + link.T
    good = (ao > .12).astype(float)
    ao = ao * good
    for _ in range(12):
        n = link @ good
        fresh = (good == 0) & (n > 0)
        ao = np.where(fresh, (link @ ao) / np.maximum(n, 1), ao)
        good = np.where(fresh, 1, good)
    ao = np.where(good > 0, ao, .5)
    return (ao + (link @ ao) / np.maximum(np.asarray(link.sum(1)).ravel(), 1)) / 2


IRIS = {73, 116, 163, 197, 232}         # colours the original gives to an iris, on any head
WHITE = {63, 218, 239}


def eyes(body, rest):
    """The original's small eye polygons: {face: (iris or white, centre, radius)}, a group for each side of the head."""
    top, total, found = rest[:, 1].max(), 0, defaultdict(list)
    for i, (pts, colour, uv, kind) in enumerate(body.faces):
        p = rest[list(pts)]
        a = np.linalg.norm(newell(p)) / 2
        total += a
        if uv is None and kind <= 1 and colour in IRIS | WHITE and p[:, 1].mean() > .58 * top and abs(p[:, 0].mean()) > 18:
            found[colour, p[:, 0].mean() > 0].append((i, a, p.mean(0)))
    out = {}
    for (colour, _), rows in found.items():
        area = sum(a for _, a, _ in rows)
        if area < .012 * total:
            centre = sum(a * c for _, a, c in rows) / area
            for i, _, _ in rows:
                out[i] = colour in IRIS, centre, np.sqrt(area / np.pi)
    return out


def paint_eyes(c, t, p, body, number):
    """Iris, pupil, glint and the upper lid, on the polygons the original has for an eye."""
    rest = body.pose()[0]
    found = eyes(body, rest)
    irises = [(e[1], e[2]) for e in found.values() if e[0]]
    skin = np.array([tint(body, i) for i, f in enumerate(body.faces) if f[2] is None and f[3] > 1 and rest[list(f[0])][:, 1].mean() > .75 * rest[:, 1].max()])
    skin = L.palette()[np.bincount(skin).argmax()] / 255 if len(skin) else np.array([.5, .4, .35])
    soft = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)[:, None]
    for i, (iris, centre, radius) in found.items():
        mine = t == i
        q = (p[mine] - centre) / radius
        far = np.linalg.norm(q, axis=1)
        if iris:
            base = np.array(L.palette()[body.faces[i][1]] / 255)
            base = np.clip(base * (1.15 + .5 * np.clip(-q[:, 1:2], -1, 1)), 0, 1)
            base *= 1 - .5 * soft(far, .75, 1.05)
            base = base * soft(far, .42, .55) + .03 * (1 - soft(far, .42, .55))
            out = np.sign(centre[0])
            glint = np.linalg.norm(q[:, :2] - (.28 * -out, .34), axis=1)
            c[mine] = base + (.97 - base) * (1 - soft(glint, .17, .27))
        else:
            c[mine] = np.array([.93, .92, .88]) * (1 - .12 * soft(q[:, 1], -.2, 1.2))
        if not iris or not any(np.linalg.norm(centre - o) > 1 for o, _ in irises):
            lid = soft(q[:, 1], .62, .7) if not iris else soft(q[:, 1], .55, .68)
            c[mine] = c[mine] * (1 - lid) + skin * .92 * lid
            crease = np.exp(-((q[:, 1] - (.6 if not iris else .53)) / .07) ** 2)[:, None]
            c[mine] *= 1 - .75 * crease


def paint(number, body, d, uv, ao):
    v, tri, tag = d["v"], d["tri"], d["tag"]
    ao = clear(ao, tri)
    owner, (place, shade, src, nrm) = raster(uv, v[tri], ao[tri][..., None], d["src"], d["n"])
    on = owner >= 0
    t, p, shade, src, nrm = tag[owner[on]], place[on].astype(float), shade[on][:, 0], src[on], nrm[on]
    pal = L.palette().astype(float) / 255
    more = extras(body, body.pose()[0])
    labels = np.array([label_of(body, i) for i in range(len(body.faces))] + [1000 + k for k in range(len(more))])
    if number == 201:
        # Unify forehead and cheeks before detecting colour boundaries.
        face = portraits.FACES[number]
        skin = [i for i, (pts, col, _, _) in enumerate(body.faces)
                if col == face.skin and face.group in body.point_group[list(pts)]]
        labels[skin] = np.bincount(labels[skin]).argmax()
    colour = np.array([pal[max(l, 0)] if l < 1000 else pal[more[l - 1000][3]] for l in labels])
    if "first" in d:
        count = (portraits.LINE + 1) * (2 if "child_skin" in d else 1)
        labels = np.r_[labels, 1000 + len(more) + np.arange(count)]
        colour = np.vstack([colour, np.tile(colour[d["skin"]], (count, 1))])
    rgb = colour[t]
    for window in {w[0] for w in body.windows if w}:
        big = enlarge(window)
        mine = np.isin(t, [i for i, w in enumerate(body.windows) if w and w[0] == window])
        q = (src[mine] % (window[2], window[3]) + 1) * 2 ** enlarge.steps(window) - .5
        rgb[mine] = np.stack([map_coordinates(big[..., k], [q[:, 1], q[:, 0]], order=1, mode="nearest") for k in range(3)], 1)
    lab = labels[t]
    ramp = np.where((lab >= 0) & (lab < 1000), lab >> 4, -1)
    natural = np.isin(ramp, NATURAL)
    tall = np.ptp(v[:, 1])
    area = np.linalg.norm(np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]), axis=1) / 2
    of = {l: area[labels[tag] == l].sum() for l in np.unique(labels)}
    big = np.array([of[l] > .02 * area.sum() for l in labels])[t]

    # Materials, faint enough not to sparkle from the game's camera.
    grain = np.ones(len(p))
    if number in ELEPHANT:
        wave = p[:, 1] + 14 * noise(p, 55., 3) + 5 * noise(p, 17., 4)
        grain = np.where(natural, 1 - .11 * np.clip(np.cos(wave * 2 * np.pi / 34), 0, 1) ** 8 * np.clip(noise(p, 50., 5) * 1.6 - .5, 0, 1), grain)
    elif number in RABBIT:
        grain = np.where(natural, .93 + .14 * clouds(p * (1, .3, 1), 13., 6, 2), grain)
    cloth = ~natural & (lab >= 0) & (lab < 1000)
    weave = .5 + .25 * (np.sin(p[:, 1] * .9) + np.sin((p[:, 0] + p[:, 2]) * .9))
    grain = np.where(cloth, .97 + .05 * weave, grain)
    folds = 1 - .1 * np.clip(clouds(p * (1, .45, 1), 95., 7, 3) - .45, 0, 1) * 2
    c = rgb * (grain * np.where(cloth, folds, 1) * (.94 + .12 * clouds(p, 160., 8, 3)))[:, None]

    # Borders between colours: a soft dark seam, and a firm line round pale eyes.
    a, b, f = tri[:, [0, 1, 2]].ravel(), tri[:, [1, 2, 0]].ravel(), np.repeat(np.arange(len(tri)), 3)
    vkey = np.unique(np.round(v, 1), axis=0, return_inverse=True)[1].ravel()
    seen, edge = {}, defaultdict(list)
    for x, y, k in zip(a.tolist(), b.tolist(), f.tolist()):
        seen[x, y] = k
    for (x, y), k in seen.items():
        o = seen.get((y, x))
        if o is not None and labels[tag[o]] != labels[tag[k]]:
            for s in np.arange(0, 1, 2 / max(np.linalg.norm(v[x] - v[y]), 2)):
                edge[labels[tag[k]]].append(v[x] * (1 - s) + v[y] * s)
    pale = rgb.min(1) > .62
    head = p[:, 1] > np.percentile(v[:, 1], 45)
    for l, at in edge.items():
        mine = lab == l
        if l >= 1000 or not mine.any():
            continue
        far, _ = cKDTree(np.array(at)).query(p[mine], distance_upper_bound=30)
        far = np.minimum(far, 30)
        eye = (~big & pale & head)[mine]
        width, deep = np.where(eye, 3.2, 4.0), np.where(eye, .7, np.where(big[mine], .3, .12))
        c[mine] *= (1 - deep * np.exp(-(far / width) ** 2))[:, None]
        c[mine] *= (1 + .07 * np.exp(-((far - 10) / 5) ** 2) * big[mine])[:, None]
    # Small dark balls are pupils: a glint up and to the front.
    for k, (_, _, _, col, ball) in enumerate(more):
        if ball is not None and ball[1] < 24 and pal[col].max() < .35:
            mine = lab == 1000 + k
            glint = np.clip((unit(p[mine] - ball[0]) @ unit(np.array([.35, .65, .7])) - .86) / .06, 0, 1)
            c[mine] = c[mine] * (1 - glint[:, None]) + .95 * glint[:, None]

    paint_eyes(c, t, p, body, number)
    if number in (49, 50):
        visor = np.isin(t, [i for i, (pts, _, _, _) in enumerate(body.faces)
                            if np.all(body.point_group[list(pts)] == 29)])
        x, y = p[visor, :2].T
        band = (y - (1165 if number == 49 else 1204) + .09*x) / 6
        c[visor] += (1-c[visor]) * (.46*np.exp(-band**2 - ((x+32)/56)**2))[:, None]
    if "first" in d:
        face = portraits.FACES[number]
        slots = t - d["first"]
        portraits.paint(face, c, slots, p, colour[d["skin"]])
        if "child_skin" in d:
            portraits.paint(face.child, c, slots - (portraits.LINE + 1), p, colour[d["child_skin"]])
    # Shade where the body closes on itself, warm; a little light from above.
    s = np.clip(shade, 0, 1)[:, None]
    c = c * (1 - (1 - s) * np.array([.52, .60, .62]))
    c *= (.97 + .05 * nrm[:, 1])[:, None]
    sheet = np.zeros(on.shape + (3,))
    sheet[on] = np.clip(c, 0, 1)
    weight = on[..., None].astype(float)
    half = lambda x: x.reshape(len(x) // 2, 2, -1, 2, x.shape[-1]).sum((1, 3))
    total = half(weight)
    return fill(half(sheet * weight) / np.maximum(total, 1), np.minimum(total, 1))


def fill(c, w):
    if len(c) == 1:
        return c
    h = len(c) // 2
    ws = w.reshape(h, 2, h, 2, 1).sum((1, 3))
    small = fill((c * w).reshape(h, 2, h, 2, 3).sum((1, 3)) / np.maximum(ws, 1e-9), np.minimum(ws, 1))
    return c * w + small.repeat(2, 0).repeat(2, 1) * (1 - w)


# ---------------------------------------------------------------- file
def write(path, body, d, uv, sheet):
    g = M.Glb()
    png = io.BytesIO()
    Image.fromarray(np.round(sheet * 255).astype(np.uint8)).save(png, "PNG")
    g.j["images"] = [dict(bufferView=g.view(png.getvalue()), mimeType="image/png")]
    g.j["textures"] = [dict(source=0)]
    g.j["materials"] = [dict(name="body", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.8))]
    at = d["tri"].ravel()
    rows = np.hstack([d["v"][at] / M.UNIT, d["n"].reshape(-1, 3), uv.reshape(-1, 2)]).astype("f")
    order = np.argsort(-d["w"], 1)[:, :4]
    if order.shape[1] < 4:
        order = np.pad(order, ((0, 0), (0, 4 - order.shape[1])))
        w = np.pad(-np.sort(-d["w"], 1), ((0, 0), (0, 4 - d["w"].shape[1])))
    else:
        w = np.take_along_axis(d["w"], order, 1)
    order = np.where(w > 0, order, 0)
    _, first, index = np.unique(np.hstack([rows, at[:, None].astype("f")]), axis=0, return_index=True, return_inverse=True)
    rows, at = rows[first], at[first]
    attr = dict(POSITION=g.acc(rows[:, :3], "VEC3"), NORMAL=g.acc(rows[:, 3:6], "VEC3"), TEXCOORD_0=g.acc(rows[:, 6:], "VEC2"),
                JOINTS_0=g.acc(order[at].astype("H"), "VEC4"), WEIGHTS_0=g.acc(w[at].astype("f"), "VEC4"))
    g.j["meshes"] = [dict(name="body", primitives=[dict(attributes=attr, indices=g.acc(index.ravel().astype("I"), "SCALAR"), material=0)])]
    rest, _ = body.pose()
    n = len(body.groups)
    world = np.array([rest[p] if i else np.zeros(3) for i, (_, p, _, _) in enumerate(body.groups)]) / M.UNIT
    nodes = [dict(name=f"group_{i:02d}", translation=(world[i] - (world[body.groups[i][0]] if i else 0)).tolist()) for i in range(n)]
    for i in range(1, n):
        nodes[body.groups[i][0]].setdefault("children", []).append(i)
    ibm = np.tile(np.eye(4, dtype="f"), (n, 1, 1))
    ibm[:, 3, :3] = -world
    g.j["skins"] = [dict(joints=list(range(n)), skeleton=0, inverseBindMatrices=g.acc(ibm, "MAT4"))]
    g.j["nodes"] = nodes + [dict(name="mesh", mesh=0, skin=0)]
    g.j["scenes"] = [dict(nodes=[0, n])]
    g.save(path)
    return len(rows)


def run(job):
    numbers, out, pack = job
    said = []
    with tempfile.TemporaryDirectory() as tmp:
        made = {}
        for n in numbers:
            try:
                made[n] = build(n)
                body = M.Body(L.hqr("BODY.HQR").entry(n))
                d = made[n]
                large = (d["tag"] == d["first"] + portraits.WHITE if "first" in d else
                         np.isin(d["tag"], list(eyes(body, body.pose()[0]))))
                if "child_skin" in d:
                    large |= d["tag"] == d["first"] + portraits.LINE + 1 + portraits.WHITE
                np.savez(Path(tmp) / f"{n}.npz", v=d["v"], tri=d["tri"], large=large)
            except Exception as e:
                said.append(f"{n:4} FAILED {type(e).__name__}: {e}")
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "remaster-tools/blender/people.py"), "--", tmp],
                           capture_output=True, text=True, errors="replace")
        for n, d in made.items():
            result = Path(tmp) / f"{n}.out.npz"
            if not result.exists():
                said.append(f"{n:4} FAILED in Blender: {(r.stdout + r.stderr)[-300:]}")
                continue
            with np.load(result) as f:
                z = {k: f[k] for k in f.files}
            uv = np.stack([z["uv"][..., 0], 1 - z["uv"][..., 1]], -1)
            body = M.Body(L.hqr("BODY.HQR").entry(n))
            path = out / f"body_{n:03}.glb"
            count = write(path, body, d, uv, paint(n, body, d, uv, z["ao"]))
            # stray: how far the new surface reaches beyond the original's box
            rest = body.pose()[0]
            stray = max((rest.min(0) - d["v"].min(0)).max(), (d["v"].max(0) - rest.max(0)).max())
            line = f"{n:4} {len(d['tri']):6} triangles {count:6} vertices  beyond the original {stray:5.0f}"
            if pack and seen_through(body):
                line += "  no pack: see-through"
            elif pack:
                r2 = subprocess.run([sys.executable, str(ROOT / "remaster-tools/assets/pack_body.py"), str(path), "--body", str(n), "--out", str(pack)], capture_output=True, text=True)
                line += "" if r2.returncode == 0 else "  PACK FAILED " + r2.stderr[-200:]
            said.append(line)
    return said


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bodies", type=int, nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/art/people")
    ap.add_argument("--pack", type=Path, help="also write the engine's files here")
    a = ap.parse_args()
    todo = FIRST + REST if a.all else a.bodies
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = [(todo[i::a.jobs], a.out.resolve(), a.pack and a.pack.resolve()) for i in range(min(a.jobs, len(todo)))]
    with ProcessPoolExecutor(len(jobs)) as pool:
        print("\n".join(sorted(x for lines in pool.map(run, jobs) for x in lines)))
