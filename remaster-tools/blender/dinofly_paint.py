"""The Dino-Fly's colours, for every texel from where it lies on the body at rest, and its rider's.

Painted hide with small scales, a plated cream belly, waxed leather, brass; 1997's greens, amber
wings from below and brown harness. Only numpy.
"""
import numpy as np

import twinsen_paint as TP
from twinsen_paint import clouds, mix, noise, rgb, step

OFF = np.array([0, 1052., -71])              # as in assets/dinofly.py
AT, UP, ON = np.array([0, 1560., 1310]), np.array([0, .766, .643]), np.array([0, -.643, .766])
EYE = AT + (122, 0, 0) + 112 * UP - 22 * ON
LOOK_AT = np.array([.30, .02, .95]) / np.linalg.norm([.30, .02, .95])
MOUTH = [(8, 104), (30, 130), (62, 220), (66, 330), (62, 440), (66, 520), (72, 562), (74, 575)]      # -u, w
# Where the cream of the underside ends, as z and y, from the throat to the tail.
UNDER = np.array([(1215, 1545), (1110, 1590), (1040, 1642), (760, 1492), (505, 1275), (330, 900), (180, 735), (0, 672), (-250, 622), (-600, 640),
                  (-820, 742), (-1180, 812), (-1600, 788), (-2090, 772)], float)


