"""Who is in a scene: its actors, and every body each one can wear.

  py cast.py 42 43 44

Reads SCENE.HQR as DISKFUNC.CPP does and the characters' files (RESS.HQR 44) as FICHE.CPP does.
A `*` marks the body an actor starts with; an actor may change it in its script.
"""
import argparse
import collections
import struct

import lba2data as L

SPRITE, INVISIBLE = 1 << 10, 1 << 9     # COMMON.H


def wardrobe(number):
    """{generic body: number in BODY.HQR} and {generic animation: number in ANIM.HQR} of a character."""
    d = L.hqr("RESS.HQR").entry(44)
    p, bodies, anims = struct.unpack_from("<I", d, number * 4)[0], {}, {}
    while d[p] != 255:
        if d[p] == 1:                   # F_BODY: generic, size, number
            bodies[d[p + 1]] = struct.unpack_from("<h", d, p + 3)[0]
            p += 2 + d[p + 2]
        elif d[p] == 3:                 # F_ANIM: generic in two bytes, size, number
            anims[struct.unpack_from("<H", d, p + 1)[0]] = struct.unpack_from("<h", d, p + 4)[0]
            p += 3 + d[p + 3]
        else:
            p += 2 + d[p + 2]
    return bodies, anims


def actors(scene):
    """[(index, flags, character, generic body, generic animation, (x, y, z), sprite)]"""
    d, p = L.hqr("SCENE.HQR").entry(scene + 1), 0

    def get(form):
        nonlocal p
        v = struct.unpack_from("<" + form, d, p)
        p += struct.calcsize("<" + form)
        return v

    get("7B")                           # island, cube x and y, shadow, maze, mode, one unused
    get("2h20h2hB")                     # light, ambience, its pauses, jingle
    get("3h")
    for _ in range(2):                  # the hero's track and life
        size, = get("H")
        p += size
    out = []
    for n in range(1, get("h")[0]):
        flags, character = get("Ih")
        body, anim, picture, x, y, z, *_ = get("BhhhhhBhhhB")
        get("4hhB")
        if flags & 1 << 18:             # ANIM_3DS
            get("Ih")
        get("BB")
        for _ in range(2):
            size, = get("H")
            p += size
        out.append((n, flags, character, body, anim, (x, y, z), picture))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", type=int, nargs="+")
    a = ap.parse_args()
    seen = collections.defaultdict(list)
    for s in a.scenes:
        for n, flags, character, body, anim, _, _ in actors(s):
            if not flags & SPRITE and character >= 0:
                seen[character].append(f"{s}:{n}{'' if body == 255 else f'/{body}'}{'i' if flags & INVISIBLE else ''}")
    for c, where in sorted(seen.items()):
        bodies, anims = wardrobe(c)
        print(f"character {c:3}  bodies {bodies}  {len(set(anims.values()))} clips  in {' '.join(where)}")
