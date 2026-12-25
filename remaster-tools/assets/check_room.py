"""Compare a room composed from the data with an engine capture of the house.

A capture may carry a different brightness than the stored palette, so the test
is structural: each palette index of the composed room must show as one colour in
the capture. Pixels off that colour are actors, props the engine draws as
objects, or errors.
"""
import sys
import numpy as np
from PIL import Image
import lba2data as L

frame = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.uint32)
out = sys.argv[2]
idx = L.Room(0).draw((10, 9, 5))
Image.fromarray(L.palette()[idx]).save(out + "/room.png")
key = frame[..., 0] << 16 | frame[..., 1] << 8 | frame[..., 2]
band = np.zeros(idx.shape, bool)
band[40:440] = True       # the capture has cinema bars above and below
off = np.zeros(idx.shape, bool)
for i in np.unique(idx[band]):
    here = band & (idx == i)
    vals, n = np.unique(key[here], return_counts=True)
    off |= here & (key != vals[n.argmax()])
ys, xs = np.nonzero(off)
print("pixels off", off.sum(), "of", band.sum(), f"= {off.sum() / band.sum():.3%}")
from scipy import ndimage
lab, n = ndimage.label(ndimage.binary_dilation(off, iterations=2))
for i, s in enumerate(ndimage.find_objects(lab)):
    c = int(off[s].sum())
    if c > 15:
        print(f"  region x {s[1].start}-{s[1].stop} y {s[0].start}-{s[0].stop}: {c}")
Image.fromarray((off * 255).astype(np.uint8)).save(out + "/diff.png")
p = L.palette().astype(int)
for i in (30, 60, 100, 150):
    here = band & (idx == i) & ~off
    if here.any():
        print("index", i, "palette", p[i], "capture", frame[here][0])
