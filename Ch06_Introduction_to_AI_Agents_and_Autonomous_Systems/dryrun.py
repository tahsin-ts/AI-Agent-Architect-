"""Prints the state at each step for the four dry runs in the book.
Every value in the dry-run tables comes from this script's output."""
import json, sqlite3
from mock_api import MockLLMAPI
from llm_client import LLMClient, build_messages
from tools import Workspace
from juno import make_juno
from memory import ConversationMemory, tokens
from store import Store

print("== Q1: one request, a 429 then a cut-off reply")
api = MockLLMAPI(["429", "bad_json"])
real = api.complete
def spy(msgs):
    print(f"   call with {len(msgs)} messages")
    try:
        r = real(msgs)
    except Exception as e:
        print(f"   -> raises {type(e).__name__}: {e}"); raise
    print(f"   -> text {r['text']!r}"); return r
api.complete = spy
waits = []
c = LLMClient(api, sleep=waits.append)
V = {"tools": "- create_task(title: str, due: str)", "context": "",
     "observations": "", "request": "Add a task to send the deck by friday"}
print("   messages built:", len(build_messages(V)))
out = c.generate(V)
for row in c.log:
    print("   log", row)
print("   waits", waits, "-> returns", out)

print("== Q2: Book 30 min with Priya friday")
ws = Workspace()
agent, _ = make_juno(ws, MockLLMAPI())
orig = agent.llm.generate
def gen(v):
    a = orig(v)
    print(f"   obs so far {len(v['observations'].splitlines())} -> action {a}")
    return a
agent.llm.generate = gen
r = agent.handle("Book 30 min with Priya friday")
for x in r["calls"]:
    print("   call", x["tool"], x.get("args"), "->", x.get("result"))
print("   status", r["status"], "steps", r["steps"], "reply", r["reply"])

print("== Q3: the q3_demo chat, context for the follow-up")
from memory import words
mem = ConversationMemory(budget=90, recent=4, k=2)
mem.remember("timezone", "Asia/Dhaka")
mem.add("user", "Book 30 min with Priya friday")
mem.record("Booked Meeting with Priya on friday at 09:00 (event E1).",
           [{"tool": "create_event", "ok": True, "result": {
               "id": "E1", "title": "Meeting with Priya",
               "day": "friday", "start": "09:00"}}])
chat = [("user", "Add a task to send the deck by thursday"),
        ("user", "Add a task to send the deck by  thursday"),
        ("assistant", "Added 'send the deck', due thursday (task T1)."),
        ("user", "Give me a tip for deep work"),
        ("assistant", "Block your top task first, before email."),
        ("user", "What's the weather in Dhaka?"),
        ("assistant", "Dhaka: 27 C, clear."),
        ("user", "Show my open tasks"),
        ("assistant", "You have 1 open: send the deck.")]
for role, text in chat:
    print("   add", repr(text[:30]), "->", mem.add(role, text))
q = "Move the meeting with Priya to 16:00"
qw = words(q)
print("   query words", sorted(qw))
facts = [f"fact: {k} = {v}" for k, v in mem.facts.items()]
print("   facts", facts, [tokens(l) for l in facts])
for t in mem.turns:
    print(f"   turn {t['i']} {t['role']:9} tok={t['tok']:2} shared={sorted(qw & t['words'])} {t['text'][:40]!r}")
for b in (90, 45):
    mem.budget = b
    mem.context(q)
    print("   budget", b, mem.last)

print("== Q4: store the first q4_demo run")
st = Store(":memory:")
ids = (st.model("mock", "mock-llm-1", 3.0, 15.0),
       st.prompt("juno-agent", "1.0", "SYSTEM"))
agent, llm = make_juno(Workspace(), MockLLMAPI(faults=["fenced"]),
                       ConversationMemory())
sid = st.session("tahsin@demo.test")
req = "Book 30 min with Omar monday"
llm.log = []
r = agent.handle(req)
print("   result", r["status"], r["steps"], r["reply"])
print("   log", llm.log)
rid = st.run(sid, req, r, llm.log, *ids)
print("   ids model/prompt/session/run", ids, sid, rid)
for t in ["users", "sessions", "messages", "agent_runs", "tool_calls"]:
    print("  ", t, st.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
print("   messages", st.db.execute("SELECT message_id, seq, role, tokens FROM messages").fetchall())
print("   run", st.db.execute("SELECT run_id, request_id, reply_id, model_id, prompt_id, status,"
      " steps, api_calls, tokens_in, tokens_out, latency_s FROM agent_runs").fetchone())
for row in st.db.execute("SELECT run_id, step, tool, ok FROM tool_calls"):
    print("   tool_call", row)
