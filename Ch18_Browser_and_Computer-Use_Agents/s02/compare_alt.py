# Point, zoom and marks on the small targets (icons, check boxes, Edit links), 20 seeds each.
from screen import Screen
from tools import ComputerTool
from mock_vision import MockVision
from agent import click_point, click_mark
from alt_zoom import click_zoom

SMALL = [e[0] for e in Screen("office-1280x800@1x").els if e[1] in ("icon", "check", "link")]
WAYS = [("point, mapped", click_point, 1), ("zoom", click_zoom, 2), ("marks", click_mark, 1)]
print(f"{len(SMALL)} small targets x 20 seeds per display")
print(f"{'display':<24}" + "".join(f"{w:>22}" for w, *_ in WAYS))
for d in ("laptop-1920x1080@1x", "windows-1536x864@1.25x", "macbook-1440x900@2x"):
    cells = []
    for name, fn, calls in WAYS:
        ok = wrong = 0
        for seed in range(20):
            m = MockVision(seed, sd=4.0)
            for label in SMALL:
                tool = ComputerTool(Screen(d)); hit = fn(tool, m, label)
                ok += bool(hit) and hit[0] == label; wrong += len(tool.s.on - {label})
        n = 20 * len(SMALL)
        cells.append(f"{100 * ok / n:5.1f}% ok, {wrong:>3} wrong")
    print(f"{d:<24}" + "".join(f"{c:>22}" for c in cells))
print("model calls per click: point 1, zoom 2, marks 1 (plus drawing marks needs the element list)")
