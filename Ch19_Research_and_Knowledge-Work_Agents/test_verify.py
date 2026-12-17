"""12 checks for Q1-Q4, the Q6 fix and the Q7 alternative."""
import itertools, re, sqlite3, sys, unittest
from extract import load, extract_claims
from origins import origins, shingles, jaccard
from verdict import verdict, naive
from brief import research, QUERIES
from minhash import signatures, candidates
import origins_fix, debug_dup

DOCS = load()
O = origins(DOCS)
T = {d["id"]: d["type"] for d in DOCS}
C = [c for d in DOCS for c in extract_claims(d)]

def V(attr, origin=O, claims=C):
    return verdict([c for c in claims if c["attr"] == attr],
                   origin, T)

class Verify(unittest.TestCase):
    def test_01_syndicated_copies_share_one_origin(self):
        ids = "S02 S03 S04 S05 S06".split()
        self.assertEqual(len({O[i] for i in ids}), 1)
    def test_02_citation_joins_forum_post_and_article(self):
        self.assertEqual(O["S19"], O["S15"])
    def test_03_independent_reporters_stay_apart(self):
        self.assertEqual(len({O["S07"], O["S08"], O["S13"]}), 3)
    def test_04_newer_capacity_supersedes_old(self):
        v, g, _ = V("cell_capacity")
        self.assertEqual((v, g["value"]), ("SUPERSEDED", 14))
    def test_05_recall_is_contested_not_verified(self):
        self.assertEqual(V("recall_units")[0], "CONTESTED")
    def test_06_revenue_verified_410_within_tolerance(self):
        v, g, _ = V("revenue_fy2025")
        self.assertEqual((v, len(g["origins"])), ("VERIFIED", 3))
    def test_07_regression_old_rule_verifies_12000(self):
        cs = [c for c in C if c["attr"] == "recall_units"]
        self.assertEqual(naive(cs)[:2], ("VERIFIED", 12000))
    def test_08_one_citation_per_origin(self):
        for _, line in research(DOCS, QUERIES)[2]:
            for grp in re.findall(r"\[([^\]]+)\]", line):
                ids = grp.split(", ")
                self.assertEqual(len(ids), len({O[i] for i in ids}))
    def test_09_sql_rule_2_origins_beats_5_docs(self):
        db = sqlite3.connect("audit.db")
        q = open("audit.sql").read().split(";")[1]
        r = {row[0]: row for row in db.execute(q)}
        self.assertLess(r["2+ origins"][3], r["5+ documents"][3])
        self.assertLess(r["2+ origins"][4], r["5+ documents"][4])
    def test_10_footers_split_copies_with_old_rule(self):
        feed = debug_dup.with_footers(DOCS)
        self.assertEqual(V("recall_units", origins(feed),
                           [c for d in feed for c in
                            extract_claims(d)])[0], "VERIFIED")
    def test_11_fix_keeps_7_origins_with_footers(self):
        feed = debug_dup.with_footers(DOCS)
        o = origins_fix.origins(feed)
        self.assertEqual(len(set(o.values())), 7)
        self.assertEqual(V("recall_units", o, [c for d in feed
                         for c in extract_claims(d)])[0], "CONTESTED")
    def test_12_minhash_finds_every_near_duplicate(self):
        sh = [shingles(d["text"]) for d in DOCS]
        exact = {(i, j) for i, j in
                 itertools.combinations(range(len(DOCS)), 2)
                 if jaccard(sh[i], sh[j]) >= 0.5}
        cand = candidates(signatures([d["text"] for d in DOCS]))
        self.assertEqual(exact, {p for p in cand
                                 if jaccard(sh[p[0]], sh[p[1]]) >= .5})

if __name__ == "__main__":
    import runner
    runner.run(sys.modules[__name__])
