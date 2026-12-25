"""Twinsen's colours, worked out for every texel from where it lies on the body at rest.

Handmade miniature, as the house: marled wool, brushed cotton, waxed leather,
painted skin. Only numpy, so a colour can be tried without Blender.
"""
import numpy as np


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def noise(p, size, seed=0):
    """Smooth value noise, 0 to 1, with features about size across."""
    q = p / size
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2])
        n = i + o
        h = (n[..., 0] * 374761393 + n[..., 1] * 668265263 + n[..., 2] * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        h = ((h ^ h >> 13) * 1274126177) & 0xFFFFFFFF
        out = out + np.prod(np.where(o, f, 1 - f), -1) * ((h ^ h >> 16) & 0xFFFF) / 65535
    return out


def clouds(p, size, seed=0, octaves=4):
    return sum(noise(p, size / 2 ** k, seed + k) / 2 ** (k + 1) for k in range(octaves)) / (1 - .5 ** octaves)


def spot(p, c, r):
    """Distance from c in radii r."""
    return np.linalg.norm((p - np.array(c)) / np.array(r), axis=-1)


def wool(p):
    """Marled yarn, charcoal with silver and a thread of ochre, knitted in columns of V."""
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    centre = 138 + (890 - q[..., 1]) * .235                             # the sleeve's axis
    sleeve = q[..., 0] > 126 + (900 - q[..., 1]).clip(0, 70) * .05
    round_ = np.where(sleeve, np.arctan2(q[..., 0] - centre, p[..., 2] - 40) * 42, np.arctan2(p[..., 0], p[..., 2] - 45) * 112)
    rib = (p[..., 1] < 646) & ~sleeve | (p[..., 1] > 972) | sleeve & (p[..., 1] < 574)
    wide, tall = 11.0, 9.0
    col = round_ / wide
    lean = np.abs(col - np.floor(col) - .5) * 2                          # 0 in the middle of a stitch, 1 between two
    row = p[..., 1] / tall + lean * .9
    gap = np.abs(row - np.floor(row) - .5) * 2
    relief = np.where(rib, .5 + .5 * np.cos(round_ / 8.5 * np.pi), 1 - .55 * lean ** 3 - .45 * gap ** 4)
    yarn = np.stack([col.round() * 7, np.floor(row) * 3.1, np.where(sleeve, 50.0, 0) + p[..., 2] * .02], -1)
    streak = .55 * clouds(p * (1, 2.6, 1), 78, 3) + .45 * noise(yarn, 5.5, 8)
    c = mix(rgb("26232B"), rgb("4C4753"), step(streak, .30, .52))
    c = mix(c, rgb("A39DAE"), step(streak, .54, .74) * .9)
    c = mix(c, rgb("8A6433"), step(noise(yarn, 3.3, 21), .74, .86) * .55)
    return c * (.62 + .46 * relief)[..., None]


def cotton(p):
    grain = noise(p * (1, .22, 1), 5, 1) * .5 + noise(p * (.3, 1, .3), 5, 2) * .5
    c = mix(rgb("124563"), rgb("27789F"), step(clouds(p, 120, 5), .25, .75))
    c = mix(c, rgb("5AA0BE"), step(noise(p, 44, 9), .62, .95) * .3)       # worn
    x = np.abs(p[..., 0])
    seam = np.abs(p[..., 2] - np.interp(p[..., 1], [50, 240, 430, 600], [-16, 8, 27, 36])) * (x > 76)
    seam = np.where(x > np.interp(p[..., 1], [50, 240, 430, 600], [100, 100, 104, 100]), seam, 99)
    c = c * (1 - .35 * (seam < 2.6) - .13 * step(9 - seam, 0, 6))[..., None]
    hem = np.abs(p[..., 1] - 72)
    return c * (.86 + .28 * grain - .3 * (hem < 2))[..., None]


def leather(p, dark, light, size=60):
    c = mix(rgb(dark), rgb(light), step(clouds(p, size, 13), .25, .8))
    return c * (.93 + .14 * noise(p, 6, 15))[..., None]


def skin(p):
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    c = mix(rgb("DDAF7C"), rgb("EBC391"), clouds(p, 90, 31))
    warm = rgb("D98A64")
    for at, size, much in (((0, 1112, 192), (34, 30, 34), .5), ((58, 1094, 146), (34, 26, 40), .38), ((104, 1126, 44), (16, 32, 30), .45)):
        c = mix(c, warm, step(1.15 - spot(q, at, size), 0, 1) * much)
    c = mix(c, warm, step(500 - p[..., 1], 0, 50) * .35 * (p[..., 1] < 600))   # fingertips
    lips = np.maximum(np.abs(p[..., 1] - (1064 + q[..., 0] ** 2 * .009)) / 12, q[..., 0] / 36)
    c = mix(c, rgb("BC6A52"), step(1.1 - lips, 0, .35) * (p[..., 2] > 140) * .75)
    line = np.maximum(np.abs(p[..., 1] - (1065.5 + q[..., 0] ** 2 * .009)) / 3.4, q[..., 0] / 32)
    c = mix(c, rgb("4A1C1A"), step(1.15 - line, 0, .3) * (p[..., 2] > 130) * .9)
    return c * (.97 + .06 * noise(p, 7, 33))[..., None]


def eyes(p):
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    r = np.hypot(q[..., 0] - 43, q[..., 1] - 1162)               # a little to the nose
    c = np.broadcast_to(rgb("F4F1EA"), p.shape)
    ray = noise(np.stack([np.arctan2(q[..., 1] - 1162, q[..., 0] - 43) * 6, r * .1, r * 0], -1), 1, 3)
    c = mix(c, mix(rgb("1B4FA8"), rgb("4C93E0"), ray * step(r, 5, 14)), step(17.5 - r, 0, 1.5))
    c = mix(c, rgb("122A5C"), step(18.2 - r, 0, 1) * step(r, 14.5, 16.5))
    c = mix(c, rgb("0B0D16"), step(9.5 - r, 0, 1.5))
    glint = np.hypot(p[..., 0] - np.sign(p[..., 0]) * 43 + 6, p[..., 1] - 1169)
    return mix(c, rgb("FFFFFF"), step(4.6 - glint, 0, 1.4))


def hair(p):
    turn = np.arctan2(p[..., 0], 40)
    lock = .5 + .5 * np.cos(turn * 14)
    strand = noise(np.stack([turn * 60, (p[..., 1] - p[..., 2]) * .06, p[..., 0] * 0], -1), 1.6, 41)
    c = mix(rgb("1E0F07"), rgb("502D16"), .25 + .45 * strand + .3 * (1 - lock))
    return mix(c, rgb("71451F"), step(strand, .72, .95) * .5)


def elastic(p):
    s = np.arctan2(p[..., 0], (p[..., 2] + 22) * .8 + (p[..., 1] - 1222) * .6)
    return mix(rgb("B4430F"), rgb("EE8126"), .5 + .5 * np.cos(s * 26)) * (.9 + .2 * noise(p, 6, 51))[..., None]


def paint(p, part, opening, names):
    """sRGB, 0 to 1, for texels at p of the numbered parts; opening is 1 where nothing is near."""
    look = dict(jersey=wool, trousers=cotton, belt=lambda p: leather(p, "6A4414", "A87A2C"),
                shoe=lambda p: leather(p, "A93A22", "DD6442"), sole=lambda p: leather(p, "3A2117", "5A3626"),
                head=skin, hand=skin, eye=eyes, hair=hair, band=elastic, brow=lambda p: leather(p, "4A2A14", "6E4320", 16))
    out = np.zeros(p.shape)
    for i, name in enumerate(names):
        at = part == i
        out[at] = look[name](p[at])
    # Creases are darker and a little warmer; the engine lights the rest.
    crease = step(opening, .05, .95)[..., None]
    return np.clip(out * (.42 + .58 * crease ** np.array([.85, 1, 1.05])), 0, 1)
