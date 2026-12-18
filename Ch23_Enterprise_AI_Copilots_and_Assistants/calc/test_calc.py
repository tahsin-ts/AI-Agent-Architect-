# Checks that the numbers quoted in Scenarios 03 to 06 come from the scripts.
import s03_calc as s3


def test_s03_pilot():
    n, k = s3.pilot()
    assert round(n) == 5040 and round(k, 1) == 8.4


def test_s03_self_serve_and_people():
    assert f"{s3.self_serve():.1%}" == "69.8%"
    assert round(s3.escalations()) == 2714
    assert round(s3.agents_at_peak(s3.DAY, s3.HANDLE_COLD), 1) == 48.8
    assert round(s3.agents_at_peak(s3.DAY, s3.HANDLE_WARM), 1) == 40.7


def test_s03_money():
    saved, model = s3.daily()
    assert round(saved) == 38976 and round(model) == 128


def test_s03_guided_flows_lower():
    sv, _ = s3.daily(s3.DAY, s3.GUIDED)
    assert f"{s3.self_serve(s3.GUIDED):.1%}" == "60.2%" and round(sv) == 33592


def test_s03_replay_removes_unasked_writes():
    assert s3.REPLAY["write action with no confirmation shown"] == 0
    assert s3.REPLAY["promised cover or a claim outcome"] == 0


import s04_calc as s4


def test_s04_pilot_rates():
    assert round(s4.ACCEPTED / s4.SHOWN, 2) == 0.31
    assert f"{s4.KEPT_30MIN / s4.SHOWN:.1%}" == "17.4%"
    assert sum(c for _, c in s4.RETIRED_SOURCE) == 2680


def test_s04_latency_inside_budget():
    assert sum(ms for _, ms in s4.LATENCY) == 355 < 400
    assert sum(t for _, t in s4.CONTEXT) == s4.INLINE_IN


def test_s04_cost_and_break_even():
    tot = sum(s4.cost_day())
    assert round(tot * s4.DAYS) == 7211
    assert round(tot / (s4.ENGINEERS * s4.RATE / 60), 1) == 0.9


import s05_calc as s5


def test_s05_value_and_audit():
    reqs, v = s5.value_6m()
    assert round(reqs) == 12480 and round(v) == 197600
    assert sum(n for _, n in s5.SPLIT_RULE[-1:]) == 41


def test_s05_option_b_keeps_risk():
    b = s5.OPTIONS[1]
    assert sum(s5.AT_RISK[k] for k in b[4]) * 2 == 899000
    assert s5.OPTIONS[2][4] == ()


import s06_calc as s6


def test_s06_judged_and_sync():
    assert s6.TOP3_GOOD / s6.JUDGED == 0.41
    assert sum(s for *_, s in s6.SYNC_LOG) == 1240
    assert all(a == 0 for _, _, a, _ in s6.SYNC_LOG)


def test_s06_options_order():
    totals = [w * s6.ENG_WEEK + r + s6.lost_hours(s) * s6.RATE for _, w, r, s in s6.OPTIONS]
    assert round(totals[2]) == 503032 and totals[2] < totals[1] < totals[0]
