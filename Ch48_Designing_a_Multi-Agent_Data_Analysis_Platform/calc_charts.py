"""Scenario 04 worked numbers: spec-first, code-first and a router. [A] assumed, [D] derived."""
DAY = 12_000                                              # [A] charts a day
PATH = {"spec": dict(cover=0.91, render=0.97, defect=0.015, p50=1.1, usd=0.004),
        "code": dict(cover=0.99, render=0.88, defect=0.060, p50=3.6, usd=0.011)}   # [A]
CAUGHT = {"spec": 0.80, "code": 0.50}   # [A] share of defects the checks catch before a user sees it

def blend(spec_share, code_defect=PATH["code"]["defect"]):
    s, c = PATH["spec"], dict(PATH["code"], defect=code_defect)
    w = lambda k: spec_share * s[k] + (1 - spec_share) * c[k]
    shown = (spec_share * s["defect"] * (1 - CAUGHT["spec"])
             + (1 - spec_share) * c["defect"] * (1 - CAUGHT["code"]))
    return dict(render=w("render"), defect=w("defect"), shown=shown, p50=w("p50"), usd=w("usd"))

print("design [D]               draws  first render  defects  shown to users  p50 s   $/chart")
for name, share, cover in (("spec only", 1.0, 0.91), ("code only", 0.0, 0.99),
                           ("router (spec, else code)", 0.91, 0.99)):
    b = blend(share)
    print(f"  {name:<24}{cover:>6.0%}{b['render']:>13.1%}{b['defect']:>9.2%}{b['shown']:>16.2%}"
          f"{b['p50']:>7.2f}{b['usd']:>10.4f}")
print("spec only cannot draw 9% of requests: "
      f"{0.09 * DAY:,.0f} charts a day refused [D]")
print("\nper day at 12,000 charts [D]")
for name, share in (("code only", 0.0), ("router", 0.91)):
    b = blend(share)
    print(f"  {name:<10} defects made {b['defect'] * DAY:>5.0f}, reach users {b['shown'] * DAY:>5.0f}, "
          f"re-renders {(1 - b['render']) * DAY:>6,.0f}, cost ${b['usd'] * DAY:>6,.2f}")

print("\nscaling the router [D]")
print(f"{'x':>4}{'charts/day':>12}{'peak/s':>8}{'code runs/s':>13}{'sandbox busy':>14}{'$/day':>9}")
for x in (1, 10, 100):
    peak = DAY * x / (10 * 3600) * 3                      # [A] 10 busy hours, peak 3x
    code = peak * 0.09
    print(f"{x:>4}{DAY * x:>12,}{peak:>8.2f}{code:>13.3f}{code * 3.6:>14.2f}"
          f"{blend(0.91)['usd'] * DAY * x:>9,.0f}")

print("\nsensitivity: defects reaching users per day, router [D]")
print("  spec coverage   code defects 3%   6%   10%")
for share in (0.80, 0.91, 0.97):
    print(f"  {share:>13.0%}" + "".join(f"{blend(share, d)['shown'] * DAY:>{w}.0f}"
                                         for d, w in ((0.03, 18), (0.06, 5), (0.10, 6))))
