"""Which scenery the islands share: one new model serves every body with the same key.

  py shared.py            bodies that repeat in more than one island, most used first
"""
import collections
import hashlib

import numpy as np

import lba2data as L
import models as M

ISLES = "CITABAU CITADEL DESERT EMERAUDE MOON OTRINGAL KNARTAS CELEBRAT CELEBRA2 ASCENCE PLATFORM MOSQUIBE SOUSCELB ILOTCX".split()


def key(data):
    """A body's shape and colours. Two islands may keep the same texture elsewhere on their pages, so where is left out."""
    b = M.Body(data)
    h = hashlib.sha1(np.asarray(b.points, "<i4").tobytes())
    for f, colour, uv, _ in b.faces:
        h.update(repr((tuple(int(i) for i in f), None if uv is not None else colour >> 4)).encode())
    return h.hexdigest()[:12]


def keys(isle):
    """{key: body numbers} of one island."""
    o, out = L.hqr(isle.upper() + ".OBL"), collections.defaultdict(list)
    for i in range(o.count):
        if data := o.entry(i):
            out[key(data)].append(i)
    return out


def placed(isle):
    """{body: how many stand on the island}"""
    h, out = L.hqr(isle.upper() + ".ILE"), collections.Counter()
    cells = np.frombuffer(h.entry(0)[:256], np.uint8) & 127
    for c in range(int(cells.max())):
        at = 3 + 6 * c
        n = np.frombuffer(h.entry(at), "<i4")[2]
        out.update((np.frombuffer(h.entry(at + 1) or b"", "<i4").reshape(-1, 12)[:n, 0] & 0xffff).tolist())
    return out


if __name__ == "__main__":
    where, uses, total = collections.defaultdict(dict), collections.Counter(), 0
    for isle in ISLES:
        n = placed(isle)
        for k, bodies in keys(isle).items():
            where[k][isle] = bodies
            uses[k] += sum(n[b] for b in bodies)
            total += len(bodies)
    shared = [k for k in where if len(where[k]) > 1]
    print(f"{total} bodies, {len(where)} different, {len(shared)} in more than one island; {sum(uses.values())} placed, {sum(uses[k] for k in shared)} of them shared")
    for k in sorted(shared, key=uses.get, reverse=True):
        print(uses[k], k, " ".join(f"{i}:{','.join(map(str, b))}" for i, b in where[k].items()))
