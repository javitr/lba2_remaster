"""Build the HD pack of an island: ground, plants, scenery and the light of its weather.

  py pack_isle.py CITABAU [--out DIR] [--layer 1024] [--preview FILE.png]

The layout is in SOURCES/HDISLEPACK.H. The ground keeps the original's heights and takes its
materials from what each texel of the 1997 page shows. Scenery comes from art/isle/models/*.npz
(see blender/isle_kit.py) where there is one, and else from the 1997 body in the new materials.
Textures are art/isle/textures/NAME.png.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

import isle as I
import lba2data as L
import models as M
import shared
from pack_body import checksum

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "remaster-work/art/isle"
T = 512                         # world units a tile
SEA = -50
SEA = -50                                   # Y_SEA of the engine
SPLAT, AUX, FINE = 1024, 512, 32            # texels a cube: weights, occlusion and depth; texels a tile when read from 1997
CUTOUT, LEAF, GLOW, SWAY = 1, 2, 4, 8

# name: how many metres (tiles) one repeat covers, how deep its relief is, how rough it is
GROUND = dict(grass=(3, 1.0, .95), dirt=(3.5, .8, .95), rock=(6, 2.2, .85), mossrock=(6, 2.0, .9), paving=(4, 1.6, .75),
              pavingx=(4, 1.6, .75), cobbles=(3, 1.8, .75), sand=(4, .7, .95), slab=(4, 1.0, .8), seabed=(6, .7, .95), soil=(2.5, 1.0, .95),
              rubble=(3, 2.0, .85))
SOLID = dict(ashlar=(3, 1.5, .8), plaster=(3, .6, .9), shingles=(3, 1.6, .8), slates=(3, 1.6, .6), planks=(2, 1.3, .8), bark=(1, 1.8, .95),
             palmbark=(1, 1.4, .95), marble=(2, .5, .6), kerb=(1, .8, .8), iron=(1, .4, .45), plain=(1, .1, .6))
CUT = ("leaves", "leaves2", "frond", "tufts", "turf", "flowers", "fern", "ivy", "signs")

# The 1997 ground page in squares of 32 texels, by row: what is there apart from grass, which its green gives away.
_ = None
PAGE = [["paving", "seabed", "rock", "cobbles", "paving", "seabed", "grass", "grass"],
        ["slab", "slab", "rock", "cobbles", "rock", "rock", "paving", "paving"],
        ["slab", "slab", "rock", "slab", "rock", "rock", "paving", "paving"],
        ["rock", "grass", "rock", "rock", "rock", "rock", "rock", "rock"],
        ["soil", "rock", "rock", "cobbles", "slab", "slab", "slab", "rubble"],
        ["cobbles", "slab", "slab", "slab", "rock", "paving", "slab", "slab"],
        ["rock", "rock", "rock", "rock", "mossrock", "mossrock", "rock", "rock"],
        ["rock", "rock", "rock", "rock", "mossrock", "mossrock", "rock", "rock"]]
# The mean colour each new texture is brought to: 1997's in daylight, a little richer.
MEAN = dict(grass=(92, 120, 50), dirt=(132, 101, 73), rock=(122, 116, 122), mossrock=(108, 112, 94), paving=(142, 136, 124), cobbles=(126, 118, 124),
            sand=(214, 188, 142), slab=(186, 178, 162), seabed=(196, 194, 150), soil=(82, 62, 48), rubble=(160, 148, 130), ashlar=(170, 168, 162),
            plaster=(222, 214, 198), shingles=(150, 88, 62), slates=(112, 104, 136), planks=(146, 104, 70), bark=(120, 88, 62), palmbark=(140, 106, 72),
            marble=(206, 204, 198), kerb=(214, 211, 204), iron=(70, 80, 88))
# The rows of square stones that edge the streets of 1997's page: x0, y0, x1, y1.
KERB = ((208, 32, 218, 80), (192, 80, 218, 89), (240, 48, 256, 57), (240, 48, 249, 64), (246, 64, 256, 96), (230, 80, 240, 96),
        (224, 86, 240, 96), (240, 160, 250, 192))
KERB_WIDE, KERB_HIGH = 215, 46              # world units; low enough for shoes that walk through it
KERB_TINT = np.array([(150, 147, 141), (168, 163, 154), (134, 132, 130), (158, 150, 136), (176, 170, 158), (186, 146, 98), (164, 128, 98)])
KERB_ODDS = (.2, .2, .17, .17, .14, .07, .05)       # grey, and now and then an ochre one
BANK = {1: "dirt", 6: "sand", 14: "slab", 4: "slab"}         # flat colours: earth, beach, walls, the dome's floor

# The scenery page (256 texels): x0, y0, x1, y1 of the walls and boards that repeat, and the new material for them.
OBJECT = [((0, 0, 32, 32), "rubble"), ((88, 0, 128, 64), "planks"), ((128, 0, 160, 64), "slates"), ((0, 64, 32, 96), "slates"),
          ((32, 64, 48, 80), "planks"), ((0, 96, 32, 160), "marble"), ((128, 96, 160, 128), "plaster"),
          ((128, 128, 160, 192), "ashlar"), ((103, 192, 128, 224), "rubble"), ((32, 224, 64, 256), "marble"), ((64, 224, 98, 256), "ashlar")]

WEATHER = dict(
    citabau=dict(sun=(-.45, .62, .5), light=(3.3, 2.85, 2.2), up=(.42, .56, .82), down=(.24, .21, .15), fog=(.50, .66, .80), far=(22000, 90000),
                 zenith=(.09, .25, .62), horizon=(.55, .72, .86), cloud=(1.0, .97, .92), cover=.42, shallow=(.08, .46, .47), deep=(.008, .105, .19),
                 depth=1400, waves=.5, wind=(.32, .18), wet=0, exposure=.68, sky=.78, haze=.05),
    citadel=dict(sun=(-.45, .72, .4), light=(.25, .33, .50), up=(.060, .085, .145), down=(.026, .030, .040), fog=(.020, .030, .050), far=(6000, 42000),
                 zenith=(.010, .016, .030), horizon=(.028, .042, .068), cloud=(.055, .070, .105), cover=1, shallow=(.018, .052, .062), deep=(.006, .019, .033),
                 depth=1100, waves=1, wind=(.75, .4), wet=.85, exposure=1.35, sky=.5, dim=.84, haze=.24))


# ------------------------------------------------------------------ materials
def texture(name, size, relief, rough):
    """Albedo with height or opacity, and normal with roughness and occlusion."""
    path = ART / "textures" / f"{'paving' if name == 'pavingx' else name}.png"
    if name == "plain" or not path.exists():
        if name != "plain":
            print("no texture yet:", name)
        n = nd.gaussian_filter(np.random.default_rng(1).normal(size=(size, size)), 3, mode="wrap")
        rgb = np.repeat((244 + 40 * n)[..., None], 3, 2)
    else:
        rgb = np.asarray(Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS), float)
    if (want := MEAN.get("paving" if name == "pavingx" else name)) and path.exists():
        rgb = np.clip(rgb * (np.array(want) / rgb.mean((0, 1))) ** .92, 0, 255)
    if name == "pavingx":
        rgb = rgb.transpose(1, 0, 2)
    if name in CUT:
        r, g, b = rgb.transpose(2, 0, 1)
        alpha = np.clip(1.25 - (np.minimum(r, b) - g) / 90, 0, 1)
        spill = np.minimum(np.maximum(np.minimum(r, b) - g, 0), 255)
        rgb[..., 0] -= spill * .9
        rgb[..., 2] -= spill * .9
        solid = alpha > .6                          # colour runs on under the edge, so mipmaps do not darken it
        near = nd.distance_transform_edt(~solid, return_distances=False, return_indices=True)
        rgb = rgb[near[0], near[1]]
        if name == "turf":                               # the blades take the lawn's colour
            rgb = np.clip(rgb * (np.array((112, 142, 58)) / rgb[solid].mean(0)), 0, 255)
            rgb = rgb.mean((0, 1)) + (rgb - rgb.mean((0, 1))) * .7
    lum = rgb @ (.3, .59, .11) / 255
    high = lum - nd.gaussian_filter(lum, size / 12, mode="wrap")
    high = nd.gaussian_filter(high, size / 900, mode="wrap")
    high = np.clip(.5 + high / (high.std() * 5 + 1e-6), 0, 1)
    gx = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * relief * size / 256
    gy = (np.roll(high, -1, 0) - np.roll(high, 1, 0)) * relief * size / 256
    k = 1 / np.sqrt(gx * gx + gy * gy + 1)
    cavity = np.clip(1 + (high - nd.gaussian_filter(high, size / 60, mode="wrap")) * 1.1 * min(relief, 1.5), .45, 1)
    a = np.concatenate([rgb, (alpha if name in CUT else high)[..., None] * 255], -1)
    b = np.stack([128 - gx * k * 127, 128 - gy * k * 127, np.full_like(k, rough * 255), cavity * 255], -1)
    return np.clip(a, 0, 255).astype(np.uint8), np.clip(b, 0, 255).astype(np.uint8)


def heavens(name, w, width=6144, height=768):
    """The painted panorama as light, so the engine's exposure and curve give the painting back; its horizon; its scale."""
    parts = sorted((ART / "sky").glob(f"{name}_*.png"))                     # each a stretch of the turn, plain at both ends
    part = width // len(parts)
    def stretch(p):                                                         # without the plain haze at the painting's foot
        im = Image.open(p).convert("RGB")
        return np.asarray(im.resize((part, height), Image.LANCZOS, (0, 0, im.width, im.height * (1 - w["haze"]))), float) / 255
    parts = [stretch(p) for p in parts]
    ends = [(p[:, :16].mean(1), p[:, -16:].mean(1)) for p in parts]
    meet = np.mean([e for pair in ends for e in pair], 0)[:, None]
    x = np.linspace(0, 1, part)[None, :, None]
    im = np.concatenate([p + (meet - a[:, None]) * np.clip(1 - x * 5, 0, 1) + (meet - b[:, None]) * np.clip(x * 5 - 4, 0, 1)
                         for p, (a, b) in zip(parts, ends)], 1).clip(0, 1)
    grey = (im @ (.3, .59, .11))[..., None]                                 # less colour, to sit with the island's paint
    im = (grey + (im - grey) * w["sky"]) * w.get("dim", 1)
    row = im.mean(1, keepdims=True)
    up = np.linspace(1, 0, height)[:, None, None]
    im = im + (row[:1] - im) * np.clip((up - .82) / .18, 0, 1) ** 1.3        # one colour overhead, where the columns meet
    im = im + (row[-1:] - im) * np.clip(1 - up / .03, 0, 1)
    light = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4)
    knee, k = .8, .2                                                        # KNEE of ISLE_GL.CPP
    light = np.where(light > knee, knee + k * (1 / np.maximum(1 - (light - knee) / k, .12) - 1), light) / w["exposure"]
    peak = float(light.max())
    v = light / peak
    white = np.clip((im.min(2) - .45) / .35, 0, 1) if w["cover"] < 1 else np.ones(im.shape[:2])
    v = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
    return np.round(np.dstack([v, white]) * 255).astype(np.uint8), light[-1].mean(0), peak


