"""Export original models as private modelling references.

  py export.py room 0
  py export.py body 0 --clips 0 1 2
Output goes to remaster-work/reference, never into the checkout.
"""
import argparse
from pathlib import Path
import numpy as np
import lba2data as L, models as M

OUT = Path(__file__).resolve().parents[2] / "remaster-work" / "reference"


def export_room(scene):
    room, g = L.Room(scene), M.Glb()
    faces = {}
    for q, n, block in M.room_boxes(room):
        faces.setdefault(block, []).append((q * (1, .5, 1), n))
    for block, fs in sorted(faces.items()):
        pos = np.array([q[k] for q, _ in fs for k in (0, 1, 2, 0, 2, 3)], "f")
        nrm = np.array([n for _, n in fs for _ in range(6)], "f")
        g.j["meshes"].append(dict(name=f"block_{block:03d}", primitives=[dict(attributes=dict(
            POSITION=g.acc(pos, "VEC3"), NORMAL=g.acc(nrm, "VEC3")))]))
        g.j["nodes"].append(dict(name=f"L{room.library:02d}_block_{block:03d}", mesh=len(g.j["meshes"]) - 1))
        g.j["scenes"][0]["nodes"].append(len(g.j["nodes"]) - 1)
    path = OUT / f"room_{scene:03d}.glb"
    g.save(path)
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["room", "body"])
    ap.add_argument("number", type=int)
    ap.add_argument("--clips", type=int, nargs="*", default=[])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.kind == "room":
        path = export_room(a.number)
    else:
        path = OUT / f"body_{a.number:03d}.glb"
        M.body_glb(M.Body(L.hqr("BODY.HQR").entry(a.number)), path, a.clips)
    print(path, path.stat().st_size, "bytes")
