# Checks that the numbers quoted in scenarios 3 to 6 hold.
import s03_calc as s3
import s04_calc as s4
import s05_calc as s5
import s06_calc as s6


def test_s03_agents_fit_capacity_only_with_multi_agent():
    assert s3.hours() > s3.CAPACITY_H
    assert s3.hours(s3.SINGLE) > s3.CAPACITY_H > s3.hours(s3.MULTI)


def test_s03_canary_first_wave_is_cheap_but_not_sure():
    n = s3.SESS_PER_MIN * 15 * s3.WAVES[0][1]
    assert 0.6 < s3.exact_gate(n)[1] < 0.9
    assert s3.exact_gate(n * 4)[1] > 0.99


def test_s03_night_soak_by_minutes_misses_most_bad_deploys():
    night = s3.NIGHT_PER_MIN * 15 * s3.WAVES[0][1]
    assert s3.exact_gate(night)[1] < 0.1
    assert s3.exact_gate(s3.sessions_needed())[1] >= 0.95


def test_s04_rebuilt_healer_refuses_the_lookalike():
    best = max(s4.NEW_PAGE, key=lambda e: s4.similarity(s4.OLD, e))
    assert best["name"] == "Continue shopping"
    picks = [e for e in s4.NEW_PAGE if s4.intent_match(s4.OLD, e)]
    assert [e["name"] for e in picks] == ["Complete purchase"]


def test_s04_similarity_healing_lets_more_bugs_through():
    none, shipped, rebuilt = (s4.year(p) for p in s4.POLICIES)
    assert shipped["escaped"] > rebuilt["escaped"] == none["escaped"]
    assert rebuilt["eng_min"] < none["eng_min"] / 5


def test_s05_all_layers_stop_every_risky_goal():
    assert s5.run([], 500, 88)[2] > 100
    assert s5.run([l[:2] for l in s5.LAYERS], 500, 88)[2] == 0


def test_s05_fixed_diff_policy_flags_every_new_origin_or_script():
    bad = [l for k, l in s5.DIFFS.items() if k != "copy change"]
    assert sum(map(s5.policy_v1, bad)) == 1
    assert all(map(s5.policy_v2, bad))
    assert not s5.policy_v2(s5.DIFFS["copy change"])


def test_s05_no_single_layer_is_load_bearing():
    full = [l[:2] for l in s5.LAYERS]
    for x in full:
        assert s5.run([y for y in full if y != x], 500, 88)[2] == 0


def test_s06_hybrid_fails_least():
    failed = {s: s6.month(s)[1] for s in
              ["all DOM", "all visual", "API, DOM",
               "API, DOM, visual fallback"]}
    assert min(failed, key=failed.get) == "API, DOM, visual fallback"


def test_s06_only_the_screenshot_agent_clicks_the_wrong_button():
    res = s6.dom_vs_visual_sim()
    assert res["role + name"][1] == res["css selector"][1] == 0
    assert res["screenshot + model"][1] > 0
    assert res["role + name"][0] < res["css selector"][0]


def test_s06_tenfold_browser_cost_makes_visual_fallback_the_bill(capsys):
    before = s6.month("API, DOM, visual fallback")[0]
    s6.browser_cost(10)
    out = capsys.readouterr().out
    assert "visual fallback alone: 419 actions, $628" in out
    assert "API, DOM, visual fallback    run $      911" in out
    assert s6.month("API, DOM, visual fallback")[0] == before
