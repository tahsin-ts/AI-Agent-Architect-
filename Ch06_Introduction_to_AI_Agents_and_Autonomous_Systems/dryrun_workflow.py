"""Prints the state behind the Step 5.7 dry run (not a listing)."""
from tools import Workspace
from workflow import Workflow, classify

ws = Workspace()
wf = Workflow(ws)
for req in ["Book 30 min with omar monday and add a task to send "
            "the deck by monday", "Move it to 16:00"]:
    print("request:", req)
    print("  classify ->", classify(req))
    reply = wf.handle(req)
    print("  reply:", reply)
    print("  last_event:", wf.last_event, "calls:", wf.calls,
          "events:", [(e["id"], e["start"]) for e in ws.events],
          "tasks:", len(ws.tasks))
