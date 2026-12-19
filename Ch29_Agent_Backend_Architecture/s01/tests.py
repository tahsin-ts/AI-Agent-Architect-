# Automated checks for Scenario 01. Run: python3 tests.py
import json
from api import create_run, get_run, resume
from data import open_db, raw
from debug_eval import check_then_insert, claim_first, replay
from engine import Crash, recover, work
from evaluate import cases, score, verdict
from incidents import case, play
from prod import Prod, canon_hash
from service import Service, lost_replies, pilot_log
from sync_plan import SyncPlan
from alt_events import Events
from tools import Tools

B = raw(dict(invoice="T07-INV-00412", supplier="Dunmore IT",
             amount=7350.0, po="PO-44120"))
CHECKS = []


def check(fn):
    CHECKS.append(fn)
    return fn


def passes(r):
    return all(v == "PASS" for _, _, v in verdict(r))


@check
def schema_has_five_tables():
    t = {r[0] for r in open_db().execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}
    return t == {"runs", "steps", "messages", "tool_calls",
                 "idem_keys"}


@check
def missing_key_is_400():
    return create_run(open_db(), "t07", "", B, 0)[0] == 400


@check
def bad_body_is_422():
    bad = raw(dict(invoice="X", supplier="Y", amount=-5, po="PO-1"))
    return create_run(open_db(), "t07", "k", bad, 0)[0] == 422


@check
def retry_returns_same_run():
    db = open_db()
    a, b = create_run(db, "t07", "k", B, 0), create_run(
        db, "t07", "k", B, 1)
    return (a[0], b[0]) == (201, 200) and \
        a[1]["run_id"] == b[1]["run_id"]


@check
def same_key_other_body_is_409():
    db = open_db()
    create_run(db, "t07", "k", B, 0)
    return create_run(db, "t07", "k", B.replace("7350", "7530"),
                      1)[0] == 409


@check
def keys_are_per_account():
    db = open_db()
    create_run(db, "t07", "k", B, 0)
    return create_run(db, "t11", "k", B, 1)[0] == 201


@check
def other_account_gets_404():
    db = open_db()
    create_run(db, "t07", "k", B, 0)
    return get_run(db, "t11", "run_000001")[0] == 404


@check
def second_tap_is_409_and_applied_once():
    db, tools = open_db(), Tools()
    create_run(db, "t07", "k", B, 0)
    work(db, tools, "run_000001", 1)
    v = get_run(db, "t07", "run_000001")[1]["version"]
    a = resume(db, "t07", "run_000001", v, "approve", "mo", 2)[0]
    b = resume(db, "t07", "run_000001", v, "approve", "mo", 3)[0]
    n = db.execute("SELECT COUNT(*) FROM steps WHERE action = "
                   "'approve'").fetchone()[0]
    return (a, b, n) == (200, 409, 1)


@check
def crash_then_recover_pays_once():
    db, tools = open_db(), Tools()
    b = B.replace("7350.0", "2350.0")
    create_run(db, "t07", "k", b, 0)
    try:
        work(db, tools, "run_000001", 1, crash=("after_tool", 3))
    except Crash:
        pass
    recover(db, tools, 2)
    return len(tools.payments.made) == 1


@check
def plan_fails_guardrails_on_fault_set():
    r = score(SyncPlan(), cases())
    return r["dup"] > 0 and r["lost"] > 0 and not passes(r)


@check
def q5_passes_fault_set():
    return passes(score(Service(), cases()))


@check
def q5_fails_pilot_replay():
    log = pilot_log()
    r = score(Service(lost_replies(log)), log)
    return r["dup"] > 0 and r["stuck"] > 0 and r["bad_appr"] > 0


@check
def i1_stable_key_pays_once():
    c = case(1, 3400.0)
    d = Prod(lost={c["body"]["invoice"]})
    play(d, [c])
    return len(d.payments.made) == 1


@check
def i2_scanner_cannot_approve():
    c = case(2, 8200.0, scanner=True, decision="reject")
    d = Prod()
    play(d, [c])
    return d.outcome(c) == "rejected" and d.scanned == 0


@check
def i3_backup_approves_after_72h():
    c = case(3, 9100.0, wait_h=290.0)
    d = Prod()
    play(d, [c])
    by = [json.loads(o)["by"] for (o,) in d.db.execute(
        "SELECT output FROM steps WHERE action = 'approve'")]
    return d.outcome(c) == "paid" and by == ["person:backup"]


@check
def i4_reserialised_body_same_hash():
    body = json.loads(B)
    return canon_hash(B) == canon_hash(raw(dict(sorted(
        body.items()))))


@check
def production_passes_pilot_replay():
    log = pilot_log()
    return passes(score(Prod(lost_replies(log)), log))


@check
def check_then_insert_race_found():
    return replay(check_then_insert, True)[0] == 2 and \
        replay(claim_first, True)[0] == 1


@check
def event_log_passes_fault_set():
    return passes(score(Events(), cases()))


if __name__ == "__main__":
    ok = 0
    for fn in CHECKS:
        good = fn()
        ok += good
        print(f"{'PASS' if good else 'FAIL'}  {fn.__name__}")
    print(f"{ok}/{len(CHECKS)} checks passed")
