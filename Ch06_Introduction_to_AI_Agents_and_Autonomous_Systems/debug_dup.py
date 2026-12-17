"""Debugging exercise: Lena's meeting is booked twice after a
worker restart. Runs the same crash under three designs and
prints the worker logs."""
from durable import Durable
from mock_api import MockLLMAPI
from prod_agent import Crash, ProdWorkspace, make_prod

class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t

REQ = "Book 30 min with Priya friday"
DESIGNS = [("A. replay the whole run", None, False),
           ("B. key = hash of tool + args", "args", False),
           ("C. checkpoint + key = job:step", "step", True)]

for name, keys, ckpt in DESIGNS:
    clock, ws = Clock(), ProdWorkspace()
    store = Durable(clock=clock)
    store.enqueue("J7", REQ)
    agent = make_prod(ws, MockLLMAPI(), store, keys=keys,
                      checkpoint=ckpt)
    agent.crash_at = ("create_event", "after_tool")
    print(f"== {name}")
    try:
        agent.run_job("J7", "w1")
    except Crash as e:
        agent.say("J7", 2, f"CRASH {e}")
    clock.t += 61                    # w1's 60 s lease runs out
    r = agent.run_job("J7", "w2")
    for line in agent.events:
        print("  ", line)
    ev = ", ".join(f"{e['id']} {e['start']}" for e in ws.events)
    print(f"   reply: {r['reply']}")
    print(f"   calendar: {ev}; deduped by calendar: {ws.replays}")
