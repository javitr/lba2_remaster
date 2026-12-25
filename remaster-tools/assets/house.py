"""Inventory of a room's blocks, a contact sheet and the whole room as drawn in 1997.

  py house.py OUT [ROOM]
"""
import collections, sys
import numpy as np
from PIL import Image, ImageDraw
import lba2data as L

out = sys.argv[1]
room = L.Room(int(sys.argv[2]) if len(sys.argv) > 2 else 0)

def instances(room):
    """Group cells into placed blocks: {(block, x0, y0, z0): cells present}."""
    found = collections.Counter()
    for z, x, y in np.argwhere(room.cells[..., 0] > 0):
        b, p = room.cells[z, x, y]
        dx, dy, dz, _ = room.blocks[b - 1]
        p = int(p)
        found[int(b), int(x) - p % dx, int(y) - p // dx % dy, int(z) - p // (dx * dy)] += 1
    return found

inst = instances(room)
by = collections.defaultdict(list)
for (b, x, y, z), n in inst.items():
    dx, dy, dz, cells = room.blocks[b - 1]
    by[b].append((x, y, z, n / (dx * dy * dz)))
print("placed blocks", len(inst), "types", len(by), "fully present", sum(1 for (b, *_), n in inst.items() if n == np.prod(room.blocks[b - 1][:3])))
cells = (room.cells[..., 0] > 0)
zz, xx, yy = np.nonzero(cells)
print("room extent x", xx.min(), xx.max(), "z", zz.min(), zz.max(), "y", yy.min(), yy.max(), "cells", cells.sum())
print("shapes", collections.Counter(room.part(z, x, y)[0] for z, x, y in np.argwhere(cells)))
# contact sheet of the 82 house blocks
def block_image(b):
    dx, dy, dz, parts = room.blocks[b - 1]
    w, h = 24 * (dx + dz) + 8, 12 * (dx + dz) + 15 * dy + 24
    img = np.zeros((h + 40, w + 40), np.uint8); m = np.zeros_like(img, bool)
    for z in range(dz):
        for x in range(dx):
            for y in range(dy):
                br = parts[x + y * dx + z * dx * dy][2]
                if not br: continue
                hx, hy, pix, mask = L.brick_image(br - 1)
                sx = 24 * (x - z) + 24 * dz - 24 + hx + 20; sy = 12 * (x + z) - 15 * y + 15 * dy - 15 + hy + 20
                img[sy:sy + pix.shape[0], sx:sx + pix.shape[1]][mask] = pix[mask]
                m[sy:sy + pix.shape[0], sx:sx + pix.shape[1]] |= mask
    rgb = np.full(img.shape + (3,), 70, np.uint8); rgb[m] = L.palette()[img[m]]
    ys, xs = np.nonzero(m)
    return Image.fromarray(rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]) if len(ys) else None
order = sorted(by, key=lambda b: -len(by[b]))
cw, ch, per = 150, 150, 12
sheet = Image.new("RGB", (cw * per, ch * ((len(order) + per - 1) // per)), (40, 40, 40))
d = ImageDraw.Draw(sheet)
for i, b in enumerate(order):
    im = block_image(b)
    x, y = i % per * cw, i // per * ch
    if im:
        im.thumbnail((cw - 8, ch - 26)); sheet.paste(im, (x + 4, y + 16))
    d.text((x + 4, y + 2), f"#{b} {'x'.join(map(str, room.blocks[b-1][:3]))} n={len(by[b])}", fill=(255, 255, 0))
sheet.save(out + "/blocks.png")
Image.fromarray(L.palette()[room.draw(((xx.min() + xx.max()) // 2, 0, (zz.min() + zz.max()) // 2), 1900, 1300)]).save(out + "/whole.png")
