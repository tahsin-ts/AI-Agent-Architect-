# Step 5.7: migrate (Q2-Q5) against pin and restart on deploy day.
# Manager answers: typical 8 h, 6% away until escalation at 96 h.
import random, sys; sys.path.append("../s04")
from minigraph import SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim
from po_v2 import build_v2, Ledger
from versioning import VersionedRunner
from restart import restart

def answer_hours(n, seed=4):
    rnd = random.Random(seed)
    return [96 + rnd.expovariate(1 / 4) if rnd.random() < 0.06
            else rnd.expovariate(1 / 8) for _ in range(n)]

def p95(xs): xs = sorted(xs); return xs[int(0.95 * (len(xs) - 1))]

def restart_design():
    erp, mail, saver = ERP(), Mail(), SqliteSaver()
    th = deploy_sim.paused_runs(saver, erp, mail)
    asks0 = sum(1 for t, _ in mail.outbox if t == "manager")
    po_agent.MODEL_CALLS[0] = 0
    ledger = Ledger(deploy_sim.TEAMS)
    vr = VersionedRunner([build_v2(erp, mail, ledger, key_for)],
                         saver, "pin")
    held = issued = 0
    for t in th:
        restart(saver, t, vr, mail)
        r = vr.run(t + "-r2", resume=deploy_sim.YES)
        if r["state"].get("po"): issued += 1
        elif r["state"].get("in_budget") is False: held += 1
    asks = sum(1 for t, _ in mail.outbox if t == "manager") - asks0
    return dict(issued=issued, held=held, over=0, extra_asks=asks,
                model=po_agent.MODEL_CALLS[0])

if __name__ == "__main__":
    first = answer_hours(212)
    second = [h + w for h, w in zip(first, answer_hours(212, 9))]
    pin = deploy_sim.deploy("pin")
    mig = deploy_sim.deploy("migrate")
    rs = restart_design()
    print(f"{'design':<10}{'issued':>7}{'held':>6}{'over budget':>13}"
          f"{'extra asks':>12}{'extra model':>13}"
          f"{'p95 wait h':>12}{'release 1 kept h':>18}")
    print(f"{'pin':<10}{pin['issued']:>7}{pin['held']:>6}"
          f"{pin['over_budget_issued']:>13}{0:>12}{0:>13}"
          f"{p95(first):>12.0f}{max(first):>18.0f}")
    print(f"{'migrate':<10}{mig['issued']:>7}{mig['held']:>6}"
          f"{mig['over_budget_issued']:>13}{0:>12}{0:>13}"
          f"{p95(first):>12.0f}{0:>18}")
    print(f"{'restart':<10}{rs['issued']:>7}{rs['held']:>6}"
          f"{rs['over']:>13}{rs['extra_asks']:>12}{rs['model']:>13}"
          f"{p95(second):>12.0f}{0:>18}")
