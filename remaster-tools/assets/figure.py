"""What the characters' shapes share: smooth solids as distance fields, bone weights, meshes.

twinsen.py and zoe.py describe a figure with these and call make(). Units are the
1997 body's own: y up, z forward, feet at 0.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes

ROOT = Path(__file__).resolve().parents[2]
GROUPS_MAX = 30        # the engine's limit is higher; make() keeps a figure's own


# ---------------------------------------------------------------- distances
def join(a, b, k):
    """Union with a fillet about k wide."""
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k / 4


def cut(a, b, k):
    """a without b."""
    return -join(-a, b, k)


def ball(p, c, r, tilt=0):
    """Ellipsoid; tilt turns it about x, its top going forward."""
    q = p - np.array(c, float)
    if tilt:
        s, t = np.sin(np.radians(tilt)), np.cos(np.radians(tilt))
        q = np.stack([q[..., 0], q[..., 1] * t + q[..., 2] * s, q[..., 2] * t - q[..., 1] * s], -1)
    r = np.broadcast_to(np.array(r, float), 3)
    a, b = np.linalg.norm(q / r, axis=-1), np.linalg.norm(q / r ** 2, axis=-1)
    return a * (a - 1) / np.maximum(b, 1e-9)


def tube(p, rows, flat=(1, 1, 1), steps=8):
    """A bent, tapering tube through rows of x, y, z, radius. Also how far along each point is."""
    rows = np.array(rows, float)
    n = np.arange(len(rows))
    fine = PchipInterpolator(n, rows)(np.linspace(0, n[-1], n[-1] * steps + 1)) if len(rows) > 2 else rows
    best, along = np.full(p.shape[:-1], 1e9), np.zeros(p.shape[:-1])
    s = np.array(flat, float)
    for i, (a, b) in enumerate(zip(fine, fine[1:])):
        q, ab = (p - a[:3]) / s, (b - a)[:3] / s
        t = np.clip(q @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(q - t[..., None] * ab, axis=-1) - (a[3] + t * (b[3] - a[3]))
        near = d < best
        best, along = np.where(near, d, best), np.where(near, (i + t) / (len(fine) - 1) * n[-1], along)
    return best, along


def loft(p, rows, edge=14, power=2.0):
    """Upright solid through sections of y, x centre, z centre, x radius, z radius."""
    rows = np.array(sorted(rows), float)
    y = p[..., 1]
    x0, z0, rx, rz = np.moveaxis(PchipInterpolator(rows[:, 0], rows[:, 1:])(np.clip(y, rows[0, 0], rows[-1, 0])), -1, 0)
    a, b = np.abs(p[..., 0] - x0) / rx, np.abs(p[..., 2] - z0) / rz
    side = ((a ** power + b ** power) ** (1 / power) - 1) * np.minimum(rx, rz)
    ends = np.maximum(rows[0, 0] - y, y - rows[-1, 0])
    return cut(side, -ends, edge)


def ring(p, c, big, thick, up=(0, 1, 0), squash=1.0):
    """Torus about the axis up; squash makes it narrower front to back."""
    up = np.array(up, float) / np.linalg.norm(up)
    q = (p - np.array(c, float)) / (1, 1, squash)
    h = q @ up
    return np.hypot(np.linalg.norm(q - h[..., None] * up, axis=-1) - big, h) - thick


def step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mirror(p):
    return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


# ---------------------------------------------------------------- bones
def blend(p, pairs):
    w = np.zeros((len(p), GROUPS_MAX))
    for g, v in pairs:
        w[:, g] += v
    return w / w.sum(1, keepdims=True)


def sides(p, right, left, v):
    """Group right on +x and left on -x, with nothing shared."""
    return [(right, v * (p[:, 0] >= 0)), (left, v * (p[:, 0] < 0))]


def _rigid(g, p):
    return blend(p, [(g[0], np.ones(len(p)))] if len(g) == 1 else sides(p, *g, np.ones(len(p))))


def rigid(*g):
    return partial(_rigid, g)


def mesh(name, part, groups):
    field, bones, h, box, keep = part
    lo, hi = np.array(box[:3], float) - 2 * h, np.array(box[3:], float) + 2 * h
    axes = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]
    d = field(np.stack(np.meshgrid(*axes, indexing="ij"), -1))
    assert min(d[0].min(), d[-1].min(), d[:, 0].min(), d[:, -1].min(), d[:, :, 0].min(), d[:, :, -1].min()) > 0, name + " leaves its box"
    v, f, _, _ = marching_cubes(d, 0, spacing=(h,) * 3)
    v += lo
    for _ in range(3):              # onto the exact surface, so flat steps of the grid do not show
        e = .5
        g = np.stack([field(v + e * np.eye(3)[k]) - field(v - e * np.eye(3)[k]) for k in range(3)], -1)
        v -= np.clip(field(v)[:, None], -h, h) * g / np.maximum((g * g).sum(1, keepdims=True), 1e-6) * (2 * e)
    w = bones(v)
    assert not w[:, groups:].any(), name
    w = w[:, :groups]
    assert np.isfinite(v).all() and np.isfinite(w).all() and ((w > 0).sum(1) <= 4).all(), name
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (n * v[f[:, 0]]).sum() < 0:  # volume, so outside is outside
        f = f[:, ::-1]
    return v.astype("f"), f.astype("i4"), w.astype("f"), keep


def make(who, parts, groups):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / f"remaster-work/art/{who}.npz")
    a = ap.parse_args()
    out = {}
    with ProcessPoolExecutor(8) as pool:
        made = {n: pool.submit(mesh, n, part, groups) for n, part in parts.items()}
        made = {n: f.result() for n, f in made.items()}
    for name, (v, f, w, keep) in made.items():
        out.update({f"{name}/v": v, f"{name}/f": f, f"{name}/w": w, f"{name}/n": keep})
        print(f"{name:9}{len(f):8} triangles  x {v[:, 0].min():.0f}..{v[:, 0].max():.0f}  y {v[:, 1].min():.0f}..{v[:, 1].max():.0f}  z {v[:, 2].min():.0f}..{v[:, 2].max():.0f}")
    np.savez(a.out, **out)
