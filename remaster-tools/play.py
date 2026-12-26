"""Run a console script across render modes and make a labeled screenshot sheet.

`shot NAME` takes a picture; `{NAME}` in another line stands for a picture's path (`ui inventory {bag}`).
"""
import argparse
import concurrent.futures as cf
import datetime
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw
import go
import review as R

MODES = {"soft": (0, 0, 0, 1), "off": (1, 1, 0, 1), "hd": (1, 1, 1, 1),
         "hd4": (1, 1, 1, 4), "wide": (1, 1, 1, 1)}
KEYS = ("Renderer", "GpuScene", "HdScene", "RenderQuality")

def expand(source, folder):
    commands, shots, ticks = [], [], 60
    for raw in source.splitlines():
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        verb, *args = line.split()
        if verb == "goto":                      # a place of places.txt
            scene, at, *_ = go.places((Path(__file__).parent / "places.txt").read_text("utf-8"))[args[0]]
            commands += go.script(scene, at).splitlines()
            ticks += 3 if at else 0
            continue
        if verb == "shot":
            if len(args) != 1 or not re.fullmatch(r"[\w.-]+", args[0]):
                raise ValueError("expected shot NAME with a single filename")
            line, ticks = f"screenshot {{{args[0]}}}{chr(10)}wait 2", ticks + 2
        elif verb == "wait":
            ticks += int(args[0]) if args else 1
        for name in re.findall(r"\{([\w.-]+)\}", line):
            if name.casefold() in {shot.casefold() for shot in shots}:
                raise ValueError(f"duplicate shot {name}")
            path = (folder / f"{name}.png").as_posix()
            if any(c.isspace() or c in ";#" for c in path):
                raise ValueError(f"console screenshot path contains whitespace, ';' or '#': {path}")
            shots.append(name)
            line = line.replace(f"{{{name}}}", path)
        commands += line.splitlines()
    return "\n".join([*commands, "status", ""]), shots, ticks

def make_sheet(out, modes, shots, crop):
    x0, y0, x1, y1 = crop or (0, 0, 640, 480)
    left, top = 48, 18
    scale = min(1, (1600 - left) / (max(1, len(shots)) * (x1 - x0)),
                (1600 - top) / (len(modes) * (y1 - y0)))
    w, h = max(1, int((x1 - x0) * scale)), max(1, int((y1 - y0) * scale))
    sheet = Image.new("RGB", (left + len(shots) * w, top + len(modes) * h), "#202020")
    draw = ImageDraw.Draw(sheet)
    for col, shot in enumerate(shots):
        draw.text((left + col * w, 2), shot, fill="white")
    for row, mode in enumerate(modes):
        y = top + row * h
        draw.text((3, y), mode, fill="white")
        for col, shot in enumerate(shots):
            path = out / mode / f"{shot}.png"
            if path.is_file():
                with Image.open(path) as img:
                    aside = (img.width * 480 / img.height - 640) / 2          # a wider view shows more on both sides
                    box = tuple(round((v + aside * (i % 2 == 0)) * img.height / 480) for i, v in enumerate(crop)) if crop else None
                    tile = (img.crop(box) if box else img).convert("RGB")
                    tile.thumbnail((w, h), Image.Resampling.LANCZOS)
                    sheet.paste(tile, (left + col * w + (w - tile.width) // 2, y + (h - tile.height) // 2))
    sheet.save(out / "sheet.png")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("script", type=Path)
    ap.add_argument("--modes", default="soft,hd")
    ap.add_argument("--packs", default="packs-twinsen")
    ap.add_argument("--resolution", default="640x480")
    ap.add_argument("--crop", type=int, nargs=4)
    ap.add_argument("--ticks", type=int)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--exe", type=Path, default=R.HD, help="another build, to compare with")
    a = ap.parse_args(argv)
    modes = list(dict.fromkeys(a.modes.split(",")))
    if unknown := [mode for mode in modes if mode not in MODES]:
        ap.error(f"unknown modes {unknown}; valid modes: {', '.join(MODES)}")
    x0, y0, x1, y1 = a.crop or (0, 0, 640, 480)
    if not (0 <= x0 < x1 <= 640 and 0 <= y0 < y1 <= 480):
        ap.error("crop must have positive area within 640x480")
    if not re.fullmatch(r"[1-9]\d*[xX][1-9]\d*", a.resolution):
        ap.error("resolution must be WxH")
    if Path(a.packs).name != a.packs or a.packs in ("", ".", ".."):
        ap.error("packs must name a folder in remaster-work")
    out = (a.out or R.WORK / "runs" / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{a.script.stem}").resolve()
    try:
        source = a.script.read_text("utf-8-sig")
        scripts = {mode: expand(source, out / mode) for mode in modes}
        _, shots, ticks = scripts[modes[0]]
        if len(shots) > 1552:
            raise ValueError("too many shots for a 1600-pixel sheet")
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise ValueError(f"output directory is not empty: {out}")
    except (OSError, ValueError) as exc:
        ap.error(str(exc))

    failed, base, warned = False, None, set()
    os.environ["LBA2_HD_PACKS"] = str(R.WORK / a.packs)
    with cf.ThreadPoolExecutor(len(modes)) as pool:
        jobs = {}
        for mode, (script, _, _) in scripts.items():
            path = out / mode / "commands.txt"
            path.parent.mkdir()
            path.write_text(script, "utf-8")
            settings = dict(zip(KEYS, MODES[mode]))
            screen = "--headless" if mode == "soft" else "--headless-gpu"
            options = ["--resolution", "1144x480" if mode == "wide" else a.resolution, "--exec-file", str(path)]
            jobs[mode] = pool.submit(R.run, path.parent, a.exe.resolve(), screen, settings, options,
                                     ticks if a.ticks is None else a.ticks)
        for mode, job in jobs.items():
            try:
                state, log = job.result()
                base = state if mode == modes[0] else base
                notes = [str(R.differences(base, state) or "same") if base is not None else "baseline unavailable"]
            except Exception as exc:
                failed, notes = True, [f"run failed: {(str(exc).splitlines() or [type(exc).__name__])[0]}"]
                log_path = out / mode / "log.txt"
                log = log_path.read_text("utf-8") if log_path.is_file() else ""
            if missing := [shot for shot in shots if not (out / mode / f"{shot}.png").is_file()]:
                failed = True
                notes.append(f"missing shots: {', '.join(missing)}")
            warnings = dict.fromkeys(line for line in log.splitlines() if "[hd]" in line and "unusable" in line)
            notes.extend(line for line in warnings if line not in warned)
            warned.update(warnings)
            print(f"{mode}: {'; '.join(notes)}")
    make_sheet(out, modes, shots, a.crop)
    print(out / "sheet.png")
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())
