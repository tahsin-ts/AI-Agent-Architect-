# Checks for the numbers behind Scenarios 03-06.
import random
import calc_close, sim_sessions, debug_lock, sim_stuck, debug_hash, redteam
T = []
def test(f): T.append(f); return f

@test
def matcher_covers_every_payment():
    assert sum(calc_close.matcher(random.Random(7)).values()) == 6000
@test
def contexts_remove_wrong_account_reads():
    assert sim_sessions.day("A")["wrong_account_reads"] > 0 and sim_sessions.day("B")["wrong_account_reads"] == 0
@test
def contexts_cut_logins():
    assert sim_sessions.day("B")["logins"] < sim_sessions.day("A")["logins"] / 2
@test
def unlock_before_save_ends_a_live_session():
    assert debug_lock.replay(False)[2] == 1 and debug_lock.replay(True)[1:] == (1, 0)
@test
def masked_ladder_never_times_out():
    rng = random.Random(5); assert all(r != "timeout" for r, _ in (sim_stuck.claim("C", rng) for _ in range(600)))
@test
def whole_screen_hash_never_sees_no_change():
    s = debug_hash.screen
    assert all(debug_hash.h(s(k * 1700), False) != debug_hash.h(s(k * 1700 + 1300), False) for k in range(5))
    assert all(debug_hash.h(s(k * 1700), True) == debug_hash.h(s(k * 1700 + 1300), True) for k in range(5))
@test
def all_controls_stop_all_but_one():
    A = redteam.attacks(); ALL = ("contexts", "allowlist", "gate", "classifier")
    assert sum(redteam.succeeds(a, ALL) for a in A) == 1
@test
def fixed_gate_stops_every_bank_attack():
    bank = [a for a in redteam.attacks() if a["goal"] == redteam.GOALS[0]]
    assert not any(redteam.succeeds(a, ("gate",), "fixed") for a in bank)
    assert any(redteam.succeeds(a, ("gate",), "4.0") for a in bank)

@test
def locale_parse_fixed():
    import debug_locale
    assert debug_locale.parse_v1("2.202,64") != 2202.64
    assert debug_locale.parse_v2("2.202,64", ",") == 2202.64
    assert debug_locale.parse_v2("2,202.64", ".") == 2202.64


@test
def scale_close_linear():
    import scale_close
    assert scale_close.run(1)[1] == 421
    assert scale_close.run(10)[0] == 60000

@test
def contexts_never_cross_accounts_at_scale():
    import sim_sessions as s
    s.RUNS_PER_DAY, s.SLOTS = 900, 24
    try:
        assert s.day("B")["wrong_account_reads"] == 0 and s.day("A")["wrong_account_reads"] > 0
    finally:
        s.RUNS_PER_DAY, s.SLOTS = 300, 8

@test
def ladder_never_times_out_and_cap_saves_no_claims():
    import scale_stuck
    assert scale_stuck.run("C", 600)[0]["timeout"] == 0
    assert scale_stuck.run("A", 600, 100)[0]["done"] == scale_stuck.run("A", 600, 400)[0]["done"]

@test
def routing_gate_closes_the_last_attack():
    import redteam_extra as x
    A = x.run()
    assert x.count(A, x.ALL) == 1 and x.count(A, x.ALL, True) == 0

if __name__ == "__main__":
    for f in T: f(); print("ok  ", f.__name__)
    print(f"{len(T)} passed")

