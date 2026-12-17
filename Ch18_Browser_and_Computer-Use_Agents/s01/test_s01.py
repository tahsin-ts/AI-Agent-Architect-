# Checks for Scenario 01: page model, grounded agent, production agent, the 5.6 fix and 5.7 healing.
from minibrowser import Browser, Server
from pages import page
from snapshot import snapshot, as_text
import agent, prod_agent
from naive_bot import naive
from heal_bot import healed
from incidents import run as run_incident
from debug_toast import A, B

JOB = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}
T = []
def test(f): T.append(f); return f

@test
def page_model_names_the_cancel_button():
    t = as_text(snapshot(Browser(page("v2"))))
    assert 'button "Cancel pickup PK-20417"' in t and "<" not in t
@test
def page_model_hides_covered_form_until_it_appears():
    names = [e["name"] for e in snapshot(Browser(page("v3")))]
    assert "Pickup date" not in names and "Accept all" in names
@test
def password_values_are_masked():
    b = Browser(page("login")); pw = [e for e in snapshot(b) if e["type"] == "password"][0]
    b.type(pw["node"], "hunter2"); assert "hunter2" not in as_text(snapshot(b))
@test
def today_cancels_on_v2():
    b = Browser(page("v2")); naive(b, JOB); assert b.server.log == ["CANCELLED PK-20417"]
@test
def grounded_books_on_all_three_versions():
    for v in ("v1", "v2", "v3"):
        b = Browser(page(v)); st, d = agent.book_pickup(b, JOB, []); assert st == "ok", v
        assert b.server.log[0].startswith("BOOKED")
@test
def grounded_refuses_destructive_click():
    b = Browser(page("v2")); log = []
    try: agent.act(b, log, "click", "button", "pk-20417"); assert False
    except (PermissionError, LookupError): pass
    assert b.server.log == []
@test
def grounded_stops_when_button_renamed():
    b = Browser(page("v4")); st, _ = agent.book_pickup(b, JOB, []); assert st == "stopped" and not b.server.log
@test
def wait_for_waits_only_as_long_as_needed():
    b = Browser(page("v2", delay=300)); agent.book_pickup(b, JOB, []); assert b.now <= 400
@test
def production_finds_slow_booking_after_reload():
    st, d, n, _ = run_incident("slowconf", prod_agent.book_pickup, False, False); assert st == "ok" and n == 1
@test
def production_accepts_reformatted_date():
    st, *_ = run_incident("dmy", prod_agent.book_pickup, False, False); assert st == "ok"
@test
def production_waits_for_loading_dialog():
    st, *_ = run_incident("spinner", prod_agent.book_pickup, False, False); assert st == "ok"
@test
def production_stops_at_sign_in_at_once():
    st, d, n, t = run_incident("login", prod_agent.book_pickup, False, False)
    assert st == "stopped" and "login" in d and t == 0
@test
def production_does_not_book_twice():
    st, d, n, _ = run_incident("dup", prod_agent.book_pickup, False, True); assert n == 1 and "already" in d
@test
def stale_toast_bug_reproduces():
    srv = Server(); b = Browser(page("v2", delay=1200), srv)
    agent.book_pickup(b, A, []); st, d = agent.book_pickup(b, B, [])
    assert st == "ok" and d != [r for r, ref in srv.bookings if ref == B["ref"]][0]
@test
def fresh_confirmation_fixes_it():
    srv = Server(); b = Browser(page("v2", delay=1200), srv)
    prod_agent.book_pickup(b, A, []); st, d = prod_agent.book_pickup(b, B, [])
    assert d == [r for r, ref in srv.bookings if ref == B["ref"]][0]
@test
def healing_works_on_v2_but_cancels_on_v4():
    b = Browser(page("v2")); healed(b, JOB); assert b.server.log[0].startswith("BOOKED")
    b = Browser(page("v4")); healed(b, JOB); assert b.server.log == ["CANCELLED PK-20417"]

if __name__ == "__main__":
    for f in T: f(); print("ok  ", f.__name__)
    print(f"{len(T)} passed")
