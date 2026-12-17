"""Scenario 04 debugging exercise (seeded simulation, all figures [S]).
Tuesday the chart renderer moved from 1.4 to 2.0. Version 2.0 changed one default: when a spec
says nothing about the y-axis, bars no longer start at zero if the values sit far from zero.
The lint checked the spec as the model wrote it, so it passed. 1,000 seeded chart specs."""
import random

def resolve(spec, version):
    """What the renderer will actually draw: the spec with the renderer's defaults filled in."""
    r = dict(spec)
    if "y_zero" not in r:
        lo, hi = min(r["values"]), max(r["values"])
        if version == "1.4":
            r["y_zero"] = r["mark"] in ("bar", "area")
        else:                                        # 2.0: "auto" zero
            r["y_zero"] = r["mark"] in ("bar", "area") and lo < 0.5 * hi
    r["y_min"] = 0 if r["y_zero"] else min(r["values"])
    return r

def lint(spec):
    if spec["mark"] in ("bar", "area") and spec.get("y_zero") is False:
        return "bar/area axis must include zero"
    return None

def lie_factor(r):
    """Visual change between smallest and largest bar over the change in the data (Tufte)."""
    lo, hi = min(r["values"]), max(r["values"])
    base = r["y_min"] - 0.02 * (hi - r["y_min"]) if not r["y_zero"] else 0
    data = hi / lo - 1
    return ((hi - base) / (lo - base) - 1) / data if data else 1.0

rng = random.Random(48)
specs = []
for i in range(1000):
    mark = rng.choices(["bar", "line", "area"], [55, 35, 10])[0]
    narrow = rng.random() < 0.40                      # values within a few % of each other
    v = [round(100 * (1 + (rng.uniform(-0.03, 0.03) if narrow else rng.uniform(-0.6, 0.6))), 1)
         for _ in range(6)]
    s = {"id": f"c{i:04d}", "mark": mark, "values": v}
    z = rng.random()
    if z < 0.10: s["y_zero"] = True
    elif z < 0.15: s["y_zero"] = False
    specs.append(s)

def run(version, lint_resolved):
    caught = drawn = 0
    example = None
    for s in specs:
        r = resolve(s, version)
        if lint(r if lint_resolved else s):
            caught += 1; continue
        if r["mark"] in ("bar", "area") and not r["y_zero"]:
            drawn += 1
            if example is None:
                example = (s, r)
    return caught, drawn, example

for title, ver, res in (("renderer 1.4, lint on the spec as written", "1.4", False),
                        ("renderer 2.0, lint on the spec as written", "2.0", False),
                        ("renderer 2.0, lint on the resolved spec (fix)", "2.0", True)):
    caught, drawn, ex = run(ver, res)
    print(f"== {title}")
    print(f"   lint stopped {caught}; misleading bar/area charts shown {drawn} of 1,000")
    if ex and ver == "2.0" and not res:
        s, r = ex
        print(f"   example {s['id']}: model spec {{mark: {s['mark']}, values: {s['values']}}}")
        print(f"   resolved by 2.0: y_zero={r['y_zero']}, y axis from {r['y_min']}")
        print(f"   data change {max(s['values']) / min(s['values']) - 1:.1%}, "
              f"lie factor {lie_factor(r):.0f} (1 is honest)")
