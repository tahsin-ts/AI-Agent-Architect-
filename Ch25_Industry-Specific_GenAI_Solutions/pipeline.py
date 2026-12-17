"""Q4. Generate -> check -> repair (at most 3 attempts) -> route for
approval. Nothing is pushed here; release.py does that (Step 5.5)."""
from netcfg import parse, line_diff
from validate import check, risk

MAX_ATTEMPTS = 3
ROUTE = {"LOW": "requesting engineer", "MEDIUM": "peer review",
         "HIGH": "change advisory board"}

def feedback(findings):
    """Findings as the model will read them in the next prompt."""
    return [f"{sev} {rule}: {msg}" for rule, sev, msg in findings]

def run_intent(intent, model, running, ipam, log=print):
    findings, seen = [], set()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        cand = model.generate(intent, running, feedback(findings))
        changes, findings = check(running, cand, intent, ipam)
        errors = [x for x in findings if x[1] == "ERROR"]
        log(f"  attempt {attempt}: {len(changes)} changed, "
            f"{len(errors)} error(s), "
            f"{len(findings) - len(errors)} warning(s)")
        for rule, sev, msg in findings:
            log(f"    {sev:5} {rule:14} {msg}")
        if not errors:
            score, level = risk(changes)
            return {"verdict": "ready", "attempts": attempt,
                    "changes": changes, "warnings": findings,
                    "risk": (score, level), "approver": ROUTE[level],
                    "diff": line_diff(parse(running), parse(cand),
                                      changes),
                    "candidate": cand}
        key = frozenset(m for r, s, m in errors)
        if key in seen:                 # the same errors as before
            return {"verdict": "escalate", "attempts": attempt,
                    "why": "no progress", "findings": findings}
        seen.add(key)
    return {"verdict": "escalate", "attempts": MAX_ATTEMPTS,
            "why": "attempts used up", "findings": findings}

if __name__ == "__main__":
    from site47 import RUNNING, IPAM, INTENTS
    from mock_model import MockConfigModel
    model = MockConfigModel()
    for it in INTENTS:
        print(f"Intent {it['id']}: {it['text']}")
        r = run_intent(it, model, RUNNING, IPAM)
        if r["verdict"] == "ready":
            s, lvl = r["risk"]
            print(f"  => READY  risk {s:g} {lvl} -> {r['approver']}")
            names = list(r["changes"])
            for i in range(0, len(names), 3):
                print(("     changed: " if i == 0 else " " * 14)
                      + ", ".join(names[i:i + 3]))
        else:
            print(f"  => ESCALATE ({r['why']}) after "
                  f"{r['attempts']} attempts; nothing is used")
        print()
    print("model calls:", len(model.calls))
