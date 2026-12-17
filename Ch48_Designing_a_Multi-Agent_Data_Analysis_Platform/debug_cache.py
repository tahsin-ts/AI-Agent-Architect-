# Step 5.6 debugging exercise: "the South manager saw North's revenue".
# Design A is the cache the team shipped first (key = the question text). Design B is Q5c's key
# (question + scope + data version). Then a seeded day of questions compares three key designs.
import hashlib, random
from mock_api import ModelAPI, FakeClock
from prod_agent import Desk
from questions import EVAL

class DeskA(Desk):                      # the first cache: key = question text only
    def key(self, user, question, version):
        return hashlib.sha256(" ".join(question.lower().split()).encode()).hexdigest()[:8]

class DeskUser(Desk):                   # safe but narrow: key per user
    def key(self, user, question, version):
        return hashlib.sha256(f"{user['id']}|{question}|{version}".encode()).hexdigest()[:8]

Q1 = EVAL["Q1"][0]
NADIA = {"id": "u-nadia", "region": "North"}
SAM = {"id": "u-sam", "region": "South"}

def replay(cls, title):
    print(f"== {title}")
    clock = FakeClock(8 * 3600 + 58 * 60 + 2)
    lines = []
    def log(msg):
        t = int(clock.t); lines.append(f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d} {msg}")
    desk = cls(ModelAPI(), clock=clock, log=log)
    for user, at in ((NADIA, 0), (SAM, 338)):
        clock.t += at
        res = desk.ask(user, Q1)
        first = res["rows"][0]
        log(f"{user['id']}({user['region']}) shown region={first[0]} revenue={first[1]:,.2f} badge={res['badge']}")
    for l in lines: print(l)
    print("audit:", desk.audit.execute(
        "SELECT user_id, scope, attempts, model_calls, cache_hit FROM questions").fetchall())

replay(DeskA, "A. key = question text (shipped Tuesday)")
replay(Desk, "B. key = question + scope + data version (Q5c)")

print("== C. a seeded day: 45 users, 600 questions from the 8-question set")
rng = random.Random(48)
users = [{"id": f"u{i:02d}", "region": r} for i, r in
         enumerate(["North"] * 10 + ["South"] * 10 + ["East"] * 10 + ["West"] * 10 + [None] * 5)]
qs = [q for q, _, _ in EVAL.values()]
day = [(rng.choice(users), rng.choice(qs)) for _ in range(600)]
print(f"{'key design':<34}{'hit rate':>9}{'wrong-scope answers':>21}{'model calls':>13}")
for cls, name in ((DeskA, "question only (A)"), (DeskUser, "user + question + version"),
                  (Desk, "scope + question + version (B)")):
    api = ModelAPI(); desk = cls(api, clock=FakeClock(), log=lambda m: None)
    desk.buckets = {}
    hits = wrong = 0
    for u, q in day:
        desk.buckets.pop(u["id"], None)          # rate limit is not under test here
        res = desk.ask(u, q)
        hits += res["cache_hit"]
        if res["rows"] and u["region"]:
            regions = {r[0] for r in res["rows"] if r[0] in ("North", "South", "East", "West")}
            wrong += bool(regions - {u["region"]})
    print(f"{name:<34}{hits / len(day):>8.1%}{wrong:>21}{api.calls:>13}")
