"""Turn a baked room into the engine's file for it.

  py pack_room.py --cube 0 [--baked DIR] [--out DIR]

Takes colour.png and depth.npz of house.py and writes room_nnn.hdp, whose layout
is in SOURCES/HDPACK.H of the engine. The file holds game-derived positions and
stays in remaster-work.
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.dont_write_bytecode = True
Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "remaster-tools" / "assets"))
import lba2data as L


def checksum(data):
    """FNV-1a over whole words, as HdPack_Sum."""
    h = 2166136261
    for w in np.frombuffer(data, "<u4", len(data) // 4).tolist():
        h = (h ^ w) * 16777619 & 0xFFFFFFFF
    return h


def spans(size, scale):
    """Cut a length of engine pixels so that every piece is a power of two in texels."""
    at, out, top = 0, [], 2048 // scale
    while at < size:
        n = top
        while n // 2 >= size - at and n > 32:
            n //= 2
        out.append((at, n))
        at += n
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", type=int, default=0)
    ap.add_argument("--baked", type=Path)
    ap.add_argument("--out", default=ROOT / "remaster-work/packs", type=Path)
    a = ap.parse_args()
    baked = a.baked or ROOT / f"remaster-work/art/room_{a.cube:03}"
    data = np.load(baked / "depth.npz")
    xz, (x0, y0, x1, y1), s = data["xz"], data["window"].tolist(), int(data["scale"])
    rgba = np.asarray(Image.open(baked / "colour.png").convert("RGBA")).astype(np.float32)
    assert rgba.shape[:2] == xz.shape == ((y1 - y0) * s, (x1 - x0) * s), "colour and depth are not of one bake"
    # The outline's soft edge fades to the black around the house, and stands where its nearest solid texel does.
    colour = (rgba[..., :3] * rgba[..., 3:] / 255 + .5).astype(np.uint8)
    solid = np.isfinite(xz)
    near = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    depth = np.where(solid | (rgba[..., 3] > 0), np.clip(np.round(xz[tuple(near)]), 1, 65535), 0).astype("<u2")

    body, count = b"", 0
    for top, h in spans(y1 - y0, s):
        for left, w in spans(x1 - x0, s):
            c, d = np.zeros((h * s, w * s, 4), np.uint8), np.zeros((h * s, w * s), "<u2")
            c[..., 3] = 255
            part = colour[top * s:(top + h) * s, left * s:(left + w) * s]
            c[:part.shape[0], :part.shape[1], :3] = part
            d[:part.shape[0], :part.shape[1]] = depth[top * s:(top + h) * s, left * s:(left + w) * s]
            if d.any():
                body += struct.pack("<2i4I", x0 + left, y0 + top, w, h, w * s, h * s) + c.tobytes() + d.tobytes()
                count += 1
    grid = L.Room(a.cube).cells
    light = L.palette()[1:].reshape(-1, 3).astype(float).sum(0)
    body = struct.pack("<I3fI", checksum(grid.tobytes()), *light, count) + body
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"room_{a.cube:03}.hdp"
    path.write_bytes(b"LBHD" + struct.pack("<2I", 2, checksum(body)) + body)
    print(path, count, "pictures", path.stat().st_size, "bytes, grid", hex(checksum(grid.tobytes())))


main()
