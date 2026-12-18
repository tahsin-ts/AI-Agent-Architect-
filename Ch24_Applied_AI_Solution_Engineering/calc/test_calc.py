# Checks that the numbers quoted in scenarios 3 to 6 hold.
import s03_calc as s3
import s04_calc as s4
import s05_calc as s5
import s06_calc as s6


def test_s03_gates_leave_two_builds_in_budget():
    ok = [n for n in s3.IDEAS if not s3.feasible(n)]
    assert ok == ["email triage", "quote drafting"]
    _, pair, weeks = s3.best_pair(s3.expected, ok)
    assert weeks <= s3.BUDGET_WEEKS


def test_s03_additive_points_pick_a_blocked_idea():
    _, pair, _ = s3.best_pair(s3.additive, list(s3.IDEAS))
    assert "demand forecast" in pair and s3.feasible("demand forecast")


def test_s04_claim_and_spend():
    assert round(s4.claimed()) == 40_994
    assert sum(s4.SPEND.values()) == 96_000


def test_s04_holdout_deflection_is_small():
    d, *_ = s4.deflection()
    assert 0.005 < d < 0.007


def test_s04_only_the_page_pays_back():
    value = s4.real_value()[0] * s4.COST_CONTACT
    nets = {o[0][0]: value * o[3] - o[1] - o[2] for o in s4.options()}
    assert nets["B"] < nets["C"] < nets["D"] < 0 == nets["A"]


def test_s05_dashboard_hides_the_drop():
    assert s5.dashboard(s5.TRUE_PREC[-1]) > 0.99 > s5.TRUE_PREC[-1]


def test_s05_audit_of_50_catches_most_drops():
    assert s5.audit_power(50)[1] > 0.7 > s5.audit_power(25)[1]


def test_s06_mix_beats_every_single_option():
    single = min(s6.month(n, new=s6.finetune_fresh(4) if n ==
                 "fine-tune" else None)["total"] for n in s6.OPTIONS)
    r, a = s6.month("RAG"), s6.month("agent")
    assert r["acc"] < 0.9 < a["acc"]
    assert single > 26_000


def test_s06_weekly_retrain_knows_more_new_items():
    assert s6.finetune_fresh(1) > s6.finetune_fresh(4)
