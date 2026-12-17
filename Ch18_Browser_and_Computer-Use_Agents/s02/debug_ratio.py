# 5.6 debugging exercise: release 2.1 of the tool layer took the ratio from the display's
# reported size (logical points) to skip decoding the image. The image service still shrinks
# the real screenshot, so the model's pixels and the tool's k no longer agree on scaled displays.
from screen import Screen, DISPLAYS
from tools import ComputerTool, MAX_W, MAX_H
from mock_vision import MockVision
from agent import click_point

class Release21(ComputerTool):
    def screenshot(self):
        img = super().screenshot()                     # image shrunk by the true ratio
        s = self.s
        self.ratio = max(s.w / MAX_W, s.h / MAX_H, 1.0)  # the bug: logical size
        self.k = s.scale / self.ratio
        return img

def rate(cls, display, labels):
    ok, log = 0, []
    for i, label in enumerate(labels):
        tool, m = cls(Screen(display)), MockVision(i)
        hit = click_point(tool, m, label)
        ok += bool(hit) and hit[0] == label
        if i < 2: log.append(f"    asked {label!r:<20} k={tool.k:.3f} -> {hit[0] if hit else 'nothing'!r}")
    return ok, log

if __name__ == "__main__":
    labels = [e[0] for e in Screen("office-1280x800@1x").els if e[1] in ("button", "tab")]
    for cls, name in ((Release21, "release 2.1: k from logical size"), (ComputerTool, "release 2.1.1: k from the image")):
        print(f"== {name}")
        for d in DISPLAYS:
            ok, log = rate(cls, d, labels)
            print(f"  {d:<24} {ok}/{len(labels)} buttons and tabs hit")
            if cls is Release21 and d.startswith(("macbook", "windows")): print("\n".join(log))