def cells(p, size, seed=0):
    """Scales: distance to the nearest centre and to the next, and a number for each cell."""
    q = p / size
    i = np.floor(q).astype(np.int64)
    first, second, who = np.full(q.shape[:-1], 9.), np.full(q.shape[:-1], 9.), np.zeros(q.shape[:-1])
    for c in range(27):
        n = i + np.array([c % 3 - 1, c // 3 % 3 - 1, c // 9 - 1])
        h = (n[..., 0] * 374761393 + n[..., 1] * 668265263 + n[..., 2] * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        h = ((h ^ h >> 13) * 1274126177) & 0xFFFFFFFF
        h = h ^ h >> 16
        at = n + .5 + (np.stack([h & 255, h >> 8 & 255, h >> 16 & 255], -1) / 255 - .5) * .7
        d = np.linalg.norm(q - at, axis=-1)
        closer = d < first
        second = np.where(closer, first, np.minimum(second, d))
        who = np.where(closer, (h >> 4 & 1023) / 1023, who)
        first = np.where(closer, d, first)
    return first, second, who


def under(p):
    """How far inside the cream a place is, and how far along it."""
    q = np.stack([p[..., 2], p[..., 1]], -1)
    d, side, along, run = np.full(q.shape[:-1], 1e9), np.zeros(q.shape[:-1]), np.zeros(q.shape[:-1]), 0
    for a, b in zip(UNDER, UNDER[1:]):
        e, w = b - a, q - a
        n = np.linalg.norm(e)
        t = np.clip(w @ e / n ** 2, 0, 1)
        far = np.linalg.norm(w - t[..., None] * e, axis=-1)
        near = far < d
        cross = e[0] * w[..., 1] - e[1] * w[..., 0]
        d, side, along = np.where(near, far, d), np.where(near, np.sign(cross), side), np.where(near, run + t * n, along)
        run += n
    return d * side, along


def local(p):
    q = p - AT
    return np.abs(q[..., 0]), q @ UP, q @ ON


def hide(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    head = z + (1560 - y).clip(0) * .7 > 1130
    head &= z > 900
    fine = head | (y < 420) | (z < -1300)
    a1, b1, c1 = cells(p, 25.0, 3)
    a2, b2, c2 = cells(p, 34.0, 5)
    a, b, who = np.where(fine, a1, a2), np.where(fine, b1, b2), np.where(fine, c1, c2)
    dome = step(b - a, .02, .34)                                      # 0 between scales
    # Darker along the back, lighter down the flanks.
    back = np.interp(z, [-2090, -1600, -1180, -820, -400, 200, 500, 800, 1050], [782, 890, 1040, 1230, 1370, 1390, 1430, 1600, 1745])
    low = np.where(head, 1.0 - step(local(p)[1], 40, 190), step(back - y, 10, 420))
    green = mix(rgb("2A806A"), rgb("44B092"), low)
    green = mix(green, rgb("5CC2A0"), step(clouds(p, 190, 7), .48, .8) * .55)
    green = mix(green, rgb("1F7466"), step(clouds(p, 130, 11), .55, .85) * .5)
    green = green * (.94 + .12 * who)[..., None] * (.80 + .22 * dome)[..., None]
    # Plates across the belly.
    inside, along = under(p)
    legs = step(x, 150, 215) * (z < -140) * (z > -800) + step(y, 470, 440) * (z > -900)
    inside = np.where((legs > .5) | head & (local(p)[2] > -150), -99, inside)
    row = along / 74 + (x / 300) ** 2 * .35
    gap = np.abs(row - np.floor(row) - .5) * 2
    plate = rgb("DCC58D") * (.93 + .1 * noise(np.stack([np.floor(row) * 9, 0 * x, 0 * x], -1), 5, 4))[..., None]
    plate = mix(plate, rgb("B99A5C"), step(gap, .62, 1) * .6)
    plate = plate * (1 - .42 * step(gap, .87, .97) + .10 * step(gap, .25, .75) * (gap < .85))[..., None]
    plate = mix(plate, rgb("C7AE74"), step(clouds(p, 80, 9), .45, .85) * .5) * (.96 + .08 * noise(p, 9, 10))[..., None]
    edge = inside + (dome - .5) * 12
    c = mix(green, green * .72, step(12 - np.abs(edge + 6), 0, 8))
    c = mix(c, plate, step(edge, -3, 3))
    # The head: muzzle paler, nostrils and the closed mouth.
    _, u, w = local(p)
    muzzle = step(w, 330, 520) * head
    c = mix(c, c * (1.10, 1.08, 1.0), muzzle)
    line = np.abs(u + np.interp(w, [m[1] for m in MOUTH], [m[0] for m in MOUTH]))
    line = np.where(head & (w > 104), line, 99)
    lip = step(26 - line, 0, 16)
    c = mix(c, rgb("63BC98"), lip * .38)
    c = mix(c, rgb("0F2B26"), step(6.5 - line, 0, 3.5))
    hole = np.sqrt(((x - 92) / 17) ** 2 + ((u - 100) / 24) ** 2 + ((w - 512) / 32) ** 2)
    hole = np.where(head, hole, 9)
    c = mix(c, rgb("12302A"), step(1.12 - hole, 0, .22))
    return c


def eye(p):
    n = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1) - EYE
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    r = np.degrees(np.arccos(np.clip(n @ LOOK_AT, -1, 1)))
    c = mix(rgb("F4EFDC"), rgb("D9CFB4"), step(r, 40, 85))
    ray = noise(n * 9, 1, 3)
    c = mix(c, mix(rgb("4E8FC4"), rgb("23437E"), step(r, 14, 29) * .8 + .2 * ray), step(30 - r, 0, 2.5))
    c = mix(c, rgb("10172E"), step(r, 26.5, 28) * step(31 - r, 0, 2))
    c = mix(c, rgb("0B0F1D"), step(17 - r, 0, 2.5))
    spark = n - (LOOK_AT + (np.array([-.16, .24, 0])))
    return mix(c, rgb("FFFFFF"), step(.13 - np.linalg.norm(spark, axis=-1), 0, .03))


def lid(p):
    a, b, who = cells(p, 15.0, 8)
    c = mix(rgb("3FAE8E"), rgb("6CCDAA"), step(p[..., 1], 1600, 1740))
    n = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1) - EYE
    r = np.linalg.norm(n, axis=-1)
    c = c * (.90 + .14 * who)[..., None] * (.82 + .2 * step(b - a, .02, .3))[..., None]
    return mix(c, rgb("1C5548"), step(70 - r, 0, 4) * .8)


def horn(p):
    t = step(p[..., 1], 1745, 1880)
    c = mix(rgb("2C8069"), rgb("D9CC9C"), step(t, .25, .85))
    rings = np.sin(p[..., 1] / 4.6 - p[..., 2] / 12)
    return c * (.93 + .09 * rings * (t > .05))[..., None]


def claw(p):
    c = mix(rgb("4A4031"), rgb("CDBB8D"), step(p[..., 1], 6, 52))
    return c * (.9 + .16 * noise(p * (1, 1, .2), 7, 12))[..., None]


FINGERS = [[(330, -40), (560, 140), (800, 285), (1120, 165), (1400, 192), (1580, -150), (1655, -520)],
           [(800, 285), (720, -40), (620, -405)], [(800, 285), (885, -80), (920, -512)], [(1400, 192), (1372, -120), (1300, -432)]]


def wing(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1] - 1100, p[..., 2]
    d = np.full(x.shape, 1e9)
    for rows in FINGERS:
        for a, b in zip(rows, rows[1:]):
            a, e = np.array(a, float), np.array(b, float) - a
            wx, wz = x - a[0], z - a[1]
            t = np.clip((wx * e[0] + wz * e[1]) / (e @ e), 0, 1)
            d = np.minimum(d, np.hypot(wx - t * e[0], wz - t * e[1]))
    wide = np.interp(x, [330, 800, 1400, 1680], [46, 26, 18, 10]) * .9
    bone = step(wide + 7 - d, 0, 12)
    a, b, who = cells(p, 27.0, 13)
    dome = step(b - a, .02, .34)
    folds = clouds(np.stack([x * .35, 0 * x, z * 1.5], -1), 60, 14)
    vein = np.abs(noise(np.stack([x, 0 * x, z], -1), 95, 15) - .5)
    vein = step(.035 - vein, 0, .035)
    near = step(120 - d, 0, 110)
    top = mix(rgb("46B391"), rgb("2B8E77"), near * .8) * (.90 + .2 * folds)[..., None]
    top = mix(top, rgb("237864"), vein * .35)
    arm = mix(rgb("1F715E"), rgb("33997E"), step(clouds(p, 90, 16), .3, .7)) * ((.90 + .2 * who) * (.72 + .32 * dome))[..., None]
    top = mix(top, arm, bone)
    low = mix(rgb("EDB45C"), rgb("CF8D3C"), near * .85) * (.88 + .22 * folds)[..., None]
    low = mix(low, rgb("A9622C"), vein * .4)
    ridge = mix(rgb("9C6A2C"), rgb("BD8538"), who) * (.80 + .22 * dome)[..., None]
    low = mix(low, ridge, bone)
    return mix(low, top, step(y, -1.5, 1.5))


def leather(p, dark, light, size=70):
    c = TP.leather(p, dark, light, size)
    c = mix(c, c * 1.28, step(clouds(p, 34, 61), .62, .85) * .5)      # rubbed
    return c * (1 - .22 * step(clouds(p * (1, .4, 1), 26, 62), .66, .8))[..., None]


def saddle(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    c = leather(p, "6B3E26", "96603C")
    seat = np.hypot(x / 150, (z + 25) / 165)
    c = mix(c, leather(p, "8A5030", "B4754A"), step(1.0 - seat, 0, .12) * (y > 1290))
    half = np.interp(y, [1000, 1110, 1170, 1260, 1400, 1600], [60, 78, 112, 186, 214, 214])
    rim = np.minimum(half - np.abs(z + 18), y - 1118)
    c = mix(c, c * .62, step(15 - rim, 0, 5) * (y < 1400))
    run = np.where(np.abs(z + 18) > half - 40, y, z) / 17
    seam = (np.abs(rim - 25) < 2.6) & (run - np.floor(run) < .6) & (y < 1400)
    seam |= (np.abs(seat - .93) < .017) & (np.sin(np.arctan2(x / 150, (z + 25) / 165) * 60) > -.3) & (y > 1290)
    return mix(c, rgb("D9BE8C"), seam * .85)


def strap(p):
    c = leather(p, "5E3421", "8A5334", 50)
    _, u, w = local(p)
    girth = p[..., 2] < 700
    nose = w - 362 + .42 * np.abs(p[..., 0])
    cheek = (p[..., 1] - 1600) * .727 + (p[..., 2] - 1268) * .687
    edge = np.where(girth, 27 - np.abs(p[..., 2] - 112), np.where(np.abs(nose) < 29, 29 - np.abs(nose), 23 - np.abs(cheek)))
    c = mix(c, c * .58, step(5 - edge, 0, 3))
    run = np.where(girth | (np.abs(nose) >= 29), p[..., 1] + np.abs(p[..., 0]) * .5, np.abs(p[..., 0]) + p[..., 1]) / 13
    return mix(c, rgb("CDAE7C"), ((np.abs(edge - 9.5) < 1.7) & (run - np.floor(run) < .6)) * .8)


def brass(p):
    c = mix(rgb("A8772C"), rgb("E6BE62"), clouds(p, 22, 71))
    return c * (.92 + .14 * noise(p, 4, 72))[..., None]


def rein(p):
    return leather(p, "2E1D16", "4A3024", 40)


# ---------------------------------------------------------------- the rider
def cloth(p, dark, mid, light):
    grain = noise(p * (1, .22, 1), 5, 1) * .5 + noise(p * (.3, 1, .3), 5, 2) * .5
    c = mix(rgb(dark), rgb(mid), step(clouds(p * (1, .45, 1), 95, 5), .2, .7))
    c = mix(c, rgb(light), step(noise(p, 50, 9), .55, .95) * .35)
    return c * (.90 + .2 * grain)[..., None]


def hems(p, c, thread):
    x = np.abs(p[..., 0])
    cuff = np.where((x > 215) & (p[..., 1] < 1700) & (p[..., 1] > 1500), np.abs(p[..., 1] - 1602), 99)
    hem = np.where((p[..., 1] < 1400) & (x > 180), np.abs(p[..., 1] - 1212 - p[..., 2] * .12), 99)
    neck = np.where(x < 80, np.abs(p[..., 1] - 2022), 99)
    return mix(c, rgb(thread), step(3.4 - np.minimum(np.minimum(cuff, hem), neck), 0, 1.6) * .8)


def tunic(p):
    return hems(p, cloth(p, "2A6F9E", "4296C6", "74BCDF"), "D8E6E4")


def stars(p):
    """Gold and white five-pointed stars sewn on blue, one to a cell of the cloth."""
    c = cloth(p, "14567C", "1F7CA8", "3E9AC2")
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    sleeve = (np.abs(x) > np.interp(y, [1560, 1734, 1850, 1950], [215, 205, 172, 190])) & (y > 1530)
    centre = np.interp(y, [1560, 1640, 1734, 1850, 1950], [280, 277, 268, 212, 140])
    round_ = np.where(sleeve, np.arctan2(np.abs(x) - centre, z + 30) * 64 + 1000 * np.sign(x), np.arctan2(x, z + 28) * 140)
    round_ = np.where((y < 1530) & (np.abs(x) > 200), z + 3000 * np.sign(x), round_)
    a, b = round_ / 104, y / 104
    row = np.floor(b)
    a = a + .5 * (row % 2)
    col = np.floor(a)
    u, v = (a - col - .5) * 104, (b - row - .5) * 104
    t = np.arctan2(u, v) + noise(np.stack([col * 5, row * 5, 0 * a], -1), 1.7, 20) * 2
    k = np.abs((t / (2 * np.pi / 5)) % 1 - .5) * 2                    # 1 at a point, 0 between two
    edge = 11 + 16 * k ** 1.7
    gold = ((row + col) % 2)[..., None]
    thread = rgb("E2AE45") * gold + rgb("F0E8D2") * (1 - gold)
    return mix(c, thread, step(edge - np.hypot(u, v), -.8, 1))


def snow(p):
    c = mix(rgb("C9CBD0"), rgb("F4F2EC"), step(noise(p * (1, .16, .5), 8, 81), .25, .7))
    return c * (.93 + .1 * noise(p * (1, .2, 1), 4, 82))[..., None]


def gold(p):
    c = brass(p) * 1.05
    q = p - (0, 1857, 112)
    r = np.hypot(q[..., 0], q[..., 1])
    face = (r < 39) & (q[..., 2] > 0)
    c = mix(c, c * .74, face)
    # Sendell's S.
    s = np.minimum(np.where((q[..., 0] < 6) | (q[..., 1] > 9), np.abs(np.hypot(q[..., 0], q[..., 1] - 10) - 10), 99),
                   np.where((q[..., 0] > -6) | (q[..., 1] < -9), np.abs(np.hypot(q[..., 0], q[..., 1] + 10) - 10), 99))
    return mix(c, rgb("5B3A12"), step(4.6 - s, 0, 1.5) * face)


def his(look):
    return lambda p: look(p - OFF)


def sash(p):
    c = leather(p, "B4613E", "E0906A", 40)
    return c


LOOK = dict(hide=hide, claw=claw, eye=eye, lid=lid, horn=horn, wing=wing, saddle=saddle, strap=strap, metal=brass, rein=rein,
            shirt=tunic, skirt=tunic, sash=sash, boot=lambda p: leather(p, "A8573A", "D98A62"),
            grip=lambda p: TP.skin(np.stack([p[..., 0], p[..., 1] - 1006, p[..., 2] + 101], -1)),
            face=his(TP.skin), look=his(TP.eyes), gold=gold, hair=his(TP.hair), lock=his(TP.hair), tip=his(TP.hair),
            band=his(TP.elastic), hat=stars, bobble=snow, beard=snow)
FACE = ("eye", "face", "look", "hair", "lock", "tip", "beard", "lid", "hat")
FLAT = dict(wing=2, claw=2, horn=1, metal=0, bobble=1, gold=1)      # Blender's axis each is seen along
FAIR = ("wing",)
SHEET = dict(eye=1.7, lid=1.3, horn=1.2, face=1.9, look=2.3, claw=.8, rein=.6, grip=1.1, gold=1.5, metal=1.1, wing=.82, strap=1.1, beard=1.2, hat=1.4)


def dress(who):
    """Both riders have the same clothes; the wizard's are starred."""
    if who == "dinofly_wizard":
        LOOK.update(shirt=lambda p: hems(p, stars(p), "E2AE45"), skirt=lambda p: hems(p, stars(p), "E2AE45"))
