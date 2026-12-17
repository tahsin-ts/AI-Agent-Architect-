# Q4: the production click - only what changed from agent.py.
from agent import click_mark

def drawn_on(tool, label, wait_ms=1000, step=100):
    """Read a toggle's state from the screen, after the redraw."""
    for _ in range(wait_ms // step + 1):
        if tool.s.due is None:                 # app has redrawn
            break
        tool.s.tick(step)
    tool.screenshot()
    return label in tool.s.shown

def ensure(tool, model, label, on=True):
    """Leave the target in the wanted state; never toggle twice."""
    if drawn_on(tool, label) == on:
        return "already", 0
    origin = (tool.s.ox, tool.s.oy)
    x, y = tool.to_logical(*model.point(tool, label))
    if (tool.s.ox, tool.s.oy) != origin:       # window moved
        tool.screenshot()
        x, y = tool.to_logical(*model.point(tool, label))
    under = tool.s.hit(x, y)                  # OS hit test first
    if under and under[0] == label:
        tool.s.press(x, y); how = "point"
    else:
        click_mark(tool, model, label); how = "mark"
    if drawn_on(tool, label) != on:
        return "unconfirmed", 1               # stop, do not retry
    return how, 1
