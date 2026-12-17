"""The productivity tools Juno may call. In-memory stand-ins for
the task, calendar, weather and mail services."""
import random

class ToolError(Exception):
    def __init__(self, msg, transient=False):
        super().__init__(msg)
        self.transient = transient

class Workspace:
    DAY = range(9, 18)                # working hours 09:00-17:00

    def __init__(self, weather_down=0.0, seed=0):
        self.tasks, self.events = [], []
        self.weather_down = weather_down
        self.rng = random.Random(seed)

    def create_task(self, title, due):
        t = {"id": f"T{len(self.tasks) + 1}", "title": title,
             "due": due, "status": "open"}
        self.tasks.append(t)
        return t

    def list_tasks(self, status):
        return [t for t in self.tasks if t["status"] == status]

    def _busy(self, day, hour):
        return any(e["day"] == day and e["start"] == f"{hour:02d}:00"
                   for e in self.events)

    def find_free_slot(self, day, minutes):
        if minutes > 120:
            raise ToolError("meetings are capped at 120 minutes")
        for h in self.DAY:
            if not self._busy(day, h):
                return {"day": day, "start": f"{h:02d}:00"}
        raise ToolError(f"no free slot on {day}")

    def create_event(self, title, day, start, minutes):
        if self._busy(day, int(start[:2])):
            raise ToolError(f"{day} {start} is already booked")
        e = {"id": f"E{len(self.events) + 1}", "title": title,
             "day": day, "start": start, "minutes": minutes}
        self.events.append(e)
        return e

    def move_event(self, event_id, start):
        e = next((e for e in self.events if e["id"] == event_id),
                 None)
        if e is None:
            raise ToolError(f"no event {event_id}")
        e["start"] = start
        return e

    def get_weather(self, city):
        if self.rng.random() < self.weather_down:
            raise ToolError("weather service timed out",
                            transient=True)
        return {"city": city, "temp_c": 27, "sky": "clear"}

    def send_email(self, to, body):
        raise ToolError("mail is not connected")
