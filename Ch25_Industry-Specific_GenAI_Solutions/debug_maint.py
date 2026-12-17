"""Scenario 04 debugging exercise: a seeded simulation of Plant 6's edge
node over ten days. The nightly sync starts failing on day 3 (an expired
certificate); pump P-6-114 is overhauled from revision B to D on day 5.
health v1 checks only that the service answers. health v2 has the cloud
monitor page when the edge's last good sync is over 26 hours old, and the
edge itself withholds spec values (torques, clearances) while its data is
that old. Counts are [S]."""
import random

def simulate(health, seed=6):
    rng = random.Random(seed)
    cloud_rev = edge_rev = "B"; last_sync = 2; renewed = None
    rows = []
    for day in range(1, 11):
        sync_ok = day < 3 or (renewed is not None and day >= renewed)
        if day == 5: cloud_rev = "D"                  # overhaul recorded in the CMMS
        if sync_ok: edge_rev, last_sync = cloud_rev, day
        age = (day - last_sync) * 24
        status, alert = health(age)
        if alert and renewed is None: renewed = day + 1   # on-call renews the certificate
        asked = rng.randint(4, 9)                     # spec questions on P-6-114
        held = asked if status == "stale" else 0
        wrong = 0 if held else (asked if edge_rev != cloud_rev else 0)
        rows.append((day, "ok" if sync_ok else "FAIL", status, age, cloud_rev, edge_rev,
                     asked, wrong, held, alert or "-"))
    return rows

def health_v1(age):
    return "ok", None                                 # process up, port open

def health_v2(age):
    return ("stale", "PAGE") if age > 26 else ("ok", None)

if __name__ == "__main__":
    for name, h in (("health v1", health_v1), ("health v2", health_v2)):
        print(f"== Plant 6 edge node, {name}")
        W = H = 0
        for d, s, st, age, cr, er, n, w, hd, al in simulate(h):
            W += w; H += hd
            print(f"d{d:<2} sync={s:4} health={st:5} age={age:3}h cmms={cr} edge={er} "
                  f"asked={n} wrong={w} held={hd} alert={al}")
        print(f"    total: wrong-revision answers {W}, spec values held back {H}")
