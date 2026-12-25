"""Turn baked models into the engine's file for one block library.

  py pack_models.py --library 0 [--baked DIR] [--out DIR]

Takes every NAME.npz + NAME.png of bake_model.py whose name is Lnn_block_bbb,
and writes blocks_nnn.hdp (the layout is in SOURCES/HDPACK.H of the engine).
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "remaster-tools" / "assets"))
import lba2data as L


def picture(path):
    """The lit picture on a power-of-two page, its colours run past the outline
    so filtering never picks up the empty background."""
    im = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    h, w = im.shape[:2]
    page = np.zeros((1 << (h - 1).bit_length(), 1 << (w - 1).bit_length(), 4), np.float32)
    page[:h, :w] = im
    colour, known = page[..., :3].copy(), page[..., 3] > 250
    while not known.all():
        total, count = np.zeros_like(colour), np.zeros(known.shape, np.float32)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = np.roll(known, (dy, dx), (0, 1))
            total += np.roll(colour, (dy, dx), (0, 1)) * k[..., None]
            count += k
        new = ~known & (count > 0)
        colour[new] = total[new] / count[new][:, None]
        known |= new
    out = np.dstack((colour, np.full(known.shape, 255, np.float32)))
    return out.round().astype(np.uint8), w, h


def model(folder, name, blocks):
    block = int(name.split("_")[-1])
    dx, dy, dz, _ = blocks[block - 1]
    data = np.load(folder / f"{name}.npz")
    tris, (x0, y0, x1, y1) = data["tris"].reshape(-1, 3), data["window"]
    page, w, h = picture(folder / f"{name}.png")
    sx = 24 * (tris[:, 0] - tris[:, 2])
    sy = 12 * (tris[:, 0] + tris[:, 2]) - 15 * tris[:, 1]
    u = (sx - x0) / (x1 - x0) * w / page.shape[1]
    v = (sy - y0) / (y1 - y0) * h / page.shape[0]
    verts = np.stack((tris[:, 0] * 512, tris[:, 1] * 256, tris[:, 2] * 512, u, v), 1).astype("<f4")
    print(f"{name}: {len(verts) // 3} triangles, picture {w}x{h} on {page.shape[1]}x{page.shape[0]}")
    return struct.pack("<7I", block, dx, dy, dz, len(verts), page.shape[1], page.shape[0]) + verts.tobytes() + page.tobytes()


def fnv(data):
    h = 2166136261
    for b in data:
        h = (h ^ b) * 16777619 & 0xFFFFFFFF
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", type=int, default=0)
    ap.add_argument("--baked", default=ROOT / "remaster-work/art/baked", type=Path)
    ap.add_argument("--out", default=ROOT / "remaster-work/packs", type=Path)
    a = ap.parse_args()
    names = sorted(p.stem for p in a.baked.glob(f"L{a.library:02}_block_*.npz"))
    blocks = L.library(a.library)
    light = L.palette()[1:].reshape(-1, 3).astype(float).sum(0)
    body = struct.pack("<I3f", len(names), *light) + b"".join(model(a.baked, n, blocks) for n in names)
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"blocks_{a.library:03}.hdp"
    path.write_bytes(b"LBHD" + struct.pack("<2I", 1, fnv(body)) + body)
    print(path, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
