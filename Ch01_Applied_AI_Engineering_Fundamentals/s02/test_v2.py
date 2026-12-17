# 19 checks for the classifier, cascade, retrain, SQL and the debugging fix. python3 test_v2.py
import random, sqlite3, os, unittest
from notes import TRAIN, TEST, NEWCARRIER, LABELS
from classic import rules, tokens, NaiveBayes
from cascade import route, run, multi_clause, sweep
from retrain import calibration, distil
from store import build, queries
from retrain_job import BUGGY, guard, nightly
from cheap_llm import CachedLLM
import mock_llm

NB = NaiveBayes().fit(TRAIN)
HERE = os.path.dirname(os.path.abspath(__file__))

class Q1(unittest.TestCase):
    def test_rules_abstain_on_two_hits(self):
        self.assertIsNone(rules("snow delay, customs hold"))
        self.assertEqual(rules("customs hold at hub"), "CUSTOMS")
    def test_tokens_include_pairs(self):
        self.assertIn("torn_open", tokens("box torn open"))
    def test_nb_confidence_is_a_probability(self):
        lab, c = NB.predict("pallet crushed on arrival")
        self.assertEqual(lab, "DAMAGED"); self.assertTrue(0 < c <= 1)
    def test_nb_refuses_empty_training(self):
        with self.assertRaises(ValueError): NaiveBayes().fit([])
    def test_unknown_words_fall_back_to_prior(self):
        self.assertEqual(NB.predict("zzz qqq")[0], max(NB.prior, key=NB.prior.get))

class Q2(unittest.TestCase):
    def test_two_clause_note_goes_to_llm(self):
        n = {"text": "box crushed and customs hold", "label": "DAMAGED", "ambiguous": True, "drift": False}
        self.assertTrue(multi_clause(n["text"])); self.assertEqual(route(n, NB)[1], "llm")
    def test_sure_one_clause_note_stays_cheap(self):
        n = {"text": "customs hold", "label": "CUSTOMS", "ambiguous": False, "drift": False}
        self.assertEqual(route(n, NB)[:2], ("CUSTOMS", "nb"))
    def test_held_out_numbers(self):
        acc, share, _ = run(TEST, NB)
        self.assertGreaterEqual(acc, 0.975); self.assertLess(share, 0.15)
    def test_higher_threshold_never_sends_fewer_notes(self):
        shares = [s for _, _, s, _ in sweep(TEST, NB)]
        self.assertEqual(shares, sorted(shares))
    def test_run_refuses_no_notes(self):
        with self.assertRaises(ValueError): run([], NB)

class Q3(unittest.TestCase):
    def test_sure_bucket_is_right(self):
        lo, hi, n, acc = calibration(NB, TEST)[0]
        self.assertGreater(n, 600); self.assertGreaterEqual(acc, 0.99)
    def test_distil_learns_codes_without_hurting_guard(self):
        model, before, after, ok = distil(TRAIN, NEWCARRIER[:150], TEST)
        self.assertTrue(ok); self.assertGreaterEqual(after, before - 0.005)
        self.assertLess(run(NEWCARRIER[150:], model)[1], 0.3)

class Q4(unittest.TestCase):
    def setUp(self):
        self.db = build(":memory:"); self.q = queries()
    def test_label_outside_six_is_refused(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO labels VALUES ('N300000','x','Damaged.','llm','llm',NULL,0)")
    def test_training_set_never_holds_a_fallback(self):
        self.db.execute("UPDATE labels SET source='nb_fallback' WHERE note_id IN"
                        " (SELECT note_id FROM labels WHERE route='llm' LIMIT 20)")
        ids = {r[0] for r in self.db.execute(self.q["training_set"])}
        fb = {r[0] for r in self.db.execute("SELECT l.note_id FROM labels l LEFT JOIN actions a"
                                            " USING (note_id) WHERE l.source='nb_fallback' AND a.note_id IS NULL")}
        self.assertTrue(fb); self.assertFalse(ids & fb)
    def test_buggy_query_does_hold_fallbacks(self):
        self.db.execute("UPDATE labels SET source='nb_fallback' WHERE route='llm'")
        n = self.db.execute("SELECT COUNT(*) FROM (" + BUGGY + ")").fetchone()[0]
        self.assertGreater(n, 0)
    def test_override_query_top_is_highest(self):
        rows = self.db.execute(self.q["override_by_carrier"]).fetchall()
        self.assertEqual([r[4] for r in rows], sorted([r[4] for r in rows], reverse=True))

class Fix(unittest.TestCase):
    def test_guard_blocks_model_that_learned_its_own_guesses(self):
        db = build(":memory:")
        for nid, text in db.execute("SELECT id, text FROM notes WHERE carrier_id='C41'").fetchall():
            db.execute("UPDATE labels SET label=?, source='nb_fallback' WHERE note_id=?",
                       (NB.predict(text)[0], nid))       # a day of outage on C41
        kept, why = nightly(db, NB, TRAIN, BUGGY, "nb-1103+p7")
        self.assertIs(kept, NB); self.assertEqual(why[0], "C41")
    def test_fixed_query_keeps_new_model(self):
        db = build(":memory:")
        kept, why = nightly(db, NB, TRAIN, queries()["training_set"], "nb-1103+p7")
        self.assertIsNone(why); self.assertIsNot(kept, NB)
    def test_cache_pays_once_per_text(self):
        c = CachedLLM(); a, b = NEWCARRIER[0], dict(NEWCARRIER[0], text=NEWCARRIER[0]["text"][:-4] + "0000")
        c.label(a); c.label(b); self.assertEqual(c.calls, 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
