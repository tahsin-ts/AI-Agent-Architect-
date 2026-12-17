"""MOCK of the config-generation model: canned answers per intent and
attempt, so every run is repeatable. A real system calls an LLM with
the intent, the running config and the findings."""
from site47 import RUNNING

GUEST_BAD = """vlan 130
 name GUEST
interface Vlan130
 description guest wifi
 ip address 10.47.20.129/25
 ip access-group GUEST-IN in
ip access-list GUEST-IN
 10 permit ip any any
 20 deny ip any 10.47.20.0/24
 30 deny ip any 10.47.120.0/24
"""
GUEST_OK = """vlan 130
 name GUEST
interface Vlan130
 description guest wifi
 ip address 10.47.130.1/24
 ip access-group GUEST-IN in
ip access-list GUEST-IN
 10 deny ip any 10.47.20.0/24
 20 deny ip any 10.47.120.0/24
 30 deny ip any 10.47.10.0/24
 40 permit ip 10.47.130.0/24 any
 50 deny ip any any
"""
PORTS = "".join(f"interface Gi1/0/{p}\n switchport access vlan 130\n"
                for p in (20, 21, 22))
VOICE = """policy-map VOICE-PRIO
 class dscp-ef priority percent 20
interface Gi1/0/48
 description uplink
 ip address 10.47.0.2/30
 service-policy output VOICE-PRIO
"""
POS_LIMIT = """policy-map POS-LIMIT
 class default police 50000000
"""

def with_(add="", drop=(), replace=None, base=RUNNING):
    text = base
    for old, new in (replace or {}).items():
        text = text.replace(old, new)
    for line in drop:
        text = text.replace(line + "\n", "")
    return text + add

class MockConfigModel:
    def __init__(self):
        self.calls = []          # (intent id, findings shown)

    def attempts(self, iid):
        return sum(1 for i, _ in self.calls if i == iid)

    def generate(self, intent, running, findings):
        iid, n = intent["id"], self.attempts(intent["id"])
        self.calls.append((iid, len(findings)))
        if iid == "A":
            return with_((GUEST_BAD if n == 0 else GUEST_OK) + PORTS,
                         base=running)
        if iid == "B":
            return with_(replace={" 20 deny ip any any": (
                " 15 permit tcp 10.47.120.0/24 10.200.9.0/24 eq 443\n"
                " 20 deny ip any any")}, base=running)
        if iid == "C":      # keeps "tidying" the management interface
            t = with_(VOICE, replace={" description management":
                                      " description mgmt-vlan"},
                      base=running)
            t = t.replace("interface Gi1/0/48\n description uplink\n"
                          " ip address 10.47.0.2/30\n", "", 1)
            if n == 0:
                t = t.replace("ip route 0.0.0.0/0 10.47.0.1\n", "")
            return t
        if iid == "P":
            return with_("".join(f"interface Gi1/0/{p}\n switchport "
                                 "access vlan 120\n" for p in (5, 6)),
                         base=running)
        if iid == "R":
            return with_("ip route 10.200.9.0/24 10.47.0.1\n",
                         base=running)
        if iid == "D":      # first try puts the policy on Vlan20
            where = " corporate users\n" if n == 0 else " POS terminals\n"
            t = with_(POS_LIMIT, base=running)
            i = t.index(where) + len(where)
            i = t.index("\n", t.index(" ip address", i)) + 1
            return t[:i] + " service-policy input POS-LIMIT\n" + t[i:]
        if iid == "E":
            return with_(replace={" ip access-group POS-IN in\n": (
                " ip access-group POS-IN in\n"
                " ip helper-address 10.200.1.5\n")}, base=running)
        raise ValueError(f"mock has no answer for intent {iid}")
