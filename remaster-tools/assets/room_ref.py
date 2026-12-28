"""What a modeller who cannot read the game's data needs to know of a room.

  py room_ref.py 7 9 37        writes remaster-work/ref/room_NNN.png, _blocks.png and .txt

The picture is 1997's, double size, with the pixels of a bake's WINDOW on its edges. The sheet
shows each block type alone, by number. The text says where each block stands, in bricks: x and z
of one brick, y of half as high, as in the Blender scripts. Private, like all that comes from the data.
"""
import argparse
import itertools
import struct
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import cast as C
import lba2data as L

OUT = Path(__file__).resolve().parents[2] / "remaster-work/ref"
W, H = 3600, 3400
SHAPES = {0: "air", 1: "full"}


def drawn(room, keep=None):
    """The room in the 1997 palette, black outside, and what it covers; the grid's corner is at W/2-9, H/2+1."""
    cells = room.cells
    if keep is not None:
        room.cells = np.where(keep[..., None], cells, 0)
    idx = room.draw((0, 0, 0), W, H)
    room.cells = cells
    return L.palette()[idx], idx > 0


def box_of(mask):
    ys, xs = np.nonzero(mask)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def split(room, own, size, block):
    """Each time the block was put down. The order of its parts is whichever leaves fewest pieces."""
    best = None
    for order in itertools.permutations(range(3)):
        step, n = [0, 0, 0], 1
        for axis in order:
            step[axis], n = n, n * size[axis]
        left, places = own.copy(), []
        offsets = np.array(list(np.ndindex(*size)))
        parts = offsets @ step
        for c in np.argwhere(own):
            if not left[tuple(c)]:
                continue
            p = int(room.cells[tuple(c)][1])
            at = c - [p // step[k] % size[k] for k in range(3)] + offsets
            ok = ((at >= 0) & (at < own.shape)).all(1)
            at, want = at[ok], parts[ok]
            at = at[left[tuple(at.T)] & (room.cells[(*at.T, 1)] == want)]
            left[tuple(at.T)] = False
            lo, hi = at.min(0), at.max(0) + 1
            places.append(((lo[1], hi[1], lo[2], hi[2], lo[0], hi[0]), at))
        if best is None or len(places) < len(best):
            best = places
    return best


def sprite(n):
    """A sprite actor's 1997 picture as colour indexes, 0 where nothing is drawn."""
    e = L.hqr("SPRITES.HQR").entry(n)
    w, h, p = e[8], e[9], 12
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        runs, p, x = e[p], p + 1, 0
        for _ in range(runs):
            kind, k = e[p] >> 6, (e[p] & 63) + 1
            p += 1
            if kind == 1:
                out[y, x:x + k] = np.frombuffer(e[p:p + k], np.uint8)
                p += k
            elif kind:
                out[y, x:x + k] = e[p]
                p += 1
            x += k
    return out


def hot_spot(n):
    """The picture's own shift, bytes 2 and 3 of its header: only a few doors have one."""
    e = L.hqr("SPRITES.HQR").entry(n)
    return struct.unpack_from("<bb", e, struct.unpack_from("<I", e)[0] + 2)


def sprites(number, picture, win, stem):
    """The sprite actors: each alone and in its place, and lines with where. Only those of SPRITES.HQR, 100 and up."""
    spots = np.frombuffer(L.hqr("RESS.HQR").entry(5), "<i2").reshape(-1, 8)
    pal = np.array(L.palette()).reshape(-1, 3).astype(np.uint8)
    found, lines = [], []
    for a in C.actors(number):
        n, (px, py, pz) = a[6], a[5]
        if not a[1] & C.SPRITE or a[1] & 1 << 18 or not 100 <= n < len(spots):
            continue
        s = sprite(n)
        h, w = s.shape
        hot = hot_spot(n)
        x = round(24 * (px - pz) / 512) + int(spots[n][0]) + hot[0]
        y = round(12 * (px + pz) / 512 - 15 * py / 256) + int(spots[n][1]) + hot[1]
        one = Image.fromarray(pal[s]).resize((w * 2, h * 2), Image.NEAREST)
        mask = Image.fromarray(np.uint8(s > 0) * 255).resize(one.size, Image.NEAREST)
        left, top = 40 + 2 * (x - win[0]), 16 + 2 * (y - win[1])
        whole = picture.copy()
        whole.paste(one, (left, top), mask)
        alone = Image.new("RGB", (400, 400), "#406040")
        alone.paste(one, (200 - w, 200 - h), mask)
        found.append((n, a[0], alone, whole.crop((left + w - 200, top + h - 200, left + w + 200, top + h + 200))))
        lines.append(f"actor {a[0]}, sprite {n}: at world ({px}, {py}, {pz}); its picture covers x {x}..{x + w}, y {y}..{y + h} in "
                     f"WINDOW pixels; box in world units from the actor (xmin xmax ymin ymax zmin zmax) {spots[n][2:].tolist()}")
    if found:
        sheet = Image.new("RGB", (404 * min(len(found), 4), 806 * ((len(found) + 3) // 4)))
        for i, (n, actor, alone, placed) in enumerate(found):
            at = i % 4 * 404, i // 4 * 806
            sheet.paste(alone, at)
            sheet.paste(placed, (at[0], at[1] + 402))
            ImageDraw.Draw(sheet).text((at[0] + 4, at[1] + 4), f"sprite {n}, actor {actor}", fill="white")
        sheet.save(OUT / f"{stem}_sprites.png")
    return lines


def main(number, grm=None):
    room = L.Room(number, grm=grm)
    stem = f"room_{number:03}" + (f"_g{grm}" if grm is not None else "")
    rgb, mask = drawn(room)
    x0, y0, x1, y1 = box_of(mask)
    ox, oy = W // 2 - 9, H // 2 + 1
    win = [int(v) for v in ((x0 - ox) // 8 * 8 - 8, (y0 - oy) // 8 * 8 - 8, -(-(x1 - ox) // 8) * 8 + 8, -(-(y1 - oy) // 8) * 8 + 8)]
    part = Image.fromarray(rgb[win[1] + oy:win[3] + oy, win[0] + ox:win[2] + ox])
    im = Image.new("RGB", (part.width * 2 + 40, part.height * 2 + 16), "#303030")
    im.paste(part.resize((part.width * 2, part.height * 2), Image.NEAREST), (40, 16))
    d = ImageDraw.Draw(im)
    for x in range(-(-win[0] // 50) * 50, win[2], 50):
        d.text((40 + (x - win[0]) * 2, 2), str(x), fill="white")
    for y in range(-(-win[1] // 50) * 50, win[3], 50):
        d.text((2, 16 + (y - win[1]) * 2), str(y), fill="white")
    im.save(OUT / f"{stem}.png")

    seen = np.zeros(room.cells.shape[:3], bool)
    for z, x, y in np.argwhere(room.cells[..., 0] > 0):
        seen[z, x, y] = room.visible(z, x, y) is not None
    lines = [f"room {number}, library {room.library}, WINDOW = {tuple(win)}", "",
             "Blocks: number, size in bricks x by y by z, then every place: x0..x1 y0..y1 z0..z1 (ends not included).",
             "A place smaller than its block was cut by another. Collision shapes that are not a full box are counted after it."]
    tiles = []
    for b in np.unique(room.cells[..., 0]):
        if not b:
            continue
        own = room.cells[..., 0] == b
        dx, dy, dz, cells = room.blocks[b - 1]
        # Two of the same side by side: a part number that begins again starts another.
        places = split(room, own, (dz, dx, dy), int(b))
        shapes = defaultdict(int)
        for c in cells:
            shapes[c[0]] += 1
        odd = ", ".join(f"shape {s} x{n}" for s, n in sorted(shapes.items()) if s not in SHAPES)
        shown = own & seen
        note = "" if shown.any() else "  INVISIBLE, collision only"
        lines.append(f"{b}: {dx}x{dy}x{dz}{note}{'  [' + odd + ']' if odd else ''}")
        lines += ["   " + "; ".join("x{}..{} y{}..{} z{}..{}".format(*p) for p, _ in places[i:i + 6]) for i in range(0, len(places), 6)]
        if shown.any() and any(seen[tuple(q[1].T)].any() for q in places):
            one = np.zeros_like(own)
            best = max((p for p in places if seen[tuple(p[1].T)].any()), key=lambda p: seen[tuple(p[1].T)].sum())[1]
            one[tuple(best.T)] = True
            c, m = drawn(room, one)
            if not m.any():
                continue
            q = box_of(m)
            tiles.append((b, Image.fromarray(c[q[1]:q[3], q[0]:q[2]])))
    x = y = tall = 0
    sheet = Image.new("RGB", (1600, 6000), "#505860")
    d = ImageDraw.Draw(sheet)
    for b, t in tiles:
        t = t.resize((t.width * 2, t.height * 2), Image.NEAREST)
        if x + max(t.width, 30) + 8 > 1600:
            x, y, tall = 0, y + tall + 18, 0
        d.text((x + 2, y + 1), str(b), fill="white")
        sheet.paste(t, (x + 2, y + 14))
        x, tall = x + max(t.width, 30) + 8, max(tall, t.height)
    sheet.crop((0, 0, 1600, y + tall + 18)).save(OUT / f"{stem}_blocks.png")
    if grm is not None:
        base = L.Room(number).cells
        lines += ["", f"GRM {grm} changes (x y z: old block/part -> new block/part):"]
        for z, x, y in np.argwhere(np.any(base != room.cells, axis=-1)):
            before, after = base[z, x, y], room.cells[z, x, y]
            lines.append(f"{x} {y} {z}: {before[0]}/{before[1]} -> {after[0]}/{after[1]}")
    lines += ["", "Actors (drawn by the engine over the room, never model them): number, x y z in bricks"]
    for a in C.actors(number):
        px, py, pz = a[5]
        lines.append(f"{a[0]}: {px / 512:.2f} {py / 256:.2f} {pz / 512:.2f}" + ("  a sprite, such as a door" if a[1] & C.SPRITE else ""))
    moving = sprites(number, Image.open(OUT / f"{stem}.png").convert("RGB"), win, stem)
    if moving:
        lines += ["", f"Sprite actors, in {stem}_sprites.png:", *moving]
    (OUT / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(number, "window", win, "types", len(tiles), "lines", len(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rooms", type=int, nargs="*")
    ap.add_argument("--grm", type=int)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for n in a.rooms:
        main(n, grm=a.grm)
