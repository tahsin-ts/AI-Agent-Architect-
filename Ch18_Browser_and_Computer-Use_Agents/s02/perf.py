# Time the tool layer's own work (no model): screenshot+shrink, marks overlay, pixel diff.
import timeit
from screen import Screen
from tools import ComputerTool
from agent import changed
for d in ("office-1280x800@1x", "macbook-1440x900@2x"):
    t = ComputerTool(Screen(d))
    n = 20
    shot = timeit.timeit(t.screenshot, number=n) / n * 1000
    marked = timeit.timeit(t.marked_screenshot, number=n) / n * 1000
    a = t.screenshot(); b = t.screenshot()
    diff = timeit.timeit(lambda: changed(a, b, (64, 137, 16, 16), t.k), number=200) / 200 * 1000
    print(f"{d:<22} screenshot+shrink {shot:6.1f} ms   marked {marked:6.1f} ms   pixel diff {diff:5.2f} ms")
