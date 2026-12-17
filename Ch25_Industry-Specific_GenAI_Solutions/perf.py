"""Step 8: how long the gate takes as configs and ACLs grow. The
shadow check compares each ACL line with every line above it, so it
is quadratic in ACL length; everything else is linear."""
import time
from validate import check

def config(vlans, acl):
    out = ["hostname big-sw"]
    for v in range(vlans):
        out += [f"vlan {v + 100}", f" name V{v}",
                f"interface Vlan{v + 100}",
                f" ip address 10.{v // 250}.{v % 250}.1/24"]
    out.append("ip access-list BIG")
    out += [f" {10 * (i + 1)} permit tcp 10.0.{i % 250}.0/24 "
            f"172.16.{i // 250}.{i % 250}/32 eq 443"
            for i in range(acl)]
    out.append(f" {10 * (acl + 1)} deny ip any any")
    return "\n".join(out) + "\n"

def timed(running, cand, scope, n=3):
    it = {"id": "X", "scope": scope, "tests": []}
    best = min(_once(running, cand, it) for _ in range(n))
    return best * 1000

def _once(running, cand, it):
    t = time.perf_counter()
    check(running, cand, it, {})
    return time.perf_counter() - t

print(f"{'VLANs':>6} {'ACL lines':>9} {'gate ms':>8}")
for vlans, acl in [(50, 50), (200, 50), (800, 50),
                   (50, 200), (50, 800), (50, 3200)]:
    run = config(vlans, acl)
    cand = run.replace(" 10 permit", " 10 permit", 1) + \
        "vlan 999\n name NEW\n"
    cand = cand.replace("deny ip any any", "deny ip any any\n"
                        f" {10 * (acl + 2)} deny tcp any any eq 23")
    ms = timed(run, cand, ["vlan 999", "ip access-list BIG"])
    print(f"{vlans:>6} {acl:>9} {ms:>8.1f}")

# The fix for long ACLs: only test pairs that involve a changed line.
from netcfg import parse, acl_entries, covers

def shadow_changed(old, new):
    """O(k x E) for k changed lines, not O(E^2). Assumes the old ACL
    already passed the gate, so it had no dead lines."""
    was = set(old)
    hot = [i for i, e in enumerate(new) if e not in was]
    dead = set()
    for i in hot:
        if any(covers(a, new[i]) for a in new[:i]):
            dead.add(i)                    # a changed line is dead
        for j in range(i + 1, len(new)):   # ... or makes one dead
            if covers(new[i], new[j]):
                dead.add(j)
    return [new[i][0] for i in sorted(dead)]

def shadow_all(new):
    return [b[0] for j, b in enumerate(new)
            if any(covers(a, b) for a in new[:j])]

print(f"\n{'ACL lines':>9} {'all pairs ms':>13} {'changed only ms':>16}")
for acl in (800, 3200):
    run = config(10, acl)
    cand = run.replace("deny ip any any", "deny ip any any\n"
                       f" {10 * (acl + 2)} deny tcp any any eq 23")
    old = acl_entries(parse(run), "BIG")
    new = acl_entries(parse(cand), "BIG")
    t = time.perf_counter(); a = shadow_all(new)
    t1 = time.perf_counter(); b = shadow_changed(old, new)
    t2 = time.perf_counter()
    assert a == b
    print(f"{acl:>9} {1000 * (t1 - t):>13.1f} {1000 * (t2 - t1):>16.1f}"
          f"   same answer: {a}")
