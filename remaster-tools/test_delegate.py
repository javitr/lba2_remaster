"""The line of delegate.py, without starting any model: py -m pytest -q test_delegate.py"""
import datetime
import json
import os
import subprocess
import sys

import delegate as D

FREE, SPENT = [("5 hours", 10, None), ("week", 30, None)], [("5 hours", 94, None), ("week", 30, None)]
A, S = "gpt-6.3-astra", "gpt-6.2-sol"


def test_order_and_limit():
    two = [("1", "a", A, True), ("2", "b", A, True), ("3", "c", A, False), ("4", "d", S, False)]
    assert not D.may_start(two, "3", FREE)          # two Astra tasks are working
    assert D.may_start(two, "4", FREE)              # Sol does not wait for Astra
    one = [("2", "b", A, True), ("3", "c", A, False), ("5", "e", A, False)]
    assert D.may_start(one, "3", FREE)
    assert not D.may_start(one, "5", FREE)          # c came first
    assert not D.may_start(one, "3", SPENT)


def test_dead_tickets_go(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "WORK", tmp_path)
    p = subprocess.Popen([sys.executable, "-c", ""])
    p.wait()
    (tmp_path / "line").mkdir()
    (tmp_path / "line/1-x.json").write_text(json.dumps(dict(name="x", model=A, pid=p.pid, working=True)))
    turn = D.Turn("me", A)
    assert [t[1] for t in D.line()] == ["me"] and D.alive(os.getpid())
    turn.leave()
    assert D.line() == []


def test_cut_task_goes_on(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "WORK", tmp_path)
    monkeypatch.setattr(D, "limits_now", lambda: FREE)
    monkeypatch.setattr(D, "cut", lambda name: True)
    calls = []

    def launch(name, settings, brief, thread=None):
        calls.append(thread)
        settings["thread"] = "t"
        return 0 if len(calls) == 3 else 1
    monkeypatch.setattr(D, "launch", launch)
    made = []
    assert D.in_line("n", dict(model=A), "b", None, lambda: made.append(1)) == 0
    assert calls == [None, "t", "t"] and made == [1]
