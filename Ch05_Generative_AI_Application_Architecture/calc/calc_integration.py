"""Scenario 05 worked numbers: load on the model and the legacy APIs, cost,
agent time saved, three ways in, scaling and sensitivity.

Inputs are assumptions for the interview [A]; results are derived [D].
Run: python3 calc_integration.py
"""
AGENTS = 600
CONTACTS = 9_000           # calls and emails a day [A]
DAY_H = 12                 # opening hours [A]
PEAK = 5                   # busiest minute is 5x the mean [A]
OPEN = 0.70                # contacts where the sidebar is opened [A]
QUESTIONS = 4              # sidebar questions per opened contact [A]
CHANGE = 0.30              # contacts that need a rebook or refund [A]
ANSWER_S = 6               # seconds to stream a sidebar answer [A]
P_IN, P_OUT = 0.80, 3.20   # mid tier, $ per 1M tokens [A]
CALLS = {"enrichment": (3000, 300), "sidebar": (4000, 250), "proposal": (3500, 200)}
API_READS = 3              # booking, fare rules, case history per fetch [A]
API_LIMIT = 20             # legacy booking API, requests a second [A]
SAVED_MIN = 1.5            # handle time saved where AI is used, minutes [A]
AGENT_HOUR = 28            # loaded cost of an agent hour, $ [A]


def cost(kind):
    i, o = CALLS[kind]
    return (i * P_IN + o * P_OUT) / 1e6


def daily(x=1, used=OPEN):
    c = CONTACTS * x
    n = {"enrichment": c, "sidebar": c * used * QUESTIONS,
         "proposal": c * CHANGE * used}
    dollars = {k: v * cost(k) for k, v in n.items()}
    side_s = n["sidebar"] / (DAY_H * 3600)
    reads = (c + c * used) * API_READS
    reads_peak = reads / (DAY_H * 3600) * PEAK
    hours = c * used * SAVED_MIN / 60
    return n, dollars, side_s, reads, reads_peak, hours


def main():
    n, d, side_s, reads, rpk, hours = daily()
    print("1. Load and cost at 600 agents [D]")
    for k in CALLS:
        print(f"   {k:<11} {n[k]:>8,.0f} calls  ${cost(k):.4f} each  ${d[k]:>6.2f} a day")
    total = sum(d.values())
    print(f"   total model cost ${total:,.2f} a day, ${total * 30:,.0f} a month")
    print(f"   sidebar calls {side_s:.2f}/s average, {side_s * PEAK:.1f}/s at peak,"
          f" {side_s * PEAK * ANSWER_S:.1f} answers streaming at once")
    print(f"   legacy API reads {reads:,.0f} a day, {rpk:.1f}/s at peak (limit {API_LIMIT}/s)")
    print(f"   agent time saved {hours:,.1f} hours a day = ${hours * AGENT_HOUR:,.0f}"
          f" against ${total:,.0f} of model cost")
    print()
    print("2. Three ways in [D]")
    print("   design             contacts used  hours saved/day  value/day  legacy change")
    for name, use, change in (("separate portal", 0.04, "none"),
                              ("browser extension", 0.35, "none, reads the page"),
                              ("console widget", 0.70, "one widget slot")):
        h = CONTACTS * use * SAVED_MIN / 60
        print(f"   {name:<18} {use:>12.0%} {h:>13.1f} {h * AGENT_HOUR:>10,.0f}  {change}")
    print()
    print("3. Scaling [D]")
    print("   x    agents  sidebar/s peak  API reads/s peak  model $/day  over API limit")
    for x in (1, 3, 10):
        n, d, s, r, rp, h = daily(x)
        print(f"   {x:<4} {AGENTS * x:>6,} {s * PEAK:>15.1f} {rp:>17.1f}"
              f" {sum(d.values()):>12,.0f}  {'yes' if rp > API_LIMIT else 'no'}")
    print()
    print("4. Sensitivity: agent hours saved a day [D]")
    print("   minutes saved   30% use   60% use   90% use")
    for m in (0.5, 1.0, 1.5, 2.0):
        row = [CONTACTS * u * m / 60 for u in (0.3, 0.6, 0.9)]
        print(f"   {m:>13} " + "".join(f"{v:>10.1f}" for v in row))


if __name__ == "__main__":
    main()
