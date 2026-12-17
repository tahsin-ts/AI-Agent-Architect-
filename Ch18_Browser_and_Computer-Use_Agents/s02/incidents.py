# The first-month incidents through the verified click (5.3) and the production click (5.5).
from screen import Screen
from tools import ComputerTool
from mock_vision import MockVision
from agent import click_verified
from prod_tools import ensure

class MovingModel(MockVision):
    """Mock model; the window or display changes while it is thinking (after its screenshot)."""
    def __init__(self, change=None, **kw):
        super().__init__(**kw); self.change, self.done = change, False
    def point(self, tool, label):
        p = super().point(tool, label)
        if self.change and not self.done:
            self.change(tool.s); self.done = True
        return p

CASES = [("I1 app redraws 300 ms late", dict(redraw_ms=300), None, False),
         ("I2 window moves 40 pt while model thinks", {}, lambda s: s.move_window(0, 40), False),
         ("I3 row already selected", {}, None, True)]
TARGET = "Select TW-88412"

def run(kw, change, pre, design):
    s = Screen("office-1280x800@1x", **kw)
    if pre: s.on.add(TARGET); s.shown.add(TARGET)
    tool, model = ComputerTool(s), MovingModel(change, seed=2)
    if design == "verified":
        _, how = click_verified(tool, model, TARGET)
    else:
        how, _ = ensure(tool, model, TARGET)
    s.tick(1000)
    others = sorted(s.on - {TARGET})
    return how, TARGET in s.on, others

if __name__ == "__main__":
    print(f"{'incident':<42}{'click':<11}{'how':<20}{'selected':<10}other rows toggled")
    for name, kw, change, pre in CASES:
        for d in ("verified", "production"):
            how, ok, others = run(kw, change, pre, d)
            print(f"{name:<42}{d:<11}{how:<20}{str(ok):<10}{', '.join(others) or '-'}")
