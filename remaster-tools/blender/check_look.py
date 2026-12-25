"""Compare the new props' silhouettes with the original blocks they replace.

  py check_look.py MASK_DIR        masks come from look_test.py --masks
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets"))
import lba2data as L

folder = Path(sys.argv[1])
ANCHOR = {30: (5, 8, 5), 54: (9, 8, 1), 48: (5, 8, 3), 90: (5, 13, 2), 80: ((11, 8, 1), (12, 8, 1)), 87: (12, 11, 1)}
SHOW = np.zeros((276, 0, 3), np.uint8)
for block, at in ANCHOR.items():
    room = L.Room(0)
    dx, dy, dz, _ = room.blocks[block - 1]
    keep = np.zeros(room.cells.shape[:3], bool)
    for z, x, y in np.argwhere(room.cells[..., 0] == block):
        p = int(room.cells[z, x, y][1])
        keep[z, x, y] = (x - p % dx, y - p // dx % dy, z - p // (dx * dy)) in (at if isinstance(at[0], tuple) else (at,))
    cells = room.cells.copy()
    cells[~keep] = 0
    room.cells = cells
    old = np.asarray(room.draw((10, 9, 5))) != 0
    new = np.asarray(Image.open(folder / f"mask_L00_block_{block:03d}.png"))[..., 3] > 127
    ys, xs = np.nonzero(old)
    yn, xn = np.nonzero(new)
    print(f"block {block:3d}: overlap {(old & new).sum() / (old | new).sum():.0%}  "
          f"original x {xs.min()}-{xs.max()} y {ys.min()}-{ys.max()}  new x {xn.min()}-{xn.max()} y {yn.min()}-{yn.max()}")
    tile = np.zeros((480, 640, 3), np.uint8)
    tile[old & ~new], tile[new & ~old], tile[old & new] = (220, 60, 60), (60, 130, 255), (150, 150, 150)
    SHOW = np.hstack([SHOW, tile[0:276, max(0, xs.min() - 12):xs.max() + 12]])
Image.fromarray(SHOW).resize((SHOW.shape[1] * 3, SHOW.shape[0] * 3), 0).save(folder / "overlap.png")
