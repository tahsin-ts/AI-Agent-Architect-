"""Scenario 01 debugging exercise (seeded simulation, all figures [S]).
Tuesday's catalog release v42 changed how revenue is defined (net of refunds, from orders_net).
The retrieval index rebuilds only on table changes, so it stays at v41 and keeps offering the
deprecated gross table. Replays the 300-question gold set before and after the fix."""
import random

CATALOG = {41: {"revenue": "orders"}, 42: {"revenue": "orders_net"}}
GOLD = ([("revenue", "total")] * 60 + [("revenue", "subset")] * 30 + [("orders", "total")] * 60
        + [("customers", "total")] * 60 + [("inventory", "total")] * 50 + [("marketing", "total")] * 40)
NET_OVER_GROSS = 1 / 1.06       # [A] refunds are about 6% of gross

def run(index_version, catalog_version, gate, seed=48, trace=()):
    rng = random.Random(seed)
    stats, lines = {}, []
    for i, (topic, kind) in enumerate(GOLD, 1):
        s = stats.setdefault(topic, [0, 0, 0])          # answered right, withheld, shown wrong
        noise = rng.random()
        if noise < 0.03:                                 # [A] other causes: withheld
            s[1] += 1; continue
        if noise < 0.045:                                # [A] other causes: shown wrong
            s[2] += 1; continue
        if topic != "revenue":
            s[0] += 1; continue
        if gate and index_version < catalog_version:     # fix part 2: refuse a stale index
            index_version = catalog_version              # (rebuild on demand, then answer)
        table = CATALOG[index_version]["revenue"]
        want = CATALOG[catalog_version]["revenue"]
        if table == want:
            s[0] += 1; continue
        if kind == "total":                              # reconciled: the validator catches it
            s[1] += 1
            why = f"revenue total x{1 / NET_OVER_GROSS:.2f} != control; withheld after 3 tries"
        else:                                            # a subset is only range-checked
            s[2] += 1
            why = "subset: range checks pass; shown as checked, gross not net"
        if i in trace:
            lines.append(f"q{i:03d} {topic}/{kind} index=v{index_version} catalog=v{catalog_version} "
                         f"retrieved=[{table}, customers]\n       -> {why}")
    return stats, lines

def report(title, stats):
    print(title)
    print(f"  {'topic':<11}{'questions':>10}{'right':>7}{'withheld':>10}{'shown wrong':>13}")
    tot = [0, 0, 0, 0]
    for t, (a, w, x) in stats.items():
        print(f"  {t:<11}{a + w + x:>10}{a:>7}{w:>10}{x:>13}")
        tot = [tot[0] + a + w + x, tot[1] + a, tot[2] + w, tot[3] + x]
    print(f"  {'all':<11}{tot[0]:>10}{tot[1]:>7}{tot[2]:>10}{tot[3]:>13}"
          f"   accuracy {tot[1] / tot[0]:.1%}")

report("== Monday: index v41, catalog v41", run(41, 41, False)[0])
st, lines = run(41, 42, False, trace=(3, 7, 64, 70))
report("== Wednesday: index v41, catalog v42 (rebuild skipped)", st)
print("  traces:")
for l in lines:
    print("   ", l)
report("== Fixed: index rebuilt on every catalog event, version gate on", run(42, 42, True)[0])
