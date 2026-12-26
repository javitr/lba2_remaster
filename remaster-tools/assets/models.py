"""Bodies, animations and room volumes as posed geometry and GLB files.

Scale: 1 GLB metre = 512 world units = one brick, so rooms land on Blender's
grid. Axes are the game's own (Y up, right handed).
"""
import json
import struct

import numpy as np
import lba2data as L

UNIT = 512.0


def matrix(alpha, beta, gamma):
    """InitMatrixStdF."""
    a, b, g = (np.array([alpha, beta, gamma]) & 4095) * (2 * np.pi / 4096)
    sa, ca, sb, cb, sg, cg = np.sin(a), np.cos(a), np.sin(b), np.cos(b), np.sin(g), np.cos(g)
    return np.array([[cg * cb, -sg, cg * sb],
                     [sg * ca * cb + sb * sa, ca * cg, sb * sg * ca - cb * sa],
                     [sa * sg * cb - ca * sb, sa * cg, sa * sg * sb + ca * cb]])


class Body:
    def __init__(self, data):
        self.info = struct.unpack_from("<I", data)[0]
        v = struct.unpack_from("<22i", data, 8)
        self.bbox = v[:6]
        n_grp, o_grp, n_pt, o_pt = v[6:10]
        n_nrm, o_nrm = v[10:12]
        o_poly, n_line, o_line, n_sph, o_sph, n_tex, o_tex = v[15:22]
        s16 = lambda off, n: np.frombuffer(data, "<i2", n * 4, off).reshape(n, 4).astype(int)
        u16 = lambda off, n: np.frombuffer(data, "<u2", n * 4, off).reshape(n, 4).astype(int)
        self.groups = u16(o_grp, n_grp)          # parent, pivot point, points, face normals
        self.raw_points = s16(o_pt, n_pt)
        self.points = self.raw_points[:, :3]
        self.normals = s16(o_nrm, n_nrm)[:, :3]
        self.lines, self.spheres = u16(o_line, n_line), u16(o_sph, n_sph)
        self.textures = struct.unpack_from(f"<{n_tex}I", data, o_tex)
        self.point_group = np.repeat(np.arange(n_grp), self.groups[:, 2])
        self.faces = []                          # (points, colour, uv or None, type)
        self.windows = []                        # per face: the part of the page that repeats (x, y, width, height) and the raw uv, or None
        p = o_poly
        while p < o_line:
            kind, count = struct.unpack_from("<HH", data, p)
            p += 8
            quad, env, base = kind >> 15, kind >> 14 & 1, kind & 255
            size = 16 if env else 12 if base <= 7 else 32 if quad else 24
            for _ in range(count):
                r = struct.unpack_from(f"<{size // 2}H", data, p)
                p += size
                uv = window = None
                if not env and base > 7:
                    tex = self.textures[r[14] if quad else r[3]]
                    ox, oy, mu, mv = tex & 255, tex >> 8 & 255, tex >> 16 & 255, tex >> 24
                    raw = np.array(r[6:14] if quad else r[6:12]).reshape(-1, 2) / 256
                    uv = np.stack([ox + np.minimum(raw[:, 0], mu + 1), oy + np.minimum(raw[:, 1], mv + 1)], 1)
                    window = (ox, oy, mu + 1, mv + 1), raw
                self.faces.append((r[:4] if quad else r[:3], r[4] & 255, uv, base))
                self.windows.append(window)

    def pose(self, frame=None, beta=0):
        """World-relative points for one keyframe (rows of type, alpha, beta, gamma)."""
        out = np.zeros((len(self.points), 3))
        mats, start = [], 0
        for g, (parent, pivot, n, _) in enumerate(self.groups):
            if g == 0:
                m, t = matrix(0, beta, 0), np.zeros(3)
            else:
                kind, a, b, c = frame[g] if frame is not None and g < len(frame) else (0, 0, 0, 0)
                m, t = mats[parent], out[pivot]
                if kind & 1:
                    t = t + m @ np.array([a, b, c])
                else:
                    m = m @ matrix(a, b, c)
            mats.append(m)
            out[start:start + n] = self.points[start:start + n] @ m.T + t
            start += n
        return out, mats


