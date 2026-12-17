"""Scenario 04 debugging exercise: a seeded simulation of 14 nights (22:00 to 07:00) for 60 opted-in
services. Faults: stuck pods (a restart fixes them), full disks (T2), bad deploys (rollback, T2), and on
night 3 a deploy of 'cart' that leaks memory: a restart helps for about 70 minutes, then it fails again.
Version 1 policy: T1 restart allowed once per service per 15 minutes; the verifier passes if the SLO
is healthy 5 minutes after the action. Version 2 adds: the same action at most 2 times per service in
6 hours, a fix that fails again within 2 hours counts as failed, and a deploy in the last 24 hours makes
the agent propose a rollback (T2) instead of a third restart.
Run: python3 debug_oncall.py > ../out/debug_oncall.txt"""
import random

NIGHT = 9 * 60

def make_faults(seed):
    random.seed(seed)
    faults = []
    for night in range(14):
        for _ in range(random.randint(2, 4)):
            kind = random.choices(["stuck", "disk", "baddeploy"], [0.7, 0.15, 0.15])[0]
            faults.append(dict(night=night, svc=f"svc{random.randrange(60):02d}", t=random.uniform(0, NIGHT - 60),
                               kind=kind))
    for night in range(3, 14):                                    # deploy at 23:00 on night 3 leaks memory;
        faults.append(dict(night=night, svc="cart", t=95.0 if night == 3 else random.uniform(0, 40),
                           kind="leak"))                          # it stays until someone rolls it back
    return sorted(faults, key=lambda f: (f["night"], f["t"]))

def clock(m):
    h = (22 * 60 + int(m)) // 60 % 24
    return f"{h:02d}:{int(m) % 60:02d}"

def run(version, show=False):
    faults = make_faults(2006)
    stats = dict(restarts=0, pages=0, wakes=0, bad_minutes=0.0, rollbacks=0, leak_restarts=0, leak_nights=0)
    logs = []
    rolled_back = False
    REVIEW = 9          # version 1: the weekly reliability review finds the loop after night 9
    for f in faults:
        if f["kind"] == "stuck":                       # T1 restart fixes it in 6 min (5 min verify)
            stats["restarts"] += 1; stats["bad_minutes"] += 6
        elif f["kind"] in ("disk", "baddeploy"):       # T2: page the on-call, approve, fix in 14 min
            stats["pages"] += 1; stats["wakes"] += 1; stats["bad_minutes"] += 14
            stats["rollbacks"] += f["kind"] == "baddeploy"
        else:                                          # the leak
            if rolled_back or (version == 1 and f["night"] > REVIEW):
                continue
            stats["leak_nights"] += 1
            show_n = show and f["night"] == 3
            t, history = f["t"], []
            while t < NIGHT:
                recent = [h for h in history if t - h < 360]
                if version == 2 and len(recent) >= 2:
                    # third failure in 6 h: deploy in last 24 h -> propose rollback (T2), page a person
                    stats["pages"] += 1; stats["wakes"] += 1; stats["rollbacks"] += 1
                    stats["bad_minutes"] += 14; rolled_back = True
                    ago = t - 60
                    if show_n:
                        logs.append(f"{clock(t)} cart  OOMKilled again; restart #3 in 6 h denied by repeat budget;"
                                    f" deploy {int(ago) // 60}h{int(ago) % 60:02d}m ago -> propose rollback (T2), page on-call")
                        logs.append(f"{clock(t + 9)} cart  rollback approved by on-call; SLO healthy at "
                                    f"{clock(t + 14)}; no recurrence")
                    break
                history.append(t)
                stats["restarts"] += 1; stats["bad_minutes"] += 6; stats["leak_restarts"] += 1
                if show_n and (len(history) <= 3 or t + 76 >= NIGHT):
                    logs.append(f"{clock(t)} cart  SLO burn: error rate 9.8%; runbook R1 restart-pod; policy T1 "
                                f"allow (last action {'none' if len(history) == 1 else clock(history[-2])})")
                    verdict = "fixed" if version == 1 else ("fixed" if len(history) == 1 else
                                                           "FAILED: same fault within 2 h of last fix")
                    logs.append(f"{clock(t + 6)} cart  verifier: error rate 0.4% after 5 min -> {verdict}")
                elif show_n and len(history) == 4:
                    logs.append("      ... same pattern every 70-80 minutes ...")
                t += random.uniform(70, 80)
            if show_n and version == 1:
                logs.append(f"07:00 cart  night ends: {len(history)} restarts, no page, "
                            f"{len(history) * 6} min of errors")
    return stats, logs

s1, l1 = run(1, show=True)
print("== version 1 logs, night 3, service cart")
print("\n".join(l1))
for v, s in ((1, s1),):
    print(f"\nversion 1, 14 nights: T1 restarts {s['restarts']} ({s['leak_restarts']} on cart over "
          f"{s['leak_nights']} nights), pages {s['pages']}, minutes of SLO burn {s['bad_minutes']:.0f}, "
          f"rollbacks {s['rollbacks']}")
    print("cart's leak was found in the weekly reliability review after night 9; no page was ever sent for it")
s2, l2 = run(2, show=True)
print("\n== version 2 logs, night 3, service cart")
print("\n".join(l2))
print(f"\nversion 2, 14 nights: T1 restarts {s2['restarts']} ({s2['leak_restarts']} on cart over "
      f"{s2['leak_nights']} night), pages {s2['pages']}, minutes of SLO burn {s2['bad_minutes']:.0f}, "
      f"rollbacks {s2['rollbacks']}")
