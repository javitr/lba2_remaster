"""Turn a baked room into the engine's file for it.

  py pack_room.py --cube 0 [--baked DIR] [--out DIR]
  py pack_room.py --cube 26 --paths [--baked DIR] [--out DIR]
  py pack_room.py --sprite 100 ...

Takes colour.png and depth.npz of house.py and writes room_nnn.hdp, or
sprite_nnn.hdp for what it baked with --sprite. For room 26, --paths reads
room_026_paths by default and writes room_026_paths.hdp. With what house.py --light
adds beside them, the room's file also lights the characters. Their layout is in
SOURCES/HDPACK.H of the engine. The file holds game-derived positions and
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

SPRITE_DEPTH = 16384                    # HDPACK_SPRITE_DEPTH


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


EXPOSURE = 1.8                          # the bake's .85 stops
BRIGHTEST = 1.2                         # a cell's most: only those against a lamp have more
SHARE_BLUR = 1.5                        # texels: the two renders' noise is not a shadow


def key_share(baked, rgba):
    """How much of each texel's brightness goes when the key light does."""
    dark = Image.open(baked / "nokey.png").convert("RGB")          # baked at half the size
    dark = np.asarray(dark.resize((rgba.shape[1], rgba.shape[0]), Image.BILINEAR)).astype(np.float32).sum(2)
    lit = rgba[..., :3].sum(2)
    dark, lit = (ndimage.gaussian_filter(v, SHARE_BLUR) for v in (dark, lit))
    return np.clip(1 - dark / np.maximum(lit, 1), 0, 1)


def light(baked):
    """What light.npz says, as the pack's last part: the key, then the cells."""
    d = np.load(baked / "light.npz")
    # What stands in a wall takes the nearest free cell's light, or a character beside it would darken.
    near = ndimage.distance_transform_edt(d["inside"] | (d["rest"].sum((0, 4)) < .06), return_distances=False, return_indices=True)
    rest, sun = d["rest"][(slice(None), *near)] * EXPOSURE, d["sun"][tuple(near)] * EXPOSURE
    key = np.percentile(sun.reshape(-1, 3), 99, axis=0)
    scale = BRIGHTEST
    nz, ny, nx = sun.shape[:3]
    cells = np.zeros((nz, ny, nx, 20), np.uint8)
    cells[..., :18] = np.moveaxis(np.clip(rest / scale * 255 + .5, 0, 255), 0, 3).reshape(nz, ny, nx, 18)
    cells[..., 18] = np.clip(sun.sum(3) / key.sum() * 255 + .5, 0, 255)
    print("key", key.round(3), "scale", round(scale, 3), "towards", d["towards"].round())
    return struct.pack("<I3f3ff3I", 1, *d["towards"], *key, scale, nx, ny, nz) + cells.tobytes()


def write(path, grid, body, count, version=2):
    light = L.palette()[1:].reshape(-1, 3).astype(float).sum(0)
    body = struct.pack("<I3fI", grid, *light, count) + body
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"LBHD" + struct.pack("<2I", version, checksum(body)) + body)
    print(path, count, "pictures", path.stat().st_size, "bytes, grid", hex(grid))


