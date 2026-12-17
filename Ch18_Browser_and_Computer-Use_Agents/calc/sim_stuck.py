# Scenario 05: a claims agent clicking through a 24-page insurer portal. 120 claims a week, five
# weeks replayed. A: today - click Continue until the 400-step budget. B: check the expected change
# with an UNMASKED screen hash, recovery ladder. C: same with the hash masking the cursor and
# clock. No portal or model runs; page events are drawn with stated odds. [A] assumed, [S] run.
import random
PAGES, CLAIMS = 24, 600
P_PANEL, P_SLOW, P_INVALID, P_CURSOR = 0.012, 0.05, 0.004, 0.30   # per page [A]
RUN_BUDGET, PAGE_BUDGET, STEP_S = 400, 25, 6                      # actions, actions, s/action [A]

def claim(design, rng):
    acts = 0
    for _ in range(PAGES):
        panel, slow = rng.random() < P_PANEL, rng.random() < P_SLOW
        invalid, cursor = rng.random() < P_INVALID, rng.random() < P_CURSOR
        page_acts, waited, dismissed = 0, 0, False
        while True:
            acts += 1; page_acts += 1
            if acts >= RUN_BUDGET: return "timeout", acts
            blocked = (panel and not dismissed) or invalid or (slow and waited < 2)
            if not blocked: break                                  # page moved on
            if slow: waited += 1                                    # time passes either way
            if design == "A": continue                              # click again
            hash_changed = cursor and design == "B"                 # blinking cursor fools B
            if hash_changed:
                if page_acts >= PAGE_BUDGET * 4: return "timeout", acts
                continue                                            # B believes it progressed
            # ladder: wait twice, dismiss a known overlay, re-ground once, then hand off
            if slow and waited < 2: continue                         # wait
            if panel and not dismissed: dismissed = True; continue
            if page_acts >= 4 or page_acts >= PAGE_BUDGET: return "to a person", acts
    return "done", acts

if __name__ == "__main__":
    print(f"{'design':<40}{'done':>6}{'to person':>11}{'timeout':>9}{'actions/claim':>15}{'hours lost':>12}")
    for d, name in (("A", "A today: click until budget"), ("B", "B ladder, unmasked hash"), ("C", "C ladder, masked hash")):
        rng = random.Random(5); res = [claim(d, rng) for _ in range(CLAIMS)]
        c = {k: sum(r == k for r, _ in res) for k in ("done", "to a person", "timeout")}
        acts = sum(a for _, a in res) / CLAIMS
        lost = sum(a for r, a in res if r != "done") * STEP_S / 3600
        print(f"{name:<40}{c['done']:>6}{c['to a person']:>11}{c['timeout']:>9}{acts:>15.1f}{lost:>12.1f}")
