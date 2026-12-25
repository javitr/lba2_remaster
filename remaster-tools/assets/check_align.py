"""Draw exported geometry over an engine capture of the house."""
import json, sys
import numpy as np
from PIL import Image
import lba2data as L, models as M

run, out = sys.argv[1:3]
S = 3
state = json.load(open(run + "/state.json"))
cap = Image.open(run + "/frame.png").convert("RGB")
img = np.asarray(cap.resize((640 * S, 480 * S), Image.NEAREST)).copy()
cam = (10, 9, 5)

def fill(img, depth, tri, colour):
    p = tri[:, :2] * S
    x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
    x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, (img.shape[1], img.shape[0]))
    if x0 >= x1 or y0 >= y1: return
    X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
    (ax, ay), (bx, by), (cx, cy) = p
    d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-9: return
    u = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
    v = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
    w = 1 - u - v
    z = u * tri[0, 2] + v * tri[1, 2] + w * tri[2, 2]
    m = (u >= 0) & (v >= 0) & (w >= 0) & (z > depth[y0:y1, x0:x1])
    depth[y0:y1, x0:x1][m] = z[m]
    img[y0:y1, x0:x1][m] = colour(u[m], v[m], w[m]) if callable(colour) else colour

# characters, drawn beside the engine's own pixels
bodies, page, pal = L.hqr("BODY.HQR"), L.texture_page(), L.palette()
frame_no = {0: 3, 4: 0}
solo = np.full((480 * S, 640 * S, 3), 60, np.uint8)
depth = np.full(solo.shape[:2], -1e9)
for a in state["actors"]:
    if a["index"] not in (0, 4): continue
    body = M.Body(bodies.entry(a["body"]))
    keys, _ = M.animation(a["anim"])
    pts, _ = body.pose(keys[frame_no[a["index"]] % len(keys)][2], a["beta"])
    s = M.project(pts + (a["x"], a["y"], a["z"]), cam)
    cover = np.array([s[:, 0].min(), s[:, 1].min(), s[:, 0].max(), s[:, 1].max()]).round()
    print("actor", a["index"], "body", a["body"], "groups", len(body.groups), "faces", len(body.faces), "screen box", cover)
    world = pts
    for q, colour, uv, base in body.faces:
        n = np.cross(world[q[1]] - world[q[0]], world[q[2]] - world[q[0]])
        n = n / (np.linalg.norm(n) or 1)
        shade = .55 + .45 * abs(n @ np.array([.3, .8, .52]))
        for t in ((0, 1, 2), (0, 2, 3))[:len(q) - 2]:
            tri = s[[q[k] for k in t]]
            if uv is not None:
                c = uv[list(t)]
                f = lambda u, v, w, c=c: (pal[page[np.clip(u * c[0, 1] + v * c[1, 1] + w * c[2, 1], 0, 255).astype(int), np.clip(u * c[0, 0] + v * c[1, 0] + w * c[2, 0], 0, 255).astype(int)]] * shade).astype(np.uint8)
            else:
                f = (pal[min(colour | 11, 255) if base >= 1 else colour] * shade).astype(np.uint8)
            fill(solo, depth, tri, f)
pair = Image.new("RGB", (2 * 420, 660))
box = (300 * S, 105 * S, 440 * S, 325 * S)
pair.paste(Image.fromarray(img).crop(box), (0, 0)); pair.paste(Image.fromarray(solo).crop(box), (420, 0))
pair.save(out + "/actors.png")

# the room volume over the capture
quads = M.room_boxes(L.Room(0))
print("room faces", len(quads))
vol = np.zeros_like(img); depth = np.full(vol.shape[:2], -1e9)
rng = np.random.default_rng(4); tint = rng.integers(90, 255, (256, 3))
for q, n, block in quads:
    s = M.project(q * (512, 256, 512), cam)
    c = (tint[block] * (1. if n[1] else .8 if n[0] else .6)).astype(np.uint8)
    fill(vol, depth, s[[0, 1, 2]], c); fill(vol, depth, s[[0, 2, 3]], c)
mix = (img * .55 + vol * .45).astype(np.uint8)
Image.fromarray(np.concatenate([vol, mix], 1)).resize((1280 * 3 // 2, 720), Image.LANCZOS).save(out + "/volume.png")
