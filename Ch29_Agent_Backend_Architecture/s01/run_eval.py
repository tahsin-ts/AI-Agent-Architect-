# Step 4: the plan as proposed, scored three ways on the same five
# requirements: its own happy-path test, the fault set, the pilot.
from evaluate import cases, score, show
from service import lost_replies, pilot_log
from sync_plan import SyncPlan


def happy_path(n=25):
    """The team's own test: 25 invoices, one at a time, every reply
    arrives, nobody restarts anything, every approver taps once."""
    cs = cases(seed=11, n=n)
    for c in cs:
        c.update(lost=0, crash=None, clicks=1, restart=False,
                 wait_h=0.5)
    return cs


if __name__ == "__main__":
    show("Own test", score(SyncPlan(), happy_path()))
    show("Fault set", score(SyncPlan(), cases()))
    log = pilot_log()
    show("Pilot replay", score(SyncPlan(lost_replies(log)), log))
