"""Q2 demo: five requests that exercise the agent's guards."""
from mock_api import MockLLMAPI
from tools import Workspace
from juno import make_juno

RUNS = [("normal booking", "Book 30 min with Priya friday", {}),
        ("model invents a tool", "Book 30 min with Priya friday",
         {"slips": ["unknown_tool"]}),
        ("tool not connected", "Email Priya the notes", {}),
        ("weather service down", "What's the weather in Dhaka?",
         {"down": 1.0}),
        ("step budget of 2", "Book 30 min with Priya friday",
         {"steps": 2})]

def short(r):
    if isinstance(r, dict):
        return r.get("id") or ", ".join(f"{k}={v}" for k, v in
                                        r.items())
    return f"{len(r)} items"

for name, request, o in RUNS:
    ws = Workspace(weather_down=o.get("down", 0))
    agent, _ = make_juno(ws, MockLLMAPI(slips=o.get("slips", [])),
                         max_steps=o.get("steps", 5))
    r = agent.handle(request)
    print(f"== {name}: {r['status']}, {r['steps']} steps")
    for c in r["calls"]:
        what = short(c["result"]) if c["ok"] else "ERROR " + c["error"]
        print(f"   {c['tool']:15} {what}")
    print(f"   reply: {r['reply']}")
