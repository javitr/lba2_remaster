"""Count what a full 3D replacement would have to cover."""
import collections, itertools, json, re, struct, sys
import numpy as np
import lba2data as L

names = {}
for line in open("../../lba2-classic-community/docs/SCENES.md", encoding="utf-8"):
    m = re.match(r"\|\s*(\d+)\s*\|\s*(.*?)\s*\|\s*(interior|exterior)", line)
    if m:
        names[int(m[1])] = (m[2], m[3])

# --- part order inside a block: which axis steps by how much
order = collections.Counter()
rooms = {}
for scene, (name, mode) in names.items():
    if mode == "interior":
        try:
            rooms[scene] = L.Room(scene)
        except Exception as e:
            print("scene", scene, name, "unreadable:", repr(e))
for r in rooms.values():
    c = r.cells.astype(int)
    for axis, tag, dim in ((1, "x", 0), (2, "y", 1), (0, "z", 2)):
        a = np.moveaxis(c, axis, 0)
        same = (a[1:, ..., 0] == a[:-1, ..., 0]) & (a[1:, ..., 0] > 0)
        d = (a[1:, ..., 1] - a[:-1, ..., 1])[same]
        b = a[:-1, ..., 0][same]
        for blk in np.unique(b):
            dx, dy, dz, _ = r.blocks[blk - 1]
            if min(dx, dy, dz) < 2 or len({dx, dy, dz}) < 3:
                continue
            step = {1: "1", dx: "dx", dy: "dy", dz: "dz", dx * dy: "dx*dy", dx * dz: "dx*dz", dy * dz: "dy*dz"}
            v, n = np.unique(d[b == blk], return_counts=True)
            order[(tag, step.get(int(v[n.argmax()]), "?"))] += 1
print("part order votes", order.most_common(8))

libs = collections.defaultdict(set)
per_room = {}
for s, r in rooms.items():
    used = set(np.unique(r.cells[..., 0]).tolist()) - {0}
    libs[r.library] |= used
    per_room[s] = (r.library, used)
print("interiors", len(rooms), "libraries", len(libs), "distinct blocks used", sum(map(len, libs.values())))
print("libraries by rooms:")
use = collections.defaultdict(list)
for s, (lib, used) in per_room.items():
    use[lib].append(s)
for lib, ss in sorted(use.items(), key=lambda kv: -len(kv[1])):
    print(f"  {lib:2d}: {len(ss):3d} rooms {len(libs[lib]):3d} blocks  e.g.", ", ".join(f"{s} {names[s][0]}" for s in ss[:4]))
h = L.bkg_header()
print("bricks", h["nbrk"])
bodies = L.hqr("BODY.HQR")
stat = []
for i in range(bodies.count):
    b = bodies.entry(i)
    if b and len(b) >= 96:
        info = struct.unpack_from("<Ihh", b)
        v = struct.unpack_from("<22i", b, 8)
        stat.append(dict(i=i, info=info[0], bbox=v[:6], groups=v[6], points=v[8], polys=v[14], lines=v[16], spheres=v[18]))
anim = [s for s in stat if s["info"] & 256]
print("bodies", len(stat), "animated", len(anim), "median points", np.median([s["points"] for s in stat]),
      "median polys field", np.median([s["polys"] for s in stat]), "max points", max(s["points"] for s in stat))
print("body 0", stat[0], "\nbody 26", [s for s in stat if s["i"] == 26])
print("anims", sum(1 for i in range(L.hqr('ANIM.HQR').count) if L.hqr('ANIM.HQR').offsets[i]))
print("fixed objects", sum(1 for i in range(L.hqr('OBJFIX.HQR').count) if L.hqr('OBJFIX.HQR').offsets[i]))
