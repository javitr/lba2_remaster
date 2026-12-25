"""Read-only access to the retail LBA2 data for the remaster asset pipeline.

Formats follow the engine source, which stays the reference: HQFILE.CPP and
LZ.CPP (archives), GRILLE.CPP (rooms), GRAPH.CPP (brick images) and AFF_OBJ.CPP
(bodies). Nothing here writes to the game folder.
"""
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

GAME = Path(r"C:\Program Files (x86)\DotEmu\Little Big Adventure 2")
NX, NY, NZ = 64, 25, 64          # room size in bricks
BRICK_XZ, BRICK_Y = 512, 256     # brick size in world units


def expand_lz(src, size, min_run):
    out = bytearray()
    s = 0
    while len(out) < size:
        flags = src[s]
        s += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                out.append(src[s])
                s += 1
            else:
                run = (src[s] & 15) + min_run
                start = len(out) - ((src[s + 1] << 4 | src[s] >> 4) + 1)
                s += 2
                for i in range(run):
                    out.append(out[start + i])
    return bytes(out[:size])


class Hqr:
    def __init__(self, name, game=GAME):
        self.data = (Path(game) / name).read_bytes()
        self.count = struct.unpack_from("<I", self.data)[0] // 4 - 1
        self.offsets = struct.unpack_from(f"<{self.count + 1}I", self.data)

    def entry(self, i):
        off = self.offsets[i]
        if not off or off + 10 > len(self.data):
            return None
        size, packed, method = struct.unpack_from("<IIh", self.data, off)
        raw = self.data[off + 10:off + 10 + (size if method == 0 else packed)]
        return raw if method == 0 else expand_lz(raw, size, method + 1)


@lru_cache(None)
def hqr(name):
    return Hqr(name)


@lru_cache(None)
def palette():
    return np.frombuffer(hqr("RESS.HQR").entry(0)[:768], np.uint8).reshape(256, 3)


@lru_cache(None)
def texture_page():
    return np.frombuffer(hqr("RESS.HQR").entry(6)[:65536], np.uint8).reshape(256, 256)


@lru_cache(None)
def bkg_header():
    keys = "gri grm bll brk nbrk forbidden".split()
    return dict(zip(keys, struct.unpack_from("<6H", hqr("LBA_BKG.HQR").entry(0))))


@lru_cache(None)
def cube_table():
    """[(type, number)] per scene. For an interior the number picks its grid."""
    h = bkg_header()
    raw = hqr("LBA_BKG.HQR").entry(h["brk"] + h["nbrk"])
    return [(raw[i * 2], raw[i * 2 + 1]) for i in range(len(raw) // 2)]


@lru_cache(None)
def brick_image(index):
    """(hot x, hot y, pixels, mask) of one 1997 brick drawing, 0-based."""
    d = hqr("LBA_BKG.HQR").entry(bkg_header()["brk"] + index)
    w, h, hx, hy = struct.unpack_from("<BBbb", d)
    pix, mask = np.zeros((h, w), np.uint8), np.zeros((h, w), bool)
    p = 4
    for y in range(h):
        runs, x, p = d[p], 0, p + 1
        for _ in range(runs):
            op, n, p = d[p] >> 6, (d[p] & 63) + 1, p + 1
            if op == 1:
                pix[y, x:x + n] = np.frombuffer(d[p:p + n], np.uint8)
                p += n
            elif op:
                pix[y, x:x + n] = d[p]
                p += 1
            if op:
                mask[y, x:x + n] = True
            x += n
    return hx, hy, pix, mask


@lru_cache(None)
def library(number):
    """Block library: [(dx, dy, dz, [(shape, sound, brick)])]."""
    d = hqr("LBA_BKG.HQR").entry(bkg_header()["bll"] + number)
    n = struct.unpack_from("<I", d)[0] // 4
    blocks = []
    for off in struct.unpack_from(f"<{n}I", d):
        if off + 3 > len(d):
            blocks.append((0, 0, 0, []))
            continue
        dx, dy, dz = d[off:off + 3]
        cells = [struct.unpack_from("<BBH", d, off + 3 + 4 * i) for i in range(dx * dy * dz)
                 if off + 7 + 4 * i <= len(d)]
        blocks.append((dx, dy, dz, cells))
    return blocks


class Room:
    """One interior as the engine unpacks it: cells[z, x, y] = (block + 1, part)."""

    def __init__(self, scene):
        self.scene = scene
        kind, number = cube_table()[scene]
        d = hqr("LBA_BKG.HQR").entry(bkg_header()["gri"] + number)
        self.library = d[0]
        self.blocks = library(self.library)
        cols = struct.unpack_from(f"<{NX * NZ}H", d, 34)
        self.cells = np.zeros((NZ, NX, NY, 2), np.uint8)
        for i, off in enumerate(cols):
            col, p = [], 34 + off
            n, p = d[p], p + 1
            for _ in range(n):
                op, run, p = d[p] >> 6, (d[p] & 63) + 1, p + 1
                if op == 0:
                    col += [(0, 0)] * run
                elif op & 1:
                    col += [(d[p + 2 * k], d[p + 2 * k + 1]) for k in range(run)]
                    p += 2 * run
                else:
                    col += [(d[p], d[p + 1])] * run
                    p += 2
            col = (col + [(0, 0)] * NY)[:NY]
            self.cells[i // NX, i % NX] = col

    def part(self, z, x, y):
        block, part = self.cells[z, x, y]
        if not block:
            return None
        cells = self.blocks[block - 1][3]
        return cells[part] if part < len(cells) else None

    def visible(self, z, x, y):
        """The cell's 0-based brick drawing, or None for air and invisible walls."""
        c = self.part(z, x, y)
        return c[2] - 1 if c and c[2] and c[2] != bkg_header()["forbidden"] + 1 else None

    def draw(self, camera, width=640, height=480):
        """Compose the 1997 image. camera is the first brick shown (x, y, z)."""
        out = np.zeros((height, width), np.uint8)
        for z in range(NZ):
            for x in range(NX):
                for y in np.nonzero(self.cells[z, x, :, 0])[0]:
                    brick = self.visible(z, x, y)
                    if brick is None:
                        continue
                    cx, cy, cz = x - camera[0], int(y) - camera[1], z - camera[2]
                    hx, hy, pix, mask = brick_image(brick)
                    sx = 24 * (cx - cz) + width // 2 - 32 + hx
                    sy = 12 * (cx + cz) - 15 * cy + height // 2 - 14 + hy
                    x0, y0 = max(sx, 0), max(sy, 0)
                    x1, y1 = min(sx + pix.shape[1], width), min(sy + pix.shape[0], height)
                    if x0 >= x1 or y0 >= y1:
                        continue
                    m = mask[y0 - sy:y1 - sy, x0 - sx:x1 - sx]
                    out[y0:y1, x0:x1][m] = pix[y0 - sy:y1 - sy, x0 - sx:x1 - sx][m]
        return out
