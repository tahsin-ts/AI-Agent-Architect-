"""Scenario 05 worked numbers: links and engineer-weeks for a rewrite,
direct calls and MCP + A2A over the year's roadmap, the load each
protocol carries, scaling to more agents and sensitivity. Inputs are
assumptions for the interview [A]; results are derived [D].
Run: python3 calc_interop.py
"""
CASES = 9000                 # hardware cases a month [A]
WARRANTY, REPLACE = .30, .20 # share needing a review / a replacement [A]
STATUS_CALLS = 1.2           # warranty status checks per case [A]
FIRST = {"A": 26, "B": 6, "C": 9}           # weeks to first release [A]
ROADMAP = [4, 5, 6]          # agents after each new one joins
REWRITE_NEW, PROTO_NEW = 10, 1   # weeks to add an agent: A, C [A]
LINK = 1                     # weeks per direct link [A]
HOP_MS = {"in process": 0, "MCP tool call": 35, "A2A task create": 60}


def links(kind, n):
    return {"A": 0, "B": n * (n - 1) // 2, "C": n}[kind]


def year(kind, link=LINK, new=ROADMAP):
    weeks = FIRST[kind]
    for n in new:
        weeks += {"A": REWRITE_NEW, "B": (n - 1) * link,
                  "C": PROTO_NEW}[kind]
    return weeks


def main():
    print("1. Load a month [D]")
    print(f"   A2A warranty review tasks   {CASES * WARRANTY:>8,.0f}")
    print(f"   MCP warranty status calls   {CASES * STATUS_CALLS:>8,.0f}")
    print(f"   MCP stock lookups           {CASES * REPLACE * 3:>8,.0f}"
          "  (3 warehouses each)")
    peak = CASES * STATUS_CALLS / (30 * 10 * 3600) * 5
    print(f"   MCP calls a second at peak  {peak:>8.2f}  (10 h days, 5x peak)")
    for k, v in HOP_MS.items():
        print(f"   added latency, {k:<16}{v:>6} ms [A]")

    print("\n2. Links and weeks over the roadmap [D]")
    print(f"   {'option':<20}{'links at 3':>11}{'links at 6':>11}"
          f"{'first release':>14}{'year total':>11}")
    for k, name in (("A", "A. rewrite"), ("B", "B. direct calls"),
                    ("C", "C. MCP + A2A")):
        print(f"   {name:<20}{links(k, 3):>11}{links(k, 6):>11}"
              f"{FIRST[k]:>14}{year(k):>11}")
    for i, n in enumerate([3] + ROADMAP):
        yb = FIRST["B"] + sum((m - 1) * LINK for m in ROADMAP[:i])
        yc = FIRST["C"] + PROTO_NEW * i
        print(f"   after agent {n}: B {yb:>3} weeks, C {yc:>3} weeks")

    print("\n3. Scaling the number of agents [D]")
    print(f"   {'agents':<8}{'B links':>9}{'C adapters':>12}"
          f"{'B weeks to add one':>20}{'C weeks to add one':>20}")
    for n in (3, 6, 12, 24):
        print(f"   {n:<8}{links('B', n):>9}{links('C', n):>12}"
              f"{(n - 1) * LINK:>20}{PROTO_NEW:>20}")

    print("\n4. Sensitivity: year total in weeks [D]")
    print(f"   {'weeks per link':<16}{'B':>5}{'C':>5}")
    for lk in (0.5, 1, 2):
        print(f"   {lk:<16}{year('B', lk):>5.0f}{year('C', lk):>5}")
    print(f"   {'new agents':<16}{'B':>5}{'C':>5}")
    for new in ([], [4], [4, 5], [4, 5, 6]):
        print(f"   {len(new):<16}{year('B', new=new):>5}"
              f"{year('C', new=new):>5}")


if __name__ == "__main__":
    main()
