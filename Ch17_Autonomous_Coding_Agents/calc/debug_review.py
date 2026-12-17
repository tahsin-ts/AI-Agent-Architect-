# Scenario 03, Step 5.6 debugging exercise. The review agent's release 0.9 capped comments at five
# but cut the list before ranking it, so it posted the first five findings in diff order. Its
# findings themselves are mocked (no model runs): each seeded PR has style findings plus, in most,
# one real problem at a random place in the list, as in the incident (finding 31 of 40).
import random

SEV = {"blocker": 0, "major": 1, "minor": 2, "style": 3}
LINT_RULES = {"naming", "line-length", "import-order"}      # the linter already covers these
MAX = 5


def post_v09(findings):
    top = findings[:MAX]                                    # BUG: cut, then rank
    return sorted(top, key=lambda f: SEV[f["sev"]])


def post_v10(findings):
    keep = [f for f in findings if f["rule"] not in LINT_RULES]
    return sorted(keep, key=lambda f: (SEV[f["sev"]], f["line"]))[:MAX]   # rank, then cut


def seeded_pr(rng, n=40, real_at=None):
    rules = ["naming", "line-length", "import-order", "docstring", "magic-number"]
    fs = [{"line": i * 3 + 1, "sev": "style" if r in LINT_RULES else "minor", "rule": r}
          for i, r in enumerate(rng.choice(rules) for _ in range(n))]
    if real_at is not None:
        fs[real_at] = {"line": real_at * 3 + 1, "sev": "blocker", "rule": "retry-not-idempotent"}
    return fs


if __name__ == "__main__":
    rng = random.Random(11)
    pr = seeded_pr(rng, 40, real_at=30)                       # finding 31 of 40
    for name, fn in (("release 0.9", post_v09), ("release 1.0", post_v10)):
        out = fn(pr)
        print(f"== {name}: posted {len(out)} comments: " +
              ", ".join(f"{f['rule']}@{f['line']}({f['sev']})" for f in out))
        print(f"   real problem posted: {any(f['sev'] == 'blocker' for f in out)}")
    print(f"PR has {len(pr)} findings, {sum(f['rule'] in LINT_RULES for f in pr)} of them already covered by the linter")
    for name, fn in (("release 0.9", post_v09), ("release 1.0", post_v10)):
        hit = noise = total = 0
        r = random.Random(5)
        for _ in range(50):                                   # 50 seeded PRs (Step 7)
            n = r.randint(5, 45)
            pos = r.randrange(n) if r.random() < .8 else None
            out = fn(seeded_pr(r, n, pos))
            if pos is not None:
                total += 1
                hit += any(f["sev"] == "blocker" for f in out)
            noise += sum(f["rule"] in LINT_RULES for f in out)
        print(f"{name}: seeded blocker posted in {hit}/{total} PRs; linter-covered comments posted {noise}")
