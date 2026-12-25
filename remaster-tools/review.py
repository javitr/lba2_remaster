"""One-command review: 1997 against the HD build, with the game state checked.

  py remaster-tools/review.py                 the three reference scenes
  py remaster-tools/review.py --replay        also the recorded door and street walks
  py remaster-tools/review.py --self-test     prove that a changed state and a changed picture are caught

Every run is hidden, uses its own profile and only reads the game data.
Results go to remaster-work/runs/<time>-review/index.html.
"""
import argparse
import concurrent.futures as cf
import copy
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "remaster-work"
GAME = r"C:\Program Files (x86)\DotEmu\Little Big Adventure 2"
CLASSIC = ROOT / "lba2-classic-community/build/win64/lba2cc.exe"
HD = WORK / "hd-win64/lba2cc.exe"
VOLATILE = ("wall_ms", "clock_src_ms", "fps", "log")

SCENES = {"House": (0, []), "Tavern street": (42, ["--exec", "cube 42"]), "Harbor": (43, ["--exec", "cube 43"])}
# name: (binary, screen flag, settings)
VARIANTS = {
    "Classic": (CLASSIC, "--headless", {}),
    "HD build, software": (HD, "--headless", {"Renderer": 0}),
    "OpenGL": (HD, "--headless-gpu", {"Renderer": 1, "GpuScene": 0}),
    "OpenGL scene": (HD, "--headless-gpu", {"Renderer": 1, "GpuScene": 1}),
    "OpenGL scene 4x": (HD, "--headless-gpu", {"Renderer": 1, "GpuScene": 1, "RenderQuality": 4}),
    # The HD models of remaster-work/packs, and depth in place of the 1997 wall paste.
    "HD scene": (HD, "--headless-gpu", {"Renderer": 1, "GpuScene": 1, "HdScene": 1}),
    "HD scene 4x": (HD, "--headless-gpu", {"Renderer": 1, "GpuScene": 1, "HdScene": 1, "RenderQuality": 4}),
}


def run(folder, binary, screen, settings, options, ticks):
    profile = folder / "profile"
    profile.mkdir(parents=True)
    config = {"TextureFilter": 0, "DitherShading": 0, **settings}
    (profile / "lba2.cfg").write_text("".join(f"{k}: {v}\n" for k, v in config.items()), "ascii")
    command = [str(binary), "--game-dir", GAME, "--user-dir", str(profile), screen, "--no-autoexec", "--no-autosave",
               "--resolution", "640x480", "--fixed-dt", "16", *options, "--tick", str(ticks),
               "--dump-state", str(folder / "state.json"), "--screenshot", str(folder / "frame.png"), "--exit"]
    env = dict(os.environ, LBA2_CAPTURE_SCALE=str(settings.get("RenderQuality", 1)),
               LBA2_HD_PACKS=os.environ.get("LBA2_HD_PACKS", str(WORK / "packs")))
    for name in ("LBA2_GPU_RENDERER", "LBA2_TEXFILTER", "LBA2_SOFT_SHADOW"):
        env.pop(name, None)
    p = subprocess.run(command, cwd=folder, capture_output=True, timeout=90, env=env)
    log = (p.stdout + p.stderr).decode("utf-8", "replace")
    (folder / "log.txt").write_text(log, "utf-8")
    (folder / "run.json").write_text(json.dumps(dict(command=command, settings=config,
                                     sha256=hashlib.sha256(Path(binary).read_bytes()).hexdigest()), indent=1))
    if p.returncode:
        raise RuntimeError(f"{folder.name}: exit {p.returncode}\n{log[-800:]}")
    # The fallback warning names OpenGL too, so look for the line that says it is active.
    if settings.get("Renderer") and "renderer active: opengl" not in log:
        raise RuntimeError(f"{folder.name}: OpenGL did not start\n{log[-800:]}")
    if "--headless-gpu" in command and "saved what the window showed" not in log:
        raise RuntimeError(f"{folder.name}: the capture is not the OpenGL picture\n{log[-800:]}")
    return json.loads((folder / "state.json").read_text("utf-8")), log


def differences(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b)) if path or k not in VOLATILE
                for d in differences(a.get(k), b.get(k), f"{path}.{k}" if path else k)]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {a} -> {b}"]


def pixels(a, b):
    """Changed pixels at the first image's size, and the mean change of those."""
    a, b = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    size = b.size
    d = np.abs(np.asarray(a).astype(int) - np.asarray(b.resize(a.size, Image.BOX)).astype(int)).max(2)
    return int((d > 0).sum()), float(d[d > 0].mean()) if (d > 0).any() else 0.0, size


