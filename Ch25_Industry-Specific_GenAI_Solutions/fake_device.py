"""In-memory stand-in for the push tool and one branch switch. It
keeps the running config, remembers every change id it has applied,
and can be scripted to fail the way real pushes fail."""
from guards import Transient
from netcfg import parse, config_hash

class FakeDevice:
    def __init__(self, name, running):
        self.name, self.running = name, running
        self.applied = {}            # change id -> hash after it
        self.faults = []             # scripted, used one per push
        self.pushes = 0              # pushes that changed the config
        self.reachable = True

    def get(self):
        return self.running, config_hash(parse(self.running))

    def push(self, change_id, new_text):
        """Replace the config. A change id seen before returns the
        first result and changes nothing (idempotent)."""
        fault = self.faults.pop(0) if self.faults else None
        if fault == "503":
            raise Transient("push tool HTTP 503")
        if change_id in self.applied:
            return self.applied[change_id]
        self.running = new_text
        self.pushes += 1
        self.reachable = True        # a good config answers again
        h = config_hash(parse(new_text))
        self.applied[change_id] = h
        if fault == "lost_reply":    # applied, but the reply is lost
            raise Transient("push tool: no answer in 30 s")
        if fault == "uplink_flap":
            self.reachable = False
        return h

    def ping_mgmt(self):
        return self.reachable
