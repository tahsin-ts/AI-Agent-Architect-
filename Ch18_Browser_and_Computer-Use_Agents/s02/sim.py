# A week of desk clicks (2,400) on the office's display mix, with the first-month shapes mixed in.
import json, random
from screen import Screen
from tools import ComputerTool
from incidents import MovingModel
from agent import click_point, click_verified
from prod_tools import ensure

DISPLAY_MIX = [("office-1280x800@1x", 30), ("laptop-1920x1080@1x", 25),
               ("windows-1536x864@1.25x", 25), ("macbook-1440x900@2x", 20)]   # [S]
SHAPES = [("normal", 88), ("redraw", 5), ("moves", 4), ("already", 3)]            # [S]
TARGETS = [e[0] for e in Screen("office-1280x800@1x").els if e[1] in ("check", "button", "tab")]
DESIGNS = ["today", "mapped", "verified", "production"]

def pick(rng, mix):
    return rng.choices([a for a, _ in mix], [w for _, w in mix])[0]

def one(design, display, shape, label, seed):
    s = Screen(display, redraw_ms=300 if shape == "redraw" else 0)
    if shape == "already": s.on.add(label); s.shown.add(label)
    change = (lambda sc: sc.move_window(0, 40)) if shape == "moves" else None
    tool = ComputerTool(s, map_coords=(design != "today"))
    model = MovingModel(change, seed=seed)
    if design in ("today", "mapped"): click_point(tool, model, label); how = "point"
    elif design == "verified": how = click_verified(tool, model, label)[1]
    else: how = ensure(tool, model, label)[0]
    s.tick(1000)
    wrong = len(s.on - {label})
    if how == "unconfirmed": return "stopped"
    if wrong: return "wrong element"
    return "correct" if label in s.on else "target not set"

if __name__ == "__main__":
    rng = random.Random(18)
    jobs = [(pick(rng, DISPLAY_MIX), pick(rng, SHAPES), rng.choice(TARGETS), i) for i in range(2400)]
    out = {}
    for d in DESIGNS:
        c = {}
        for disp, shape, label, i in jobs:
            r = one(d, disp, shape, label, i); c[r] = c.get(r, 0) + 1
        out[d] = c
    json.dump(out, open("out/week.json", "w"), indent=1)
    keys = ["correct", "target not set", "wrong element", "stopped"]
    print(f"{'design':<12}" + "".join(f"{k:>16}" for k in keys) + f"{'correct %':>11}")
    for d, c in out.items():
        print(f"{d:<12}" + "".join(f"{c.get(k, 0):>16}" for k in keys) + f"{100 * c.get('correct', 0) / 2400:>10.1f}%")