PAGE = """<!doctype html><meta charset="utf-8"><title>LBA2 HD review</title>
<style>body{margin:0;background:#17191c;color:#eee;font:15px/1.45 system-ui}header,section{padding:14px 20px}
h2{font-size:17px;margin:0 0 8px}button{background:#2c3036;color:#eee;border:1px solid #555;border-radius:4px;padding:5px 10px;margin:0 4px 8px 0}
button[aria-pressed=true]{background:#d8b36a;color:#111}.v{position:relative;width:min(100%%,calc(92vh*4/3));aspect-ratio:4/3;background:#000}
.v img{position:absolute;inset:0;width:100%%;height:100%%;object-fit:contain;image-rendering:pixelated}.v input{position:absolute;inset:auto 0 6px;width:100%%}
.bad{color:#ff8f80}small{color:#aaa}</style><header><b>1997 on the left, selected variant on the right.</b> Drag the slider.</header>%s
<script>for(const s of document.querySelectorAll('section')){const t=s.querySelector('.top'),r=s.querySelector('input'),n=s.querySelector('small');
const cut=()=>t.style.clipPath=`inset(0 0 0 ${r.value}%%)`;r.oninput=cut;cut();
for(const b of s.querySelectorAll('button'))b.onclick=()=>{t.src=b.dataset.src;n.textContent=b.dataset.note;s.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b))};
[...s.querySelectorAll('button')].pop().click()}</script>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--tick", type=int, default=60)
    a = ap.parse_args()
    out = WORK / "runs" / (datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-review")
    lines, failed, html = [], [], ""

    def say(text, ok=True):
        lines.append(("ok    " if ok else "FAIL  ") + text)
        print(lines[-1])
        if not ok:
            failed.append(text)

    jobs = {}
    with cf.ThreadPoolExecutor(4) as pool:
        for scene, (cube, options) in SCENES.items():
            for name, (binary, screen, settings) in VARIANTS.items():
                folder = out / f"{scene}-{name}".replace(" ", "-").replace(",", "")
                jobs[scene, name] = folder, pool.submit(run, folder, binary, screen, settings, options, a.tick)
        if a.replay:
            source = sorted((WORK / "runs").glob("*-replay/Street.rec"))[-1].parent
            for route in ("Door", "Street"):
                want = json.loads((source / f"{route}-Record/state.json").read_text("utf-8-sig"))
                for name, (binary, screen, settings) in VARIANTS.items():
                    folder = out / f"replay-{route}-{name}".replace(" ", "-").replace(",", "")
                    jobs[route, name] = folder, pool.submit(run, folder, binary, screen, settings,
                                                            ["--replay", str(source / f"{route}.rec")], 120), want
    if a.self_test:
        try:
            run(out / "no-gpu", HD, "--headless", {"Renderer": 1}, [], 5)
            say("self-test: a silent fallback to software is caught", False)
        except RuntimeError as e:
            say("self-test: a silent fallback to software is caught", "did not start" in str(e))
    for scene, (cube, _) in SCENES.items():
        base_folder, job = jobs[scene, "Classic"]
        base = job.result()[0]
        if base["scene"]["cube"] != cube:
            raise RuntimeError(f"{scene}: wrong scene {base['scene']['cube']}")
        buttons = ""
        for name in list(VARIANTS)[1:]:
            folder, job = jobs[scene, name]
            state = job.result()[0]
            diff = differences(base, state)
            count, mean, size = pixels(base_folder / "frame.png", folder / "frame.png")
            note = f"{count} of 307200 pixels differ, mean step {mean:.0f}, capture {size[0]}x{size[1]}"
            say(f"{scene} / {name}: state {'same' if not diff else diff[:4]}; {note}", not diff)
            if name == "HD build, software":
                say(f"{scene} / {name}: picture identical", count == 0)
            buttons += f'<button data-src="{folder.name}/frame.png" data-note="{note}">{name}</button>'
        html += (f'<section><h2>{scene}</h2>{buttons}<br><small></small><div class="v"><img src="{base_folder.name}/frame.png">'
                 f'<img class="top"><input type="range" value="50" aria-label="Split"></div></section>')
        if a.self_test:
            moved = copy.deepcopy(base)
            moved["hero"]["x"] += 1
            say(f"{scene} / self-test: one unit in the state is caught", bool(differences(base, moved)))
            hero = base["hero"]
            folder = out / f"moved-hero-{cube}"
            shifted, _ = run(folder, HD, "--headless", {"Renderer": 0},
                             SCENES[scene][1] + ["--exec-at", "30", f"teleport {hero['x'] + 200} {hero['y']} {hero['z']}"], a.tick)
            say(f"{scene} / self-test: an engine run with the hero moved is caught in state and picture",
                bool(differences(base, shifted)) and pixels(base_folder / "frame.png", folder / "frame.png")[0] > 0)
            img = Image.open(base_folder / "frame.png").convert("RGB")
            spot = img.crop((300, 200, 340, 260))
            img.paste(spot, (303, 200))
            img.save(out / f"moved-{cube}.png")
            say(f"{scene} / self-test: a prop shifted three pixels is caught",
                pixels(base_folder / "frame.png", out / f"moved-{cube}.png")[0] > 0)
    for key, value in jobs.items():
        if len(value) < 3:
            continue
        folder, job, want = value
        state, log = job.result()
        ticks = re.search(r"(\d+) ticks checked, first hash mismatch (-?\d+)", log)
        view = re.search(r"first world mismatch (-?\d+), first view mismatch (-?\d+)", log)
        good = bool(ticks and view) and int(ticks[1]) >= 120 and ticks[2] == view[1] == view[2] == "-1"
        diff = differences(want, state)
        say(f"replay {key[0]} / {key[1]}: ticks {ticks and ticks[1]} hash {ticks and ticks[2]} world {view and view[1]} "
            f"view {view and view[2]} state {'same' if not diff else diff[:4]}", good and not diff)
    (out / "index.html").write_text(PAGE % html, "utf-8")
    (out / "checks.txt").write_text("\n".join(lines) + "\n", "utf-8")
    print(out / "index.html")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
