"""Bank relief in physical bricks. Independent of Blender for contact proofs."""
from math import cos, exp, hypot, sin


def clamp(x):
    return max(0., min(1., x))


def folds(x, y, h, strength=1):
    # Shear in opposite directions on the two banks. Long channels fork
    # where the secondary current crosses a shoulder of the first.
    u = x + y + .34*h + .17*sin(3*x-2*y+2*h) + .09*sin(4*h-3*y)
    v = x - y - .21*h + .12*cos(3*u+2*h)
    a = .5 + .5*cos(13*u + 1.4*sin(5*v+h))
    b = .5 + .5*sin(16*v + 2*sin(4*u-2*h))
    body = .53 + .13*sin(4*u-2*h) + .09*cos(5*v+h)
    return clamp(body + strength*(.23*a + .12*b - .44*(1-a)**3 - .23*(1-b)**4))


# Half-width, physical half-height, shear, brow slope, mouth width, gape,
# lip curvature, glint (left, right, both or neither).
SHAPES = {
    32: (1.07, 1.06,  .28,  .18, .56, .075, -.24, 0),
    33: ( .91, 1.02, -.19,  .32, .59, .086,  .24, 0),
    36: ( .52,  .65,  .06,  .43, .69, .095,  .13, 0),
    37: ( .98,  .78, -.09,  .54, .52, .100, -.37, 0),
    38: ( .88,  .64,  .24, -.13, .66, .090,  .32, 0),
    39: ( .48,  .71, -.22,  .23, .36, .160, -.13, 1),
    40: ( .83,  .67, -.24,  .14, .43, .105, -.22, 0),
    41: ( .84,  .71,  .31,  .37, .44, .145, -.18,-1),
    51: ( .48, 1.12, -.15,  .32, .55, .077,  .12, 0),
    53: ( .49, 1.15,  .22, -.12, .32, .235, -.12, 0),
    54: ( .53,  .99, -.23,  .14, .45, .083, -.21, 0),
    68: ( .48,  .81,  .13,  .38, .67, .080,  .25, 1),
    70: ( .48,  .79, -.18,  .24, .38, .216,  .13,-1),
    71: ( .47,  .96,  .28,  .31, .45, .100, -.16, 0),
    72: ( .61,  .48,  .34, -.08, .31, .316,  .08, 1),
    164:( .54,  .56, -.21, -.13, .30, .323, -.04, 2),
    165:( .68,  .73,  .23, -.14, .32, .296,  .08,-1),
    166:( .49,  .84, -.14,  .09, .41, .306, -.06, 2),
}


def eyes(kind):
    w, h, lean, *_, glint = SHAPES[kind]
    for sign in (-1, 1):
        v = .23 + sign*.045
        yield w*(sign*.38 + lean*v), h*v, glint in (sign, 2)


def sculpt(base, dx, dy, kind):
    w, h, lean, slope, span, gape, curl, _ = SHAPES[kind]
    v = dy/h
    u = dx/w - lean*v
    fade = clamp((1.45-u*u-v*v)*1.6)
    if not fade:
        return base
    v -= .12*u
    a = abs(u)

    def mound(x, y, rx, ry):
        return exp(-((x/rx)**2 + (y/ry)**2))

    brow = mound(a-.38, v-.42-slope*(a-.32), .47, .156)
    socket = mound(a-.38, v-.23, .212, .164)
    cheek = mound(a-.56, v+.07-.38*(a-.55), .25, .138)
    nose = mound(u+.045*sin(6*v), v-.04, .155, .42)
    tip = mound(u, v+.10, .24, .12)
    nostril = mound(a-.14, v+.15, .065, .053)
    r = hypot(u/span, (v+.43-curl*u*u)/gape)
    lip = exp(-((r-1.19)*min(3.6, gape*12))**2)
    mouth = clamp((1.1-r)*3.5)
    relief = (.39*brow - .50*socket + .23*cheek + .29*nose + .22*tip
              - .29*nostril + .19*lip - .72*mouth)
    return clamp(base + fade*(.66*(.50-base) + relief))
