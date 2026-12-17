"""Q3. The validation gate: deterministic checks between the model's
config and the network, and a risk score. No model is called here."""
import ipaddress as ip
from netcfg import (ConfigError, parse, diff, acl_entries, covers,
                    first_match)

PROTECTED = {"interface Vlan10",              # management path
             "ip route 0.0.0.0/0 10.47.0.1"}
KNOWN = ("hostname", "vlan ", "interface ", "ip access-list ",
         "ip route ", "policy-map ")

def check(running_txt, candidate_txt, intent, ipam):
    """Return (changed stanzas, findings); a finding is
    (rule, 'ERROR' or 'WARN', message)."""
    f = []
    add = lambda rule, sev, msg: f.append((rule, sev, msg))
    run = parse(running_txt)
    try:
        cand = parse(candidate_txt)
    except ConfigError as e:                          # R0 readable
        add("SYNTAX", "ERROR", str(e))
        return {}, f
    changes = diff(run, cand)
    for k in cand:                                    # R1 known types
        if not k.startswith(KNOWN):
            add("SYNTAX", "ERROR", f"unknown stanza '{k}'")
    for k, kind in changes.items():                   # R2, R3
        if k in PROTECTED:
            add("PROTECTED", "ERROR", f"{kind} protected '{k}'")
        elif k not in intent["scope"]:
            add("OUT_OF_SCOPE", "ERROR",
                f"{kind} '{k}' is outside the intent")
    for k in changes:                                 # R4 IPAM
        for line in cand.get(k, []):
            if k.startswith("interface ") and \
                    line.startswith("ip address"):
                net = ip.ip_interface(line.split()[2]).network
                for owner, used in ipam.items():
                    if owner != k and net.overlaps(
                            ip.ip_network(used)):
                        add("IP_CONFLICT", "ERROR",
                            f"{net} overlaps {used} ({owner})")
    for k in changes:                                 # R5 ACL logic
        if k.startswith("ip access-list ") and k in cand:
            acl_findings(cand, k.split()[-1], add)
    for name, proto, src, dst, port, want in intent["tests"]:  # R6
        try:
            got, seq = first_match(acl_entries(cand, name),
                                   proto, src, dst, port)
        except ConfigError as e:
            add("SYNTAX", "ERROR", str(e)); continue
        if got != want:
            add("INTENT", "ERROR", f"{proto} {src}->{dst}:{port} "
                f"is {got} (line {seq}), want {want}")
    return changes, f

def acl_findings(cand, name, add):
    """Dead (shadowed) lines, and an explicit final deny."""
    try:
        e = acl_entries(cand, name)
    except ConfigError as err:
        add("SYNTAX", "ERROR", str(err)); return
    for j, b in enumerate(e):
        for a in e[:j]:
            if covers(a, b):
                add("ACL_SHADOW", "ERROR", f"{name} line {b[0]} "
                    f"never matches (line {a[0]} first)")
                break
    last = e[-1] if e else None
    if not last or (last[1], last[3].prefixlen,
                    last[4].prefixlen) != ("deny", 0, 0):
        add("ACL_FINAL_DENY", "WARN",
            f"{name} does not end with 'deny ip any any'")

WEIGHT = [("vlan ", 1), ("interface Vlan", 1),
          ("interface Gi1/0/48", 4), ("interface Gi", 0.5),
          ("ip access-list ", 2), ("ip route ", 3),
          ("policy-map ", 1), ("hostname", 2)]

def risk(changes):
    """Score the blast radius; the level decides who approves."""
    score = 0
    for k, kind in changes.items():
        w = next(v for p, v in WEIGHT if k.startswith(p))
        edit = kind == "changed" and k.startswith("ip access-list ")
        score += w / 2 if edit else w
    level = "LOW" if score < 4 else "MEDIUM" if score < 8 else "HIGH"
    return score, level
