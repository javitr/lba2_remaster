"""Give a task to a Codex model in its own clone, and report what it did and what it cost.

  py delegate.py run NAME ROLE BRIEF.md [--with FILE ...]        ROLE: code, hard, model or image
  py delegate.py resume NAME BRIEF.md          go on with the same conversation
  py delegate.py quota                         the ChatGPT quota, as last reported

--with copies references (captures, models) into remaster-work/ref of the clone, where git
ignores them. They go to OpenAI: see AGENTS.md for what may.

The clone is remaster-work/astra/NAME, made from this repository's last commit. The
answer, the events and the settings go beside it. The roles are in AGENTS.md. Run it in
the background: a task takes minutes. It spends the user's ChatGPT quota.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "remaster-work" / "astra"
ROLES = dict(code=("gpt-6.2-sol", "medium"), hard=("gpt-6.3-astra", "high"),
             model=("gpt-6.3-astra", "medium"), image=("gpt-6.2-sol", "medium"))
RULES = """Work only in the current directory, a disposable clone. These rules come before the task:
- Do not read files outside it, except the compiler in C:/msys64/mingw64 and SDL3 in {deps}. In particular no game data and nothing else of the project's remaster-work. You cannot run the game. What the task gives you to look at is in `remaster-work/ref` of the clone; never add it to git.
- No commits, no pushes, no network, no new dependencies, no relaxed or removed tests.
- Ignore the root AGENTS.md, the journal and the plan: another agent keeps them. For engine code follow lba2-classic-community/AGENTS.md, reading only the sections the task needs.
- Python does not start in your sandbox. Do not try to work round it: write the Python tests, say they are unrun, and the director runs them.
- Build, if you need to, inside `remaster-work/` of the clone, which git ignores.
- Make the smallest correct change. Print only the lines you need from builds, tests and searches.
- End with a message under 300 words: what changed with file:line, what you ran with its real result, what you could not check.

