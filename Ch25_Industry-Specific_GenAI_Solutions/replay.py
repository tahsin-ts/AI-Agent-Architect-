"""Step 7: (1) replay the three incidents through the gate; (2) inject
seven kinds of fault into good candidates and count what the gate
stops. A gate is only as good as what it misses, so we look."""
import random
from collections import Counter
from site47 import RUNNING, IPAM, A, B, C, P, R
from mock_model import with_, GUEST_BAD, GUEST_OK, PORTS, VOICE
from templates import MockSlotModel, render
from validate import check

def blocked(cand, intent, sev="ERROR"):
    return [r for r, s, m in check(RUNNING, cand, intent, IPAM)[1]
            if s == sev]

overlap = GUEST_OK.replace("10.47.130.1/24", "10.47.20.129/25")
INCIDENTS = [
    ("Branch 47 subnet overlap", with_(overlap + PORTS), A),
    ("guest ACL opens POS", with_(GUEST_BAD.replace(
        "10.47.20.129/25", "10.47.130.1/24") + PORTS), A),
    ("QoS change cuts management", with_(VOICE, replace={
        " description management": " description mgmt-vlan",
        "ip route 0.0.0.0/0 10.47.0.1\n": "",
        "interface Gi1/0/48\n description uplink\n"
        " ip address 10.47.0.2/30\n": ""}), C)]
print("Incident replay")
for name, cand, it in INCIDENTS:
    rules = sorted(set(blocked(cand, it)))
    print(f"  {name:28} {'BLOCKED' if rules else 'MISSED':8}",
          ", ".join(rules))

slots = MockSlotModel()
GOOD = [(it, render(RUNNING, slots.pick(it))) for it in (A, B, C, P, R)]
FAULTS = {
  "subnet overlaps IPAM": lambda t: t.replace(
      "10.47.130.1/24", "10.47.120.65/26"),
  "edit outside scope": lambda t: t.replace(" name CORP",
                                            " name CORP-OLD"),
  "protected object": lambda t: t.replace(
      "ip route 0.0.0.0/0 10.47.0.1\n", ""),
  "permit any first": lambda t: t.replace(" 10 ",
      " 5 permit ip any any\n 10 ", 1),
  "tab in a line": lambda t: t.replace(" name POS", "\tname POS"),
  "final deny dropped": lambda t: t.replace(
      " 50 deny ip any any\n", ""),
  "right object, wrong VLAN": lambda t: t.replace(
      "access vlan 130", "access vlan 120").replace(
      "access vlan 120\ninterface Gi1/0/6", "access vlan 20\n"
      "interface Gi1/0/6"),
}
rng = random.Random(25)
seen, caught, warned = Counter(), Counter(), Counter()
for _ in range(300):
    it, good = rng.choice(GOOD)
    name = rng.choice(list(FAULTS))
    bad = FAULTS[name](good)
    if bad == good:                 # the fault does not apply here
        continue
    seen[name] += 1
    caught[name] += bool(blocked(bad, it))
    warned[name] += bool(blocked(bad, it, "WARN"))
print("\nFault injection (300 draws; draws where a fault did not apply"
      " are skipped)")
for name in FAULTS:
    s, c = seen[name], caught[name]
    print(f"  {name:26} {c:3}/{s:<3} blocked {100 * c / s:5.1f}%"
          f"  warned {warned[name]}")
s, c = sum(seen.values()), sum(caught.values())
print(f"  {'all':26} {c:3}/{s:<3} blocked {100 * c / s:5.1f}%")
