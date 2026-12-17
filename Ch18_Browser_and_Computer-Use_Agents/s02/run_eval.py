# 26 click targets x 4 seeds on four displays; each click on a fresh screen.
from screen import Screen, DISPLAYS
from tools import ComputerTool
from mock_vision import MockVision
from agent import click_point, click_mark, click_verified

TARGETS = [e[0] for e in Screen("office-1280x800@1x").els if e[1] != "text"]
METHODS = {"today: raw point": click_point, "point, mapped": click_point,
           "marks": click_mark, "verified": click_verified}

def trial(display, method, seed):
    model, hits, wrong = MockVision(seed), 0, 0
    for label in TARGETS:
        tool = ComputerTool(Screen(display), map_coords=(method != "today: raw point"))
        r = METHODS[method](tool, model, label)
        hit = r[0] if method == "verified" else r
        hits += bool(hit) and hit[0] == label
        wrong += len(tool.s.on - {label})
    return hits, wrong

if __name__ == "__main__":
    print(f"{'display':<24}{'ratio':>6}" + "".join(f"{m:>22}" for m in METHODS))
    for d in DISPLAYS:
        t = ComputerTool(Screen(d)); t.screenshot(); cells = []
        for m in METHODS:
            h = w = 0
            for seed in range(4):
                a, b = trial(d, m, seed); h += a; w += b
            cells.append(f"{h:>3}/104, {w:>2} wrong")
        print(f"{d:<24}{t.ratio:>6.2f}" + "".join(f"{c:>22}" for c in cells))
    print("ok/104 = target clicked; wrong = another element toggled")
