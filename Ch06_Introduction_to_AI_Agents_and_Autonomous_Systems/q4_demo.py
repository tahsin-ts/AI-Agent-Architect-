"""Q4 demo: create the schema, store one session, test the rules."""
import os, sqlite3
from mock_api import MockLLMAPI
from tools import Workspace
from memory import ConversationMemory
from juno import make_juno
from llm_client import SYSTEM
from store import Store

if os.path.exists("demo.db"):
    os.remove("demo.db")
st = Store("demo.db")
ids = (st.model("mock", "mock-llm-1", 3.0, 15.0),
       st.prompt("juno-agent", "1.0", SYSTEM))
agent, llm = make_juno(Workspace(), MockLLMAPI(faults=["fenced"]),
                       ConversationMemory())
sid = st.session("tahsin@demo.test")
for req in ["Book 30 min with Omar monday", "Move it to 16:00"]:
    llm.log = []
    st.run(sid, req, agent.handle(req), llm.log, *ids)
for t in ["users", "sessions", "messages", "agent_runs",
          "tool_calls", "models", "prompts"]:
    n = st.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t:11} {n} rows")
for label, sql in [
        ("bad role", "INSERT INTO messages (session_id, seq, role, "
                     "content, tokens) VALUES (1, 9, 'bot', 'x', 1)"),
        ("orphan run", "INSERT INTO tool_calls (run_id, step, tool,"
                       " ok) VALUES (99, 1, 'x', 1)"),
        ("same seq twice", "INSERT INTO messages (session_id, seq, "
                           "role, content, tokens) VALUES "
                           "(1, 1, 'user', 'x', 1)")]:
    try:
        st.db.execute(sql)
        print(f"{label:15} accepted (wrong!)")
    except sqlite3.IntegrityError as e:
        print(f"{label:15} rejected: {e}")
