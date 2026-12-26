"""Zoé's colours, worked out for every texel from where it lies on the body at rest.

Same hand as twinsen_paint.py, whose helpers it uses.
"""
import numpy as np

from twinsen_paint import clouds, mix, noise, rgb, step


def jersey_cloth(p):
    """A soft red knit with a fine rib, drawn over the belly."""
    c = mix(rgb("8E1218"), rgb("C22A2C"), step(clouds(p, 130, 5), .2, .8))
    c = mix(c, rgb("DC5148"), step(noise(p, 40, 9), .66, .95) * .25)
    turn = np.arctan2(np.abs(p[..., 0]) - 80 * (p[..., 1] < 455), p[..., 2]) * np.where(p[..., 1] < 455, 58, 118)
    rib = .5 + .5 * np.cos(turn / 6.5 * np.pi)
    seam = np.abs(p[..., 1] - 762) < 2.5
    return c * (.90 + .10 * rib + .10 * noise(p, 5, 3) - .3 * seam)[..., None]


def skin(p):
    c = mix(rgb("E3B286"), rgb("EEC398"), clouds(p, 90, 31))
    q = np.abs(p[..., 0])
    face = p[..., 2] > 10
    # Pink lids, as in the title picture.
    x, y, z = q - 35, p[..., 1] - 1150, p[..., 2] - 26
    out = np.sqrt((x / 36.5) ** 2 + ((y - 1) / 39) ** 2 + (z / 36) ** 2)
    lid = step(1.12 - out, 0, .09) * step(y, 4, 9) * step(z, -30, -8)
    c = mix(c, rgb("E09088"), lid * .62)
    c = mix(c, rgb("E49A78"), step(1 - np.hypot((q - 40) / 22, (p[..., 1] - 1098) / 16), 0, .8) * .35 * face)
    x, y = p[..., 0], p[..., 1] - 1082 - p[..., 0] ** 2 * .008
    front = p[..., 2] > 34
    c = mix(c, rgb("B52A2E"), step(1 - np.hypot(x / 20, (y + 1) / 12.5), 0, .12) * front)
    c = mix(c, rgb("2A0C10"), step(1 - np.hypot(x / 12, (y + 1) / 6), 0, .18) * front)
    c = mix(c, rgb("DE9068"), step(535 - p[..., 1], 0, 40) * .3)          # fingertips
    return c * (.98 + .04 * noise(p, 7, 33))[..., None]


def eyes(p):
    x, y = np.abs(p[..., 0]) - 38, (p[..., 1] - 1149) / 1.2
    r = np.hypot(x, y) + 99 * (p[..., 2] < 26)
    c = np.broadcast_to(rgb("F5F3EE"), p.shape)
    c = mix(c, mix(rgb("1E3A8C"), rgb("3E6FCE"), step(r, 5, 11)), step(12 - r, 0, 1.5))
    c = mix(c, rgb("0E1030"), step(5.6 - r, 0, 1.5))
    glint = np.hypot(p[..., 0] - np.sign(p[..., 0]) * 38 + 4, p[..., 1] - 1154)
    return mix(c, rgb("FFFFFF"), step(2.8 - glint, 0, 1.4))


def hair(p):
    """One smooth fair lock, combed along its length."""
    along = np.stack([p[..., 0], (p[..., 1] - 1200) * .25, p[..., 2] * .12], -1)
    c = mix(rgb("C98A2B"), rgb("F0BE58"), step(clouds(p, 70, 41), .2, .8))
    strand = noise(along, 6, 44) * .6 + noise(along, 13, 45) * .4
    return c * (.88 + .22 * strand)[..., None]


def plain(p, dark, light, size, seed=13):
    c = mix(rgb(dark), rgb(light), step(clouds(p, size, seed), .25, .8))
    return c * (.95 + .10 * noise(p, 6, 15))[..., None]


def slipper(p):
    c = plain(p, "267A5E", "4DB08C", 60)
    return mix(c, rgb("5A4030"), step(9 - p[..., 1], 0, 2))


def cloth(p):
    """Dark waxed cotton in eight panels, sewn along the ribs, with a hem."""
    x, z = p[..., 0] - 133, p[..., 2] - 99
    r, turn = np.hypot(x, z), np.arctan2(z, x)
    c = plain(p, "2B2638", "463F5C", 110, 51)
    off = np.abs((turn + np.pi / 8) % (np.pi / 4) - np.pi / 8) * r
    c = c * (1 - .35 * step(3.2 - off, 0, 2))[..., None]
    hem = 272 - 22 * (.5 - .5 * np.cos(8 * turn)) - r
    return c * (1 - .3 * step(2 - np.abs(hem - 10), 0, 1.5))[..., None]


LOOK = dict(skin=skin, suit=jersey_cloth, shoe=slipper, head=skin, hand=skin, eye=eyes, hair=hair, lock=hair, tip=hair,
            band=lambda p: plain(p, "1E6B4C", "3E9C74", 30), earring=lambda p: plain(p, "C77A22", "F0B04A", 20),
            cord=lambda p: np.where((p[..., 1] < 938)[..., None], plain(p, "2E7C96", "58B0C4", 12), plain(p, "235A78", "3A80A2", 12)),
            canopy=cloth, ribs=lambda p: plain(p, "55565E", "7D7F88", 40), stick=lambda p: plain(p, "2A262C", "474049", 60),
            handle=lambda p: plain(p, "5A3218", "8A5228", 30))
FACE = ("head", "eye")
FAIR = ("hair", "lock", "tip", "skin", "hand", "cord")    # so fair that a crease between two parts shows as a crack
SHEET = dict(head=1.9, eye=2.3, hand=1.2, hair=1.2, lock=1.2, tip=1.2, earring=1.4, cord=1.4, shoe=.9, canopy=.7, ribs=.5, stick=.6)
FLAT = dict(canopy=2)
LOOSE = ("canopy", "ribs")
