"""A stand-in for an LLM HTTP API. No real model is called.

It reads the prompt the way a function-calling model would and
answers with one JSON action. Faults are injected from a script
(for demos and tests) or at stated rates (for the evaluation).
"""
import json, random, re

class APIError(Exception):
    def __init__(self, status, msg=""):
        super().__init__(f"HTTP {status} {msg}".strip())
        self.status = status

class APITimeout(Exception):
    pass

RATES = {"timeout": .03, "429": .02, "bad_json": .04,
         "fenced": .05, "wrong_schema": .02}
SLIPS = {"unknown_tool": .02, "missing_arg": .03}

def section(prompt, name):
    m = re.search(name + r":\n(.*?)(?:\n\w+:\n|\nRequest:|$)",
                  prompt, re.S)
    return [] if not m else [l for l in m.group(1).split("\n") if l]

class MockLLMAPI:
    def __init__(self, faults=(), slips=(), seed=None):
        self.faults, self.slips = list(faults), list(slips)
        self.rng = random.Random(seed) if seed is not None else None
        self.calls = 0

    def _draw(self, script, rates):
        if script:
            return script.pop(0)
        if self.rng:
            for kind, p in rates.items():
                if self.rng.random() < p:
                    return kind
        return None

    def complete(self, messages, max_tokens=300):
        self.calls += 1
        repair = "not valid" in messages[-1]["content"]
        fault = None if repair else self._draw(self.faults, RATES)
        if fault == "timeout":
            raise APITimeout("no response in 10 s")
        if fault and fault.isdigit():
            raise APIError(int(fault))
        user = next(m["content"] for m in messages
                    if m["role"] == "user")
        if "JSON" not in messages[0]["content"]:
            text = plain_reply(user)
        else:
            act = decide(user, self._draw(self.slips, SLIPS))
            text = json.dumps(act)
            if fault == "bad_json":
                text = text[: len(text) // 2]
            elif fault == "fenced":
                text = "```json\n" + text + "\n```"
            elif fault == "wrong_schema":
                text = json.dumps({"tool": act.get("tool")})
        tin = sum(len(m["content"]) for m in messages) // 4
        return {"text": text, "tokens_in": tin,
                "tokens_out": len(text) // 4,
                "latency": round(0.5 + len(text) / 400, 2)}

def plain_reply(user):
    """The prototype: one free-text answer, no tools."""
    req = user.split("Request:")[-1].strip().lower()
    if req.startswith(("how", "give me")):
        return "Block your top task first, before email."
    if req.startswith("what's the weather"):
        return "It looks sunny today."
    if req.startswith(("what's on", "show")):
        return "You have three open tasks."
    return "Done! I've taken care of that for you."

def decide(user, slip=None):
    req = user.split("Request:")[-1].strip()
    obs = [json.loads(o) for o in section(user, "Observations")]
    ctx = section(user, "Context")
    last = obs[-1] if obs else None
    if last and not last["ok"] and "tool" in last["error"]:
        slip = None                    # fix the mistake shown
    if last and not last["ok"] and "argument" in last["error"]:
        slip = None
    done = {o["tool"]: o for o in obs if o["ok"]}
    act = plan(req.lower(), req, obs, done, ctx)
    if slip == "unknown_tool" and act["action"] == "tool":
        act = dict(act, tool="add_" + act["tool"].split("_")[-1])
    if slip == "missing_arg" and act["action"] == "tool" \
            and act["args"]:
        act = dict(act, args=dict(list(act["args"].items())[1:]))
    return act

def tool(name, **args):
    return {"action": "tool", "tool": name, "args": args}

def final(text):
    return {"action": "final", "reply": text}

def plan(low, req, obs, done, ctx):
    if " and " not in low:
        return plan_one(low, req, obs, done, ctx)
    first, rest = low.split(" and ", 1)    # "X and Y": X, then Y
    a = plan_one(first, req, obs, done, ctx)
    if a["action"] != "final":
        return a
    b = plan(rest, req, obs, done, ctx)
    if b["action"] != "final":
        return b
    return final(a["reply"] + " " + b["reply"])

def plan_one(low, req, obs, done, ctx):
    m = re.match(r"(?:add a task to|remind me to) (.+) (?:by|on) "
                 r"(\w+)", low)
    if m:
        if "create_task" in done:
            r = done["create_task"]["result"]
            return final(f"Added '{r['title']}', due {r['due']} "
                         f"(task {r['id']}).")
        return tool("create_task", title=m.group(1), due=m.group(2))
    if low.startswith(("what's on my", "show my")):
        if "list_tasks" in done:
            ts = done["list_tasks"]["result"]
            names = ", ".join(t["title"] for t in ts) or "nothing"
            return final(f"You have {len(ts)} open: {names}.")
        return tool("list_tasks", status="open")
    m = re.match(r"book (\d+) min with (\w+) (\w+)", low)
    if m:
        mins, who, day = int(m.group(1)), m.group(2).title(), m.group(3)
        if "create_event" in done:
            e = done["create_event"]["result"]
            return final(f"Booked {e['title']} on {e['day']} at "
                         f"{e['start']} (event {e['id']}).")
        if "find_free_slot" in done:
            s = done["find_free_slot"]["result"]
            return tool("create_event", title=f"Meeting with {who}",
                        day=day, start=s["start"], minutes=mins)
        return tool("find_free_slot", day=day, minutes=mins)
    m = re.match(r"move it to (\d+):00", low)
    if m:
        if "move_event" in done:
            e = done["move_event"]["result"]
            return final(f"Moved event {e['id']} to {e['start']}.")
        ids = re.findall(r"event (E\d+)", " ".join(ctx))
        if not ids:
            return final("Which event should I move?")
        return tool("move_event", event_id=ids[-1],
                    start=f"{int(m.group(1)):02d}:00")
    m = re.match(r"what's the weather in (\w+)", low)
    if m:
        if "get_weather" in done:
            w = done["get_weather"]["result"]
            return final(f"{w['city']}: {w['temp_c']} C, {w['sky']}.")
        if any(o["tool"] == "get_weather" for o in obs):
            return final("The weather service isn't answering, "
                         "so I can't check right now.")
        return tool("get_weather", city=m.group(1).title())
    m = re.match(r"email (\w+) (.+)", low)
    if m:
        last = obs[-1] if obs else {}
        if last.get("tool") == "send_email" and last["ok"]:
            return final(f"Sent to {m.group(1).title()} "
                         f"(message {last['result']['id']}).")
        if "confirmation" in last.get("error", ""):
            return final(f"I've drafted it for {m.group(1).title()}"
                         ". Say yes and I'll send it.")
        if last.get("tool") == "send_email":
            return final("I can't send email yet. Here is a draft "
                         f"for {m.group(1).title()}: {m.group(2)}.")
        return tool("send_email", to=m.group(1), body=m.group(2))
    return final("Block your top task first, before email.")
