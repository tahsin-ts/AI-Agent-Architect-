# Scenario 06, Step 4.5 debugging exercise: the on-call moved the prod alias back to v1, but v2 kept answering.
# Simulated fleet: 24 replicas, each caching alias -> adapter for one hour from its own last lookup.
# Run: python3 debug_rollback.py
import random
random.seed(16)
REPLICAS, TTL, RPS = 24, 3600, 2.0                    # [A] replicas, cache seconds, requests a second per replica
REG = {"behaviour@prod": "sha:v2"}

class Replica:
    def __init__(self, i, mode):
        self.mode = mode; self.alias_cache = {}; self.loaded = {"sha:v1", "sha:v2"}
        self.t0 = -random.uniform(0, TTL)             # each replica last looked the alias up at a random time
        self.alias_cache["behaviour@prod"] = ("sha:v2", self.t0)
    def resolve(self, now):
        if self.mode == "buggy":                      # cache by ALIAS for an hour
            h, t = self.alias_cache["behaviour@prod"]
            if now - t >= TTL:
                h = REG["behaviour@prod"]; self.alias_cache["behaviour@prod"] = (h, now)
            return h
        return REG["behaviour@prod"]                  # fixed: resolve alias every request (a 1 ms lookup);
                                                      # only adapter WEIGHTS are cached, keyed by hash
def run(mode):
    fleet = [Replica(i, mode) for i in range(REPLICAS)]
    REG["behaviour@prod"] = "sha:v1"                  # rollback at t = 0
    print(f"{mode.upper()}: share of answers still from v2 after the rollback")
    marks = {0, 60, 600, 1200, 1800, 2700, 3590}
    tot = v2 = 0
    for t in range(0, TTL + 10, 10):
        on = sum(r.resolve(t) == "sha:v2" for r in fleet)
        if t < TTL: tot += REPLICAS * RPS * 10; v2 += on * RPS * 10
        if t in marks or t == TTL:
            print(f"  t = {t:>5} s   replicas on v2 {on:>2} of {REPLICAS}   share {on / REPLICAS:5.1%}")
    print(f"  answers from v2 in the first hour: {v2:,.0f} of {tot:,.0f} ({v2 / tot:.1%})")
    REG["behaviour@prod"] = "sha:v2"
print("ON-CALL LOG: 14:02 alias behaviour@prod -> sha:v1 (ok); 14:20 complaints still arriving; dashboards show "
      "the alias at v1\n")
run("buggy"); print(); run("fixed")
print("\nCHECK: every response carries the header X-Adapter-Sha; the rollback runbook waits until share of sha:v2 = 0")