def animation(index):
    """Keyframes: [(duration, step, rows)], rows[g] = type, alpha, beta, gamma."""
    d = L.hqr("ANIM.HQR").entry(index)
    n, groups, loop, _ = struct.unpack_from("<4H", d)
    a = np.frombuffer(d, "<i2", n * (groups + 1) * 4, 8).reshape(n, groups + 1, 4).astype(int)
    return [(int(f[0, 0]), f[0, 1:], f[1:]) for f in a], loop


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.j = dict(asset=dict(version="2.0", generator="lba2 remaster"), buffers=[], bufferViews=[],
                      accessors=[], meshes=[], nodes=[], materials=[], scenes=[dict(nodes=[])], scene=0)

    def view(self, raw):
        self.bin += b"\0" * (-len(self.bin) % 4)
        self.j["bufferViews"].append(dict(buffer=0, byteOffset=len(self.bin), byteLength=len(raw)))
        self.bin += raw
        return len(self.j["bufferViews"]) - 1

    def acc(self, a, kind):
        a = np.asarray(a)
        code = {"f": 5126, "H": 5123, "I": 5125}[a.dtype.char]
        flat = a.reshape(len(a), -1)
        self.j["accessors"].append(dict(bufferView=self.view(a.tobytes()), componentType=code, count=len(a), type=kind,
                                        min=flat.min(0).tolist(), max=flat.max(0).tolist()))
        return len(self.j["accessors"]) - 1

    def save(self, path):
        self.j["buffers"] = [dict(byteLength=len(self.bin) + (-len(self.bin) % 4))]
        js = json.dumps({k: v for k, v in self.j.items() if v != []}).encode()
        js += b" " * (-len(js) % 4)
        body = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(body)))
            f.write(struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(body), b"BIN\0") + body)


