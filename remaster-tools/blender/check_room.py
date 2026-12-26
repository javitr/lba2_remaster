"""Bake a draft of a room and put it beside 1997's picture.

  py check_room.py paul 7 [--samples 24] [--scale 2] [--keep]      --keep compares the last bake again

Writes remaster-work/runs/rooms/NAME/sheet.png: 1997, the draft, and 1997 with the draft's edges over it in
red, so a thing out of place shows. Prints how much of the room each one covers that the other does not.
Needs what assets/room_ref.py writes.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "remaster-work"


def original(number, size):
    """room_ref.py's picture without its ruler."""
    im = Image.open(WORK / f"ref/room_{number:03}.png").convert("RGB")
    return im.crop((40, 16, im.width, im.height)).resize(size, Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("number", type=int)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    out = WORK / "runs/rooms" / a.name
    out.mkdir(parents=True, exist_ok=True)
    if not a.keep:
        blender = sorted((WORK / "deps/blender").glob("*/blender.exe"))[-1]
        r = subprocess.run([str(blender), "-b", "--factory-startup", "-P", str(Path(__file__).with_name(a.name + ".py")), "--", "--out", str(out),
                            "--samples", str(a.samples), "--scale", str(a.scale)], capture_output=True, text=True, errors="replace")
        (out / "bake.log").write_text(r.stdout + r.stderr, encoding="utf-8")
        lines = (r.stdout + r.stderr).splitlines()
        bad = [i for i, s in enumerate(lines) if re.search(r"Traceback|Error", s)]
        print("\n".join(lines[max(0, bad[0] - 2):bad[0] + 14] if bad else [s for s in lines if s.startswith("BAKED")]))
        if bad:
            sys.exit(1)
    new = Image.open(out / "colour.png").convert("RGBA")
    black = Image.new("RGBA", new.size, "black")
    black.alpha_composite(new)
    size = (1000, round(1000 * new.height / new.width))
    old, solid = original(a.number, size), np.asarray(new.getchannel("A").resize(size)) > 127
    new = black.convert("RGB").resize(size, Image.LANCZOS)
    was = ndimage.binary_opening(ndimage.binary_fill_holes(np.asarray(old).sum(2) > 24))
    print(f"covers {(solid & ~was).sum() / was.sum():.2%} that 1997 does not, misses {(was & ~solid).sum() / was.sum():.2%}")
    grey = np.asarray(new.convert("L")).astype(float)
    edge = np.abs(ndimage.gaussian_gradient_magnitude(grey, 1.0))
    over = np.asarray(old).copy()
    over[edge > np.percentile(edge[solid], 91)] = (255, 40, 40)
    sheet = Image.new("RGB", (size[0] * 2, size[1] * 2))
    for i, im in enumerate((old, new, Image.fromarray(over))):
        sheet.paste(im, (i % 2 * size[0], i // 2 * size[1]))
    d = Image.fromarray(np.uint8(np.dstack([solid & ~was, was & ~solid, solid & was]) * [255, 255, 60]))
    sheet.paste(d, (size[0], size[1]))
    sheet.save(out / "sheet.png")
    print(out / "sheet.png")


if __name__ == "__main__":
    main()
