"""8 checks for the fixed workflow (Step 5.7). python3 test_workflow.py"""
import unittest
from tools import Workspace
from workflow import Workflow, classify

class Flow(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        self.wf = Workflow(self.ws)
    def test_01_classify_slots(self):
        self.assertEqual(classify("Book 30 min with Omar friday"),
                         ("book", ("30", "omar", "friday")))
    def test_02_unknown_goes_to_chat(self):
        self.assertEqual(classify("Cancel my gym plan")[0], "chat")
    def test_03_book_then_move(self):
        self.wf.handle("Book 30 min with Lena monday")
        r = self.wf.handle("Move it to 14:00")
        self.assertEqual(self.ws.events[0]["start"], "14:00")
        self.assertIn("E1", r)
    def test_04_move_without_event_asks(self):
        r = self.wf.handle("Move it to 16:00")
        self.assertEqual(r, "Which event should I move?")
    def test_05_weather_down_twice(self):
        self.ws.weather_down = 1.0
        self.assertIn("isn't answering",
                      self.wf.handle("What's the weather in Dhaka?"))
    def test_06_email_is_draft_only(self):
        self.assertIn("can't send",
                      self.wf.handle("Email Priya the notes"))
    def test_07_tool_error_is_reported(self):
        r = self.wf.handle("Book 180 min with Kofi friday")
        self.assertIn("couldn't", r)
        self.assertEqual(self.ws.events, [])
    def test_08_two_part_does_first_only(self):
        self.wf.handle("Add a task to call the bank by friday and "
                       "show my open tasks")
        self.assertEqual(len(self.ws.tasks), 1)
        self.assertEqual(self.wf.calls, 1)

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(
        __import__(__name__))
    res = unittest.TestResult()
    for case in suite:
        for t in case:
            n = len(res.failures) + len(res.errors)
            t.run(res)
            ok = n == len(res.failures) + len(res.errors)
            name = t._testMethodName[8:].replace("_", " ")
            print(f"{type(t).__name__:10} {t._testMethodName[5:7]} "
                  f"{name:38} {'ok' if ok else 'FAIL'}")
    bad = len(res.failures) + len(res.errors)
    print(f"{res.testsRun} tests, {res.testsRun - bad} passed")
