"""Alternative to the agent loop: one classify call, then fixed code."""
import re
from tools import ToolError

INTENTS = [("task", r"(?:add a task to|remind me to) (.+) by (\w+)"),
           ("list", r"(?:show my|what's on my)"),
           ("book", r"book (\d+) min with (\w+) (\w+)"),
           ("move", r"move it to (\d+):00"),
           ("weather", r"what's the weather in (\w+)"),
           ("email", r"email (\w+) (.+)")]

def classify(req):
    """MOCK of one model call that returns an intent and its slots."""
    low = req.lower().rstrip("?.")
    for name, pat in INTENTS:
        m = re.match(pat, low)
        if m:
            return name, m.groups()
    return "chat", ()

class Workflow:
    def __init__(self, ws):
        self.ws, self.last_event, self.calls = ws, None, 0

    def handle(self, req):
        intent, slots = classify(req)
        self.calls += 1                    # the only model call
        try:
            return getattr(self, "do_" + intent)(*slots)
        except ToolError as e:
            return f"I couldn't do that: {e}."

    def do_task(self, title, due):
        t = self.ws.create_task(title, due)
        return f"Added '{title}', due {due} (task {t['id']})."

    def do_list(self):
        ts = self.ws.list_tasks("open")
        names = ", ".join(t["title"] for t in ts) or "nothing"
        return f"You have {len(ts)} open: {names}."

    def do_book(self, mins, who, day):
        slot = self.ws.find_free_slot(day, int(mins))
        e = self.ws.create_event(f"Meeting with {who.title()}", day,
                                 slot["start"], int(mins))
        self.last_event = e["id"]
        return (f"Booked {e['title']} on {day} at {e['start']} "
                f"(event {e['id']}).")

    def do_move(self, hour):
        if self.last_event is None:
            return "Which event should I move?"
        e = self.ws.move_event(self.last_event, f"{int(hour):02d}:00")
        return f"Moved event {e['id']} to {e['start']}."

    def do_weather(self, city):
        for _ in range(2):                 # one retry if it times out
            try:
                w = self.ws.get_weather(city.title())
                return f"{w['city']}: {w['temp_c']} C, {w['sky']}."
            except ToolError as e:
                if not e.transient:
                    raise
        return "The weather service isn't answering right now."

    def do_email(self, who, body):
        return (f"I can't send email yet. Here is a draft for "
                f"{who.title()}: {body}.")

    def do_chat(self):
        return "Block your top task first, before email."