def waves(n=256, frames=32, seconds=4.0):
    """A stretch of wind sea that repeats in space and time: (frame, row, column) of slopes, height and how much it folds."""
    rng = np.random.default_rng(3)
    f = np.fft.fftfreq(n) * n
    kx, kz = np.meshgrid(f, f)                                              # waves a tile; the wind blows to +x
    k = np.hypot(kx, kz); k[0, 0] = 1
    turn = np.clip(kx / k, 0, 1) ** 2 + .06
    size = np.exp(-(2.6 / k) ** 2) * k ** -3.6 * turn * np.exp(-(k / 70) ** 2)
    size[0, 0] = 0
    h0 = np.sqrt(size) * (rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n)))
    speed = np.maximum(1, np.round(np.sqrt(k) * 2.75 * seconds / (2 * np.pi))) * 2 * np.pi / seconds
    out = np.zeros((frames, n, n, 4))
    for i in range(frames):
        h = h0 * np.exp(-1j * speed * i * seconds / frames)
        go = lambda a: np.fft.ifft2(a).real * n * n
        out[i, ..., 0], out[i, ..., 1], out[i, ..., 2] = go(1j * kx * h), go(1j * kz * h), go(h)
        out[i, ..., 3] = -(go(-kx * kx / k * h) + go(-kz * kz / k * h))     # the surface crowds together at the crests
    out[..., :2] /= out[..., :2].std() * 3.2
    out[..., 2] /= out[..., 2].std() * 2.6
    out[..., 3] /= out[..., 3].std() * 3
    return np.round(out.clip(-1, 1) * 127.5 + 127.5).astype(np.uint8)


def old_page(page, size):
    """The 1997 scenery page, enlarged without its steps: for signs, doors and windows until each has its own."""
    rgb, solid = L.palette()[page].astype(np.uint8), page > 0
    near = nd.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    im = Image.fromarray(rgb[near[0], near[1]])
    for step in (512, size):
        im = im.resize((step, step), Image.BICUBIC).filter(ImageFilter.MedianFilter(3))
    a = np.asarray(im.filter(ImageFilter.UnsharpMask(3, 90, 2)))
    o = np.asarray(Image.fromarray(solid.astype(np.uint8) * 255).resize((size, size), Image.BICUBIC), float) / 255
    b = np.full((size, size, 4), (128, 128, 200, 255), np.uint8)
    return np.dstack([a, np.clip(o * 255 * 1.0, 0, 255).astype(np.uint8)]), b


# --------------------------------------------------------------------- ground
def mosaic(isle):
    """The cubes side by side, so what is blurred or measured crosses their edges."""
    ox, oy = isle.origin
    return ox, oy, max(c.x for c in isle.cubes) - ox + 1, max(c.y for c in isle.cubes) - oy + 1


