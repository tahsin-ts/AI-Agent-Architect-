# Q3: the worker side. One step at a time, each step saved before
# the next starts, so a crash loses at most the step in progress.
import json
from contextlib import contextmanager
from data import Q
from mock_model import next_action
from tools import ToolTimeout


class Crash(Exception):
    """The worker process died at this point."""


@contextmanager
def tx(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def load(db, run_id):
    run = db.execute("SELECT * FROM runs WHERE id = ?",
                     (run_id,)).fetchone()
    steps = [dict(action=a, output=json.loads(o)) for a, o in
             db.execute("SELECT action, output FROM steps WHERE "
                        "run_id = ? ORDER BY n", (run_id,))]
    return run, json.loads(run["input"]), steps


def note(db, run_id, role, text):
    seq = db.execute("SELECT COUNT(*) FROM messages WHERE run_id=?",
                     (run_id,)).fetchone()[0] + 1
    db.execute("INSERT INTO messages VALUES (?, ?, ?, ?)",
               (run_id, seq, role, text))


def tool_key(db, run_id, n):
    """The key sent to the tool for step n of this run."""
    tries = db.execute("SELECT COUNT(*) FROM tool_calls WHERE "
                       "run_id = ? AND step_n = ? AND status = "
                       "'error'", (run_id, n)).fetchone()[0]
    return f"{run_id}:{n}:{tries + 1}"


def step(db, tools, run_id, now, crash=None, key_fn=tool_key):
    """Do the next step of one run; return the run's new status."""
    run, body, steps = load(db, run_id)
    n, act = len(steps) + 1, next_action(body, steps)
    if act["action"] == "approve":            # wait for a person
        with tx(db):
            db.execute("UPDATE runs SET status = 'waiting', wait_for"
                       " = ?, version = version + 1, updated = ? "
                       "WHERE id = ?", (act["wait_for"], now, run_id))
            note(db, run_id, "agent", "waiting: " + act["wait_for"])
        return "waiting"
    out = act.get("out")
    if "tool" in act:
        key = key_fn(db, run_id, n)
        db.execute("INSERT OR IGNORE INTO tool_calls VALUES (?, ?, ?,"
                   " ?, ?, 'started', NULL)", (key, run_id, n,
                   act["tool"], json.dumps(act["args"])))
        if crash == "before_tool":
            raise Crash(run_id)
        try:
            out = tools.call(act["tool"], key, act["args"])
        except ToolTimeout:
            db.execute("UPDATE tool_calls SET status = 'error' "
                       "WHERE tool_key = ?", (key,))
            return "running"                  # try the step again
        if crash == "after_tool":
            raise Crash(run_id)
        db.execute("UPDATE tool_calls SET status = 'ok', result = ? "
                   "WHERE tool_key = ?", (json.dumps(out), key))
    status = "done" if act["action"] == "finish" else "running"
    with tx(db):
        db.execute("INSERT INTO steps VALUES (?, ?, ?, ?, ?)",
                   (run_id, n, act["action"], json.dumps(out), now))
        note(db, run_id, "agent", f"{act['action']}: "
             + json.dumps(out))
        db.execute("UPDATE runs SET status = ?, version = version + "
                   "1, updated = ? WHERE id = ?", (status, now, run_id))
    return status


def work(db, tools, run_id, now, crash=None, key_fn=tool_key):
    """Run one queued run until it waits, finishes or crashes.
    crash = (point, step number) makes the worker die there once."""
    db.execute("UPDATE runs SET status = 'running', updated = ? "
               "WHERE id = ?", (now, run_id))
    status, n = "running", 0
    while status == "running":
        n += 1
        hit = crash[0] if crash and crash[1] == n else None
        status = step(db, tools, run_id, now, hit, key_fn)
    return status


def recover(db, tools, now, key_fn=tool_key):
    """After a restart: finish every run a dead worker left."""
    stuck = [r[0] for r in db.execute(Q["q_stuck"])]
    for run_id in stuck:
        work(db, tools, run_id, now, key_fn=key_fn)
    return stuck


if __name__ == "__main__":
    from api import create_run, get_run, resume
    from data import open_db, raw
    from tools import Tools
    db, tools = open_db(), Tools()
    b = raw(dict(invoice="T07-INV-00412", supplier="Dunmore IT",
                 amount=7350.0, po="PO-44120"))
    create_run(db, "t07", "inv-412", b, 1.0)
    print("work:", work(db, tools, "run_000001", 2.0))
    v = get_run(db, "t07", "run_000001")[1]["version"]
    print("resume v%d:" % v, resume(db, "t07", "run_000001", v,
                                    "approve", "mo", 3.0)[0])
    try:
        work(db, tools, "run_000001", 4.0, crash=("after_tool", 1))
    except Crash:
        print("crash after the payment call, before it was saved")
    print("payments so far:", len(tools.payments.made))
    print("recovered:", recover(db, tools, 5.0))
    print("payments now:", len(tools.payments.made),
          "| duplicates:", tools.payments.duplicates())
    for r in db.execute(Q["q_audit"]):
        print("audit:", dict(r))
    for r in db.execute("SELECT n, action FROM steps"):
        print("step", r[0], r[1])
