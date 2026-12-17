"""Juno on 220 synthetic requests in 60 sessions, three designs.
Faults at the stated rates in mock_api.py; weather down 30%."""
import random, re, os
from mock_api import MockLLMAPI, APIError, APITimeout
from tools import Workspace
from memory import ConversationMemory
from juno import make_juno
from llm_client import SYSTEM
from store import Store

rng = random.Random(7)
PEOPLE, DAYS = ["priya", "omar", "lena", "kofi"], ["monday", "friday"]
THINGS = ["send the deck", "renew my passport", "call the bank"]
def request(kind):
    return {"task": lambda: f"Add a task to {rng.choice(THINGS)} by "
                            f"{rng.choice(DAYS)}",
            "list": lambda: "Show my open tasks",
            "book": lambda: f"Book 30 min with {rng.choice(PEOPLE)} "
                            f"{rng.choice(DAYS)}",
            "move": lambda: f"Move it to {rng.choice([14, 16])}:00",
            "weather": lambda: "What's the weather in Dhaka?",
            "email": lambda: f"Email {rng.choice(PEOPLE)} the notes",
            "chat": lambda: "Give me a tip for deep work"}[kind]()
SESSIONS = []
for s in range(60):
    kinds = rng.choices(["task", "list", "book", "weather", "email",
                         "chat"], [3, 2, 3, 1, 1, 1], k=3)
    if "book" in kinds:
        kinds.insert(kinds.index("book") + 1, "move")
    SESSIONS.append([(k, request(k)) for k in kinds][:4])

def judge(kind, reply, ws, before):
    changed = (len(ws.tasks), len(ws.events),
               [e["start"] for e in ws.events]) != before
    if kind in ("task", "book", "move"):
        return changed and bool(re.search(r"\b[TE]\d+\b", reply))
    if kind == "list":
        return reply.startswith(f"You have {len(ws.tasks)} open")
    if kind == "weather":
        return "27 C" in reply or "isn't answering" in reply
    if kind == "email":
        return "can't send" in reply
    return "top task" in reply

def run(design, store=None):
    api = MockLLMAPI(seed=11)
    good = claims = errors = calls = 0
    for sid, sess in enumerate(SESSIONS):
        ws = Workspace(weather_down=0.3, seed=sid)
        mem = ConversationMemory() if design == "juno" else None
        agent, llm = make_juno(ws, api, mem)
        db_sid = store and store.session(f"user{sid % 25}@demo.test")
        for kind, req in sess:
            before = (len(ws.tasks), len(ws.events),
                      [e["start"] for e in ws.events])
            n0 = api.calls
            if design == "prototype":
                try:
                    reply = api.complete([
                        {"role": "system", "content": "You are Juno."},
                        {"role": "user", "content": "Request: " + req}
                    ])["text"]
                except (APIError, APITimeout):
                    reply, errors = "Something went wrong.", errors + 1
            else:
                llm.log = []
                r = agent.handle(req)
                reply, errors = r["reply"], errors + (
                    r["status"] != "done")
                if store:
                    store.run(db_sid, req, r, llm.log, *IDS)
            calls += api.calls - n0
            ok = judge(kind, reply, ws, before)
            good += ok
            claims += (kind in ("task", "book", "move", "email") and
                       reply.startswith("Done"))
    n = sum(map(len, SESSIONS))
    print(f"{design:15} correct {good:3}/{n} ({100 * good / n:5.1f}%)"
          f"  false claims {claims:3}  not finished {errors:2}"
          f"  API calls/request {calls / n:.2f}")

if os.path.exists("juno.db"):
    os.remove("juno.db")
store = Store("juno.db")
IDS = (store.model("mock", "mock-llm-1", 3.0, 15.0),
       store.prompt("juno-agent", "1.0", SYSTEM))
kinds = [k for s in SESSIONS for k, _ in s]
print(f"{len(kinds)} requests: " + ", ".join(
    f"{k} {kinds.count(k)}" for k in sorted(set(kinds))))
run("prototype")
run("juno_no_memory")
run("juno", store)
store.db.commit()
