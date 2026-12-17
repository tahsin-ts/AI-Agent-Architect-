"""Q2. A basic agent: pick a registered tool, run it, answer."""
import json, re
from llm_client import LLMError

class Tool:
    def __init__(self, name, fn, params, writes=False, enabled=True):
        self.name, self.fn, self.params = name, fn, params
        self.writes, self.enabled = writes, enabled

    def spec(self):
        args = ", ".join(f"{k}: {t.__name__}"
                         for k, t in self.params.items())
        return f"- {self.name}({args})"

class ToolRegistry:
    def __init__(self):
        self.tools = {}

    def register(self, tool):
        if tool.name in self.tools:
            raise ValueError(f"duplicate tool {tool.name}")
        self.tools[tool.name] = tool

    def describe(self):
        return "\n".join(t.spec() for t in self.tools.values()
                         if t.enabled)

def check_args(tool, args):
    if set(args) != set(tool.params):
        return (f"wrong argument names for {tool.name}: expected "
                f"{sorted(tool.params)}, got {sorted(args)}")
    for k, typ in tool.params.items():
        if not isinstance(args[k], typ):
            return f"argument '{k}' must be {typ.__name__}"
    return None

CLAIM = re.compile(r"\b(added|booked|moved|sent)\b", re.I)

class Agent:
    def __init__(self, llm, registry, memory=None, max_steps=5):
        self.llm, self.reg, self.memory = llm, registry, memory
        self.max_steps = max_steps

    def handle(self, request):
        obs, calls = [], []
        ctx = ""
        if self.memory:
            ctx = self.memory.context(request)
            self.memory.add("user", request)
        for step in range(1, self.max_steps + 1):
            try:
                act = self.llm.generate({
                    "tools": self.reg.describe(), "context": ctx,
                    "observations": "\n".join(map(json.dumps, obs)),
                    "request": request})
            except LLMError:
                return self._end("I can't reach my model right now. "
                                 "Please try again shortly.",
                                 "llm_error", step, calls)
            if act["action"] == "final":
                reply = act["reply"]
                if CLAIM.search(reply) and not any(
                        c["ok"] and self.reg.tools[c["tool"]].writes
                        for c in calls):
                    obs.append({"tool": "reply", "ok": False,
                                "error": "claim without a receipt"})
                    continue
                return self._end(reply, "done", step, calls)
            o = self._run(act["tool"], act["args"])
            obs.append(o)
            calls.append(o)
        made = [f"{c['tool']} {c['result'].get('id', '')}"
                for c in calls
                if c["ok"] and self.reg.tools[c["tool"]].writes]
        note = f" Done so far: {', '.join(made)}." if made else ""
        return self._end("I couldn't finish that." + note +
                         " I've saved it for a person to check.",
                         "budget", self.max_steps, calls)

    def _run(self, name, args):
        tool = self.reg.tools.get(name)
        if tool is None or not tool.enabled:
            return {"tool": name, "ok": False,
                    "error": f"unknown or unavailable tool '{name}'"}
        bad = check_args(tool, args)
        if bad:
            return {"tool": name, "ok": False, "error": bad}
        for attempt in (1, 2):        # one retry if it is transient
            try:
                return {"tool": name, "ok": True, "args": args,
                        "result": tool.fn(**args)}
            except Exception as e:
                if not getattr(e, "transient", False) or attempt == 2:
                    return {"tool": name, "ok": False,
                            "args": args, "error": str(e)}

    def _end(self, reply, status, steps, calls):
        if self.memory:
            self.memory.record(reply, calls)
        return {"reply": reply, "status": status, "steps": steps,
                "calls": calls}
