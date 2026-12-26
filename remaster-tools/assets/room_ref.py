"""What a modeller who cannot read the game's data needs to know of a room.

  py room_ref.py 7 9 37        writes remaster-work/ref/room_NNN.png, _blocks.png and .txt

The picture is 1997's, double size, with the pixels of a bake's WINDOW on its edges. The sheet
shows each block type alone, by number. The text says where each block stands, in bricks: x and z
of one brick, y of half as high, as in the Blender scripts. Private, like all that comes from the data.
"""
import itertools
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import cast as C
import lba2data as L

OUT = Path(__file__).resolve().parents[2] / "remaster-work/ref"
W, H = 2600, 1800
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


def main(number):
    room = L.Room(number)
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
    im.save(OUT / f"room_{number:03}.png")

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
    sheet.crop((0, 0, 1600, y + tall + 18)).save(OUT / f"room_{number:03}_blocks.png")
    lines += ["", "Actors (drawn by the engine over the room, never model them): number, x y z in bricks"]
    for a in C.actors(number):
        px, py, pz = a[5]
        lines.append(f"{a[0]}: {px / 512:.2f} {py / 256:.2f} {pz / 512:.2f}" + ("  a sprite, such as a door" if a[1] & C.SPRITE else ""))
    (OUT / f"room_{number:03}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(number, "window", win, "types", len(tiles), "lines", len(lines))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for n in map(int, sys.argv[1:]):
        main(n)
