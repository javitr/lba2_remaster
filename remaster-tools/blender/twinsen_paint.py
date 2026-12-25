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
    """Even, as in the portraits: no eyebrows and hardly any blush."""
    c = mix(rgb("DDB08A"), rgb("E9C19C"), clouds(p, 90, 31))
    c = mix(c, rgb("D98A64"), step(500 - p[..., 1], 0, 50) * .3 * (p[..., 1] < 600))   # fingertips
    x, y = p[..., 0], p[..., 1] - 1067
    front = p[..., 2] > 128
    c = mix(c, rgb("D08E72"), step(1.35 - np.hypot(x / 26, y / 16), 0, .35) * front * .5)
    c = mix(c, rgb("22100F"), step(1.1 - np.hypot(x / 19.5, y / 9), 0, .2) * front)
    c = mix(c, rgb("EDE9E0"), step(1.05 - np.hypot(x / 18, y / 8.5), 0, .15) * step(y, 2.2, 3.4) * front)   # teeth
    return c * (.98 + .04 * noise(p, 7, 33))[..., None]


def eyes(p):
    """White, with a small deep blue iris looking ahead from under the lid."""
    x, y = np.abs(p[..., 0]) - 48, (p[..., 1] - 1170) / 1.25
    r = np.hypot(x, y) + 99 * (p[..., 2] < 113)
    c = np.broadcast_to(rgb("F5F3EE"), p.shape)
    c = mix(c, mix(rgb("2B2FA8"), rgb("4557DC"), step(r, 5, 11)), step(12.5 - r, 0, 1.5))
    c = mix(c, rgb("10103A"), step(5.5 - r, 0, 1.5))
    glint = np.hypot(p[..., 0] - np.sign(p[..., 0]) * 48 + 4, p[..., 1] - 1175)
    return mix(c, rgb("FFFFFF"), step(2.8 - glint, 0, 1.4))


def hair(p):
    """One smooth moulded lock."""
    c = mix(rgb("2A160A"), rgb("47290F"), clouds(p * (1, .5, .5), 40, 41))
    return c * (.96 + .08 * noise(p, 7, 42))[..., None]


def elastic(p):
    return mix(rgb("C4482C"), rgb("DE6A3C"), clouds(p, 30, 51))


LOOK = dict(jersey=wool, trousers=cotton, belt=lambda p: leather(p, "6A4414", "A87A2C"),
            shoe=lambda p: leather(p, "A93A22", "DD6442"), sole=lambda p: leather(p, "3A2117", "5A3626"),
            head=skin, hand=skin, eye=eyes, hair=hair, lock=hair, tip=hair, band=elastic)
FACE = ("head", "eye", "hair", "lock", "tip")          # where parts sink in, black would show as a line
SHEET = dict(head=1.7, eye=2.2, hand=1.2, hair=1.2, lock=1.2, tip=1.2, sole=.5, belt=.9)    # share of the texture


def paint(p, part, opening, names, look=LOOK, face=FACE, fair=()):
    """sRGB, 0 to 1, for texels at p of the numbered parts; opening is 1 where nothing is near."""
    out = np.zeros(p.shape)
    for i, name in enumerate(names):
        at = part == i
        out[at] = look[name](p[at])
    # Creases are darker and a little warmer; the engine lights the rest.
    crease = step(opening, .05, .95)
    crease = np.where(np.isin(part, [names.index(n) for n in face]), .7 + .3 * crease, crease)
    crease = np.where(np.isin(part, [names.index(n) for n in fair]), .94 + .06 * crease, crease)[..., None]
    return np.clip(out * (.42 + .58 * crease ** np.array([.85, 1, 1.05])), 0, 1)
