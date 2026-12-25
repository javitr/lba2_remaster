"""Dense clumps for the lawn, art/isle/textures/turf.png, from the single stalks of tufts.png: four clumps in a row on magenta."""
from pathlib import Path

import numpy as np
from PIL import Image

T = Path(__file__).resolve().parents[2] / "remaster-work/art/isle/textures"
S, rng = 1024, np.random.default_rng(3)
a = np.asarray(Image.open(T / "tufts.png").convert("RGB"), float)
solid = np.clip(1.25 - (np.minimum(a[..., 0], a[..., 2]) - a[..., 1]) / 90, 0, 1)
stalks = [Image.fromarray(np.dstack([a, solid * 255])[380:, i * 256:(i + 1) * 256].astype(np.uint8), "RGBA") for i in range(4)]      # leaves, without the seed heads
out = Image.new("RGBA", (S, S), (255, 0, 255, 255))
for cell in range(4):
    clump = Image.new("RGBA", (256, S), (0, 0, 0, 0))
    for k in range(26):
        near = k / 26                                                   # back to front: shorter and brighter
        x = rng.uniform(-1, 1)
        h = int(S * (1.0 - .5 * near - .35 * abs(x)) * rng.uniform(.75, 1))
        s = stalks[rng.integers(4)].resize((int(rng.uniform(110, 190)), max(h, 150)), Image.LANCZOS)
        s = s.transpose(Image.FLIP_LEFT_RIGHT) if rng.random() < .5 else s
        s = s.rotate(-x * 16 + rng.uniform(-5, 5), Image.BICUBIC, center=(s.width / 2, s.height))
        p = np.asarray(s, float)
        p[..., :3] *= (.62 + .45 * near) * np.array([.92, 1.0, .8])
        clump.alpha_composite(Image.fromarray(p.clip(0, 255).astype(np.uint8), "RGBA"), (max(0, min(256 - s.width, int(128 + x * 62 - s.width / 2))), S - s.height))
    p = np.asarray(clump).copy()
    p[:, :3, 3] = p[:, -3:, 3] = p[:4, :, 3] = 0
    p[..., 3] = np.where(p[..., 3] > 110, 255, 0)
    c = Image.fromarray(p, "RGBA")
    out.paste(c, (cell * 256, 0), c)
out.convert("RGB").save(T / "turf.png")
