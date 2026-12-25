"""Shared pieces for the islands' scenery: build in Blender, write art/isle/models/NAME.npz for pack_isle.py.

Coordinates are the game's: x, y up, z, in world units (512 is a metre and a tile; Twinsen is 1240
tall), from the body's own origin. A material is a texture's name (GROUND, SOLID and CUT in
assets/pack_isle.py). One model serves every body with the same key (assets/shared.py), on any island.

    k = Kit("bench", "66a525147218")
    k.box((x0, y0, z0), (x1, y1, z1), "planks", tint=(200, 60, 50), bevel=12)
    k.lathe((x, y, z), [(radius, height), ...], "iron")
    k.tube([(x, y, z), ...], [radius, ...], "bark")
    k.card(root, up, side, "leaves", normal=n, sway=(0, 255))
    k.save(preview="file.png")
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "remaster-work/art/isle"
M = 512
CUTOUT, LEAF, GLOW, SWAY = 1, 2, 4, 8
REPEAT = dict(grass=3, dirt=3.5, rock=6, mossrock=6, paving=4, cobbles=3, sand=4, slab=4, soil=2.5, rubble=3, ashlar=3, plaster=3, shingles=3,
              slates=3, planks=2, bark=1, palmbark=1, marble=2, iron=1, plain=1)      # metres a repeat covers


class Kit:
    def __init__(self, name, *keys):
        self.name, self.keys = name, keys
        self.pos, self.nrm, self.uv, self.tint, self.mat, self.flags, self.sway, self.idx = ([] for _ in range(8))
        self.names, self.rng = [], np.random.default_rng(sum(map(ord, name)))

    def _add(self, P, N, U, tint, mat, flags, sway, idx):
        if mat not in self.names:
            self.names.append(mat)
        k, n = sum(map(len, self.pos)), np.size(P) // 3
        self.pos.append(np.asarray(P, float).reshape(-1, 3)); self.nrm.append(np.asarray(N, float).reshape(-1, 3)); self.uv.append(np.asarray(U, float).reshape(-1, 2))
        self.tint.append(np.broadcast_to(np.asarray(tint, float), (n, 3)).copy()); self.mat.append(np.full(n, self.names.index(mat)))
        self.flags.append(np.full(n, flags)); self.sway.append(np.broadcast_to(np.asarray(sway), (n,)).copy()); self.idx.append(np.asarray(idx).ravel() + k)

    def mesh(self, bm, mat, tint=(255, 255, 255), smooth=40, scale=1.0, flags=0, turn=False, shift=(0, 0)):
        """Any bmesh in game coordinates. The texture lies on each face at true size, its v downwards; turn lays it along x."""
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.normal_update()
        limit = math.cos(math.radians(smooth))
        P, N, U, idx, size = [], [], [], [], REPEAT.get(mat, 1) * M * scale
        for f in bm.faces:
            n = f.normal
            side = Vector((0, 1, 0)).cross(n)
            side = side.normalized() if side.length > .2 else Vector((1, 0, 0))
            down = n.cross(side)
            down = -down if down.y > 0 else down
            k = len(P)
            for v in f.verts:
                s = Vector()
                for g in v.link_faces:
                    if g.normal.dot(n) >= limit:
                        s += g.normal * g.calc_area()
                P.append(v.co[:]); N.append((s.normalized() if s.length else n)[:])
                u = (v.co.dot(side) / size + shift[0], v.co.dot(down) / size + shift[1])
                U.append(u[::-1] if turn else u)
            idx += [(k, k + i, k + i + 1) for i in range(1, len(f.verts) - 1)]
        self._add(P, N, U, tint, mat, flags, 0, idx)
        bm.free()

    def box(self, a, b, mat, tint=(255, 255, 255), bevel=8, segments=2, matrix=None, **kw):
        bm = bmesh.new()
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector((lo + hi) / 2 + np.array(v.co) * (hi - lo))
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, float((hi - lo).min()) * .45), segments=segments, affect="EDGES", profile=.5)
        if matrix is not None:
            bm.transform(matrix)
        self.mesh(bm, mat, tint, **kw)

    def prism(self, outline, y0, y1, mat, tint=(255, 255, 255), bevel=8, matrix=None, **kw):
        """An outline [(x, z)] pulled up from y0 to y1."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, y0, z)) for x, z in outline])
        top = bmesh.ops.extrude_face_region(bm, geom=[f])["geom"]
        for v in top:
            if isinstance(v, bmesh.types.BMVert):
                v.co.y = y1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=.5)
        if matrix is not None:
            bm.transform(matrix)
        self.mesh(bm, mat, tint, **kw)

    def _rings(self, rings, mat, tint, around, along, smooth=60, caps=True, flags=0):
        """Rows of points joined into a skin; u goes round, v along."""
        n = len(rings[0])
        bm = bmesh.new()
        rows = [[bm.verts.new(p) for p in r] for r in rings]
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                try:
                    bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
                except ValueError:
                    pass
        if caps:
            for r in (rows[0], rows[-1]):
                bm.faces.new(r)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        P = np.array(rings, float)
        N = np.array([[v.normal[:] for v in r] for r in rows])
        bm.free()
        P, N = np.concatenate([P, P[:, :1]], 1), np.concatenate([N, N[:, :1]], 1)
        dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P.mean(1), axis=0), axis=1) + np.abs(np.diff(np.linalg.norm(P - P.mean(1, keepdims=True), axis=2).mean(1))))]
        U = np.stack(np.broadcast_arrays(np.linspace(0, around, n + 1)[None], (-dist / along)[:, None]), -1)
        k = n + 1
        q = [(r * k + i, (r + 1) * k + i, (r + 1) * k + i + 1, r * k + i + 1) for r in range(len(P) - 1) for i in range(n)]
        flip = np.einsum("i,i", np.cross(P[1, 0] - P[0, 0], P[1, 1] - P[0, 0]), N[0, 0] + N[1, 0]) < 0
        idx = [t for a, b, c, d in q for t in (((a, c, b), (a, d, c)) if flip else ((a, b, c), (a, c, d)))]
        self._add(P, N, U, tint, mat, flags, 0, idx)

    def lathe(self, at, profile, mat, tint=(255, 255, 255), n=20, scale=1.0):
        """[(radius, height)] turned about the upright through `at`, bottom to top."""
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        rings = [np.stack([at[0] + r * np.cos(a), np.full(n, at[1] + y), at[2] + r * np.sin(a)], 1) for r, y in profile]
        size = REPEAT.get(mat, 1) * M * scale
        self._rings(rings, mat, tint, max(1, round(2 * math.pi * max(r for r, _ in profile) / size)), size)

    def tube(self, path, radii, mat, tint=(255, 255, 255), n=12, scale=1.0, rough=0.0):
        """A round skin along a path; rough bends its surface, a share of the radius."""
        path, rings = np.asarray(path, float), []
        for i, p in enumerate(path):
            d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
            d /= np.linalg.norm(d)
            side = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
            side /= np.linalg.norm(side)
            up, a = np.cross(side, d), np.linspace(0, 2 * np.pi, n, endpoint=False)
            r = radii[i] * (1 + rough * np.sin(a * 3 + i * .7) * .6 + rough * self.rng.uniform(-.4, .4, n))
            rings.append(p + np.outer(np.cos(a) * r, side) + np.outer(np.sin(a) * r, up))
        size = REPEAT.get(mat, 1) * M * scale
        self._rings(rings, mat, tint, max(1, round(2 * math.pi * max(radii) / size)), size)

    def card(self, root, up, side, mat, normal=None, tint=(255, 255, 255), sway=(0, 255), cell=(0, 0, 1, 1), bend=0, steps=1):
        """A cutout from its bottom's middle `root`: `up` its height, `side` its whole width, as vectors. normal: one for all, or None
        for its own. bend drops the tip by that share of its length over `steps` pieces."""
        root, up, side = (np.asarray(v, float) for v in (root, up, side))
        n = np.cross(side, up) if normal is None else np.asarray(normal, float)
        n = n / np.linalg.norm(n)
        P, U, S, idx = [], [], [], []
        u0, v0, u1, v1 = cell
        for i in range(steps + 1):
            t = i / steps
            c = root + up * t - np.array([0, 1, 0]) * bend * np.linalg.norm(up) * t * t
            P += [c - side / 2, c + side / 2]
            U += [(u0, v1 + (v0 - v1) * t), (u1, v1 + (v0 - v1) * t)]
            S += [sway[0] + (sway[1] - sway[0]) * t] * 2
            if i:
                k = 2 * i
                idx += [(k - 2, k - 1, k + 1), (k - 2, k + 1, k)]
        self._add(P, np.broadcast_to(n, (len(P), 3)), U, tint, mat, CUTOUT | LEAF | SWAY, S, idx)

    def crown(self, at, radii, mat, count, size, tint=(255, 255, 255), spread=.12, sway=140, inner=.55):
        """A ball of leaf cards that shades as one round mass: `count` cards of `size` over an ellipsoid of `radii`."""
        at, radii = np.asarray(at, float), np.asarray(radii, float)
        for i in range(count):
            y = 1 - 2 * (i + .5) / count
            a, r = i * 2.39996, math.sqrt(1 - y * y)
            d = np.array([math.cos(a) * r, y, math.sin(a) * r])
            n = d / radii
            n /= np.linalg.norm(n)
            deep = 1 - (self.rng.uniform(0, 1) ** 2) * inner * (i % 3 == 0)
            p = at + d * radii * deep * self.rng.uniform(1 - spread, 1 + spread)
            face = n + self.rng.uniform(-.55, .55, 3)
            face /= np.linalg.norm(face)
            up = np.cross(face, self.rng.normal(size=3))
            up /= np.linalg.norm(up)
            s = size * self.rng.uniform(.8, 1.2)
            shade = (.62 + .38 * deep) * (.86 + .14 * y) * self.rng.uniform(.9, 1.06)
            self.card(p - up * s / 2, up * s, np.cross(up, face) * s, mat, normal=n * .85 + (0, .15, 0), tint=np.clip(np.array(tint) * shade, 0, 255), sway=(sway * .8, sway))

    def occlusion(self, rays=40, reach=900, floor=True):
        """How open each vertex is, from rays at the model itself and the ground under it."""
        P, N, idx = np.concatenate(self.pos), np.concatenate(self.nrm), np.concatenate(self.idx).reshape(-1, 3)
        leaf = np.concatenate(self.flags)[idx[:, 0]] & LEAF > 0
        tris = [tuple(map(int, t)) for t in idx[~leaf]]
        pts = [Vector(p) for p in P]
        if floor:
            k, y = len(pts), min(0.0, float(P[:, 1].min()))
            pts += [Vector((x, y - 2, z)) for x, z in ((-9e3, -9e3), (9e3, -9e3), (9e3, 9e3), (-9e3, 9e3))]
            tris += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        tree = BVHTree.FromPolygons(pts, tris)
        i = np.arange(rays) + .5
        y, a = 1 - 2 * i / rays, i * 2.39996
        dirs = np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], 1)
        out, seen = np.ones(len(P)), {}
        for j, (p, n) in enumerate(zip(P, N)):
            key = (*np.round(p).astype(int), *np.round(n * 4).astype(int))
            if key not in seen:
                w = dirs @ n
                o, total, open_ = Vector(p + n * 6), 0.0, 0.0
                for d, c in zip(dirs[w > .05], w[w > .05]):
                    hit = tree.ray_cast(o, Vector(d), reach)[3]
                    total += c
                    open_ += c * (1 if hit is None else min(hit / reach, 1) ** .7)
                seen[key] = open_ / total
            out[j] = seen[key]
        return np.where(np.concatenate(self.flags) & LEAF > 0, 1, out)

    def save(self, preview=None, rays=40):
        P, idx = np.concatenate(self.pos), np.concatenate(self.idx)
        N = np.concatenate(self.nrm)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        ao = self.occlusion(rays) if rays else np.ones(len(P))
        tint = np.c_[np.concatenate(self.tint), ao * 255].clip(0, 255).astype(np.uint8)
        path = ART / "models" / f"{self.name}.npz"
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, keys=" ".join(self.keys), names=np.array(self.names), pos=P.astype("f4"), normal=N.astype("f4"), uv=np.concatenate(self.uv).astype("f4"),
                            tint=tint, layer=np.concatenate(self.mat).astype("u1"), flags=np.concatenate(self.flags).astype("u1"),
                            sway=np.concatenate(self.sway).clip(0, 255).astype("u1"), index=idx.astype("u4"))
        print(f"MODEL {self.name}: {len(P)} vertices, {len(idx) // 3} triangles, x {P[:, 0].min():.0f}..{P[:, 0].max():.0f} "
              f"y {P[:, 1].min():.0f}..{P[:, 1].max():.0f} z {P[:, 2].min():.0f}..{P[:, 2].max():.0f}")
        if preview:
            render(path, preview)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render(path, out, size=512, turn=.6, page=None):
    """A quick sunny picture of a model file, with its textures."""
    clear()
    d = np.load(path)
    names, W = [str(n) for n in d["names"]], .01
    g = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])                # the game's y is Blender's z
    P = d["pos"] @ g.T * W
    tri = d["index"].reshape(-1, 3)
    me = bpy.data.meshes.new("m")
    me.from_pydata(P.tolist(), [], tri.tolist())
    me.uv_layers.new(), me.color_attributes.new("tint", "BYTE_COLOR", "CORNER")
    uv, col = me.uv_layers[0], me.color_attributes["tint"]         # taken after both exist: adding one moves the other
    loop = tri.ravel()
    uv.data.foreach_set("uv", (d["uv"][loop] * (1, -1) + (0, 1)).ravel())
    c = d["tint"][loop] / 255
    col.data.foreach_set("color_srgb", np.c_[c[:, :3] * (.35 + .65 * c[:, 3:]), np.ones(len(c))].ravel())
    me.normals_split_custom_set((d["normal"] @ g.T)[loop].tolist())
    for n in names:
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        t, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
        a, mix = t.nodes.new("ShaderNodeVertexColor"), t.nodes.new("ShaderNodeMix")
        a.layer_name, mix.data_type, mix.blend_type = "tint", "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1
        t.links.new(a.outputs[0], mix.inputs[6])
        f = ART / "textures" / f"{n}.png"
        if f.exists():
            im = t.nodes.new("ShaderNodeTexImage")
            im.image = bpy.data.images.load(str(f))
            t.links.new(im.outputs[0], mix.inputs[7])
            if n in ("leaves", "leaves2", "frond", "tufts", "flowers", "fern", "ivy"):          # magenta is nothing
                s, k = t.nodes.new("ShaderNodeSeparateColor"), t.nodes.new("ShaderNodeMath")
                sub = t.nodes.new("ShaderNodeMath")
                sub.operation, k.operation, k.inputs[1].default_value = "SUBTRACT", "LESS_THAN", .12
                t.links.new(im.outputs[0], s.inputs[0]); t.links.new(s.outputs[2], sub.inputs[0]); t.links.new(s.outputs[1], sub.inputs[1])
                t.links.new(sub.outputs[0], k.inputs[0]); t.links.new(k.outputs[0], b.inputs["Alpha"])
        else:
            mix.inputs[7].default_value = (.8, .8, .8, 1)
        t.links.new(mix.outputs[2], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .8
        me.materials.append(m)
    me.polygons.foreach_set("material_index", d["layer"][tri[:, 0]].astype(np.int32))
    o, sc = bpy.data.objects.new("m", me), bpy.context.scene
    sc.collection.objects.link(o)
    lo, hi = P.min(0), P.max(0)
    mid, big = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo))
    bpy.ops.mesh.primitive_plane_add(size=big * 20, location=(mid.x, mid.y, min(lo[2], 0) - .01))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    at = Vector((math.sin(turn), -math.cos(turn), .42)).normalized()
    cam.location = mid + at * big * 1.75
    cam.rotation_euler = (-at).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.clip_end = 60, 1e5
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy, sun.data.angle, sun.rotation_euler = 4, .05, (.7, .25, .5)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.5, .65, .9, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = .7
    r = sc.render
    sc.camera, r.engine, r.resolution_x, r.resolution_y, r.filepath = cam, "BLENDER_EEVEE_NEXT", size, size, str(out)
    sc.view_settings.view_transform = "AgX"
    bpy.ops.render.render(write_still=True)
