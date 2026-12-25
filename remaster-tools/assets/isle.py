"""An island of the original as arrays: heights, ground triangles, scenery and texture pages.

Formats follow LBA_EXT.H, LOADISLE.CPP and TERRAIN.CPP. World units: 512 a tile, 64 tiles a cube.
"""
import numpy as np

import lba2data as L

N = 64


class Cube:
    def __init__(self, h, number, x, y):
        self.number, self.x, self.y = number, x, y
        at = 3 + 6 * number
        info = np.frombuffer(h.entry(at), "<i4")
        self.sea = [bool(info[0] >> 16 & 0xffff & 1 << b) for b in range(16)]       # 4 x 4 squares, x fastest
        self.alpha, self.beta, decors, self.sky, self.fog0, self.fog1 = int(info[0]) & 0xffff, *map(int, info[1:6])
        # body and flags, x, y, z, game code, beta (its high half: the game variable that hides it), box
        self.decors = np.frombuffer(h.entry(at + 1) or b"", "<i4").reshape(-1, 12)[:decors]
        g = np.frombuffer(h.entry(at + 2), "<u4").reshape(N, N, 2)                   # z, x, half
        self.bank, self.tex, self.poly = g & 15, g >> 4 & 3, g >> 6 & 3
        self.step, self.code, self.turn = g >> 8 & 15, g >> 12 & 15, (g[..., 0] >> 16 & 1).astype(bool)
        self.index = g >> 19
        self.uv = np.frombuffer(h.entry(at + 3), "<u2").reshape(-1, 3, 2) / 256
        self.height = np.frombuffer(h.entry(at + 4), "<i2").reshape(N + 1, N + 1).astype(float)     # z, x
        self.light = np.frombuffer(h.entry(at + 5), np.uint8).reshape(N + 1, N + 1) & 15

    def triangles(self):
        """(z, x, half, corners) of every half tile; a corner is (x, z)."""
        for z in range(N):
            for x in range(N):
                c = ((x, z), (x, z + 1), (x + 1, z + 1), (x + 1, z))
                order = ((0, 1, 3), (1, 2, 3)) if self.turn[z, x] else ((0, 1, 2), (2, 3, 0))
                for half in (0, 1):
                    yield z, x, half, [c[i] for i in order[half]]

    def painted(self, page, size=32):
        """The ground from above: index into the texture page (-1 where only the flat colour shows) and the flat colour's bank (-1 none)."""
        W = N * size
        texel, bank = np.full((W, W), -1, np.int32), np.full((W, W), -1, np.int8)
        g = (np.arange(size) + .5) / size
        fx, fz = np.meshgrid(g, g)
        for z, x, half, corner in self.triangles():
            if not (self.tex[z, x, half] or self.poly[z, x, half]):
                continue
            side = (fx + fz < 1) == (half == 0) if self.turn[z, x] else (fz >= fx) == (half == 0)
            s = np.s_[z * size:(z + 1) * size, x * size:(x + 1) * size]
            if self.poly[z, x, half]:
                bank[s][side] = self.bank[z, x, half]
            if self.tex[z, x, half]:
                p = np.array([[a - x, b - z, 1] for a, b in corner], float)
                uv = np.stack([fx, fz, np.ones_like(fx)], -1) @ np.linalg.solve(p, self.uv[self.index[z, x, half]])
                q = np.clip(uv, 0, 255).astype(int)
                t = q[..., 1] * 256 + q[..., 0]
                ok = side & (page.ravel()[t] > 0)
                texel[s][ok] = t[ok]
        return texel, bank


class Isle:
    def __init__(self, name):
        self.name = name.lower()
        h = L.hqr(name.upper() + ".ILE")
        self.objects = L.hqr(name.upper() + ".OBL")
        cells = np.frombuffer(h.entry(0)[:256], np.uint8).reshape(16, 16) & 127
        self.ground, self.page = (np.frombuffer(h.entry(i)[:65536], np.uint8).reshape(256, 256) for i in (1, 2))
        self.cubes = [Cube(h, int(cells[y, x]) - 1, int(x), int(y)) for y, x in np.argwhere(cells)]
        self.origin = min(c.x for c in self.cubes), min(c.y for c in self.cubes)
