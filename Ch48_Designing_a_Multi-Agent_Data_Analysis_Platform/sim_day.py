# [S] A seeded Monday for the monitoring numbers in Step 10: 45 users, 600 questions between
# 09:00 and 19:00 (a third of them 09:00-10:00), a 15-minute warehouse brownout at 09:20 and 3% of
# model calls failing once with a 429. Writes out/audit_day.db for queries.sql.
import os, random
from guards import Transient
from mock_api import ModelAPI, FakeClock
from prod_agent import Desk
from scope import run_scoped
from questions import EVAL

rng = random.Random(48)
users = [{"id": f"u{i:02d}", "region": r} for i, r in
         enumerate(["North"] * 10 + ["South"] * 10 + ["East"] * 10 + ["West"] * 10 + [None] * 5)]
qs = [q for q, _, _ in EVAL.values()]
times = sorted([rng.uniform(9, 10) * 3600 for _ in range(200)] +
               [rng.uniform(10, 19) * 3600 for _ in range(400)])
clock = FakeClock()

class ModelAPI429(ModelAPI):
    def generate(self, question, feedback, attempt):
        if rng.random() < 0.03:
            self.calls += 1; self.errors += 1
            raise Transient("HTTP 429")
        return super().generate(question, feedback, attempt)

def run(db, sql):                         # brownout 09:20:00-09:35:00
    if 9 * 3600 + 1200 <= clock.t < 9 * 3600 + 2100:
        raise Transient("503 warehouse busy")
    return run_scoped(db, sql)

path = os.path.join(os.path.dirname(__file__), "out", "audit_day.db")
if os.path.exists(path): os.remove(path)
api = ModelAPI429()
desk = Desk(api, audit_path=path, clock=clock, run=run, rng=rng, log=lambda m: None)
for t in times:
    clock.t = max(clock.t, t)
    u, q = rng.choice(users), rng.choice(qs)
    desk.ask(u, q)
    with desk.audit:
        s = int(clock.t)
        desk.audit.execute("UPDATE questions SET asked_at = ? WHERE id = (SELECT MAX(id) FROM questions)",
                           (f"2026-10-05 {s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}",))
desk.audit.commit()
n = desk.audit.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
print(f"{n} questions written to out/audit_day.db; model calls {api.calls} ({api.errors} failed with 429)")
