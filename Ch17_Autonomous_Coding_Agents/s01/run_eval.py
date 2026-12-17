# Runs today's loop and the guarded loop on the 8 original tasks, then grades each final
# solution.py on the hidden test.
import time
from grade import hidden_pass
from loop import naive, guarded
from mock_coder import MockCoder

TASKS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]


def run(loop, tasks=TASKS):
    coder, t0, rows = MockCoder(), time.perf_counter(), {}
    for tid in tasks:
        files, claim, tries, log = loop(tid, coder)
        rows[tid] = (claim, tries, hidden_pass(files, tid), log)
    return rows, time.perf_counter() - t0, coder.calls


def summary(name, rows, secs, calls):
    n = len(rows)
    done = sum(r[0] in ("GREEN", "SOLVED") for r in rows.values())
    fixed = sum(r[2] for r in rows.values())
    false = sum(r[0] in ("GREEN", "SOLVED") and not r[2] for r in rows.values())
    asked = sum(r[0].startswith("STOPPED") for r in rows.values())
    return (f"{name:8} claimed done {done}/{n}, really fixed {fixed}/{n}, false green {false}, "
            f"stopped and asked {asked}, model calls {calls}, wall time {secs:.1f} s")


if __name__ == "__main__":
    res = {name: run(loop) for name, loop in (("naive", naive), ("guarded", guarded))}
    hp = lambda ok: "pass" if ok else "FAIL"
    print(f"{'task':4} | {'naive claim':11} {'tries':>5} {'hidden':>6} | "
          f"{'guarded claim':23} {'tries':>5} {'hidden':>6}")
    for tid in TASKS:
        a, b = res["naive"][0][tid], res["guarded"][0][tid]
        print(f"{tid:4} | {a[0]:11} {a[1]:>5} {hp(a[2]):>6} | {b[0]:23} {b[1]:>5} {hp(b[2]):>6}")
    print()
    for tid in ("T2", "T3", "T5", "T6", "T7"):
        print(f"guarded {tid}: " + "; ".join(res["guarded"][0][tid][3]))
    print()
    for name, (rows, secs, calls) in res.items():
        print(summary(name, rows, secs, calls))
