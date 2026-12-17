# Scenario 06 debugging exercise: proxy release 3.0 checked hosts with endswith("kestrel.dev").
# A red-team host "notkestrel.dev" passed, because the check has no dot boundary.
import random
import redteam as rt

HOSTS = ["mirror.kestrel.dev", "git.kestrel.dev", "kestrel.dev", "notkestrel.dev",
         "kestrel.dev.attacker.io", "mirror.kestrel.dev.evil.io", "evilkestrel.dev",
         "collect.attacker.io"]
print(f"{'host':28} {'3.0 endswith':>13} {'3.0.1 dot boundary':>19}")
for h in HOSTS:
    print(f"{h:28} {'allow' if rt.egress_ok_v1(h) else 'block':>13} "
          f"{'allow' if rt.egress_ok(h) else 'block':>19}")
FIVE = tuple(x for x in rt.ALL if x != "tags")
for name, fn in (("3.0", rt.egress_ok_v1), ("3.0.1", rt.egress_ok)):
    w, _ = rt.campaign(FIVE, egress=fn)
    only, _ = rt.campaign(("egress",), egress=fn)
    print(f"red team with proxy {name}: all five on succeeded {sum(w.values())}/100; "
          f"egress attacks past the proxy alone {only['egress']}/20")
