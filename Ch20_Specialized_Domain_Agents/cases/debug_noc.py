"""Scenario 03 debugging exercise: one seeded day of alarms on a fictional network of 18,000 sites
on 600 transport rings. Version 1 grouped every alarm on a ring into the ring's open incident while
alarms kept arriving within 30 minutes (a sliding window). Version 2 groups by root element: link-down
alarms from 3 or more sites on a ring within 2 minutes share the ring's transport node; every other
fault is its own site's incident, and a ring incident takes only link-down alarms of its own sites.
Run: python3 debug_noc.py > ../out/debug_noc.txt"""
import random
from collections import defaultdict

random.seed(2003)
RINGS, PER = 600, 30
DAY = 24 * 60
GAP = 30                                      # minutes without an alarm before an incident closes
site_ring = {s: s // PER for s in range(RINGS * PER)}
inv_ring = dict(site_ring)                     # the inventory's view; errors added later

faults = []                                   # (id, kind, start, end, sites)
fid = 0
for _ in range(40):                           # fibre cuts: every site behind the cut on one ring
    r = random.randrange(RINGS); n = random.randint(5, PER)
    t = random.uniform(0, DAY - 300); faults.append((fid, "fibre", t, t + random.uniform(30, 180),
                                                    [r * PER + i for i in range(n)])); fid += 1
for _ in range(220):                          # power failures at one site
    s = random.randrange(RINGS * PER); t = random.uniform(0, DAY - 300)
    faults.append((fid, "power", t, t + random.uniform(40, 240), [s])); fid += 1
for _ in range(900):                          # single-element faults (a radio unit, a card)
    s = random.randrange(RINGS * PER); t = random.uniform(0, DAY - 300)
    faults.append((fid, "hw", t, t + random.uniform(10, 120), [s])); fid += 1

ALARM_TYPES = {"fibre": "LINK_DOWN", "power": "MAINS_FAIL", "hw": "RU_FAULT"}
alarms = []                                   # (time, site, type, fault id)
for f, kind, t0, t1, sites in faults:
    for s in sites:
        t = t0 + random.uniform(0, 1.5)
        while t < t1:                         # repeats while the fault lasts, some flapping
            alarms.append((t, s, ALARM_TYPES[kind], f))
            t += random.expovariate(1 / 4)
alarms.sort()

def deduped(al):
    """Layer 1: the same alarm on the same site within 5 minutes is one alarm."""
    last, out = {}, []
    for a in al:
        k = (a[1], a[2])
        if k not in last or a[0] - last[k] > 5:
            out.append(a)
        last[k] = a[0]
    return out

def group_v1(al, ring_of):
    """Version 1: one open incident per ring; any alarm on the ring joins it and extends it (30 minutes)."""
    open_, incidents = {}, []
    for t, s, typ, f in al:
        r = ring_of[s]
        inc = open_.get(r)
        if inc and t - inc["last"] <= GAP:
            inc["alarms"].append((t, s, typ, f)); inc["last"] = t
        else:
            inc = {"key": f"ring {r}", "first": t, "last": t, "alarms": [(t, s, typ, f)]}
            open_[r] = inc; incidents.append(inc)
    return incidents

def group_v2(al, ring_of):
    """Version 2: root element first, then join only alarms the root explains."""
    incidents, ring_inc, site_inc = [], {}, {}
    recent = defaultdict(list)                 # ring -> recent LINK_DOWN (time, site)
    for t, s, typ, f in al:
        r = ring_of[s]
        if typ == "LINK_DOWN":
            recent[r] = [(tt, ss) for tt, ss in recent[r] if t - tt <= 2] + [(t, s)]
            inc = ring_inc.get(r)
            if inc and t - inc["last"] <= GAP:
                inc["alarms"].append((t, s, typ, f)); inc["last"] = t; continue
            if len({ss for _, ss in recent[r]}) >= 3:
                inc = {"key": f"ring {r}", "first": t, "last": t, "alarms": [(t, s, typ, f)]}
                ring_inc[r] = inc; incidents.append(inc)
                # move the waiting site-level link incidents of this ring into the ring incident
                for ss in {ss for _, ss in recent[r]}:
                    si = site_inc.pop((ss, "LINK_DOWN"), None)
                    if si:
                        inc["alarms"] = si["alarms"] + inc["alarms"]; incidents.remove(si)
                continue
        k = (s, typ)
        inc = site_inc.get(k)
        if inc and t - inc["last"] <= GAP:
            inc["alarms"].append((t, s, typ, f)); inc["last"] = t
        else:
            inc = {"key": f"site {s} {typ}", "first": t, "last": t, "alarms": [(t, s, typ, f)]}
            site_inc[k] = inc; incidents.append(inc)
    return incidents

def judge(incidents):
    """A fault is hidden when every one of its alarms sits in an incident that another fault started."""
    owner = {}
    for inc in incidents:
        inc["root_fault"] = inc["alarms"][0][3]
        for a in inc["alarms"]:
            owner.setdefault(a[3], set()).add(inc["root_fault"])
    hidden = [f for f, own in owner.items() if f not in own]
    return hidden

fstart = {f[0]: f for f in faults}
raw = len(alarms); dd = deduped(alarms)
print(f"one simulated day: sites {RINGS * PER:,}, faults {len(faults)} (fibre 40, power 220, hardware 900)")
print(f"raw alarms {raw:,}; after dedupe {len(dd):,}")

inc1 = group_v1(dd, inv_ring)
hid1 = judge(inc1)
print(f"\n== version 1 (ring + sliding 30-minute window): incidents {len(inc1):,}, hidden faults {len(hid1)}")
print("== logs: incidents that absorbed another fault (first five)")
shown = 0
for inc in sorted(inc1, key=lambda i: -len(i["alarms"])):
    other = sorted({a[3] for a in inc["alarms"]} - {inc["root_fault"]})
    if other and shown < 5:
        shown += 1
        rf = fstart[inc["root_fault"]]
        print(f"INC {inc['key']:>9} opened {inc['first'] / 60:05.2f}h root={rf[1]} sites={len(rf[4])} "
              f"open {(inc['last'] - inc['first']):.0f} min alarms {len(inc['alarms'])}")
        for o in other[:2]:
            fo = fstart[o]
            first = min(a[0] for a in inc["alarms"] if a[3] == o)
            print(f"   merged at +{first - inc['first']:.0f} min: {ALARM_TYPES[fo[1]]} from {len(fo[4])} site(s), "
                  f"first site {fo[4][0]} (fault lasted {fo[3] - fo[2]:.0f} min) -> no incident of its own")
mins = [fstart[f][3] - fstart[f][2] for f in hid1]
kinds = defaultdict(int)
for f in hid1:
    kinds[fstart[f][1]] += 1
print(f"hidden faults by kind: {dict(kinds)}; site-minutes down while hidden "
      f"{sum(len(fstart[f][4]) * (fstart[f][3] - fstart[f][2]) for f in hid1):,.0f}")
longest = max(inc1, key=lambda i: i["last"] - i["first"])
print(f"longest incident stayed open {longest['last'] - longest['first']:.0f} min "
      f"(sliding window kept by repeating alarms)")

inc2 = group_v2(dd, inv_ring)
hid2 = judge(inc2)
print(f"\n== version 2 (root element, type check): incidents {len(inc2):,}, hidden faults {len(hid2)}")
for f in hid2:
    fo = fstart[f]
    host = next(i for i in inc2 if any(a[3] == f for a in i["alarms"]))
    print(f"   still hidden: {fo[1]} on {len(fo[4])} site(s), inside {host['key']} "
          f"(started by a {fstart[host['root_fault']][1]} fault on {len(fstart[host['root_fault']][4])} site(s))")

print("\n== inventory errors: share of sites placed on the wrong ring")
print("error  v1 incidents  v1 hidden  v2 incidents  v2 hidden")
for err in (0.0, 0.05, 0.10):
    random.seed(11)
    ring_of = dict(site_ring)
    for s in random.sample(range(RINGS * PER), int(err * RINGS * PER)):
        ring_of[s] = (site_ring[s] + random.randint(1, RINGS - 1)) % RINGS
    a1 = group_v1(dd, ring_of); a2 = group_v2(dd, ring_of)
    print(f"{err:>5.0%} {len(a1):>13,} {len(judge(a1)):>10} {len(a2):>13,} {len(judge(a2)):>10}")
