"""Re-read a skinned GLB and compare every keyframe with the engine's own pose math."""
import json, struct, sys
import numpy as np
from scipy.spatial.transform import Rotation
import lba2data as L, models as M

path, number = sys.argv[1], int(sys.argv[2])
d = open(path, "rb").read()
n = struct.unpack_from("<I", d, 12)[0]
j, b = json.loads(d[20:20 + n]), d[28 + n:]
def acc(i):
    a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]
    w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    t = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
    return np.frombuffer(b, t, a["count"] * w, v["byteOffset"]).reshape(a["count"], w)
body = M.Body(L.hqr("BODY.HQR").entry(number))
skin = j["skins"][0]; ibm = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
parent = {c: i for i, nd in enumerate(j["nodes"]) for c in nd.get("children", [])}
worst = 0
for clip in j["animations"]:
    keys, _ = M.animation(int(clip["name"].split("_")[1]))
    for k, key in enumerate(keys):
        t = {i: np.array(nd.get("translation", (0, 0, 0)), float) for i, nd in enumerate(j["nodes"])}
        r = {i: np.eye(3) for i in t}
        for c in clip["channels"]:
            v = acc(clip["samplers"][c["sampler"]]["output"])[k]
            if c["target"]["path"] == "rotation": r[c["target"]["node"]] = Rotation.from_quat(v).as_matrix()
            else: t[c["target"]["node"]] = v
        world = []
        for i in skin["joints"]:
            m = np.eye(4); m[:3, :3] = r[i]; m[:3, 3] = t[i]
            world.append(world[parent[i]] @ m if i in parent else m)
        want, _ = body.pose(key[2])
        want = want / M.UNIT
        for pr in j["meshes"][0]["primitives"]:
            p, g = acc(pr["attributes"]["POSITION"]), acc(pr["attributes"]["JOINTS_0"])[:, 0]
            h = np.c_[p, np.ones(len(p))]
            got = np.einsum("nij,nj->ni", (np.array(world) @ ibm)[g], h)[:, :3]
            near = np.array([np.abs(want - q).max(1).min() for q in got])
            worst = max(worst, near.max())
print(path.split("/")[-1], "clips", len(j["animations"]), "worst vertex error (world units)", round(worst * M.UNIT, 3))
