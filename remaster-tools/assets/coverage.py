"""Share of a room's visible cells that a set of finished blocks covers.

  py coverage.py 0 1 7 9 15 37       blocks of the first room against the others
"""
import sys
import numpy as np
import lba2data as L

def visible_blocks(scene):
    r = L.Room(scene)
    return r.library, [int(r.cells[z, x, y, 0]) for z, x, y in np.argwhere(r.cells[..., 0] > 0)
                       if r.visible(z, x, y) is not None]

if __name__ == "__main__":
    first, *rest = map(int, sys.argv[1:])
    lib, done = visible_blocks(first)
    done = set(done)
    print("room", first, "library", lib, "visible block types", len(done))
    for s in rest:
        other, cells = visible_blocks(s)
        if other == lib:
            kinds = set(cells)
            print(f"room {s}: types {len(kinds)}, new {len(kinds - done)}, cells covered {np.isin(cells, list(done)).mean():.0%}")
