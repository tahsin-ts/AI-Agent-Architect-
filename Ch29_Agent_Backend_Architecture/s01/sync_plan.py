# The plan as proposed: POST /agent/invoice runs the whole agent
# inside the request and keeps what it knows in process memory.
import json
from mock_model import LIMIT, next_action, run_seconds, seconds
from tools import ToolTimeout, Tools

TIMEOUT = 30.0                     # customers' HTTP clients give up


class SyncPlan:
    name = "Plan as proposed"

    def __init__(self, lost=()):
        self.tools, self.memory = Tools(lost), {}
        self.payments = self.tools.payments

    def submit(self, case, key, raw, now, approved=False):
        """One POST: the agent runs to the end before it answers.
        The Idempotency-Key header is ignored."""
        body = json.loads(raw)
        steps, waited, crash = [], 0.0, case.get("crash")
        while True:
            act = next_action(body, steps)
            if act["action"] == "approve" and approved:
                steps.append(dict(action="approve",
                                  output=dict(decision="approve")))
                continue
            waited += seconds(act["action"], body["invoice"])
            if crash and crash[1] == len(steps) + 1:
                case["crash"] = None         # the process died here
                if crash[0] == "after_tool" and "tool" in act:
                    self.tools.call(act["tool"], None, act["args"])
                return 502, None, waited
            if act["action"] == "approve":
                self.memory[body["invoice"]] = "waiting"
                return 200, {"status": "needs_approval"}, waited
            out = act.get("out")
            if "tool" in act:
                try:
                    out = self.tools.call(act["tool"], None,
                                          act["args"])
                except ToolTimeout:          # paid, reply lost
                    return 502, None, waited
            steps.append(dict(action=act["action"], output=out))
            if act["action"] == "finish":
                self.memory[body["invoice"]] = out["result"]
                break
        if waited > TIMEOUT:                 # done, but nobody heard
            return 504, None, TIMEOUT
        return 200, {"status": "done"}, waited

    def approve(self, case, click, now, by):
        """The client sends the invoice again with approved=true."""
        inv = case["body"]["invoice"]
        if self.memory.get(inv) is None:      # inbox forgot it
            return 404
        if case["decision"] == "reject":
            self.memory[inv] = "rejected"
            return 200
        case["_taps"] = case.get("_taps", 0) + 1
        return self.submit(case, case["key"], case["raw"], now,
                           approved=True)[0]

    def scan(self, case, now):
        pass                                 # no links to open

    def background(self, case, now):
        pass                                 # nothing runs later

    def restart(self, now):
        self.memory.clear()                  # a deploy forgets all

    def outcome(self, case):
        inv = case["body"]["invoice"]
        if inv in self.payments.paid:
            return "paid"
        return self.memory.get(inv)

    def approvals(self, case):
        return case.get("_taps", 0)

    def traced(self, payment):
        return False                         # no record but memory
