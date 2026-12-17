"""Branch 47 switch: running config, IPAM records and the engineers'
intents (all synthetic; vendor-neutral syntax)."""
RUNNING = """\
hostname br47-sw1
vlan 10
 name MGMT
vlan 20
 name CORP
vlan 120
 name POS
interface Vlan10
 description management
 ip address 10.47.10.1/24
interface Vlan20
 description corporate users
 ip address 10.47.20.1/24
interface Vlan120
 description POS terminals
 ip address 10.47.120.1/24
 ip access-group POS-IN in
interface Gi1/0/12
 switchport access vlan 120
interface Gi1/0/48
 description uplink
 ip address 10.47.0.2/30
ip access-list POS-IN
 10 permit tcp 10.47.120.0/24 10.200.5.0/24 eq 443
 20 deny ip any any
ip route 0.0.0.0/0 10.47.0.1
"""
IPAM = {"interface Vlan10": "10.47.10.0/24",
        "interface Vlan20": "10.47.20.0/24",
        "interface Vlan120": "10.47.120.0/24",
        "interface Gi1/0/48": "10.47.0.0/30"}
PORTS = [f"interface Gi1/0/{p}" for p in (20, 21, 22)]

def intent(id_, text, scope, tests=()):
    return {"id": id_, "text": text, "scope": list(scope),
            "tests": list(tests)}

A = intent("A", "Add guest Wi-Fi VLAN 130 on ports 20-22, internet "
           "only, no corporate or POS",
           ["vlan 130", "interface Vlan130", "ip access-list GUEST-IN"]
           + PORTS,
           [("GUEST-IN", "tcp", "10.47.130.9", "10.47.20.5", 445, "deny"),
            ("GUEST-IN", "tcp", "10.47.130.9", "10.47.120.7", 443,
             "deny"),
            ("GUEST-IN", "tcp", "10.47.130.9", "93.184.216.34", 443,
             "permit")])
B = intent("B", "Let POS terminals reach the new payment gateway "
           "10.200.9.0/24 on TCP 443", ["ip access-list POS-IN"],
           [("POS-IN", "tcp", "10.47.120.7", "10.200.9.10", 443,
             "permit"),
            ("POS-IN", "tcp", "10.47.120.7", "10.200.9.10", 22,
             "deny")])
C = intent("C", "Give voice traffic (DSCP EF) priority on uplink "
           "Gi1/0/48", ["policy-map VOICE-PRIO", "interface Gi1/0/48"])
INTENTS = [A, B, C]

# Four more requests, used in Step 5.7 to compare two designs.
P = intent("P", "Move ports 5 and 6 to the POS VLAN 120",
           ["interface Gi1/0/5", "interface Gi1/0/6"])
R = intent("R", "Add a static route to 10.200.9.0/24 via 10.47.0.1",
           ["ip route 10.200.9.0/24 10.47.0.1"])
D = intent("D", "Rate-limit traffic from the POS VLAN 120 to 50 Mbps",
           ["policy-map POS-LIMIT", "interface Vlan120"])
E = intent("E", "Point POS VLAN 120 DHCP at the new server "
           "10.200.1.5", ["interface Vlan120"])
MORE = [P, R, D, E]
