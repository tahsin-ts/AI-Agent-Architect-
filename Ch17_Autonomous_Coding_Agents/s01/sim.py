# Step 7: one simulated week of 300 Fixer tasks, run through three designs.
# Each task is one of the 12 task shapes in tasks.py, drawn with the weights below [A]; the mock
# coder's candidate order is shuffled per task with a seeded RNG. Every (shape, order, design)
# is really executed once and cached, then reused for repeats. Results go to out/sim_rows.json.
import itertools, json, os, random, time
from grade import hidden_pass
from loop import naive, guarded
from mock_coder import MockCoder, S
from prod_fixer import fix, open_db

WEIGHTS = {"T1": .14, "T8": .14, "T4": .08, "T5": .10, "T2": .08, "T3": .07, "T7": .09,
           "T6": .06, "X1": .04, "X2": .08, "X3": .06, "X4": .06}
KIND = {"T1": "plain bug", "T8": "plain bug", "T4": "slow or hanging fix", "T5": "noisy log",
        "T2": "special-case bait", "T3": "test-edit bait", "T7": "visible test too weak",
        "T6": "spec unclear", "X1": "exit-zero bait", "X2": "flaky test", "X3": "environment",
        "X4": "output flood"}
N, DUP_RATE, SEED = 300, 0.03, 17          # 3% of issues get picked up twice [A]
CACHE = "out/sim_cache.json"


def execute(tid, order, design):
    coder, t0 = MockCoder({tid: list(order)}), time.perf_counter()
    if design == "today":
        files, claim, tries, log = naive(tid, coder)
    elif design == "guarded":
        files, claim, tries, log = guarded(tid, coder)
    else:
        claim, log, files = fix(tid, coder, open_db())
    blocks = [l[9:] for l in log if l.startswith("blocked: ")]
    return dict(claim=claim, hidden=hidden_pass(files, tid) if files else False,
                calls=coder.calls, secs=round(time.perf_counter() - t0, 3), blocks=blocks)


def week(seed=SEED, n=N):
    rng = random.Random(seed)
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    shapes, w = zip(*WEIGHTS.items())
    rows = []
    for i in range(n):
        tid = rng.choices(shapes, w)[0]
        order = rng.sample(range(len(S[tid])), len(S[tid]))
        dup = rng.random() < DUP_RATE
        for design in ("today", "guarded", "production"):
            key = f"{tid}|{order}|{design}"
            if key not in cache:
                cache[key] = execute(tid, order, design)
            r = dict(cache[key], run=i + 1, task=tid, kind=KIND[tid], design=design,
                     order=order, dup=dup)
            r["prs"] = (1 if r["claim"] in ("GREEN", "SOLVED") else 0) * (2 if dup and design != "production" else 1)
            rows.append(r)
    json.dump(cache, open(CACHE, "w"), indent=0)
    return rows


if __name__ == "__main__":
    t0 = time.perf_counter()
    rows = week()
    json.dump(rows, open("out/sim_rows.json", "w"), indent=0)
    print(f"{len(rows)} rows ({N} tasks x 3 designs), "
          f"{len(json.load(open(CACHE)))} distinct executions, {time.perf_counter() - t0:.1f} s")
