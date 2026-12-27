"""Twinsen without his tunic, blowing the blow gun: body_1000.hdp.

  py blowgun.py [--out DIR]

1997 only has the gun on the bodies with the tunic, so before Twinsen finds it he blows into his bare hands.
The engine (HDBODY.CPP) shows this pack in place of body 0 while he plays that clip. The gun is where body 3
has it: along the hand, group 7.
"""
import argparse
from pathlib import Path

import numpy as np

import lba2data as L, models as M, pack_body as K

ROOT = Path(__file__).resolve().parents[2]
HAND, GUN = 7, 24
# Along the tube, 0 at the mouth's end: place, radius in gun radii, colour.
CANE, KNOT, BAND = (150, 104, 52), (92, 58, 26), (38, 92, 104)
PROFILE = [(0, .75, KNOT), (.0, 1.25, KNOT), (.05, 1.3, KNOT), (.07, .9, CANE), (.30, .86, CANE), (.31, 1.02, KNOT), (.335, 1.02, KNOT),
           (.345, .86, CANE), (.56, .86, CANE), (.57, 1.12, BAND), (.64, 1.12, BAND), (.65, .86, CANE), (.80, .86, CANE), (.81, 1.02, KNOT),
           (.835, 1.02, KNOT), (.845, .86, CANE), (.96, .9, CANE), (.965, 1.2, KNOT), (1, 1.2, KNOT), (1, .75, KNOT)]


def tube(steps=18):
    old, new = (M.Body(L.hqr("BODY.HQR").entry(n)) for n in (3, 0))
    rest, bare = old.pose()[0], new.pose()[0]
    p = rest[old.point_group == GUN]
    # The hand is the same one in both bodies, but for a unit or two.
    p = p + bare[new.point_group == HAND].mean(0) - rest[old.point_group == HAND].mean(0)
    lo, hi = p.min(0), p.max(0)
    centre, radius = (lo + hi) / 2, (hi - lo)[:2].mean() / 2
    turn = np.arange(steps + 1) * 2 * np.pi / steps
    rows, colours = [], []
    for t, r, c in PROFILE:
        z = np.full(steps + 1, lo[2] + t * (hi - lo)[2])
        rows.append(np.stack([centre[0] + r * radius * np.cos(turn), centre[1] + r * radius * np.sin(turn), z], 1))
        colours.append(c)
    place, normal, colour = [], [], []
    for i in range(len(rows) - 1):
        for k in range(steps):
            q = [rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]]
            n = np.cross(q[1] - q[0], q[3] - q[0]) if np.linalg.norm(q[3] - q[0]) else np.zeros(3)
            if not n.any():
                continue
            for a in (0, 1, 2, 0, 2, 3):
                place.append(q[a])
                normal.append(n / np.linalg.norm(n))
                colour.append(colours[i + 1])
    for row, way in ((rows[0], -1), (rows[-1], 1)):         # the dark bore at both ends
        for k in range(steps):
            place += [row.mean(0), *((row[k + 1], row[k]) if way < 0 else (row[k], row[k + 1]))]
            normal += [np.array([0, 0, way])] * 3
            colour += [(12, 9, 6)] * 3
    n = len(place)
    joints, weights = np.zeros((n, 4), int), np.zeros((n, 4), np.uint8)
    joints[:, 0], weights[:, 0] = HAND, 255
    return dict(place=np.array(place), normal=np.array(normal, float), joints=joints, weights=weights, image=None,
                colour=np.array(colour, np.uint8), uv=None)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", type=Path, default=ROOT / "remaster-work/art/twinsen/body_000.glb")
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/packs-c15")
    a = ap.parse_args()
    K.pack([*K.read(a.model), tube()], 0, 1000, a.out)