def linear(rgb):
    c = np.asarray(rgb, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def round_parts(g, body, rest):
    """The spheres as balls and the lines as rods a pixel thick, in a mesh of their own."""
    pos, nrm, col, jnt = [], [], [], []

    def part(centres, radius, colour, points, rows, cols=20):
        """Rings of vertices: (centre, unit normals) each, joined into quads."""
        at = [[centres[i] + radius * v for v in rows[i]] for i in range(len(rows))]
        for i in range(len(rows) - 1):
            for k in range(cols):
                m = (k + 1) % cols
                for a, b in ((i, k), (i + 1, k), (i + 1, m), (i, k), (i + 1, m), (i, m)):
                    pos.append(at[a][b] / UNIT)
                    nrm.append(rows[a][b])
                    col.append(linear(L.palette()[colour & 255]))
                    jnt.append((points[a], 0, 0, 0))

    turn = np.arange(20) * 2 * np.pi / 20
    for _, colour, p, radius in body.spheres:
        rows = [np.stack([np.sin(t) * np.sin(turn), np.full(20, np.cos(t)), np.sin(t) * np.cos(turn)], 1)
                for t in np.linspace(0, np.pi, 13)]
        # The engine draws a disc of whole pixels, 34/512 of the radius rounded down.
        part([rest[p]] * 13, (radius * 34 >> 9) * 512 / 34, colour, [body.point_group[p]] * 13, rows)
    for _, colour, p, q in body.lines:
        way = rest[p] - rest[q]
        if not way.any():
            continue
        way = way / (np.linalg.norm(way) or 1)
        side = np.cross(way, (0, 0, 1) if abs(way[2]) < .9 else (1, 0, 0))
        side /= np.linalg.norm(side)
        ring = np.stack([np.cos(t) * side + np.sin(t) * np.cross(way, side) for t in turn])
        part([rest[p], rest[q]], 7.5, colour, [body.point_group[p], body.point_group[q]], [ring, ring])
    if pos:
        f = lambda a: np.array(a, "f")
        w = np.zeros((len(pos), 4), "f")
        w[:, 0] = 1
        g.j["meshes"].append(dict(name="round", primitives=[dict(attributes=dict(
            POSITION=g.acc(f(pos), "VEC3"), NORMAL=g.acc(f(nrm), "VEC3"), JOINTS_0=g.acc(np.array(jnt, "H"), "VEC4"),
            WEIGHTS_0=g.acc(w, "VEC4"), COLOR_0=g.acc(f(col), "VEC3")), material=0)]))


def body_glb(body, path, clips=()):
    """Skinned GLB: one joint per 1997 group, rigid weights, optional clips."""
    import io
    from PIL import Image
    g = Glb()
    png = io.BytesIO()
    Image.fromarray(L.palette()[L.texture_page()]).save(png, "PNG")
    g.j["images"] = [dict(bufferView=g.view(png.getvalue()), mimeType="image/png")]
    g.j["textures"] = [dict(source=0)]
    g.j["materials"] = [dict(name="colour", pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.8)),
                        dict(name="texture", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.8))]
    rest, _ = body.pose()
    prims = []
    for mat in (0, 1):
        pos, nrm, col, uvs, jnt = [], [], [], [], []
        for pts, colour, uv, base in body.faces:
            if (uv is not None) != bool(mat):
                continue
            for t in ((0, 1, 2), (0, 2, 3))[:len(pts) - 2]:
                for k in t:
                    q = pts[k]
                    pos.append(rest[q] / UNIT)
                    v = body.normals[q].astype(float) if q < len(body.normals) else np.array([0, 1., 0])
                    nrm.append(v / (np.linalg.norm(v) or 1))
                    col.append(linear(L.palette()[min(colour | 11, 255) if base >= 1 else colour]))
                    uvs.append(uv[k] / 256 if mat else (0, 0))
                    jnt.append((body.point_group[q], 0, 0, 0))
        if not pos:
            continue
        f = lambda a: np.array(a, "f")
        w = np.zeros((len(pos), 4), "f")
        w[:, 0] = 1
        attr = dict(POSITION=g.acc(f(pos), "VEC3"), NORMAL=g.acc(f(nrm), "VEC3"),
                    JOINTS_0=g.acc(np.array(jnt, "H"), "VEC4"), WEIGHTS_0=g.acc(w, "VEC4"))
        attr.update(TEXCOORD_0=g.acc(f(uvs), "VEC2")) if mat else attr.update(COLOR_0=g.acc(f(col), "VEC3"))
        prims.append(dict(attributes=attr, material=mat))
    g.j["meshes"] = [dict(name="body", primitives=prims)]
    round_parts(g, body, rest)
    n = len(body.groups)
    world = np.array([rest[p] if i else np.zeros(3) for i, (_, p, _, _) in enumerate(body.groups)]) / UNIT
    nodes = [dict(name=f"group_{i:02d}", translation=(world[i] - (world[body.groups[i][0]] if i else 0)).tolist()) for i in range(n)]
    for i in range(1, n):
        nodes[body.groups[i][0]].setdefault("children", []).append(i)
    ibm = np.tile(np.eye(4, dtype="f"), (n, 1, 1))
    ibm[:, 3, :3] = -world                      # column-major, so translation is the last row here
    g.j["skins"] = [dict(joints=list(range(n)), skeleton=0, inverseBindMatrices=g.acc(ibm, "MAT4"))]
    g.j["nodes"] = nodes + [dict(name="mesh", mesh=0, skin=0)]
    g.j["nodes"] += [dict(name="round", mesh=1, skin=0)] if len(g.j["meshes"]) > 1 else []
    g.j["scenes"] = [dict(nodes=[0] + list(range(n, len(g.j["nodes"]))))]
    g.j["animations"] = []
    from scipy.spatial.transform import Rotation
    for number in clips:
        frames, _ = animation(number)
        times = np.cumsum([0] + [f[0] for f in frames[1:]]) / 1000
        ch, sa = [], []
        for i in range(1, min(n, len(frames[0][2]))):
            rows = np.array([f[2][i] for f in frames])
            turn = np.array([Rotation.from_matrix(matrix(*r[1:]) if not r[0] & 1 else np.eye(3)).as_quat() for r in rows])
            for k in range(1, len(turn)):
                if turn[k] @ turn[k - 1] < 0:
                    turn[k] *= -1
            move = np.array([np.array(nodes[i]["translation"]) + (r[1:] / UNIT if r[0] & 1 else 0) for r in rows])
            t = g.acc(times.astype("f"), "SCALAR")
            for prop, val, kind in (("rotation", turn, "VEC4"), ("translation", move, "VEC3")):
                sa.append(dict(input=t, output=g.acc(val.astype("f"), kind)))
                ch.append(dict(sampler=len(sa) - 1, target=dict(node=i, path=prop)))
        g.j["animations"].append(dict(name=f"anim_{number}", channels=ch, samplers=sa))
    g.save(path)


def room_boxes(room):
    """Outer faces of the solid cells, as quads in brick units with a block id."""
    solid = np.zeros((L.NZ + 2, L.NX + 2, L.NY + 2), bool)
    real = room.cells[..., 0] > 0
    for z, x, y in np.argwhere(real):
        real[z, x, y] = room.visible(z, x, y) is not None
    solid[1:-1, 1:-1, 1:-1] = real
    quads = []
    for z, x, y in np.argwhere(real):
        o = np.array([x, y, z], float)
        for (dx, dy, dz), corners in (
                ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]),
                ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
                ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)])):
            if not solid[z + 1 + dz, x + 1 + dx, y + 1 + dy]:
                quads.append((o + np.array(corners), (dx, dy, dz), int(room.cells[z, x, y, 0])))
    return quads


def project(p, camera, centre=(311, 241)):
    """The interior view: world units to 640x480 pixels, plus a depth (nearer is larger)."""
    q = np.asarray(p, float) - np.array(camera) * (512, 256, 512)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    return np.stack([centre[0] + (x - z) * 3 / 64, centre[1] + ((x + z) * 6 - y * 15) / 256, (x + z) * .6124 + y * .5], -1)
