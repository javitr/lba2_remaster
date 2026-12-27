"""Turn a skinned GLB into the engine's file for a body.

  py pack_body.py MODEL.glb --body 0 [--out DIR]

The skin has one joint per group of the 1997 body, in its order, and stands with
every group at rest: what `export.py body` writes, or a model made on it. One
metre is 512 world units. Writes body_nnn.hdp, whose layout is in SOURCES/HDSKIN.H
of the engine. The file holds game-derived positions and stays in remaster-work.

Colours: a base colour texture, vertex colours, or a plain base colour. All of them
go into one texture.
"""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

import lba2data as L, models as M

ROOT = Path(__file__).resolve().parents[2]
SWATCH = 4


def checksum(words, h=2166136261):
    """FNV-1a, a value at a time: HdPack_Sum over U32, HdSkin_Sum16 over U16."""
    for w in words.tolist():
        h = (h ^ w) * 16777619 & 0xFFFFFFFF
    return h


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.round(np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255).astype(np.uint8)


class Reader:
    WIDTH = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
    TYPE = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}

    def __init__(self, path):
        d = Path(path).read_bytes()
        assert d[:4] == b"glTF", "not a GLB"
        n = struct.unpack_from("<I", d, 12)[0]
        self.j, self.bin = json.loads(d[20:20 + n]), d[28 + n:]

    def acc(self, i):
        a = self.j["accessors"][i]
        v = self.j["bufferViews"][a["bufferView"]]
        w, t = self.WIDTH[a["type"]], np.dtype(self.TYPE[a["componentType"]])
        at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride") or w * t.itemsize
        raw = np.frombuffer(self.bin, "u1", step * (a["count"] - 1) + w * t.itemsize, at)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], w * t.itemsize), (step, 1))
        out = np.ascontiguousarray(rows).view(t).astype(float).reshape(a["count"], w)
        return out / np.iinfo(t).max if a.get("normalized") else out

    def image(self, i):
        v = self.j["bufferViews"][self.j["images"][self.j["textures"][i]["source"]]["bufferView"]]
        at = v.get("byteOffset", 0)
        return Image.open(io.BytesIO(self.bin[at:at + v["byteLength"]])).convert("RGBA")


def weights(w):
    """Four bytes that add up to 255, the rounding on the largest."""
    w = w / w.sum(1, keepdims=True)
    b = np.round(w * 255).astype(int)
    b[np.arange(len(b)), w.argmax(1)] += 255 - b.sum(1)
    return b.astype(np.uint8)


def read(path):
    """Every skinned triangle corner: place, normal, joints, weights, and its image or colour."""
    g, parts = Reader(path), []
    for node in g.j["nodes"]:
        if "mesh" not in node or "skin" not in node:
            continue
        joints = np.array(g.j["skins"][node["skin"]]["joints"])
        names = [g.j["nodes"][k].get("name", "") for k in joints]
        order = np.array([int(n.split("_")[1]) for n in names])         # group_07: Blender may reorder them
        for prim in g.j["meshes"][node["mesh"]]["primitives"]:
            assert prim.get("mode", 4) == 4, "only triangles"
            at = prim["attributes"]
            assert "JOINTS_1" not in at, "more than four groups on a vertex"
            n = g.j["accessors"][at["POSITION"]]["count"]
            corner = g.acc(prim["indices"])[:, 0].astype(int) if "indices" in prim else np.arange(n)
            pbr = g.j["materials"][prim["material"]].get("pbrMetallicRoughness", {}) if "material" in prim else {}
            image = pbr.get("baseColorTexture", {}).get("index")
            colour = np.tile(pbr.get("baseColorFactor", [1, 1, 1, 1])[:3], (n, 1)).astype(float)
            if "COLOR_0" in at:
                colour *= g.acc(at["COLOR_0"])[:, :3]
            parts.append(dict(place=g.acc(at["POSITION"])[corner] * M.UNIT, normal=g.acc(at["NORMAL"])[corner],
                              joints=order[g.acc(at["JOINTS_0"]).astype(int)][corner],
                              weights=weights(g.acc(at["WEIGHTS_0"]))[corner],
                              image=None if image is None else g.image(image), colour=srgb(colour)[corner],
                              uv=g.acc(at["TEXCOORD_0"])[corner] if image is not None else None))
    return parts


