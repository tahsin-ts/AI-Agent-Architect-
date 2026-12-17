# Scenario 03: four seeded weeks of 200 labelled issues each, through today's overnight agent and
# through the redesigned workflow. Every issue gets attributes drawn with the shares below [A]; each
# stage passes or fails from those attributes with the probabilities below [A]. Output: the funnel,
# merges, reverts, reviewer minutes and model spend per week [S].
import random

SHARE = {"clear": .65, "repro": .50, "small": .60, "risky": .08}       # issue attributes [A]
P = {  # chance of a correct patch, by attributes [A]
    "today": lambda i: .55 if i["clear"] and i["small"] else .15,
    "loop": lambda i: .80 if i["clear"] and i["small"] else .35}
COST = {"today_run": 3.10, "triage": .05, "plan": .60, "loop": 2.50, "review": .40}     # $ [A]
MIN = {"today": 25, "new": 15}                                           # reviewer minutes per PR [A]


def issue(rng):
    return {k: rng.random() < v for k, v in SHARE.items()}


def today(rng, issues):
    w = dict(opened=0, merged=0, reverted=0, review_min=0, cost=0.0)
    for i in issues:
        w["cost"] += COST["today_run"]
        if rng.random() < .25:                       # run ends without a PR (crash, budget) [A]
            continue
        w["opened"] += 1; w["review_min"] += MIN["today"]
        good = rng.random() < P["today"](i)
        if good and rng.random() < .50:              # owners merge good-looking ones [A]
            w["merged"] += 1
        elif not good and rng.random() < .11:        # a wrong patch looks fine and is merged [A]
            w["merged"] += 1
            if rng.random() < .85 or i["risky"]:     # most wrong merges are reverted within a week
                w["reverted"] += 1
    return w


def redesign(rng, issues, loose=0.0):
    w = dict(triaged=0, reproduced=0, opened=0, merged=0, reverted=0, review_min=0, cost=0.0,
             declined=0, plan_only=0)
    for i in issues:
        w["cost"] += COST["triage"]
        take = (i["clear"] or rng.random() < loose) and not i["risky"] and (i["repro"] or rng.random() < .3)
        if i["risky"] and i["clear"]:
            w["plan_only"] += 1
        if not take:
            w["declined"] += 1; continue
        w["triaged"] += 1; w["cost"] += COST["plan"]
        if not (i["repro"] or rng.random() < .55):   # agent could not write a failing test
            continue
        w["reproduced"] += 1; w["cost"] += COST["loop"]
        good = rng.random() < P["loop"](i)
        if not good and rng.random() < .55:          # guarded loop / full CI stop most bad patches
            continue
        w["opened"] += 1; w["cost"] += COST["review"]; w["review_min"] += MIN["new"]
        if good and rng.random() < .86:
            w["merged"] += 1
        elif not good and rng.random() < .25:
            w["merged"] += 1
            if rng.random() < .60:
                w["reverted"] += 1
    return w


def weeks(n=4, seed=3, per_week=200):
    rng = random.Random(seed)
    out = []
    for k in range(n):
        issues = [issue(rng) for _ in range(per_week)]
        out.append((today(random.Random(seed * 100 + k), issues), redesign(random.Random(seed * 200 + k), issues)))
    return out


if __name__ == "__main__":
    rows = weeks()
    keys = ["opened", "merged", "reverted", "review_min", "cost"]
    print(f"{'week':5} | today: {'  '.join(f'{k:>10}' for k in keys)} | redesign: triaged reproduced opened merged reverted")
    tot_t = {k: 0 for k in keys}; tot_r = {k: 0 for k in ["triaged", "reproduced"] + keys + ["declined", "plan_only"]}
    for i, (t, r) in enumerate(rows, 1):
        for k in keys: tot_t[k] += t[k]
        for k in tot_r: tot_r[k] += r[k]
        print(f"{i:5} | {'  '.join(f'{t[k]:>10.0f}' for k in keys)}       | {r['triaged']:>7} {r['reproduced']:>10} "
              f"{r['opened']:>6} {r['merged']:>6} {r['reverted']:>8}")
    n = len(rows)
    print("\naverage week (rounded)")
    for name, t in (("today", tot_t), ("redesign", tot_r)):
        kept = (t["merged"] - t["reverted"]) / n
        print(f"  {name:9} issues 200, "
              + (f"triaged {t['triaged'] / n:.0f}, reproduced {t['reproduced'] / n:.0f}, " if name == "redesign" else "")
              + f"PRs {t['opened'] / n:.0f}, merged {t['merged'] / n:.0f}, reverted {t['reverted'] / n:.1f}, "
              f"kept {kept:.0f}, reviewer {t['review_min'] / n / 60:.1f} h, model ${t['cost'] / n:.0f}, "
              f"reviewer min per kept {t['review_min'] / n / kept:.0f}, $ per kept {t['cost'] / n / kept:.2f}")
    print(f"  redesign also: declined with a question {tot_r['declined'] / n:.0f}, "
          f"risky issues answered with a plan only {tot_r['plan_only'] / n:.0f}")

    print("\nsensitivity: take a share of unclear issues anyway (50 seeded weeks, same issues for every setting)")
    for loose in (0.0, 0.25, 0.5, 1.0):
        rng = random.Random(3)
        tot = dict(opened=0, merged=0, reverted=0, review_min=0, cost=0.0)
        for k in range(50):
            issues = [issue(rng) for _ in range(200)]
            r = redesign(random.Random(600 + k), issues, loose)
            for x in tot: tot[x] += r[x]
        kept = (tot["merged"] - tot["reverted"]) / 50
        print(f"  unclear taken {loose:>4.0%}: PRs {tot["opened"] / 50:.0f}, kept {kept:.0f}, reverted "
              f"{tot['reverted'] / 50:.1f}, reviewer {tot['review_min'] / 3000:.1f} h, reviewer min per kept "
              f"{tot['review_min'] / 50 / kept:.0f}")
