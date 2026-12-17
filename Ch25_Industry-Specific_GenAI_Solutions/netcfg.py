"""Q2. Parse a vendor-neutral switch config into stanzas, diff two
configs, and read ACLs. Pure functions: no device, no model."""
import hashlib
import ipaddress as ip

class ConfigError(ValueError):
    """The text is not a config the gate can read."""

def parse(text):
    """{stanza header: [child lines]}; a stanza starts at column 0."""
    cfg, cur = {}, None
    for n, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        if "\t" in raw:
            raise ConfigError(f"line {n}: tab character")
        if raw[0] != " ":
            cur = raw.strip()
            if cur in cfg:
                raise ConfigError(f"line {n}: '{cur}' appears twice")
            cfg[cur] = []
        elif cur is None:
            raise ConfigError(f"line {n}: child line before a stanza")
        else:
            cfg[cur].append(raw.strip())
    return cfg

def diff(old, new):
    """Stanzas added, removed or changed between two parsed configs."""
    out = {}
    for k in sorted(set(old) | set(new)):
        if old.get(k) != new.get(k):
            out[k] = ("added" if k not in old else
                      "removed" if k not in new else "changed")
    return out

def line_diff(old, new, keys):
    """What the reviewer reads: only the changed stanzas, line by
    line, '-' for removed and '+' for added."""
    rows = []
    for k in keys:
        a, b = old.get(k), new.get(k)
        if a is None:
            rows += [f"+ {k}"] + [f"+   {l}" for l in b]
        elif b is None:
            rows += [f"- {k}"] + [f"-   {l}" for l in a]
        else:
            rows.append(f"  {k}")
            rows += [f"-   {l}" for l in a if l not in b]
            rows += [f"+   {l}" for l in b if l not in a]
    return rows

def config_hash(cfg):
    """Fingerprint of a parsed config, used to detect a stale base."""
    text = "\n".join(k + "".join("|" + l for l in v)
                     for k, v in sorted(cfg.items()))
    return hashlib.sha256(text.encode()).hexdigest()[:8]

def _net(t):
    return ip.ip_network("0.0.0.0/0" if t == "any" else t)

def acl_entries(cfg, name):
    """'10 permit tcp SRC DST eq 443' ->
    (10, 'permit', 'tcp', src net, dst net, 443 or None), by seq."""
    out = []
    for line in cfg.get(f"ip access-list {name}", []):
        p = line.split()
        try:
            port = int(p[6]) if len(p) > 6 and p[5] == "eq" else None
            out.append((int(p[0]), p[1], p[2], _net(p[3]),
                        _net(p[4]), port))
        except (IndexError, ValueError) as e:
            raise ConfigError(f"{name}: cannot read '{line}'") from e
    return sorted(out, key=lambda e: e[0])

def covers(a, b):
    """True if entry a matches every packet that entry b matches."""
    return ((a[2] == "ip" or a[2] == b[2])
            and b[3].subnet_of(a[3]) and b[4].subnet_of(a[4])
            and (a[5] is None or a[5] == b[5]))

def first_match(entries, proto, src, dst, port=None):
    """Action and line of the first entry that matches one packet;
    every ACL ends in an implicit deny."""
    s, d = ip.ip_address(src), ip.ip_address(dst)
    for seq, act, pr, sn, dn, pt in entries:
        if ((pr == "ip" or pr == proto) and s in sn and d in dn
                and (pt is None or pt == port)):
            return act, seq
    return "deny", "implicit"
