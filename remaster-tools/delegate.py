"""Give a task to a Codex model in its own clone, and report what it did and what it cost.

  py delegate.py run NAME ROLE BRIEF.md [--with FILE ...]        ROLE: code, hard, model or image
  py delegate.py resume NAME BRIEF.md          go on with the same conversation
  py delegate.py quota                         the ChatGPT quota, as last reported
  py delegate.py line                          who is working and who waits

With --wait after run or resume, the task stands in line: at most two Astra tasks work at once, in the
order they were given; none starts with the 5-hour quota nearly spent; one that the quota cuts goes on
by itself when it renews. Give each task its own background command, and each tells you when it ends.

--with copies references (captures, models) into remaster-work/ref of the clone, where git
ignores them. They go to OpenAI: see AGENTS.md for what may.

The clone is remaster-work/astra/NAME, made from this repository's last commit. The
answer, the events and the settings go beside it. The roles are in AGENTS.md. Run it in
the background: a task takes minutes. It spends the user's ChatGPT quota.
"""
import argparse
import ctypes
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


ASTRA_AT_ONCE = 2
START_BELOW = 88                        # percent of a quota used; a room costs 5 to 10


def alive(pid):
    """Is this process still running? os.kill(pid, 0) would end it on Windows."""
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    handle = k.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
    k.CloseHandle(ctypes.c_void_p(handle))
    return code.value == 259


def line():
    """[(ticket, name, model, working)] in order. A ticket whose process is gone is dropped."""
    out = []
    for f in sorted((WORK / "line").glob("*.json")):
        try:
            t = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):       # being written, or just gone
            continue
        if alive(t["pid"]):
            out.append((f.name, t["name"], t["model"], t["working"]))
        else:
            f.unlink(missing_ok=True)
    return out


def may_start(tickets, mine, limits):
    """Is it this ticket's turn? Those of its model go in order; other models do not hold it up."""
    if any(used >= START_BELOW for _, used, _ in limits):
        return False
    model = next(m for t, _, m, _ in tickets if t == mine)
    same = [(t, working) for t, _, m, working in tickets if m == model]
    if sum(working for _, working in same) >= (ASTRA_AT_ONCE if "astra" in model else 4):
        return False
    return next(t for t, working in same if not working) == mine


class Turn:
    """A place in the line, held until the task ends."""
    def __init__(self, name, model):
        (WORK / "line").mkdir(parents=True, exist_ok=True)
        self.file = WORK / "line" / f"{time.time_ns()}-{name}.json"
        self.says = dict(name=name, model=model, pid=os.getpid(), working=False)
        self.write()

    def write(self):
        part = self.file.with_suffix(".part")
        part.write_text(json.dumps(self.says), encoding="utf-8")
        part.replace(self.file)

    def wait(self):
        self.says["working"] = False
        self.write()
        while not may_start(line(), self.file.name, limits_now()):
            time.sleep(20)
        self.says["working"] = True
        self.write()

    def leave(self):
        self.file.unlink(missing_ok=True)


def cut(name):
    """Did the quota stop the last turn?"""
    if any(used >= 97 for _, used, _ in limits_now()):
        return True
    tail = (WORK / f"{name}-events.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()[-5:]
    return any("usage limit" in x.lower() or "rate limit" in x.lower() for x in tail)


def in_line(name, settings, brief, thread, prepare=lambda: None):
    turn = Turn(name, settings["model"])
    try:
        turn.wait()
        prepare()
        code = launch(name, settings, brief, thread)
        for _ in range(4):
            if code == 0 or not settings["thread"] or not cut(name):
                break
            print(f"{name}: the quota cut it; it goes on when it renews", flush=True)
            turn.wait()
            code = launch(name, settings, "The quota cut you off. Look at what is already in the files and finish the task.", settings["thread"])
        return code
    finally:
        turn.leave()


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
    p.add_argument("--wait", action="store_true")
    p = sub.add_parser("resume")
    p.add_argument("name")
    p.add_argument("brief", type=Path)
    p.add_argument("--wait", action="store_true")
    sub.add_parser("quota")
    sub.add_parser("line")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.do == "quota":
        return print(quota())
    if a.do == "line":
        for _, name, model, working in line():
            print(f"{name}: {model}, {'working' if working else 'waiting'}")
        return
    if not re.fullmatch(r"[a-z0-9-]+", a.name):
        sys.exit("NAME: lower-case letters, digits and dashes")
    spent = [f"{name} until {ends:%d %b %H:%M}" for name, used, ends in limits_now() if used >= 97]
    if spent and not a.wait:
        sys.exit("The ChatGPT quota is spent: " + ", ".join(spent))
    WORK.mkdir(parents=True, exist_ok=True)
    brief = a.brief.read_text(encoding="utf-8")
    state = WORK / f"{a.name}.json"
    (WORK / f"{a.name}-answer.md").unlink(missing_ok=True)          # of an earlier turn
    if a.do == "resume":
        settings = json.loads(state.read_text(encoding="utf-8"))
        go = in_line if a.wait else launch
        return sys.exit(go(a.name, settings, brief, settings["thread"]))
    for f in a.refs:
        inside = (ROOT / "remaster-work").resolve() in f.resolve().parents
        if not f.is_file() or f.suffix.lower() not in SENDABLE or not inside or any("player" in p.lower() for p in f.resolve().parts):
            sys.exit(f"{f}: only pictures, models and notes from remaster-work can be sent")
    if len({f.name.lower() for f in a.refs}) < len(a.refs):
        sys.exit("two references have the same name")
    if (WORK / a.name).exists():
        sys.exit(f"{WORK / a.name} exists: use another name, or resume")

    def prepare():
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
    settings = dict(role=a.role, model=model, effort=effort)
    if a.wait:                          # cloned when its turn comes, so with what was committed by then
        sys.exit(in_line(a.name, settings, rules + brief, None, prepare))
    prepare()
    sys.exit(launch(a.name, settings, rules + brief))


if __name__ == "__main__":
    main()