def materials(isle):
    """Weights (names, H, W) at half of SPLAT, where flowers grow with their colour, and where there is ground."""
    pal, names = L.palette().astype(float), list(GROUND)
    rgb = pal[isle.ground.ravel()]
    label = np.repeat(np.repeat(np.array([[names.index(n) for n in row] for row in PAGE]), 32, 0), 32, 1).ravel()
    r, g, b = rgb.T
    green = (g > r * 1.02) & (g > b * 1.18) & ~np.isin(label, [names.index("seabed")])
    label = np.where(green & (label != names.index("mossrock")), names.index("grass"), label)
    ox, oy, nx, ny = mosaic(isle)
    S = SPLAT // 2
    full = np.full((ny * 64 * FINE // 2, nx * 64 * FINE // 2), -1, np.int8)
    bloom = np.zeros(full.shape + (3,), np.uint8)
    rock, grass = names.index("rock"), names.index("grass")
    flowerbed = np.zeros((256, 256), bool)
    flowerbed[0:32, 192:224] = flowerbed[32:96, 224:256] = True
    vivid = (rgb.max(1) - rgb.min(1) > 70) & ~green & flowerbed.ravel()
    label[(flowerbed.ravel()) & (label != names.index("paving"))] = grass
    label[vivid] = grass
    for c in isle.cubes:
        texel, bank = c.painted(isle.ground, FINE)
        out = np.full(texel.shape, -1, np.int8)
        for k, n in BANK.items():
            out[bank == k] = names.index(n)
        out[(bank >= 0) & (out < 0)] = names.index("dirt")
        out[texel >= 0] = label[texel[texel >= 0]]
        # Slabs laid the other way: the street's courses follow the picture's u.
        for z, x, h in np.argwhere(c.tex > 0):
            uv, i = c.uv[c.index[z, x, h]], names.index("paving")
            corner = ((0, 1, 3), (1, 2, 3)) if c.turn[z, x] else ((0, 1, 2), (2, 3, 0))
            P = np.array([((0, 0), (0, 1), (1, 1), (1, 0))[k] for k in corner[h]], float)
            e = np.linalg.solve(np.c_[P, np.ones(3)], uv)           # d(uv)/dx, d(uv)/dz
            if abs(e[0, 1]) > abs(e[0, 0]):
                s = np.s_[z * FINE:(z + 1) * FINE, x * FINE:(x + 1) * FINE]
                gz, gx = np.mgrid[:FINE, :FINE] / FINE
                side = (gx + gz < 1) == (h == 0) if c.turn[z, x] else (gz >= gx) == (h == 0)
                out[s][side & (out[s] == i)] = names.index("pavingx")
        at = np.s_[(c.y - oy) * 64 * FINE // 2:(c.y - oy + 1) * 64 * FINE // 2, (c.x - ox) * 64 * FINE // 2:(c.x - ox + 1) * 64 * FINE // 2]
        full[at] = out[::2, ::2]
        hit = (texel >= 0) & vivid[np.maximum(texel, 0)]
        bloom[at] = np.where(hit, 1, 0)[::2, ::2, None] * rgb[np.maximum(texel, 0)][::2, ::2].astype(np.uint8)
    return names, full, bloom


def lift(isle):
    """Heights over the whole mosaic, (tiles + 1) each way; NaN where there is no cube."""
    ox, oy, nx, ny = mosaic(isle)
    H = np.full((ny * 64 + 1, nx * 64 + 1), np.nan)
    solid = np.zeros((ny * 64, nx * 64), bool)
    wet = np.zeros_like(solid)
    for c in isle.cubes:
        z, x = (c.y - oy) * 64, (c.x - ox) * 64
        H[z:z + 65, x:x + 65] = c.height
        solid[z:z + 64, x:x + 64] = ((c.tex + c.poly) > 0).any(2)
        water = np.zeros((64, 64), bool)
        for h in (0, 1):
            uv = c.uv[np.minimum(c.index[..., h], len(c.uv) - 1)]
            u, v = uv[..., 0].mean(-1), uv[..., 1].mean(-1)
            water |= (c.tex[..., h] > 0) & (v < 32) & ((u >= 32) & (u < 64) | (u >= 160) & (u < 192))
            water |= (c.tex[..., h] > 0) & (v >= 160) & (v < 192) & (u >= 64) & (u < 112)
        wet[z:z + 64, x:x + 64] = water
    return H, solid, wet


def smooth_normals(H):
    h = np.where(np.isnan(H), 0, H)
    gz, gx = np.gradient(h, T)
    n = np.dstack([-gx, np.ones_like(gx), -gz])
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Mesh:
    """Vertices and indices of the whole pack, in the order of the file."""

    def __init__(self):
        self.parts, self.index, self.nv, self.ni = [], [], 0, 0

    def add(self, pos, normal, uv, tint, layer, flags, sway, index):
        n = len(pos)
        v = np.zeros(n, [("p", "<f4", 3), ("n", "i1", 4), ("uv", "<f4", 2), ("c", "u1", 4), ("m", "u1", 4)])
        v["p"], v["uv"], v["c"] = pos, uv, tint
        v["n"][:, :3] = np.clip(np.round(np.asarray(normal) * 127), -127, 127)
        v["n"][~v["n"].any(1), 1] = 127                 # a face without area has no side
        v["m"][:, 0], v["m"][:, 1], v["m"][:, 2] = layer, flags, sway
        first = self.ni
        self.parts.append(v)
        self.index.append((np.asarray(index).ravel() + self.nv).astype("<u4"))
        self.nv, self.ni = self.nv + n, self.ni + np.size(index)
        return first, np.size(index)


def sink(H, solid, wet):
    """The heights with the corners of the painted sea under the water: just under at the shore, deeper beyond."""
    def about(mask):                                            # any of the four tiles round a corner
        m = np.pad(mask, 1)
        return m[:-1, :-1] | m[1:, :-1] | m[:-1, 1:] | m[1:, 1:]
    under = about(wet) & (np.nan_to_num(H) <= 60)
    return np.where(under, np.where(about(solid & ~wet), -60, -330), H)


def shoreline(isle, H, solid, k=AUX // 64):
    """Tiles from the waterline, k samples a tile: more than 0 on the sea, less on land."""
    h = np.where(np.isnan(H), -900, H)
    n, m = solid.shape
    at = lambda size: (np.arange(size * k) + .5) / k
    z, x = np.meshgrid(at(n), at(m), indexing="ij")
    land = nd.map_coordinates(h, [z, x], order=1) > SEA
    there = solid.repeat(k, 0).repeat(k, 1)                                 # an empty tile is sea, whatever its height says
    ox, oy, *_ = mosaic(isle)
    pz, px = np.meshgrid(at(1), at(1), indexing="ij")
    for c in isle.cubes:                                                    # and so is the empty half of a tile
        drawn = (c.tex + c.poly) > 0
        for tz, tx, half, tri in c.triangles():
            if drawn[tz, tx, half] and not drawn[tz, tx].all():
                (ax, az), (bx, bz), (ex, ez) = [(a - tx, b - tz) for a, b in tri]
                side = lambda x0, z0, x1, z1: (x1 - x0) * (pz - z0) - (z1 - z0) * (px - x0)
                s = np.stack([side(ax, az, bx, bz), side(bx, bz, ex, ez), side(ex, ez, ax, az)])
                r, q = (tz + (c.y - oy) * 64) * k, (tx + (c.x - ox) * 64) * k
                there[r:r + k, q:q + k] = (s >= 0).all(0) | (s <= 0).all(0)
    land &= there
    d = nd.distance_transform_edt(~land) - nd.distance_transform_edt(land)
    return nd.gaussian_filter(d / k, k * .3)


def ground(mesh, c, isle, H, solid, wet, normals, shade):
    """The cube's triangles; those of the painted sea go under the water, and where the land ends it goes on down."""
    ox, oy, *_ = mosaic(isle)
    oz, oxx = (c.y - oy) * 64, (c.x - ox) * 64
    P, N, A, idx = [], [], [], []

    def corner(x, z):
        gx, gz = x + oxx, z + oz
        y = H[gz, gx]
        P.append((x * T, y, z * T)); N.append(normals[gz, gx]); A.append(shade[gz, gx])
        return len(P) - 1

    at, edges = {}, set()
    get = lambda x, z: at.get((x, z)) if (x, z) in at else at.setdefault((x, z), corner(x, z))
    for z, x, h, tri in c.triangles():
        if c.tex[z, x, h] or c.poly[z, x, h]:
            idx += [get(*k) for k in tri]
            edges |= {frozenset((tuple(tri[i]), tuple(tri[i - 1]))) for i in range(3)}
    # Where low land ends, a wall down to the floor under the water.
    for z in range(64):
        for x in range(64):
            if not solid[z + oz, x + oxx]:
                continue
            for dz, dx, a, b in ((-1, 0, (x + 1, z), (x, z)), (1, 0, (x, z + 1), (x + 1, z + 1)), (0, -1, (x, z), (x, z + 1)), (0, 1, (x + 1, z + 1), (x + 1, z))):
                q, r = z + oz + dz, x + oxx + dx
                if 0 <= q < solid.shape[0] and 0 <= r < solid.shape[1] and solid[q, r]:
                    continue
                if frozenset((a, b)) not in edges:
                    continue
                if max(H[a[1] + oz, a[0] + oxx], H[b[1] + oz, b[0] + oxx]) > 200:
                    continue
                row = []
                for out, down in ((0, None), (4, SEA - 14)):
                    for k in (a, b):
                        if down is None:
                            row.append(get(*k)); continue
                        P.append((k[0] * T + dx * out, down, k[1] * T + dz * out)); N.append((dx * .5, .8, dz * .5)); A.append(.8)
                        row.append(len(P) - 1)
                a0, b0, a1, b1 = row
                idx += [a0, a1, b0, b0, a1, b1]
    # A floor just under the water wherever 1997 left a hole near land. Its corners stay off the
    # lattice of whole tiles, which is the engine's list of the ground's own heights.
    near = nd.binary_dilation(solid, iterations=4)
    drawn = (c.tex + c.poly) > 0
    for z in range(64):
        for x in range(64):
            if near[z + oz, x + oxx] and not drawn[z, x].all():
                k = len(P)
                for a, b in ((0, 0), (0, 1), (1, 1), (1, 0)):
                    P.append((x * T + a * T + .25, SEA - 14, z * T + b * T + .25)); N.append((0, 1, 0)); A.append(.8)
                idx += [k, k + 1, k + 2, k, k + 2, k + 3]
    if not idx:
        return 0, 0
    P = np.array(P, float)
    tint = np.full((len(P), 4), 255, np.uint8)
    tint[:, 3] = np.clip(np.array(A) * 255, 0, 255)
    return mesh.add(P, np.array(N), np.zeros((len(P), 2)), tint, 0, 0, 0, idx)


def height_at(c, x, z):
    """The ground's height at points in tiles, on the same triangles the game walks on."""
    i, j = np.clip(x.astype(int), 0, 63), np.clip(z.astype(int), 0, 63)
    fx, fz, h = x - i, z - j, c.height
    y0, y1, y2, y3 = h[j, i], h[j + 1, i], h[j + 1, i + 1], h[j, i + 1]
    a = np.where(fz >= fx, y0 + (y1 - y0) * fz + (y2 - y1) * fx, y0 + (y3 - y0) * fx + (y2 - y3) * fz)
    b = np.where(fx + fz < 1, y0 + (y3 - y0) * fx + (y1 - y0) * fz, y2 + (y1 - y2) * (1 - fx) + (y3 - y2) * (1 - fz))
    return np.where(c.turn[j, i], b, a)


def plants(mesh, c, grassy, bloom, normals, at, layers, rng, page):
    """Kerbs, tufts of grass and wild flowers as crossed cards: what the engine draws with the cube but without a shadow."""
    def cards(x, z, wide, high, cell, layer, tint, blades=2, rng=rng):
        n = len(x)
        if not n:
            return
        y = height_at(c, x, z)
        turn = rng.uniform(0, np.pi, n)
        P, N, U, C, W, F = [], [], [], [], [], []
        up = normals[at[0] + np.clip(z.round().astype(int), 0, 64), at[1] + np.clip(x.round().astype(int), 0, 64)]
        for k in range(blades):
            t = turn + k * np.pi / blades
            d = np.stack([np.cos(t), np.zeros(n), np.sin(t)], 1) * wide[:, None] / 2
            root = np.stack([x * T, y - 12, z * T], 1)
            lean = rng.uniform(-.25, .25, (n, 3)) * high[:, None] * (1, 0, 1)
            top = root + (0, 1, 0) * high[:, None] + lean
            P.append(np.stack([root - d, root + d, top + d, top - d], 1))
            u0 = cell / 4 + .004
            U.append(np.stack([np.stack([u0, np.full(n, .995)], 1), np.stack([u0 + .242, np.full(n, .995)], 1),
                               np.stack([u0 + .242, np.full(n, .01)], 1), np.stack([u0, np.full(n, .01)], 1)], 1))
            N.append(np.repeat(up[:, None], 4, 1))
            C.append(np.repeat(tint[:, None], 4, 1) * np.array([1, 1, 1, 1])[None, :, None])
            W.append(np.tile([0, 0, 255, 255], (n, 1)))
        P, N, U, C, W = (np.concatenate(v).reshape(-1, *np.shape(v[0])[2:]) for v in (P, N, U, C, W))
        C = C.copy()
        C[W == 0, 3] = C[W == 0, 3] * .7                           # dark at the root
        q = np.arange(len(P) // 4)[:, None] * 4
        mesh.add(P, N, U, C, layers.index(layer), CUTOUT | LEAF | SWAY, W, (q + [0, 1, 2, 0, 2, 3]))

    first = mesh.ni
    own = np.random.default_rng(1997 + c.number)            # so the meadows stay as they were
    stones, foot = kerbs(mesh, c, page, layers, own)
    if len(foot):
        lush = nd.zoom(own.uniform(0, 1, (24, 24)), 11, order=3)
        lush = lush[(foot[:, 1] * 4).astype(int), (foot[:, 0] * 4).astype(int)]
        foot, lush = foot[lush > .52], lush[lush > .52]
        n = len(foot)
        tint = np.c_[np.clip(own.uniform(.7, 1.0, (n, 1)) * (1, 1, .88), 0, 1) * 255, np.full(n, 255)].astype(np.uint8)
        cards(foot[:, 0], foot[:, 1], own.uniform(90, 190, n), own.uniform(45, 95, n) + 60 * np.clip(lush - .6, 0, 1), own.integers(0, 4, n), "turf", tint, rng=own)
    S = grassy.shape[0]
    n = 64 * 64 * 26
    x, z = rng.uniform(0, 64, n), rng.uniform(0, 64, n)
    w = grassy[(z / 64 * S).astype(int), (x / 64 * S).astype(int)]
    patch = nd.zoom(rng.uniform(0, 1, (22, 22)), 64 / 22 * 4, order=3)
    thick = patch[np.clip((z * 4).astype(int), 0, patch.shape[0] - 1), np.clip((x * 4).astype(int), 0, patch.shape[1] - 1)]
    keep = (w > .62) & (rng.uniform(0, 1, n) < .35 + .75 * thick)
    x, z, thick = x[keep], z[keep], thick[keep]
    n = len(x)
    dry = rng.uniform(.75, 1.05, (n, 1)) * np.array([[1.0, 1.0, .9]]) + rng.uniform(-.06, .06, (n, 3))
    tint = np.c_[np.clip(dry, 0, 1) * 255, np.full(n, 255)].astype(np.uint8)
    cards(x, z, rng.uniform(190, 330, n), rng.uniform(80, 150, n) + 90 * np.clip(thick, 0, 1), rng.integers(0, 4, n), "turf", tint)
    # Flowers: where 1997 painted them, in the nearest of the four colours, and a few loose ones in the meadows.
    spots = np.argwhere(bloom.any(-1))
    if len(spots):
        spots = spots[rng.permutation(len(spots))[:len(spots) // 9]]
        col = bloom[spots[:, 0], spots[:, 1]].astype(float)
        kind = np.where(col[:, 2] > col[:, 0] * 1.05, 2, np.where(col[:, 1] < col[:, 0] * .62, 0, np.where(col[:, 2] > 150, 3, 1)))
        fx, fz = (spots[:, 1] + rng.uniform(0, 1, len(spots))) * 64 / S, (spots[:, 0] + rng.uniform(0, 1, len(spots))) * 64 / S
    else:
        kind, fx, fz = np.zeros(0, int), np.zeros(0), np.zeros(0)
    m = min(len(x) // 26, 700)
    if m:
        pick, group = rng.integers(0, len(x), m), rng.integers(0, 4, m)
        fx, fz, kind = np.r_[fx, x[pick] + rng.uniform(-.2, .2, m)], np.r_[fz, z[pick] + rng.uniform(-.2, .2, m)], np.r_[kind, group]
        fx, fz = np.clip(fx, 0, 63.99), np.clip(fz, 0, 63.99)
    n = len(fx)
    cards(fx, fz, rng.uniform(120, 180, n), rng.uniform(190, 330, n), kind, "flowers", np.full((n, 4), 255, np.uint8))
    return first, mesh.ni - first, stones


def kerb_sides(c, page):
    """Where 1997 edges a street with stones: (64, 64, 4) for the sides -z, +z, -x, +x of each tile; the lone corners (z, x, dz, dx)."""
    stone = np.zeros((256, 256), bool)
    for x0, y0, x1, y1 in KERB:
        stone[y0:y1, x0:x1] = True
    texel, _ = c.painted(page, FINE)
    m = ((texel >= 0) & stone.ravel()[np.maximum(texel, 0)]).reshape(64, FINE, 64, FINE).transpose(0, 2, 1, 3)
    a, b, e = 2, 9, FINE - 9                        # a strip near the side; the corners tell nothing
    mean = lambda q: q.mean((2, 3))
    f = np.s_[3:-3]                                 # nearly the whole side: a kerb that only passes its end fills five eighths
    sides = np.stack([mean(m[:, :, a:b, f]), mean(m[:, :, e:-a, f]), mean(m[:, :, f, a:b]), mean(m[:, :, f, e:-a])], -1) > .8
    lone = []
    for dz, zs in ((0, np.s_[a:b]), (1, np.s_[e:-a])):
        for dx, xs in ((0, np.s_[a:b]), (1, np.s_[e:-a])):
            hit = (mean(m[:, :, zs, xs]) > .7) & ~sides[..., dz] & ~sides[..., 2 + dx]
            lone += [(z, x, dz, dx) for z, x in np.argwhere(hit)]
    return sides, lone


def kerbs(mesh, c, page, layers, rng):
    """The kerbs of 1997's streets as hewn blocks, and where grass may grow at their foot: points in tiles."""
    sides, lone = kerb_sides(c, page)
    w, foot, blocks = KERB_WIDE / T, [], []                 # a block: x0, z0, x1, z1 in tiles
    for s in range(4):                                      # stretches of tiles in a row, cut in blocks of uneven length
        along_x = s < 2
        grid = sides[..., s] if along_x else sides[..., s].T
        for line in range(64):
            row = np.flatnonzero(np.diff(np.r_[0, grid[line].astype(int), 0]))
            for i, j in row.reshape(-1, 2):
                a, b = float(i), float(j)
                if not along_x:                             # the other direction takes the corner
                    a += w * sides[i, line, 0]
                    b -= w * sides[j - 1, line, 1]
                n = max(1, round((b - a) / .85))
                cut = np.linspace(a, b, n + 1)
                cut[1:-1] += rng.uniform(-.2, .2, n - 1)
                near = line + (s % 2) * (1 - w)
                for p, q in zip(cut, cut[1:]):
                    blocks.append((p, near, q, near + w) if along_x else (near, p, near + w, q))
                m = int((b - a) * 9)
                t, off = rng.uniform(a, b, m), np.where(rng.uniform(size=m) < .6, w + rng.uniform(.02, .1, m), rng.uniform(-.08, -.01, m))
                off = line + (off if s % 2 == 0 else 1 - off)
                foot.append(np.stack([t, off] if along_x else [off, t], 1))
    blocks += [(x + dx * (1 - w), z + dz * (1 - w), x + dx * (1 - w) + w, z + dz * (1 - w) + w) for z, x, dz, dx in lone]
    if not blocks:
        return 0, np.zeros((0, 2))
    B, n = np.array(blocks) * T, len(blocks)
    B += np.array([5, 0, -5, 0]) * (rng.uniform(.6, 1.6, (n, 1))) + np.array([0, 5, 0, -5]) * (rng.uniform(.6, 1.6, (n, 1)))
    high = KERB_HIGH + rng.uniform(-9, 9, n)
    tint = KERB_TINT[rng.choice(len(KERB_TINT), n, p=KERB_ODDS)] * rng.uniform(.92, 1.08, (n, 1))
    # Three rings of eight points, corners cut: the foot under the ground, the shoulder, the top a little smaller.
    ring = np.array([(0, 0, 1, 0), (1, 0, -1, 0), (1, 0, 0, 1), (1, 1, 0, -1), (1, 1, -1, 0), (0, 1, 1, 0), (0, 1, 0, -1), (0, 0, 0, 1)], float)
    P = []
    skew = rng.uniform(-5, 5, (n, 8))
    for inset, chamfer, level in ((0, 20, None), (2, 22, .68), (17, 24, 1)):
        x = B[:, [0]] + inset + (B[:, [2]] - B[:, [0]] - 2 * inset) * ring[:, 0] + ring[:, 2] * chamfer
        z = B[:, [1]] + inset + (B[:, [3]] - B[:, [1]] - 2 * inset) * ring[:, 1] + ring[:, 3] * chamfer
        base = height_at(c, np.clip(x / T, 0, 63.999), np.clip(z / T, 0, 63.999))
        y = base - 30 if level is None else base + high[:, None] * level + skew * level
        P.append(np.stack([x, y, z], -1))
    P = np.stack(P, 1)                                      # block, ring, corner, xyz
    V, UV, C = [], [], []
    slide = rng.uniform(0, 1, (n, 2))
    for r in (0, 1):                                        # the sides, then the worn edge
        for i in range(8):
            j = (i + 1) % 8
            q = np.stack([P[:, r, i], P[:, r, j], P[:, r + 1, j], P[:, r + 1, i]], 1)
            V.append(q)
            along = np.linalg.norm(q[:, 1] - q[:, 0], axis=1) / T
            up = np.linalg.norm(q[:, 3] - q[:, 0], axis=1) / T
            zero = np.zeros(n)
            UV.append(np.stack([np.stack([zero, zero], 1), np.stack([along, zero], 1), np.stack([along, up], 1), np.stack([zero, up], 1)], 1) + slide[:, None] + i * .13)
            C.append(np.broadcast_to(np.array([150, 150, 240, 240] if r == 0 else [240, 240, 255, 255], float), (n, 4)))
    middle = P[:, 2].mean(1)
    middle[:, 1] += 3
    for i in range(8):
        j = (i + 1) % 8
        q = np.stack([P[:, 2, i], P[:, 2, j], middle, middle], 1)
        V.append(q); UV.append(q[..., [0, 2]] / T + slide[:, None]); C.append(np.full((n, 4), 255.))
    V, UV, C = np.stack(V, 1), np.stack(UV, 1), np.stack(C, 1)          # block, face, corner
    flat = np.cross(V[:, :, 1] - V[:, :, 0], V[:, :, 2] - V[:, :, 0])
    outward = V.mean(2) - (P[:, 1].mean(1)[:, None] - (0, 30, 0))
    turn = (flat * outward).sum(-1) < 0
    flat[turn] *= -1
    flat /= np.maximum(np.linalg.norm(flat, axis=-1, keepdims=True), 1e-6)
    N = np.repeat(flat[:, :, None], 4, 2)
    N[:, 8:16, 0:2] = N[:, 8:16, 0:2] * .5 + N[:, 0:8, 0:2] * .5        # the edge rounds from the side to the top
    N[:, 8:16, 2:4] = N[:, 8:16, 2:4] * .4 + np.array([0, .6, 0])
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    order = np.where(turn[..., None], [0, 2, 1, 0, 3, 2], [0, 1, 2, 0, 2, 3])
    index = (np.arange(n * 24).reshape(n, 24, 1) * 4 + order)
    top = np.where(turn[:, 16:, None], [0, 2, 1], [0, 1, 2]) + np.arange(n * 24).reshape(n, 24, 1)[:, 16:] * 4
    index = np.r_[index[:, :16].ravel(), top.ravel()]
    shade = np.concatenate([np.broadcast_to(tint[:, None, None], (n, 24, 4, 3)), C[..., None]], -1)
    mesh.add(V.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), shade.reshape(-1, 4).clip(0, 255).astype(np.uint8), layers.index("kerb"), 0, 0, index)
    foot = np.concatenate(foot) if foot else np.zeros((0, 2))
    return n, foot[(foot > .01).all(1) & (foot < 63.99).all(1)]


# -------------------------------------------------------------------- scenery
def tiles(q, raw, w, h):
    """A face whose picture repeats, cut where it starts again: polygons of (point, uv inside the window)."""
    for t in ((0, 1, 2), (0, 2, 3))[:len(q) - 2]:
        full = np.c_[q[list(t)], raw[list(t)]]
        lo, hi = np.floor(full[:, 3:].min(0) / (w, h) + 1e-6), np.ceil(full[:, 3:].max(0) / (w, h) - 1e-6)
        for j in range(int(lo[1]), max(int(hi[1]), int(lo[1]) + 1)):
            for i in range(int(lo[0]), max(int(hi[0]), int(lo[0]) + 1)):
                part = full
                for axis, at, sign in ((3, i * w, 1), (3, i * w + w, -1), (4, j * h, 1), (4, j * h + h, -1)):
                    d = (part[:, axis] - at) * sign if len(part) else []
                    out = []
                    for a in range(len(part)):
                        b = (a + 1) % len(part)
                        if d[a] >= 0:
                            out.append(part[a])
                        if (d[a] > 0 > d[b]) or (d[a] < 0 < d[b]):
                            out.append(part[a] + (part[b] - part[a]) * d[a] / (d[a] - d[b]))
                    part = np.array(out)
                if len(part) > 2:
                    yield part[:, :3], np.clip(part[:, 3:] - (i * w, j * h), .3, (w - .3, h - .3))


def old_body(mesh, data, layers, tall):
    """A 1997 body in the new materials: walls and boards by what the page shows there, the rest its own picture or colour."""
    b, pal = M.Body(data), L.palette().astype(float)
    p, _ = b.pose(None)
    lo, hi = p[:, 1].min(), max(p[:, 1].max(), p[:, 1].min() + 1)
    P, N, U, C, Y, F, idx = [], [], [], [], [], [], []
    for (f, colour, uv, kind), window in zip(b.faces, b.windows):
        q = p[list(f)]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        if len(f) == 4 and np.linalg.norm(n) < 1:
            n = np.cross(q[2] - q[0], q[3] - q[0])
        n = n / (np.linalg.norm(n) or 1)
        flags, tint = 0, (255, 255, 255)
        layer, box = "plain", None
        if uv is None:
            tint = pal[(colour & 0xf0) + min(11, 11)]
            u = np.zeros((len(f), 2)); box = 1.0
        else:
            mid, u = uv.mean(0), uv / 256
            (wx, wy, ww, wh), raw = window
            again = (raw.max(0) > (ww + 1, wh + 1)).any()
            if again:
                mid = np.array([wx + ww / 2, wy + wh / 2])
            layer, flags = "page", CUTOUT
            for (x0, y0, x1, y1), name in OBJECT:
                if x0 <= mid[0] < x1 and y0 <= mid[1] < y1:
                    layer, flags, box = name, 0, SOLID.get(name, GROUND.get(name))[0]
        if box:                                             # laid on the face at true size, courses level
            side = np.cross((0, 1, 0), n)
            if np.linalg.norm(side) < .2:
                side = np.array([1.0, 0, 0])
            side /= np.linalg.norm(side)
            down = np.cross(n, side)
            down = down if down[1] <= 0 else -down
            u = np.stack([q @ side, q @ down], 1) / (box * T)
        elif uv is not None and again:
            for part, inside in tiles(q, raw, ww, wh):
                k, m = len(P), len(part)
                P += list(part); N += [n] * m; U += list((inside + (wx, wy)) / 256); Y += [layers.index("page")] * m; F += [CUTOUT] * m
                C += [(255, 255, 255, 120 + 135 * np.clip((y - lo) / min(hi - lo, 700), 0, 1) if tall else 235) for y in part[:, 1]]
                idx += [v for i in range(1, m - 1) for v in (k, k + i, k + i + 1)]
            continue
        k = len(P)
        P += list(q); N += [n] * len(f); U += list(u); Y += [layers.index(layer)] * len(f); F += [flags] * len(f)
        ao = 120 + 135 * np.clip((q[:, 1] - lo) / (min(hi - lo, 700)), 0, 1) if tall else np.full(len(f), 235)
        C += [(*tint, a) for a in ao]
        idx += [k, k + 1, k + 2] + ([k, k + 2, k + 3] if len(f) == 4 else [])
    if not P:
        return 0, 0
    P, N = np.array(P, float), np.array(N, float)
    # Rounded things shade round: corners that meet within 40 degrees share their normal.
    _, same = np.unique(np.round(P), axis=0, return_inverse=True)
    order = np.argsort(same.ravel())
    out = N.copy()
    for g in np.split(order, np.flatnonzero(np.diff(same.ravel()[order])) + 1):
        near = N[g] @ N[g].T > .72
        s = near @ N[g]
        out[g] = s / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-6)
    return mesh.add(P, out, np.array(U), np.array(C).clip(0, 255).astype(np.uint8), np.array(Y), np.array(F), 0, idx)


def new_model(mesh, path, layers):
    d = np.load(path, allow_pickle=False)
    layer = np.array([layers.index(str(n)) for n in d["names"]])[d["layer"]]
    return mesh.add(d["pos"], d["normal"], d["uv"], d["tint"], layer, d["flags"], d["sway"], d["index"])


# ----------------------------------------------------------------------- file
def total_sum(data, step=1 << 22):
    words, h = np.frombuffer(data, "<u4"), 2166136261
    for i in range(0, len(words), step):
        h = checksum(words[i:i + step], h)
    return h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("isle")
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/packs-isle")
    ap.add_argument("--layer", type=int, default=1024)
    ap.add_argument("--preview", type=Path, help="the ground's materials from above")
    a = ap.parse_args()
    isle, rng = I.Isle(a.isle), np.random.default_rng(7)
    w = WEATHER[isle.name]
    layers = [*GROUND, *SOLID, *CUT, "page"]
    colour, detail, repeat = [], [], []
    for n in layers:
        if n == "page":
            t = old_page(isle.page, a.layer)
        else:
            t = texture(n, a.layer, *(GROUND | SOLID).get(n, (1, .5, .8))[1:])
        colour.append(t[0]); detail.append(t[1]); repeat.append((GROUND.get(n) or (1,))[0] * T)

    names, full, bloom = materials(isle)
    H, solid, wet = lift(isle)
    low = sink(H, solid, wet)
    normals = smooth_normals(H)
    ox, oy, nx, ny = mosaic(isle)
    # Occlusion of the ground: lower than what is round it, near and far.
    h = np.where(np.isnan(H), 0, H)
    hollow = sum(k * np.clip((nd.gaussian_filter(h, s) - h) / (s * T), 0, 1) for s, k in ((1, .9), (3, 1.0), (7, .8)))
    shade = np.clip(1 - hollow, .35, 1)
    shore = shoreline(isle, low, solid)
    deep = np.clip(shore / 11, 0, 1) ** 1.2
    charted = np.zeros_like(solid)                                  # beyond the island's cubes the sea is deep: arrive there deep
    for c in isle.cubes:
        charted[(c.y - oy) * 64:(c.y - oy + 1) * 64, (c.x - ox) * 64:(c.x - ox + 1) * 64] = True
    edge = nd.distance_transform_edt(np.pad(charted, 1))[1:-1, 1:-1] - 1
    far = nd.zoom(edge, AUX // 64, order=1)                          # and its shore ends there, so foam does not stop at a line
    shore = np.where(shore <= 0, shore, np.maximum(shore, 4 * np.clip(1 - far / .75, 0, 1)))
    deep = np.where(shore <= 0, deep, np.maximum(deep, nd.zoom(np.clip(1 - edge / 9, 0, 1), AUX // 64, order=1)))
    # Weights: a little noise bends the pixel steps of 1997 into natural edges, and a blur joins them.
    size = full.shape
    warp = [nd.zoom(rng.normal(size=(size[0] // 10 + 1, size[1] // 10 + 1)), 10, order=3)[:size[0], :size[1]] * 2.6 for _ in range(2)]
    gz, gx = np.mgrid[:size[0], :size[1]]
    paved = np.isin(full, [names.index(n) for n in ("paving", "pavingx", "slab", "cobbles", "rubble")])
    calm = nd.gaussian_filter((~nd.binary_dilation(paved, iterations=10)).astype(np.float32), 4)
    near = nd.distance_transform_edt(full < 0, return_distances=False, return_indices=True)
    full = full[near[0], near[1]]                                   # holes and shores take the nearest material
    qz, qx = np.clip(gz + warp[0] * calm, 0, size[0] - 1).astype(int), np.clip(gx + warp[1] * calm, 0, size[1] - 1).astype(int)
    full = full[qz, qx]
    weights = np.zeros((len(names),) + size, np.float32)
    for i in range(len(names)):
        if (full == i).any():
            weights[i] = nd.gaussian_filter((full == i).astype(np.float32), 1.7)
    # Steep earth is rock, and rock near grass that lies flat is mossy.
    steep = nd.zoom(normals[:-1, :-1, 1], FINE // 2, order=1)
    cliff = np.clip((.80 - steep) / .14, 0, 1)
    rock, moss, grass = (names.index(n) for n in ("rock", "mossrock", "grass"))
    for n in ("dirt", "grass", "sand"):
        i = names.index(n)
        weights[rock] += weights[i] * cliff * .9
        weights[i] *= 1 - cliff * .9
    green = nd.gaussian_filter(weights[grass], 26)
    # Grass strays onto bare flat earth near it, in tongues and patches, and leaves the middle of the paths clear.
    dirt = names.index("dirt")
    tongue = sum(nd.zoom(rng.normal(size=(size[0] // k + 2, size[1] // k + 2)), k, order=3)[:size[0], :size[1]] * f for k, f in ((40, .6), (12, .35), (4, .15)))
    near_grass = np.clip(nd.gaussian_filter(weights[grass], 20) * 2.4 + nd.gaussian_filter(weights[grass], 60) * .8, 0, 1)
    stray = np.clip((tongue * .55 + near_grass * 1.5 - .75) * 4, 0, 1) * np.clip((steep - .85) / .08, 0, 1)
    weights[grass] += weights[dirt] * stray
    weights[dirt] *= 1 - stray
    patches = np.clip(nd.zoom(rng.normal(size=(size[0] // 24 + 1, size[1] // 24 + 1)), 24, order=3)[:size[0], :size[1]] * .5 + .5, 0, 1)
    m = np.clip(green * 2.2 * patches, 0, .9)
    weights[moss] += weights[rock] * m
    weights[rock] *= 1 - m
    # A shore: sand under water everywhere near it.
    under = np.clip(nd.zoom(nd.gaussian_filter(wet.astype(np.float32), .6), FINE // 2, order=1) * 1.6, 0, 1)
    under *= np.clip((330 - nd.zoom(h[:-1, :-1], FINE // 2, order=1)) / 260, 0, 1)          # not up the rocks that stand in it
    for i in range(len(names)):
        if i != names.index("seabed"):
            weights[i] *= 1 - under
    weights[names.index("seabed")] += under
    weights /= weights.sum(0) + 1e-6
    if a.preview:
        mean = np.array([colour[layers.index(n)][..., :3].mean((0, 1)) for n in names])
        im = np.tensordot(weights[:, ::4, ::4], mean, (0, 0)) * (solid.repeat(4, 0).repeat(4, 1)[..., None] * .85 + .15)
        a.preview.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(a.preview)

    mesh, cubes = Mesh(), []
    for c in isle.cubes:
        z, x = (c.y - oy) * 64, (c.x - ox) * 64
        S = 64 * FINE // 2
        s = np.s_[z // 64 * S:(z // 64 + 1) * S, x // 64 * S:(x // 64 + 1) * S]
        local = weights[(slice(None),) + s]
        order = np.argsort(-local.sum((1, 2)))[:8]
        order = [int(i) for i in order if local[i].sum() > 4]
        g = ground(mesh, c, isle, low, solid, wet, normals, shade)
        free = nd.binary_erosion(solid[z:z + 64, x:x + 64]).repeat(S // 64, 0).repeat(S // 64, 1)
        steepness = steep[s] > .78
        p = plants(mesh, c, local[grass] * free * steepness, bloom[s], normals, (z, x), layers, rng, isle.ground)
        maps = np.zeros((2, SPLAT, SPLAT, 4), np.uint8)
        for k, i in enumerate(order):
            maps[k // 4, ..., k % 4] = np.round(nd.zoom(local[i], SPLAT // S, order=1).clip(0, 1) * 255) if SPLAT != S else np.round(local[i] * 255)
        aux = np.zeros((AUX, AUX, 4), np.uint8)
        k = AUX // 64
        aux[..., 0] = 255 * nd.zoom(shade[z:z + 64, x:x + 64], k, order=1).clip(0, 1)
        aux[..., 1] = 255 * deep[z * k:(z + 64) * k, x * k:(x + 64) * k].clip(0, 1)
        aux[..., 2] = 255 * (.25 + shore[z * k:(z + 64) * k, x * k:(x + 64) * k] * .75 / 4).clip(0, 1)
        lamps = lights(isle, c)
        cubes.append(np.array([c.x, c.y, *g, *p[:2], *order, *[0xffffffff] * (8 - len(order)), len(lamps)], "<u4").tobytes()
                     + np.array(lamps, "<f4").tobytes() + maps.tobytes() + aux.tobytes())
        print(f"cube {c.number} at {c.x},{c.y}: ground {g[1] // 3} plants {p[1] // 3} triangles, {p[2]} kerbstones, {', '.join(names[i] for i in order)}, {len(lamps)} lamps")

    made, table = {}, []
    for path in sorted((ART / "models").glob("*.npz")):
        for k in str(np.load(path)["keys"]).split():
            made[k] = path
    done = {}
    for i in range(isle.objects.count):
        data = isle.objects.entry(i)
        if not data:
            continue
        k = shared.key(data)
        if k in made:
            if made[k] not in done:
                done[made[k]] = new_model(mesh, made[k], layers)
            table.append((i, *done[made[k]], 0))
        else:
            r = old_body(mesh, data, layers, M.Body(data).bbox[3] > 600)
            if r[1]:
                table.append((i, *r, 0))
    print(f"{len(table)} models, {sum(shared.key(isle.objects.entry(t[0])) in made for t in table)} of them new")

    dome, horizon, peak = heavens(isle.name, w)
    sea = waves()
    sun = np.array(w["sun"]) / np.linalg.norm(w["sun"])
    env = [*sun, *w["light"], *w["up"], *w["down"], *horizon, *w["far"], *w["zenith"], *horizon, *w["cloud"], w["cover"],
           *w["shallow"], *w["deep"], w["depth"], w["waves"], *w["wind"], w["wet"], w["exposure"], peak]
    assert len(env) == 40
    body = b"".join([np.array(env, "<f4").tobytes(),
                     np.array([a.layer, len(layers), SPLAT, AUX, mesh.nv, mesh.ni, len(table), len(cubes)], "<u4").tobytes(),
                     *(t.tobytes() for t in colour), *(t.tobytes() for t in detail), np.array(repeat, "<f4").tobytes(),
                     *(v.tobytes() for v in mesh.parts), *(i.tobytes() for i in mesh.index), np.array(table, "<u4").tobytes(), *cubes,
                     np.array([*dome.shape[1::-1], *sea.shape[1::-1], layers.index("seabed")], "<u4").tobytes(), dome.tobytes(), sea.tobytes()])
    total = np.array([16 + len(body)], "<u4").tobytes()
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"isle_{isle.name}.hdp"
    path.write_bytes(b"LBHI" + np.array([2, total_sum(total + body)], "<u4").tobytes() + total + body)
    print(f"{path} {(16 + len(body)) / 1e6:.0f} MB, {mesh.nv} vertices, {mesh.ni // 3} triangles, {len(layers)} layers")


def lights(isle, c):
    """Street lamps shine in bad weather and at dusk: (x, y, z, radius, r, g, b, 0)."""
    out = []
    if WEATHER[isle.name]["cover"] < .9:
        return out
    for d in c.decors:
        data = isle.objects.entry(int(d[0]) & 0xffff)
        if shared.key(data) in LAMP_KEYS:
            out.append((d[1], d[2] + LAMP_KEYS[shared.key(data)], d[3], 5200, 3.4, 2.1, .9, 0))
    return out


LAMP_KEYS = {"cd15fa156db1": 2300, "74094338298d": 2300}        # shared.key of a street lamp: how high its light is

if __name__ == "__main__":
    main()
