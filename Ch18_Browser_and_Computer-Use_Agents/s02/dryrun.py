# Values for the Step 5 dry runs (seeded mock; one case each).
from screen import Screen
from tools import ComputerTool
from mock_vision import MockVision
from agent import click_verified
from prod_tools import ensure
from incidents import MovingModel
L = "Select TW-88412"
print("== Q1 laptop 1920x1080@1x, 'Assign driver', no pixel error")
for m in (False, True):
    t = ComputerTool(Screen("laptop-1920x1080@1x"), map_coords=m); img = t.screenshot()
    px = MockVision(0, sd=0).point(t, "Assign driver"); pt = t.to_logical(*px); hit = t.s.hit(*pt)
    print(f"   map={m!s:<5} image {img.size} ratio {t.ratio:.2f} k {t.k:.3f} model says ({px[0]:.1f},{px[1]:.1f}) "
          f"-> OS gets ({pt[0]:.1f},{pt[1]:.1f}) -> {hit[0] if hit else 'nothing'}")
print("== Q2 marks on laptop: first five marks")
t = ComputerTool(Screen("laptop-1920x1080@1x")); t.marked_screenshot()
for n, e in list(t.marks().items())[:5]: print(f"   mark {n}: {e[0]} at ({e[2]},{e[3]}) {e[4]}x{e[5]} pt")
n = [k for k, e in t.marks().items() if e[0] == L][0]; print(f"   '{L}' is mark {n}; size on image {16 * t.k:.1f} px")
print("== Q3 verified click, 'Assign driver' on macbook, seed 1")
t = ComputerTool(Screen("macbook-1440x900@2x")); r = click_verified(t, MockVision(1), "Assign driver")
print(f"   how={r[1]!r} hit={r[0][0]!r} clicks={[(round(x), round(y), h) for x, y, h in t.s.clicks]}")
print("== Q4 production ensure() on I2 (window moves 40 pt while the model thinks)")
s = Screen("office-1280x800@1x"); t = ComputerTool(s)
how, n = ensure(t, MovingModel(lambda sc: sc.move_window(0, 40), seed=2), L); s.tick(1000)
print(f"   origin now ({s.ox},{s.oy}); clicks {[(round(x), round(y), h) for x, y, h in s.clicks]}; how={how}; selected={L in s.on}")
