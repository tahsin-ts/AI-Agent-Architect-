"""Agent loop vs fixed workflow on the same 220 requests [S],
then three two-part requests. No API faults, so only design differs."""
import contextlib, io, textwrap
with contextlib.redirect_stdout(io.StringIO()):   # eval.py prints
    from eval import SESSIONS, judge
from mock_api import MockLLMAPI
from tools import Workspace
from memory import ConversationMemory
from juno import make_juno
from workflow import Workflow

def run(design):
    good = calls = n = 0
    for sid, sess in enumerate(SESSIONS):
        ws = Workspace(weather_down=0.3, seed=sid)
        api = MockLLMAPI(seed=None)
        agent, _ = make_juno(ws, api, ConversationMemory())
        wf = Workflow(ws)
        for kind, req in sess:
            before = (len(ws.tasks), len(ws.events),
                      [e["start"] for e in ws.events])
            if design == "agent":
                c0 = api.calls
                reply = agent.handle(req)["reply"]
                calls += api.calls - c0
            else:
                c0 = wf.calls
                reply = wf.handle(req)
                calls += wf.calls - c0
            good += judge(kind, reply, ws, before)
            n += 1
    return good, n, calls

print(f"{'design':10} {'correct':>12} {'calls/req':>10} "
      f"{'est. s/req':>11}")
for d in ("agent", "workflow"):
    g, n, c = run(d)
    print(f"{d:10} {g:>4}/{n} {g / n:6.1%} {c / n:10.2f} "
          f"{c / n * 0.75:11.2f}")
print("est. s/req = calls x 0.75 s per model call [A]")

TWO = [("Book 30 min with omar monday and add a task to send "
        "the deck by monday", lambda ws, r: len(ws.events) == 1
        and len(ws.tasks) == 1),
       ("Add a task to call the bank by friday and show my open "
        "tasks", lambda ws, r: len(ws.tasks) == 1 and "You have" in r),
       ("What's the weather in Dhaka and show my open tasks",
        lambda ws, r: "27 C" in r and "You have" in r)]
print("\nTwo-part requests")
for req, ok in TWO:
    print(textwrap.fill(req, 70))
    for d in ("agent", "workflow"):
        ws, api = Workspace(), MockLLMAPI(seed=None)
        if d == "agent":
            agent, _ = make_juno(ws, api)
            reply, calls = agent.handle(req)["reply"], api.calls
        else:
            wf = Workflow(ws)
            reply, calls = wf.handle(req), wf.calls
        print(f"  {d:8} {'ok  ' if ok(ws, reply) else 'MISS'} "
              f"{calls} calls")
        print(textwrap.fill(reply, 68, initial_indent="    ",
                            subsequent_indent="    "))
