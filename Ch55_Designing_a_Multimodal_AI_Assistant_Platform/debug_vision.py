"""Scenario 04 debugging exercise: curve readings that passed the region check and were still wrong.

A seeded simulation of one week of vision-path questions about fan and pump curves [S]. Each record has the
page image width the vision model received, the value it read and the value a technical writer read.
Release 1 renders pages through the preview cache (612 px wide for half the manuals); release 2 renders
every vision page at 200 dpi (1,700 px) and refuses images narrower than 1,200 px.
Run: python3 debug_vision.py   (output saved to out/debug_vision.txt)
"""
import random

TOL = 0.03            # a reading within 3% of the writer's value counts as correct [A]


def reading_error(width, rng):
    """Relative reading error: small pages blur the grid lines and axis labels [A]."""
    if width >= 1200:
        return rng.gauss(0, 0.012)
    return rng.gauss(0.0, 0.07) + rng.choice((-1, 1)) * 0.03 * (rng.random() < 0.5)


def week(release, seed=7):
    rng = random.Random(seed)
    rows = []
    for i in range(1200):
        manual = rng.choice(["AH-200", "AH-300", "CP-40", "CP-60", "RT-10", "RT-12"])
        cached = manual in ("AH-300", "CP-60", "RT-12")       # these manuals have preview-cache entries
        width = 612 if (cached and release == 1) else 1700
        true = rng.uniform(800, 4000)
        lo, hi = true * rng.uniform(1.05, 1.25), true * rng.uniform(0.75, 0.95)   # captioned points either side
        refused = release == 2 and width < 1200
        read = true * (1 + reading_error(width, rng))
        in_range = hi <= read <= lo
        rows.append(dict(manual=manual, width=width, true=true, read=read, in_range=in_range, refused=refused))
    return rows


def report(rows, title):
    print(f"== {title}")
    shown = [r for r in rows if r["in_range"] and not r["refused"]]
    wrong = [r for r in shown if abs(r["read"] / r["true"] - 1) > TOL]
    print(f"questions {len(rows)}; passed the region check {len(shown)}; "
          f"wrong by more than {TOL:.0%} {len(wrong)} ({len(wrong)/max(1,len(shown)):.1%})")
    for w in sorted({r["width"] for r in rows}):
        s = [r for r in shown if r["width"] == w]
        bad = [r for r in s if abs(r["read"] / r["true"] - 1) > TOL]
        print(f"  image width {w:>5} px: shown {len(s):4d}, wrong {len(bad):4d} ({len(bad)/max(1,len(s)):.1%})")
    return wrong


def main():
    wrong = report(week(1), "release 1, one week of curve questions [S]")
    print("sample of wrong answers (manual, width, writer's value, model's value):")
    for r in wrong[:4]:
        print(f"  {r['manual']:7s} {r['width']:5d} px  writer {r['true']:6.0f}  model {r['read']:6.0f}  "
              f"({r['read']/r['true']-1:+.1%})")
    by_manual = {}
    for r in wrong:
        by_manual[r["manual"]] = by_manual.get(r["manual"], 0) + 1
    print("wrong answers by manual: " + ", ".join(f"{m} {n}" for m, n in sorted(by_manual.items())))
    print()
    report(week(2), "fix: render vision pages at 200 dpi, refuse images under 1,200 px [S]")


if __name__ == "__main__":
    main()
