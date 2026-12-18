# Scenario 5 numbers: the purchasing copilot and the internal audit.
# [A] assumed, [D] derived, [S] simulated replay, [M] measured in the story.

WEEKS = 13
REQS = 6_240                    # [M] requisitions raised through the copilot
DAYS_TO_PO = (4.1, 1.3)         # [M] request to purchase order: forms, copilot
CC_ERRORS = (0.09, 0.02)        # [M] wrong cost centre: forms, copilot
MIN_SAVED, RATE = 25, 38        # [A] minutes saved per requisition, GBP an hour
THRESHOLD = 5_000               # [A] GBP: above this a head of department approves

# internal audit of the 13 weeks [M]
AUDIT = [
    ("orders split to stay under the 5k threshold", 41, 312_000),
    ("  of which the copilot suggested the split", 29, 221_000),
    ("bulk 'approve all' commands", 214, None),
    ("  approvals made through them", 1_180, None),
    ("  items the approver never opened", 63, 148_000),
    ("approved above the approver's own limit", 7, 86_400),
    ("approved by a delegate after the cover ended", 12, 41_300),
    ("requester approved their own requisition", 3, 9_800),
]

# 4.5: the split rule as first built, and as fixed [M]
SPLIT_RULE = [("same requester, supplier NAME, cost centre, 7 days", 12),
              ("same requester, supplier ID, cost centre, 7 days", 37),
              ("same requester, supplier ID, any cost centre, 7 days", 41)]
SPLIT_FALSE = 22                # [S] legitimate separate orders also flagged

# the same 13 weeks replayed through the redesign [S]
REPLAY = {"over limit": 0, "ended cover": 0, "own approval": 0,
          "splits flagged": 41, "unopened approvals": 0, "days to PO": 1.6}

# options for the next six months
OPTIONS = [  # name, build weeks, days to PO, share of time saving kept,
             # audit findings still possible
    ("A Switch off; back to forms", 0, 4.1, 0.0, ()),
    ("B Keep, remove 'approve all'", 1, 1.5, 0.95,
     ("split", "limit", "cover", "own")),
    ("C Redesign: drafts, own identity, rules", 6, 1.6, 0.92, ()),
]
AT_RISK = {"split": 312_000, "limit": 86_400, "cover": 41_300, "own": 9_800}
ENG_WEEK = 4_200                # [A] GBP per engineer-week


def value_6m(share=1.0):
    reqs = REQS / WEEKS * 26
    return reqs, reqs * MIN_SAVED / 60 * RATE * share


if __name__ == "__main__":
    print("== Thirteen weeks of the copilot")
    print(f"requisitions {REQS:,}; request to PO {DAYS_TO_PO[0]} -> {DAYS_TO_PO[1]} days; "
          f"wrong cost centre {CC_ERRORS[0]:.0%} -> {CC_ERRORS[1]:.0%} [M]")
    reqs, v = value_6m()
    print(f"six months: {reqs:,.0f} requisitions; time saved worth GBP {v:,.0f} [D]")
    print("\n== Internal audit findings [M]")
    for what, n, gbp in AUDIT:
        money = f"GBP {gbp:>9,}" if gbp else ""
        print(f"  {what:<48}{n:>6,}  {money}")
    print(f"items never opened: {63 / 1180:.1%} of bulk approvals")
    print("\n== Split-order rule")
    for rule, n in SPLIT_RULE:
        print(f"  {rule:<54}{n:>3} of 41")
    print(f"  legitimate separate orders also flagged for a buyer   {SPLIT_FALSE} [S]")
    print("\n== Replay through the redesign [S]")
    print(f"over limit 7 -> {REPLAY['over limit']}; ended cover 12 -> {REPLAY['ended cover']}; "
          f"own approval 3 -> {REPLAY['own approval']}")
    print(f"unopened approvals 63 -> {REPLAY['unopened approvals']}; splits flagged "
          f"{REPLAY['splits flagged']} of 41; request to PO {REPLAY['days to PO']} days")
    print("\n== Options for the next six months")
    for name, wk, days, keep, risk in OPTIONS:
        _, val = value_6m(keep)
        cost = wk * ENG_WEEK
        r = sum(AT_RISK[k] for k in risk) * 26 / WEEKS
        print(f"{name:<40} build GBP {cost:>6,}  to PO {days} days")
        print(f"   time saved GBP {val:>8,.0f}  net GBP {val - cost:>8,.0f}  "
              f"out-of-policy spend at today's rate GBP {r:>8,.0f}")
    print("option B leaves: approvals as the copilot's own account, no limit "
          "check, no split rule")
    print("\n== Scale")
    for x in (1, 3, 10):
        per_day = REQS / (WEEKS * 5) * x
        print(f"{x}x: {per_day:,.0f} requisitions a working day; approvals a day "
              f"{per_day * 1.4:,.0f}; split checks a day {per_day:,.0f}; "
              f"buyer reviews of flagged splits a week {(41 + SPLIT_FALSE) / WEEKS * x:,.0f}")
