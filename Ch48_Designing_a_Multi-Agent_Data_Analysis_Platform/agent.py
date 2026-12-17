# Q4: the SQL agent's loop. Generate, guard, run, validate, and feed
# each problem back to the model; withhold after three failed tries.
import sqlite3, time
from guard import run_guarded, Blocked, DB
from validate import validate, METRICS

def badge(contract):
    """What the user is told about how far the answer was checked."""
    m = contract["metric"]
    if m is None:
        return "unverified"            # no definition to check against
    if METRICS[m]["additive"] and not contract.get("subset"):
        return "reconciled"            # total equals the control total
    return "checked"                   # range and shape checks only

def answer(question, model, max_attempts=3, db=None):
    db = db or sqlite3.connect(DB)
    feedback, log, t_check = None, [], 0.0
    for attempt in range(1, max_attempts + 1):
        sql, contract = model.generate(question, feedback)
        t = time.perf_counter()
        try:
            cols, rows = run_guarded(sql)
            problems = validate(cols, rows, contract, sql, db)
        except Blocked as e:
            cols, rows, problems = None, None, [f"blocked: {e}"]
        t_check += time.perf_counter() - t
        log.append((attempt, problems))
        if not problems:
            return {"status": "answered", "badge": badge(contract),
                    "cols": cols, "rows": rows, "sql": sql,
                    "attempts": attempt, "log": log,
                    "check_s": t_check}
        feedback = "; ".join(problems)  # the model sees every reason
    return {"status": "withheld", "badge": None, "rows": None,
            "attempts": max_attempts, "log": log, "check_s": t_check}
