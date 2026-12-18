# Step 7: replay the pilot fortnight (4,400 questions from 40
# handlers) through five designs and count what each did to the
# team. Minutes per question are assumptions agreed with Claims Ops.
from data import load_db
from retrieve import Index
from evaluate import score, secrets
from copilot import vendor_cached, copilot, pilot_log
from prod import prod
from alt_indexes import group_indexes, per_group

SEARCH_MIN = 6.0     # [A] find it in the library search yourself
READ_MIN = 1.5       # [A] read a cited answer and open the source
REFUSED_MIN = 0.5    # [A] read a refusal, then search yourself
REWORK_MIN = 25.0    # [A] put right a claim paid on the wrong edition


def minutes(r):
    n = r["answerable"]
    right = r["right"] * n
    refused = r["refused"] * n
    other = n - right - refused          # answered, not right
    return (right * READ_MIN + refused * (REFUSED_MIN + SEARCH_MIN)
            + other * (READ_MIN + SEARCH_MIN)
            + r["wrong_ed"] * REWORK_MIN)


if __name__ == "__main__":
    db = load_db()
    ix = Index(db)
    sec = secrets(db, ix)
    log = pilot_log(db)
    designs = [("vendor plan", vendor_cached(db, ix), log),
               ("rebuilt (Q5)", copilot(db, ix), log),
               ("production", prod(db, ix), log),
               ("per-group indexes", per_group(db, group_indexes(db)),
                log)]
    print(f"{'design':<18} {'right':>6} {'leaks':>5} {'wrong ed':>8}"
          f" {'hours/wk':>8} {'saved/wk':>8}")
    n = sum(1 for q in log if q["allowed"])
    base = n * SEARCH_MIN / 60 / 2
    print(f"{'library search':<18} {'-':>6} {0:5} {0:8} {base:8.0f}"
          f" {0:8.0f}")
    for name, run, qs in designs:
        r = score(run, qs, db, ix, sec)
        h = minutes(r) / 60 / 2
        print(f"{name:<18} {r['right']:6.1%} {r['leaks']:5} "
              f"{r['wrong_ed']:8} {h:8.0f} {base - h:8.0f}")