def sprite(a, data, baked):
    """One picture, placed and as deep as seen from where the actor stands."""
    xz, (x0, y0, x1, y1), (x, y, z), s = data["xz"], data["window"].tolist(), data["at"].tolist(), int(data["scale"])
    rgba = np.asarray(Image.open(baked / "colour.png").convert("RGBA"))
    solid = np.isfinite(xz) & (rgba[..., 3] > 127)
    assert solid.any() and not (solid[0].any() or solid[-1].any() or solid[:, 0].any() or solid[:, -1].any()), "the window cuts it"
    # No soft edge: the picture is not blended. The rest takes the nearest colour, for the filter.
    near = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    colour = rgba[tuple(near)].copy()
    colour[..., 3] = 255
    depth = np.where(solid, np.clip(np.round(np.nan_to_num(xz) - x - z + SPRITE_DEPTH), 1, 65535), 0).astype("<u2")
    # As the engine rounds the actor's point; a room's corner is drawn a pixel right of where a point there projects.
    left, top = x0 + 1 - ((x - z) * 3 >> 6), y0 - ((x + z) * 6 - y * 15 >> 8)
    body = struct.pack("<2i4I", left, top, x1 - x0, y1 - y0, xz.shape[1], xz.shape[0]) + colour.tobytes() + depth.tobytes()
    write(a.out / f"sprite_{a.sprite:03}.hdp", 0, body, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", type=int, default=0)
    ap.add_argument("--sprite", type=int)
    ap.add_argument("--grm", type=int)
    ap.add_argument("--paths", action="store_true", help="pack the hidden paths of room 26")
    ap.add_argument("--plain", action="store_true", help="without the light for the characters (version 2)")
    ap.add_argument("--baked", type=Path)
    ap.add_argument("--out", default=ROOT / "remaster-work/packs", type=Path)
    a = ap.parse_args()
    if a.sprite is not None and a.grm is not None:
        ap.error("--grm requires a room")
    if a.paths and (a.cube != 26 or a.sprite is not None or a.grm is not None):
        ap.error("--paths requires --cube 26")
    stem = f"room_{a.cube:03}" if a.sprite is None else f"sprite_{a.sprite:03}"
    if a.paths:
        stem += "_paths"
    folder = stem + (f"_g{a.grm}" if a.grm is not None else "")
    baked = a.baked or ROOT / "remaster-work/art" / folder
    data = np.load(baked / "depth.npz")
    if a.sprite is not None:
        return sprite(a, data, baked)
    xz, (x0, y0, x1, y1), s = data["xz"], data["window"].tolist(), int(data["scale"])
    rgba = np.asarray(Image.open(baked / "colour.png").convert("RGBA")).astype(np.float32)
    assert rgba.shape[:2] == xz.shape == ((y1 - y0) * s, (x1 - x0) * s), "colour and depth are not of one bake"
    # The outline's soft edge fades to the black around the house, and stands where its nearest solid texel does.
    colour = (rgba[..., :3] * rgba[..., 3:] / 255 + .5).astype(np.uint8)
    solid = np.isfinite(xz)
    near = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    depth = np.where(solid | (rgba[..., 3] > 0), np.clip(np.round(xz[tuple(near)]), 1, 65535), 0).astype("<u2")

    lit = (baked / "light.npz").exists() and not a.plain
    alpha = 255 - np.round(key_share(baked, rgba) * 255 * (rgba[..., 3] > 0)).astype(np.uint8) if lit else np.full(xz.shape, 255, np.uint8)

    body, count = b"", 0
    for top, h in spans(y1 - y0, s):
        for left, w in spans(x1 - x0, s):
            c, d = np.zeros((h * s, w * s, 4), np.uint8), np.zeros((h * s, w * s), "<u2")
            c[..., 3] = 255
            part = colour[top * s:(top + h) * s, left * s:(left + w) * s]
            c[:part.shape[0], :part.shape[1], :3] = part
            c[:part.shape[0], :part.shape[1], 3] = alpha[top * s:(top + h) * s, left * s:(left + w) * s]
            d[:part.shape[0], :part.shape[1]] = depth[top * s:(top + h) * s, left * s:(left + w) * s]
            if d.any():
                body += struct.pack("<2i4I", x0 + left, y0 + top, w, h, w * s, h * s) + c.tobytes() + d.tobytes()
                count += 1
    grid_sum = checksum(L.Room(a.cube, grm=a.grm).cells.tobytes())
    suffix = f"_{grid_sum:08x}" if a.grm is not None else ""
    write(a.out / f"{stem}{suffix}.hdp", grid_sum, body + (light(baked) if lit else b""), count, 3 if lit else 2)


main()
