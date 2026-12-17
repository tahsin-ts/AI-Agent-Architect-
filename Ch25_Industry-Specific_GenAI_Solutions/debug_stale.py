"""Step 5.6 debugging exercise: two approved changes for the same
switch, both generated from the 09:00 snapshot. The old release path
pushes full configs with no base check; the new one compares hashes."""
import random
from netcfg import parse, config_hash, diff
from guards import Retry, Breaker
from release import Release
from fake_device import FakeDevice
from site47 import RUNNING, IPAM, A, B
from mock_model import MockConfigModel
from pipeline import run_intent

def gate(intent, running):
    return run_intent(intent, MockConfigModel(), running, IPAM,
                      log=lambda m: None)["candidate"]

BASE = config_hash(parse(RUNNING))
C1042, C1043 = gate(A, RUNNING), gate(B, RUNNING)

print("== Old path: push the full candidate, check only its own tests")
dev = FakeDevice("br47-sw1", RUNNING)
for at, cid, cand in (("10:02", "C-1042", C1042),
                      ("10:03", "C-1043", C1043)):
    h = dev.push(cid, cand)
    print(f"{at} {cid} pushed, device hash {h}, post-checks passed")
d = diff(parse(C1042), parse(dev.running))
print("11:40 ticket: guest Wi-Fi down at branch 47")
gone = sorted(k for k, v in d.items() if v == "removed")
print(f"      removed since C-1042 ({len(gone)}):")
for i in range(0, len(gone), 3):
    print("        " + ", ".join(gone[i:i + 3]))

print("== New path: lease + base-hash check")
dev = FakeDevice("br47-sw1", RUNNING)
rel = Release(retry=Retry(rng=random.Random(1), sleep=lambda s: None),
              breaker=Breaker(), log=lambda m: print("     ", m))
rel.submit("C-1042", dev.name, "A", BASE, C1042)
rel.submit("C-1043", dev.name, "B", BASE, C1043)
print("C-1042:", rel.release("C-1042", dev, "w1", A["tests"]))
print("C-1043:", rel.release("C-1043", dev, "w2", B["tests"]))
fresh, fresh_hash = dev.get()
rebased = gate(B, fresh)                 # re-gate on today's config
rel.submit("C-1043r", dev.name, "B", fresh_hash, rebased)
print("C-1043r:", rel.release("C-1043r", dev, "w2", B["tests"]))
cfg = parse(dev.running)
print("both kept:", "vlan 130" in cfg,
      "10.200.9.0/24" in "".join(cfg["ip access-list POS-IN"]))
