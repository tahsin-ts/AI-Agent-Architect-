# 16 checks for the scorer, harness, choice, SQL and the judge. python3 test_v2.py
import unittest
from decimal import Decimal
from invoices import DEMO, EVAL, with_typos
from models import extract
from score import amount, date, vendor, score
from harness import evaluate, summary, wilson
from choose import verified, passes, choose, gate
from evalstore import build, queries
from judge import judge

S = {m: summary(m, evaluate(m, EVAL)) for m in "ABC"}

class Q1(unittest.TestCase):
    def test_amount_formats(self):
        self.assertEqual(amount("-1.234,56 €"), Decimal("-1234.56"))
        self.assertEqual(amount("(£1,234.56)"), Decimal("-1234.56"))
    def test_dropped_cents_differ(self):
        self.assertNotEqual(amount("1.234 €"), Decimal("1234.56"))
    def test_dates_and_bad_month(self):
        self.assertEqual(date("07.03.2026"), date("7 Mar 2026")); self.assertIsNone(date("7 Foo 2026"))
    def test_vendor_suffix_ignored(self):
        self.assertEqual(vendor("Lindqvist Glass"), vendor("LINDQVIST GLASS AB"))
    def test_raw_compare_fails_good_answers(self):
        d = DEMO[0]
        self.assertFalse(all(score(extract("A", d), d["gold"], naive=True).values()))
        self.assertTrue(all(score(extract("A", d), d["gold"]).values()))

class Q2(unittest.TestCase):
    def test_wilson_is_inside_0_1_and_around_p(self):
        lo, hi = wilson(52, 57); self.assertTrue(0 < lo < 52 / 57 < hi < 1)
    def test_every_type_is_reported(self):
        self.assertEqual(set(S["B"]["slices"]), {"clean", "scanned", "eu_format", "multi_page", "credit_note"})
    def test_order_by_quality(self):
        self.assertGreater(S["A"]["acc"], S["B"]["acc"]); self.assertGreater(S["B"]["acc"], S["C"]["acc"])

class Q3(unittest.TestCase):
    def test_subtotal_as_total_held(self):
        p = {"subtotal": "£100.00", "tax": "£20.00", "total": "£100.00", "date": "1 Mar 2026", "number": "A-12345"}
        self.assertFalse(verified(p))
    def test_future_date_held(self):
        p = {"subtotal": "£100.00", "tax": "£20.00", "total": "£120.00", "date": "1 Mar 2027", "number": "A-12345"}
        self.assertFalse(verified(p))
    def test_us_model_out_and_b_chosen(self):
        self.assertTrue(any("EU" in w for w in passes(S["A"]))); self.assertEqual(choose(S.values())["model"], "B")
    def test_gate_blocks_c(self):
        self.assertTrue(gate(S["C"], S["B"])); self.assertEqual(gate(S["B"], S["B"]), [])

class Q4(unittest.TestCase):
    def test_suspect_gold_finds_typos(self):
        db, q = build(), queries()
        got = {r[0] for r in db.execute(q["suspect_gold"], {"prompt": "p3"})}
        self.assertIn("INV8003", got); self.assertIn("INV8211", got)
    def test_sql_gate_matches_python_gate(self):
        db, q = build(EVAL), queries()
        sql = {r[0] for r in db.execute(q["release_gate"], {"old": 2, "new": 3})}
        py = {x.split(":")[0] for x in gate(S["C"], S["B"])}
        self.assertEqual(sql, py)
    def test_typos_are_three(self):
        a, b = EVAL, with_typos(EVAL)
        self.assertEqual(sum(x["gold"] != y["gold"] for x, y in zip(a, b)), 3)

class Alt(unittest.TestCase):
    def test_judge_misses_some_multi_page_totals(self):
        mp = [d for d in EVAL if d["slice"] == "multi_page" and not score(extract("C", d), d["gold"])["total"]]
        self.assertGreater(sum(judge("C", d)["total"] for d in mp), 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
