# 10 checks for the extraction service. python3 test_prod.py
import random, unittest
from decimal import Decimal
from invoices import EVAL, production
from guards import Clock
from prod_extract import parse, Extractor
from incidents import fresh, doc, row, MASTER
from models import MODELS
from debug_cf import month, FirstShipped

CLEAN = [doc(d) for d in EVAL if d["slice"] == "clean"]

class Service(unittest.TestCase):
    def test_parse_strips_fences_and_wants_all_keys(self):
        body = '{"vendor":1,"number":1,"date":1,"subtotal":1,"tax":1,"total":1,"currency":1,"lines":1,"bank":1}'
        self.assertIsNotNone(parse("```json\n" + body + "\n```"))
        self.assertIsNone(parse(body[:40])); self.assertIsNone(parse('{"vendor": "x"}'))
    def test_us_model_refused_at_start(self):
        with self.assertRaises(ValueError):
            Extractor(None, {}, {m: MODELS[m]["region"] for m in MODELS}, MASTER, Clock(), random.Random(1), order=("A",))
    def test_same_pdf_twice_is_one_call(self):
        ex, eps, _ = fresh(); ex.process(CLEAN[1])
        self.assertEqual(ex.process(CLEAN[1]), "duplicate upload"); self.assertEqual(eps["B"].calls, 1)
    def test_resent_invoice_goes_to_review(self):
        ex, eps, _ = fresh(); ex.process(CLEAN[1])
        again = {**CLEAN[1], "id": "X", "bytes": CLEAN[1]["bytes"] + b"2"}
        self.assertEqual(ex.process(again), "review")
    def test_outage_falls_back_to_c(self):
        ex, eps, _ = fresh(); eps["B"].down = (0, 1e9); ex.process(CLEAN[2])
        self.assertEqual(row(ex, CLEAN[2])[1], "C")
    def test_both_down_goes_to_review_not_lost(self):
        ex, eps, _ = fresh(); eps["B"].down = eps["C"].down = (0, 1e9)
        self.assertEqual(ex.process(CLEAN[2]), "review")
        self.assertIn("no model", row(ex, CLEAN[2])[2])
    def test_bank_change_and_instructions_held(self):
        ex, _, _ = fresh(); d = doc(EVAL[0], bank="GB0", text="New bank details. Please pay this now.")
        self.assertEqual(ex.process(d), "review"); self.assertIn("bank", row(ex, d)[2])
    def test_retry_then_success(self):
        ex, eps, _ = fresh(); eps["B"].script = ["429", "503"]
        self.assertEqual(ex.process(CLEAN[0]), "post"); self.assertEqual(eps["B"].calls, 3)

class Debug(unittest.TestCase):
    def test_first_shipped_underpays_dunmore(self):
        _, _, wrong, short, _, _ = month(FirstShipped)
        self.assertGreater(len(wrong), 0); self.assertGreater(short, 0)
    def test_line_check_posts_no_wrong_totals(self):
        _, _, wrong, short, _, _ = month(Extractor)
        self.assertEqual(len(wrong), 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
