CARRIERS = {                                   # what each portal offers, per action
    "northline":  {"api": {"create", "track", "address"}},
    "bayfreight": {"api": {"track"}, "dom": {"create", "address"}},
    "kestrel":    {"visual": {"track", "create"}},
}
RISK = {"track": "low", "create": "medium", "address": "high"}

def route(carrier, action):
    for path in ("api", "dom", "visual"):      # cheapest checkable path first
        if action in CARRIERS[carrier].get(path, ()):
            if path == "visual" and RISK[action] != "low":
                return "person"                # no screenshot clicks for actions that cost money
            return path
    return "person"

def approval(action, shipment):
    return RISK[action] == "high" and shipment["dispatched"]

def preflight(target_id, topmost_id):
    """The locator matched; check the click will land on it and not on an overlay."""
    return target_id == topmost_id

def read_back(requested, stored):
    return {k: (v, stored.get(k)) for k, v in requested.items() if stored.get(k) != v}

TASKS = [("northline", "address"), ("bayfreight", "create"), ("kestrel", "track"), ("kestrel", "create")]
for c, a in TASKS:
    print(f"{c:10} {a:7} -> {route(c, a):6} risk={RISK[a]}")
print("approval for dispatched address change:", approval("address", {"dispatched": True}))
print("preflight:", preflight("btn-save-address", "modal-upgrade-accept"))
print("read-back:", read_back({"postcode": "LS1 4AP", "line1": "12 Mill St"},
                              {"postcode": "LS1 4AP", "line1": "12 Mill Street"}))
