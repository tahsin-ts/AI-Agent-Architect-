# 10 checks for the production build (5.5): one or more per incident. Run: python3 test_prod.py
import json, unittest
import prod_pipeline as pp
from data import logs, golden

L = logs(); G = golden(L)
for i, r in enumerate(L): r["id"] = i
quiet = lambda m: None

class Prod(unittest.TestCase):
    def test_uk_phone_and_dotted_email_scrubbed(self):
        self.assertEqual(pp.scrub("ring +44 7700 900123, mail jo.k+1@post.co.uk"), "ring <phone>, mail <email>")
    def test_dates_and_tracking_kept(self):
        self.assertEqual(pp.scrub("KF1234567890 on 2024-01-12"), "KF1234567890 on 2024-01-12")
    def test_same_input_built_once(self):
        st = {}; pp.build(L, {"golden": G}, [], st, log=quiet)
        self.assertIsNone(pp.build(L, {"golden": G}, [], st, log=quiet))
    def test_short_export_stops(self):
        with self.assertRaises(pp.BuildStopped):
            pp.build(L[:900], {"golden": G}, [], {"last_count": len(L)}, log=quiet)
    def test_review_names_normalised(self):
        tr, dev, _ = pp.build(L, {"golden": G}, [(2, "Refund Status ")], {}, log=quiet)
        r = next(x for x in tr + dev if x["id"] == 2)
        self.assertEqual((r["tool"], r["label_src"]), ("refund_status", "review"))
    def test_many_bad_review_names_stop(self):
        with self.assertRaises(pp.BuildStopped):
            pp.build(L, {"golden": G}, [(i, "refund") for i in range(20)], {}, log=quiet)
    def test_every_eval_set_used(self):
        copy = dict(L[0], text=L[0]["text"] + " please")
        tr, dev, _ = pp.build(L, {"golden": G, "golden_v2": [copy]}, [], {}, log=quiet)
        self.assertNotIn(0, {r["id"] for r in tr + dev})
    def test_long_row_quarantined(self):
        huge = dict(L[3], id=99999, customer="C990", text="log " * 5000)
        tr, dev, _ = pp.build(L + [huge], {"golden": G}, [], {}, log=quiet)
        self.assertNotIn(99999, {r["id"] for r in tr + dev})
    def test_lines_are_three_turn_json(self):
        _, _, lines = pp.build(L, {"golden": G}, [], {}, log=quiet)
        m = json.loads(lines[0])["messages"]
        self.assertEqual([x["role"] for x in m], ["system", "user", "assistant"])
        self.assertIn("tool", json.loads(m[2]["content"]))
    def test_manifest_ignores_order(self):
        self.assertEqual(pp.manifest(L), pp.manifest(list(reversed(L))))

if __name__ == "__main__":
    unittest.main(verbosity=2)
