"""Prints the values behind the Step 5 dry runs (not a listing)."""
import random
from netcfg import parse, diff, acl_entries, covers, first_match
from netcfg import config_hash
from validate import check, risk
from site47 import RUNNING, IPAM, A, B, C
from mock_model import MockConfigModel, with_, GUEST_BAD, PORTS
from pipeline import run_intent
from templates import render, MockSlotModel

print("== Q2 parse + diff on intent B")
run = parse(RUNNING)
print("stanzas:", len(run), "| POS-IN lines:", run["ip access-list POS-IN"])
cand = MockConfigModel().generate(B, RUNNING, [])
d = diff(run, parse(cand)); print("diff:", d)
e = acl_entries(parse(cand), "POS-IN")
for x in e: print("  entry", x[0], x[1], x[2], x[3], x[4], x[5])
print("first_match 10.47.120.7->10.200.9.10:443",
      first_match(e, "tcp", "10.47.120.7", "10.200.9.10", 443))
print("first_match ... :22",
      first_match(e, "tcp", "10.47.120.7", "10.200.9.10", 22))
print("hash run", config_hash(run), "cand", config_hash(parse(cand)))

print("== Q3 check on A attempt 1")
ch, f = check(RUNNING, with_(GUEST_BAD + PORTS), A, IPAM)
print("changes:", ch)
for x in f: print("  ", x)
ge = acl_entries(parse(with_(GUEST_BAD + PORTS)), "GUEST-IN")
print("GUEST-IN entries:", [(x[0], x[1], str(x[4])) for x in ge])
print("risk of good A:", risk({k: "added" for k in ch}))

print("== Q4 intent C")
m = MockConfigModel()
r = run_intent(C, m, RUNNING, IPAM)
print(r["verdict"], r["why"], r["attempts"], "calls", m.calls)

print("== 5.7 template B")
ch = MockSlotModel().pick(B); print(ch)
print(parse(render(RUNNING, ch))["ip access-list POS-IN"])
