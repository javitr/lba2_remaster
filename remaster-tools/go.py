"""Open the game in a window at any place, with the weather and the look you want.

  py go.py                       choose from a list
  py go.py taberna [--storm] [--1997] [--size 1920x1080] [--packs packs-twinsen]
  py go.py 47                    any scene by its number (docs/SCENES.md)
  py go.py --install             only write the places into the test profile

It uses the test profile, never the player's saves. Each place is also a console script of that
profile: in the game press F12 and write `exec faro`; `exec sol` and `exec tormenta` set the
weather for the next place. Places are in places.txt.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import review as R

PROFILE = R.WORK / "player-twinsen-test"
SUN, STORM = "vargame 253 2", "vargame 253 1"       # the chapter: the island's storm ends with the second


def places(text):
    """{name: (scene, position, description)}"""
    out = {}
    for n, line in enumerate(text.splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        name, scene, at, what = (part.strip() for part in line.split("|"))
        if not re.fullmatch(r"[a-z0-9]+", name) or name in out or not scene.isdigit() or len(at.split()) not in (0, 4):
            raise ValueError(f"places.txt line {n}: {line}")
        out[name] = int(scene), at, what
    return out


def script(scene, at, weather=None):
    """What the console runs to get there."""
    lines = [weather] if weather else []
    lines.append(f"cube {scene}")
    if at:
        lines += ["wait 3", f"teleport {at}"]
    return "\n".join(lines) + "\n"


def install(all_places, profile):
    profile.mkdir(parents=True, exist_ok=True)
    for name, (scene, at, _) in all_places.items():
        (profile / f"{name}.cfg").write_text(script(scene, at), "ascii")
    (profile / "sol.cfg").write_text(SUN + "\n", "ascii")
    (profile / "tormenta.cfg").write_text(STORM + "\n", "ascii")


def choose(all_places):
    names = list(all_places)
    for i, name in enumerate(names, 1):
        print(f"{i:3}  {name:13} {all_places[name][2]}")
    answer = input("\nNúmero o nombre (T delante para tormenta, por ejemplo T3): ").strip().lower()
    storm = bool(re.fullmatch(r"t\d+", answer))
    answer = answer[1:] if storm else answer
    if answer.isdigit() and 1 <= int(answer) <= len(names):
        answer = names[int(answer) - 1]
    return answer, storm


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("place", nargs="?")
    ap.add_argument("--storm", action="store_true", help="the first chapter's rain; the sun shines without it")
    ap.add_argument("--1997", dest="old", action="store_true", help="start with HD off (key 8 switches)")
    ap.add_argument("--size", default="")
    ap.add_argument("--packs", default="packs-twinsen")
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    known = places((Path(__file__).parent / "places.txt").read_text("utf-8"))
    install(known, PROFILE)
    if a.install:
        return 0
    if a.place is None:
        a.place, a.storm = choose(known)
    if a.place in known:
        scene, at, _ = known[a.place]
    elif a.place.isdigit():
        scene, at = int(a.place), ""
    else:
        ap.error(f"unknown place {a.place}; known: {', '.join(known)}")
    config = PROFILE / "lba2.cfg"
    if not config.exists():
        config.write_text("Renderer: 1\nGpuScene: 1\nHdScene: 1\nRenderQuality: 4\n", "ascii")
    start = PROFILE / "go-start.cfg"
    start.write_text("skipmodals 1\nwait 330\n" + script(scene, at, STORM if a.storm else SUN)
                     + f"hdscene {int(not a.old)}\nwait 5\nskipmodals 0\n", "ascii")
    command = [str(R.HD), "--game-dir", R.GAME, "--user-dir", str(PROFILE), "--exec-file", str(start)]
    if a.size:
        command += ["--resolution", a.size]
    return subprocess.Popen(command, env=dict(os.environ, LBA2_HD_PACKS=str(R.WORK / a.packs))).pid and 0


if __name__ == "__main__":
    sys.exit(main())