"""
SENDABLE = {".png", ".jpg", ".glb", ".npz", ".txt", ".md", ".json", ".py"}
SUSPECT = re.compile(r"DotEmu|\.codex[\\/](?!generated_images|skills)|\bcurl\b|Invoke-WebRequest|https?://|git\s+(commit|push)", re.I)


def codex():
    found = sorted((Path(os.environ["LOCALAPPDATA"]) / "OpenAI/Codex/bin").glob("*/codex.exe"), key=lambda p: p.stat().st_mtime)
    if not found:
        sys.exit("codex.exe not found: is the ChatGPT app installed?")
    return str(found[-1])


def limits_now():
    """(name, percent used, when it renews) from the newest session that wrote them."""
    files = sorted((Path.home() / ".codex/sessions").rglob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    for f in files[:20]:
        for line in reversed(f.read_text(encoding="utf-8", errors="replace").splitlines()):
            if '"rate_limits"' not in line:
                continue
            limits = (json.loads(line).get("payload") or {}).get("rate_limits") or {}
            out = []
            for key, name in (("primary", "5 hours"), ("secondary", "week")):
                w = limits.get(key)
                if w:
                    ends = datetime.datetime.fromtimestamp(w["resets_at"])
                    out.append((name, 0 if ends < datetime.datetime.now() else w["used_percent"], ends))
            if out:
                return out
    return []


def quota():
    return "; ".join(f"{name}: {used:.0f}% used, renews {ends:%d %b %H:%M}" for name, used, ends in limits_now()) or "unknown"


def report(name):
    """Commands worth a look, tokens, and the answer."""
    count, odd, errors, usage, thread = 0, [], set(), {}, None
    other = re.compile(r"remaster-work[\\/]+(?!deps|astra[\\/]+" + re.escape(name) + r")", re.I)
    for line in (WORK / f"{name}-events.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        thread = e.get("thread_id") or thread
        for k, v in (e.get("usage") or {}).items():
            usage[k] = usage.get(k, 0) + v
        if e.get("type") in ("error", "turn.failed"):
            errors.add(e.get("message") or json.dumps(e.get("error")))
        command = (e.get("item") or {}).get("command")
        if e.get("type") == "item.completed" and command:
            count += 1
            if SUSPECT.search(command) or other.search(command):
                odd.append(command[:240])
    print(f"thread {thread}; {count} commands; tokens {usage}")
    print("quota:", quota())
    for c in odd:
        print("CHECK", c)
    for m in sorted(errors):
        print("ERROR", m[:400])
    answer = WORK / f"{name}-answer.md"
    print(answer.read_text(encoding="utf-8") if answer.exists() else "NO ANSWER: see " + str(WORK / f"{name}-err.txt"))
    clone = WORK / name
    print(subprocess.run(["git", "status", "--short"], cwd=clone, capture_output=True, text=True).stdout)
    return thread


def launch(name, settings, brief, thread=None):
    model, effort = settings["model"], settings["effort"]
    options = ["--ignore-user-config", "-m", model, "-c", f'model_reasoning_effort="{effort}"', "-c", 'windows.sandbox="elevated"',
               "-c", 'sandbox_mode="workspace-write"', "--json", "-o", str(WORK / f"{name}-answer.md")]
    command = [codex(), "exec", *(["resume"] if thread else []), *options, *([thread] if thread else []), "-"]
    start = time.time()
    with open(WORK / f"{name}-events.jsonl", "a" if thread else "w", encoding="utf-8") as out, open(WORK / f"{name}-err.txt", "w", encoding="utf-8") as err:
        code = subprocess.run(command, input=brief.encode(), stdout=out, stderr=err, cwd=WORK / name).returncode
    print(f"{name}: {model} {effort}, exit {code}, {(time.time() - start) / 60:.1f} min")
    settings["thread"] = report(name) or thread
    (WORK / f"{name}.json").write_text(json.dumps(settings), encoding="utf-8")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("run")
    p.add_argument("name")
    p.add_argument("role", choices=ROLES)
    p.add_argument("brief", type=Path)
    p.add_argument("--with", dest="refs", type=Path, nargs="+", default=[])
    p = sub.add_parser("resume")
    p.add_argument("name")
    p.add_argument("brief", type=Path)
    sub.add_parser("quota")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.do == "quota":
        return print(quota())
    if not re.fullmatch(r"[a-z0-9-]+", a.name):
        sys.exit("NAME: lower-case letters, digits and dashes")
    spent = [f"{name} until {ends:%d %b %H:%M}" for name, used, ends in limits_now() if used >= 97]
    if spent:
        sys.exit("The ChatGPT quota is spent: " + ", ".join(spent))
    WORK.mkdir(parents=True, exist_ok=True)
    brief = a.brief.read_text(encoding="utf-8")
    state = WORK / f"{a.name}.json"
    (WORK / f"{a.name}-answer.md").unlink(missing_ok=True)          # of an earlier turn
    if a.do == "resume":
        settings = json.loads(state.read_text(encoding="utf-8"))
        return sys.exit(launch(a.name, settings, brief, settings["thread"]))
    for f in a.refs:
        inside = (ROOT / "remaster-work").resolve() in f.resolve().parents
        if not f.is_file() or f.suffix.lower() not in SENDABLE or not inside or any("player" in p.lower() for p in f.resolve().parts):
            sys.exit(f"{f}: only pictures, models and notes from remaster-work can be sent")
    if len({f.name.lower() for f in a.refs}) < len(a.refs):
        sys.exit("two references have the same name")
    if (WORK / a.name).exists():
        sys.exit(f"{WORK / a.name} exists: use another name, or resume")
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        print("note: uncommitted changes here are not in the clone")
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(WORK / a.name)], check=True)
    subprocess.run(["git", "remote", "remove", "origin"], cwd=WORK / a.name, check=True)
    if a.refs:
        ref = WORK / a.name / "remaster-work" / "ref"
        ref.mkdir(parents=True)
        for f in a.refs:
            shutil.copy(f, ref)
        print("sent:", ", ".join(f.name for f in a.refs))
    model, effort = ROLES[a.role]
    rules = RULES.format(deps=(ROOT / "remaster-work/deps/sdl3").as_posix())
    sys.exit(launch(a.name, dict(role=a.role, model=model, effort=effort), rules + brief))


if __name__ == "__main__":
    main()
