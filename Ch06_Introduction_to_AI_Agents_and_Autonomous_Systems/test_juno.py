"""20 checks for Q1-Q4. Run: python3 test_juno.py"""
import sqlite3, unittest
from mock_api import MockLLMAPI
from llm_client import (LLMClient, LLMError, SchemaError,
                        build_messages, extract_json, validate)
from tools import Workspace
from memory import ConversationMemory
from juno import make_juno
from store import Store

V = {"tools": "", "context": "", "observations": "",
     "request": "Add a task to call the bank by monday"}
def client(faults):
    return LLMClient(MockLLMAPI(faults), sleep=lambda s: None)
def juno(**kw):
    ws = Workspace(weather_down=kw.pop("down", 0))
    api = MockLLMAPI(slips=kw.pop("slips", []))
    return make_juno(ws, api, **kw)[0], ws

class Q1Client(unittest.TestCase):
    def test_01_missing_variable(self):
        with self.assertRaises(KeyError):
            build_messages({"request": "hi"})
    def test_02_fenced_json(self):
        self.assertEqual(extract_json('```json\n{"a": 1}\n```'),
                         {"a": 1})
    def test_03_schema_rejects_wrong_shape(self):
        with self.assertRaises(SchemaError):
            validate({"action": "final", "reply": 3})
    def test_04_repairs_truncated_json(self):
        c = client(["bad_json"])
        self.assertEqual(c.generate(V)["tool"], "create_task")
        self.assertEqual(len(c.log), 2)
    def test_05_retries_rate_limit(self):
        self.assertEqual(client(["429", "503"]).generate(V)["action"],
                         "tool")
    def test_06_auth_error_not_retried(self):
        c = client(["401"])
        with self.assertRaises(LLMError):
            c.generate(V)
        self.assertEqual(len(c.log), 1)

class Q2Agent(unittest.TestCase):
    def test_07_books_in_three_steps(self):
        a, ws = juno()
        r = a.handle("Book 30 min with Omar friday")
        self.assertEqual((r["status"], r["steps"]), ("done", 3))
        self.assertEqual(len(ws.events), 1)
    def test_08_unknown_tool_is_an_observation(self):
        a, ws = juno(slips=["unknown_tool"])
        r = a.handle("Add a task to call the bank by monday")
        self.assertFalse(r["calls"][0]["ok"])
        self.assertEqual(len(ws.tasks), 1)
    def test_09_bad_arguments_never_run(self):
        a, ws = juno(slips=["missing_arg"])
        r = a.handle("Add a task to call the bank by monday")
        self.assertIn("argument", r["calls"][0]["error"])
        self.assertEqual(len(ws.tasks), 1)
    def test_10_disabled_tool_not_run(self):
        a, _ = juno()
        r = a.handle("Email Omar the notes")
        self.assertIn("can't send", r["reply"])
    def test_11_transient_failure_retried_once(self):
        a, ws = juno(down=0.5)
        ws.rng.seed(1)                 # first call fails, retry works
        r = a.handle("What's the weather in Dhaka?")
        self.assertIn("27 C", r["reply"])
    def test_12_budget_reports_what_was_done(self):
        a, _ = juno(max_steps=2)
        r = a.handle("Book 30 min with Omar friday")
        self.assertEqual(r["status"], "budget")
        self.assertIn("E1", r["reply"])

class Q3Memory(unittest.TestCase):
    def test_13_double_send_kept_once(self):
        m = ConversationMemory()
        self.assertTrue(m.add("user", "Show my open tasks"))
        self.assertFalse(m.add("user", "Show  my open tasks "))
    def test_14_context_fits_budget(self):
        m = ConversationMemory(budget=30)
        for i in range(20):
            m.add("user", f"message number {i} about the project")
        m.context("project")
        self.assertLessEqual(m.last["tokens"], 30)
    def test_15_relevant_old_turn_returns(self):
        m = ConversationMemory(budget=200, recent=2)
        m.add("user", "Priya prefers mornings")
        for i in range(6):
            m.add("user", f"unrelated chat {i}")
        self.assertIn("Priya", m.context("meeting with priya"))
    def test_16_fact_updates_in_place(self):
        m = ConversationMemory()
        m.remember("timezone", "UTC"); m.remember("timezone", "BST")
        self.assertEqual(m.context("x").count("timezone"), 1)
    def test_17_follow_up_resolves_it(self):
        a, ws = juno(memory=ConversationMemory())
        a.handle("Book 30 min with Omar friday")
        a.handle("Move it to 16:00")
        self.assertEqual(ws.events[0]["start"], "16:00")

class Q4Store(unittest.TestCase):
    def setUp(self):
        self.st = Store(":memory:")
        self.ids = (self.st.model("mock", "m", 1, 1),
                    self.st.prompt("p", "1", "t"))
    def test_18_run_writes_all_rows(self):
        a, _ = juno()
        a.llm.log = []
        sid = self.st.session("a@b.c")
        self.st.run(sid, "Book 30 min with Omar friday",
                    a.handle("Book 30 min with Omar friday"),
                    a.llm.log, *self.ids)
        n = self.st.db.execute("SELECT COUNT(*) FROM tool_calls")
        self.assertEqual(n.fetchone()[0], 2)
    def test_19_foreign_keys_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.st.db.execute("INSERT INTO sessions (user_id, "
                               "channel) VALUES (42, 'app')")
    def test_20_same_prompt_version_stored_once(self):
        self.assertEqual(self.st.prompt("p", "1", "t"), self.ids[1])

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(
        __import__(__name__))
    res = unittest.TestResult()
    for case in suite:
        for t in case:
            n = len(res.failures) + len(res.errors)
            t.run(res)
            ok = n == len(res.failures) + len(res.errors)
            name = t._testMethodName[5:].replace("_", " ")
            print(f"{type(t).__name__:9} {name:42} "
                  f"{'ok' if ok else 'FAIL'}")
    bad = len(res.failures) + len(res.errors)
    print(f"{res.testsRun} tests, {res.testsRun - bad} passed")