def atlas(parts):
    """One texture: the images side by side, and a square for each plain colour under them."""
    images, x, height = [], 0, 0
    for p in parts:
        if p["image"] is not None and not any(p["image"] == q for q, _ in images):
            images.append((p["image"], x))
            x, height = x + p["image"].width, max(height, p["image"].height)
    plain = [p["colour"] for p in parts if p["image"] is None]
    colours = np.unique(np.concatenate(plain), axis=0) if plain else np.zeros((0, 3), np.uint8)
    w = 64
    while w < x:
        w *= 2
    across = w // SWATCH
    need, h = height + -(-len(colours) // across) * SWATCH, 64
    while h < need:
        h *= 2
    sheet = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    for im, left in images:
        sheet.paste(im, (left, 0))
    a = np.asarray(sheet).copy()
    for i, c in enumerate(colours):
        a[height + i // across * SWATCH:, i % across * SWATCH:][:SWATCH, :SWATCH, :3] = c
    a[..., 3] = 255
    for p in parts:
        if p["image"] is not None:
            left = next(left for im, left in images if im == p["image"])
            p["uv"] = (p["uv"] * (p["image"].width, p["image"].height) + (left, 0)) / (w, h)
        else:
            i = np.array([np.flatnonzero((colours == c).all(1))[0] for c in p["colour"]])
            p["uv"] = np.stack([(i % across + .5) * SWATCH / w, (height + (i // across + .5) * SWATCH) / h], 1)
    return a


def pack(parts, number, name, out):
    """Write a model of body `number` as body_`name`.hdp."""
    body = M.Body(L.hqr("BODY.HQR").entry(number))
    assert parts, "no skinned mesh"
    texture = atlas(parts)
    kind = np.dtype([("f", "<f4", 8), ("joints", "u1", 4), ("weights", "u1", 4)])
    corners = np.zeros(sum(len(p["place"]) for p in parts), kind)
    corners["f"] = np.concatenate([np.hstack([p["place"], p["normal"], p["uv"]]) for p in parts])
    corners["joints"] = np.concatenate([np.where(p["weights"] > 0, p["joints"], 0) for p in parts])
    corners["weights"] = np.concatenate([p["weights"] for p in parts])
    assert corners["joints"].max() < len(body.groups), "a joint is not a group of this body"
    same = np.frombuffer(corners.tobytes(), np.dtype((np.void, kind.itemsize)))
    _, first, index = np.unique(same, return_index=True, return_inverse=True)
    vertices, index = corners[first], index.reshape(-1)
    assert len(vertices) <= 65535, "too many vertices"

    skeleton = checksum(np.concatenate([body.groups.reshape(-1), body.raw_points.reshape(-1)]) & 0xFFFF)
    light = L.palette()[1:].reshape(-1, 3).astype(float).sum(0)
    data = struct.pack("<I3f5I", skeleton, *light, len(body.groups), len(vertices), len(index),
                       texture.shape[1], texture.shape[0])
    data += vertices.tobytes() + index.astype("<u2").tobytes() + b"\0\0" * (len(index) % 2) + texture.tobytes()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"body_{name:03}.hdp"
    path.write_bytes(b"LBHB" + struct.pack("<2I", 1, checksum(np.frombuffer(data, "<u4"))) + data)
    print(path, len(index) // 3, "triangles", len(vertices), "vertices", texture.shape[1], "x", texture.shape[0],
          "skeleton", hex(skeleton))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", type=Path)
    ap.add_argument("--body", type=int, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "remaster-work/packs")
    a = ap.parse_args()
    pack(read(a.model), a.body, a.body, a.out)


if __name__ == "__main__":
    main()
