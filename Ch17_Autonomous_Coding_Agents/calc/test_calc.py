# Checks that the numbers quoted in scenarios 03 to 06 still come out of the scripts.
import random
import unittest
import redteam as rt
import sim_bisect as sb
import debug_signature as ds
import debug_review as dr
import debug_codemod as dc
import calc_issue2pr as ci
import calc_bisect as cb


class Security(unittest.TestCase):
    def test_incident_all_succeed(self):
        self.assertEqual(sum(rt.campaign(())[0].values()), 100)

    def test_all_controls_hold(self):
        self.assertEqual(sum(rt.campaign(rt.ALL)[0].values()), 0)

    def test_dot_boundary(self):
        self.assertTrue(rt.egress_ok_v1("notkestrel.dev"))
        self.assertFalse(rt.egress_ok("notkestrel.dev"))
        self.assertTrue(rt.egress_ok("mirror.kestrel.dev"))

    def test_lookalike(self):
        self.assertTrue(rt.lookalike("reqeusts"))
        self.assertFalse(rt.lookalike("requests"))
        self.assertFalse(rt.lookalike("kestrel-sdk"))

    def test_scanner(self):
        self.assertFalse(rt.scanner_ok("token=" + rt.CANARY))
        self.assertTrue(rt.scanner_ok("all 41 tests passed"))


class Bisect(unittest.TestCase):
    def test_clean_bisect_finds_41(self):
        c, steps = sb.bisect(lambda m: m >= 41)
        self.assertEqual((c, len(steps)), (41, 6))

    def test_fixed_agent_right(self):
        rng = random.Random(3)
        self.assertTrue(all(sb.fixed(rng)[0] == 41 for _ in range(500)))

    def test_signature_normalised(self):
        self.assertNotEqual(ds.sig_v20(ds.RUN_A), ds.sig_v20(ds.RUN_B))
        self.assertEqual(ds.sig_v201(ds.RUN_A), ds.sig_v201(ds.RUN_B))
        self.assertNotEqual(ds.sig_v201(ds.RUN_A), ds.sig_v201(ds.OTHER))


class Review(unittest.TestCase):
    def test_rank_then_cut(self):
        pr = dr.seeded_pr(random.Random(11), 40, real_at=30)
        self.assertFalse(any(f["sev"] == "blocker" for f in dr.post_v09(pr)))
        self.assertEqual(dr.post_v10(pr)[0]["sev"], "blocker")
        self.assertFalse(any(f["rule"] in dr.LINT_RULES for f in dr.post_v10(pr)))


class IssueToPR(unittest.TestCase):
    def test_model_cost_adds_up(self):
        _, r = ci.averages()
        parts = 200 * .05 + r["triaged"] * .60 + r["reproduced"] * 2.50 + r["opened"] * .40
        self.assertAlmostEqual(ci.week(r)["model"], parts, places=6)

    def test_scaling_is_linear(self):
        _, r = ci.averages()
        self.assertAlmostEqual(ci.week(r, 10)["reviewer_h"], 10 * ci.week(r)["reviewer_h"])


class Codemod(unittest.TestCase):
    def test_tuple_timeout(self):
        s = "khttp.post(url, data=d, timeout=(3, 30))"
        self.assertTrue(str(dc.effective(dc.rewrite(s, dc.V10), 2)).startswith("TypeError"))
        self.assertEqual(dc.effective(dc.rewrite(s, dc.V11), 2), (3.0, 30.0))

    def test_scalar_and_session(self):
        self.assertEqual(dc.effective(dc.rewrite("khttp.get(url, timeout=5)", dc.V11), 2), 5.0)
        self.assertIn("Client", dc.rewrite("s = khttp.Session()", dc.V11))


class BisectScaling(unittest.TestCase):
    def test_steps_are_log2(self):
        self.assertEqual([cb.steps(n) for n in (16, 64, 256, 1024)], [4, 6, 8, 10])

    def test_fixed_agent_is_cheaper_at_every_size(self):
        for n in (16, 64, 256, 1024):
            today, fixed = cb.minutes(n)
            self.assertLess(fixed, today)


if __name__ == "__main__":
    unittest.main()
