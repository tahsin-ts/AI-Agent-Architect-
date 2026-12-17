# Scenario 05: (1) a cheaper-looking alternative, today's agent with a 100-action cap instead of 400;
# (2) the chosen design C per week at 1x, 3x and 10x the claims. Same odds as sim_stuck.py.
import random
import sim_stuck as s

def run(design, claims, budget=400, seed=5):
    s.RUN_BUDGET = budget
    rng = random.Random(seed); res = [s.claim(design, rng) for _ in range(claims)]
    s.RUN_BUDGET = 400
    c = {k: sum(r == k for r, _ in res) for k in ("done", "to a person", "timeout")}
    agent_h = sum(a for _, a in res) * s.STEP_S / 3600
    lost_h = sum(a for r, a in res if r != "done") * s.STEP_S / 3600
    return c, agent_h, lost_h

if __name__ == "__main__":
    print("1. Five weeks, 600 claims")
    print(f"   {'design':<34}{'done':>6}{'to person':>11}{'timeout':>9}{'hours lost':>12}")
    for name, d, b in (("A today, 400-action cap", "A", 400), ("A with a 100-action cap", "A", 100),
                       ("C ladder, masked hash", "C", 400)):
        c, _, lost = run(d, 600, b)
        print(f"   {name:<34}{c['done']:>6}{c['to a person']:>11}{c['timeout']:>9}{lost:>12.1f}")
    print("2. Design C per week (5 weeks averaged)")
    print(f"   {'scale':<6}{'claims/week':>12}{'agent h/week':>14}{'to person/week':>16}{'timeouts':>10}")
    for x in (1, 3, 10):
        c, agent_h, _ = run("C", 600 * x)
        print(f"   {str(x) + 'x':<6}{120 * x:>12}{agent_h / 5:>14.1f}{c['to a person'] / 5:>16.1f}{c['timeout']:>10}")
