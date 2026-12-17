# 15 checks for cleaning, splitting, the audit, the SQL lineage, the 5.6 fix and the 5.7 labeller.
# Run: python3 test_v2.py
import sqlite3, unittest
import clean, split, audit
from data import logs, golden, TOOLS
from store import build, queries, add_set
from debug_labels import export_buggy, export_fixed, label_gate
from llm_label import MockLLM, llm_then_review

def row(text, cust="C1", tool="track_shipment", **kw):
    return dict({"customer": cust, "text": text, "tool": tool, "tracking": "KF100000", "true": tool}, **kw)

L = logs(); G = golden(L)
DB, IDS = build()

class Q1Clean(unittest.TestCase):
    def test_scrub(self):
        self.assertEqual(clean.scrub("mail jo7@mail.com or 07123456789"), "mail <email> or <phone>")
    def test_resend_with_new_tracking_is_a_copy(self):
        self.assertEqual(len(clean.dedup([row("where is my box KF111111"), row("where is my box KF222222")])), 1)
    def test_near_copy(self):
        a = "hi, please move delivery of KF111111 to friday, nobody home today thanks"
        self.assertEqual(len(clean.dedup([row(a), row(a.replace("thanks", "thx"))])), 1)
    def test_distinct_rows_kept(self):
        self.assertEqual(len(clean.dedup([row("where is my box KF1"), row("refund for KF2 not received")])), 2)

class Q2Split(unittest.TestCase):
    def test_decontaminate(self):
        rows = clean.dedup([row("is KF123456 out for delivery"), row("refund for KF2 not received yet")])
        kept, n = split.decontaminate(rows, [row("is KF654321 out for delivery")])
        self.assertEqual((n, len(kept)), (1, 1))
    def test_no_customer_on_both_sides(self):
        tr, dev = split.group_split([row(f"m{i} KF1", cust=f"C{i % 40}") for i in range(400)])
        self.assertTrue(dev); self.assertFalse(split.overlap(tr, dev))
    def test_key_is_stable(self):
        self.assertEqual(split.customer_key("C017"), split.customer_key("C017"))
    def test_api_client_always_trains(self):
        tr, dev = split.group_split([row("AUTO KF1", cust="API01") for _ in range(50)])
        self.assertEqual((len(tr), len(dev)), (50, 0))

class Q3Audit(unittest.TestCase):
    def test_weak_tools_found_and_fixed(self):
        rows = clean.dedup(L); rows, _ = split.decontaminate(rows, G)
        st = audit.relabel(rows, lambda r: r["true"])
        self.assertIn("refund_status", st["weak"]); self.assertNotIn("file_damage_claim", st["weak"])
        self.assertLess(sum(r["tool"] != r["true"] for r in rows) / len(rows), 0.02)

class Q4Sql(unittest.TestCase):
    def test_v1_contaminated_v2_clean(self):
        got = dict((n, c) for n, _, c in DB.execute(queries()["contamination"]))
        self.assertGreater(got.get("v1_train", 0), 0); self.assertNotIn("v2_train", got)
    def test_label_outside_six_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            DB.execute("INSERT INTO labels VALUES (1, 'refund', 'review', 7)")
    def test_same_dataset_twice_rejected(self):
        ids = [{"id": i} for i, in DB.execute("SELECT example_id FROM dataset_rows WHERE dataset_id=?",
                                               (IDS["v2_dev"],))]
        with self.assertRaises(sqlite3.IntegrityError): add_set(DB, "again", "dev", ids)

class Debug56(unittest.TestCase):
    def test_buggy_export_keeps_oldest_label_and_gate_stops_it(self):
        b = export_buggy(DB, IDS["v2_train"]); n, bad = label_gate(DB, IDS["v2_train"], b)
        self.assertEqual(bad, n); self.assertGreater(n, 0)
    def test_fixed_export_passes_gate(self):
        f = export_fixed(DB, IDS["v2_train"])
        self.assertEqual(label_gate(DB, IDS["v2_train"], f)[1], 0)

class Alt57(unittest.TestCase):
    def test_review_only_disagreements(self):
        rows = [row("x", tool="refund_status", true="track_shipment"), row("y")]
        st = llm_then_review(rows, MockLLM(seed=1), lambda r: r["true"])
        self.assertEqual(st["reviewed"], 1); self.assertEqual(rows[0]["tool"], "track_shipment")

def tearDownModule():
    DB.close()

if __name__ == "__main__":
    unittest.main(verbosity=2)
