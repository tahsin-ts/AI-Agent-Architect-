"""Step 5.7 alternative: golden templates. The model only picks a
template and fills its slots (one call); the config text itself comes
from code that network engineers wrote and reviewed."""
from netcfg import parse

def dump(cfg):
    return "".join(k + "\n" + "".join(f" {l}\n" for l in v)
                   for k, v in cfg.items())

def segment(cfg, vlan, name, gw, ports, deny):
    acl = f"{name}-IN"
    cfg[f"vlan {vlan}"] = [f"name {name}"]
    cfg[f"interface Vlan{vlan}"] = [f"description {name.lower()}",
                                    f"ip address {gw}",
                                    f"ip access-group {acl} in"]
    net = gw.rsplit(".", 1)[0] + ".0/" + gw.split("/")[1]
    rules = [f"deny ip any {d}" for d in deny]
    rules += [f"permit ip {net} any", "deny ip any any"]
    cfg[f"ip access-list {acl}"] = [f"{10 * (i + 1)} {r}"
                                    for i, r in enumerate(rules)]
    for p in ports:
        cfg[f"interface Gi1/0/{p}"] = [f"switchport access vlan {vlan}"]

def acl_permit(cfg, acl, proto, src, dst, port):
    lines = cfg[f"ip access-list {acl}"]
    last = int(lines[-1].split()[0])          # the final deny
    lines.insert(-1, f"{last - 5} permit {proto} {src} {dst} eq {port}")

def uplink_qos(cfg, iface, dscp, percent, name):
    pm = f"{name}-PRIO"
    cfg[f"policy-map {pm}"] = [f"class dscp-{dscp} priority percent "
                               f"{percent}"]
    cfg[f"interface {iface}"].append(f"service-policy output {pm}")

def port_vlan(cfg, ports, vlan):
    for p in ports:
        cfg[f"interface Gi1/0/{p}"] = [f"switchport access vlan {vlan}"]

def static_route(cfg, prefix, via):
    cfg[f"ip route {prefix} {via}"] = []

TEMPLATES = {"segment": segment, "acl_permit": acl_permit,
             "uplink_qos": uplink_qos, "port_vlan": port_vlan,
             "static_route": static_route}

def render(running, choice):
    """choice = (template name, slots) from the model; the result
    still goes through the same gate as an LLM-written config."""
    name, slots = choice
    if name not in TEMPLATES:
        raise KeyError(f"no template '{name}'")
    cfg = parse(running)
    TEMPLATES[name](cfg, **slots)
    return dump(cfg)

class MockSlotModel:
    """MOCK: one call per intent, returns (template, slots) or None
    when no template fits the request."""
    ANSWERS = {
        "A": ("segment", dict(vlan=130, name="GUEST",
              gw="10.47.130.1/24", ports=[20, 21, 22],
              deny=["10.47.20.0/24", "10.47.120.0/24",
                    "10.47.10.0/24"])),
        "B": ("acl_permit", dict(acl="POS-IN", proto="tcp",
              src="10.47.120.0/24", dst="10.200.9.0/24", port=443)),
        "C": ("uplink_qos", dict(iface="Gi1/0/48", dscp="ef",
              percent=20, name="VOICE")),
        "P": ("port_vlan", dict(ports=[5, 6], vlan=120)),
        "R": ("static_route", dict(prefix="10.200.9.0/24",
              via="10.47.0.1")),
    }

    def __init__(self):
        self.calls = 0

    def pick(self, intent):
        self.calls += 1
        return self.ANSWERS.get(intent["id"])
