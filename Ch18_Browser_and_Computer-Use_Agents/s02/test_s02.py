# Checks for Scenario 02: mapping, marks, verified click, production click, the 5.6 fix and 5.7 zoom.
from screen import Screen
from tools import ComputerTool
from mock_vision import MockVision
from agent import click_point, click_mark, click_verified
from prod_tools import ensure
from incidents import run as run_incident, CASES
from debug_ratio import Release21
from alt_zoom import click_zoom

MAC, LAP, OFF = "macbook-1440x900@2x", "laptop-1920x1080@1x", "office-1280x800@1x"
T = []
def test(f): T.append(f); return f

@test
def macbook_ratio_and_k():
    t = ComputerTool(Screen(MAC)); img = t.screenshot()
    assert t.ratio == 2.25 and img.size == (1280, 800) and abs(t.k - 2 / 2.25) < 1e-9
@test
def office_is_one_to_one():
    t = ComputerTool(Screen(OFF)); t.screenshot(); assert t.k == 1 and t.to_logical(10, 20) == (10, 20)
@test
def raw_point_misses_on_laptop():
    t = ComputerTool(Screen(LAP), map_coords=False)
    hit = click_point(t, MockVision(0, sd=0), "Assign driver"); assert not hit or hit[0] != "Assign driver"
@test
def mapped_point_hits_on_laptop():
    t = ComputerTool(Screen(LAP)); hit = click_point(t, MockVision(0, sd=0), "Assign driver")
    assert hit[0] == "Assign driver"
@test
def marks_hit_small_checkbox_on_every_display():
    for d in (OFF, LAP, MAC):
        t = ComputerTool(Screen(d)); assert click_mark(t, MockVision(0), "Select TW-88413")[0] == "Select TW-88413"
@test
def verified_sends_small_targets_to_marks():
    t = ComputerTool(Screen(LAP)); _, how = click_verified(t, MockVision(0), "Select TW-88411")
    assert how == "mark"
@test
def incidents_fixed_in_production_only():
    for name, kw, change, pre in CASES:
        assert run_incident(kw, change, pre, "production")[1] is True, name
        assert run_incident(kw, change, pre, "verified")[1] is False, name
@test
def ensure_never_toggles_twice():
    s = Screen(OFF, redraw_ms=300); t = ComputerTool(s)
    ensure(t, MockVision(1), "Select TW-88410"); ensure(t, MockVision(2), "Select TW-88410"); s.tick(1000)
    assert "Select TW-88410" in s.on and len([c for c in s.clicks if c[2]]) == 1
@test
def release_21_breaks_scaled_displays_and_211_fixes():
    hit = click_point(Release21(Screen(MAC)), MockVision(0, sd=0), "Drivers")
    assert not hit or hit[0] != "Drivers"
    assert click_point(ComputerTool(Screen(MAC)), MockVision(0, sd=0), "Drivers")[0] == "Drivers"
@test
def zoom_hits_small_target_when_error_is_large():
    t = ComputerTool(Screen(LAP)); assert click_zoom(t, MockVision(3, sd=4), "Select TW-88414")[0] == "Select TW-88414"

if __name__ == "__main__":
    for f in T: f(); print("ok  ", f.__name__)
    print(f"{len(T)} passed")
