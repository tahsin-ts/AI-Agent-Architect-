"""Prints the state behind the Q5 dry runs (not a listing)."""
import json
from durable import Durable
from mock_api import MockLLMAPI
from prod_agent import Crash, ProdWorkspace, make_prod

class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t

clock, ws = Clock(), ProdWorkspace()
st = Durable(clock=clock)
st.enqueue("J7", "Book 30 min with Priya friday")
a = make_prod(ws, MockLLMAPI(), st)
orig = st.save_step
def spy(job, step, state, key=None, result=None):
    orig(job, step, state, key, result)
    print(f"save_step step={step} key={key} result_id="
          f"{(result or {}).get('id')} checkpoint={st.load(job)[0]}")
st.save_step = spy
a.crash_at = ("create_event", "after_tool")
print("lease w1:", st.db.execute("SELECT status, owner, lease_until, "
      "tries FROM jobs").fetchone())
try:
    a.run_job("J7", "w1")
except Crash as e:
    print("crash:", e)
print("after crash:", st.db.execute("SELECT status, owner, "
      "lease_until, tries FROM jobs").fetchone(), "idem rows",
      st.db.execute("SELECT COUNT(*) FROM idem").fetchone()[0])
clock.t = 1030
print("w2 lease at t=1030:", st.lease("J7", "w2"))
clock.t = 1061
step, s = st.load("J7")
print("load:", step, [o["tool"] for o in s["obs"]],
      s["obs"][0]["result"])
r = a.run_job("J7", "w2")
print("jobs:", st.db.execute("SELECT status, owner, tries FROM jobs")
      .fetchone(), "checkpoints",
      st.db.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0],
      "idem", st.db.execute("SELECT * FROM idem").fetchall())
print("calendar:", ws.events, "replays", ws.replays)
print("\n".join(a.events))
