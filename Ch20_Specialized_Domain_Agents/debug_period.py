# Support for Step 5.6 (debugging exercise): the night after the model update. Runs the real
# desk.py with the OLD period reader (verify.phrase_period), prints the logs an engineer would
# see, groups them, finds the cause, then runs the same night with periods.parse_period.
import re, collections
import desk, periods, verify
from nightlib import night

def clock_txt(t):                       # the run starts at 01:00 a.m.
    t = int(t) + 3600; return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"

print("NIGHT 1  model mock-fin-1, verifier reads periods from a phrase list")
desk.parse_period = verify.phrase_period
r1 = night(label="dbg1")
print({k: r1[k] for k in ("published", "drafts_with_removed", "removed_sentences", "check_retries")})

print("\nNIGHT 2  model switched to mock-fin-2 (same seed), nothing else changed")
r2, db, filings = night(label="dbg2", v2_share=0.33, keep_db=True)
print({k: r2[k] for k in ("published", "drafts_with_removed", "removed_sentences", "check_retries")})
print(f"drafts with a removed sentence: {r1['drafts_with_removed']} -> {r2['drafts_with_removed']} "
      f"({100 * r2['drafts_with_removed'] / r2['published']:.1f}% of {r2['published']})")

print("\nLOG  first 8 check failures of night 2")
rows = db.execute("SELECT at, worker, filing_id, event FROM log WHERE event LIKE '%retry, %'"
                  " AND event NOT LIKE '%bad reply%' ORDER BY at LIMIT 8").fetchall()
for at, w, f, e in rows: print(f"{clock_txt(at)} {w} {f} {e}")

print("\nGROUP  check failures by reason and by sentence")
ev = [e for (e,) in db.execute("SELECT event FROM log WHERE event LIKE '%retry, %'")]
reason = collections.Counter(re.match(r"s\d+ retry, ([^:]+)", e)[1] for e in ev)
sent = collections.Counter(e.split()[0] for e in ev if "no period" in e)
print("reason:", dict(reason.most_common()))
print("'no period' by sentence:", dict(sorted(sent.items())))

print("\nCAUSE  the same sentences through both period readers")
samples = ["Revenue for 3Q26 was $606.0 million [F1].",
           "Operating income for Q3 2026 was $53.0 million [F5].",
           "Third-quarter revenue was $606.0 million [F1].",
           "Revenue for the three months ended September 30 was $606.0 million [F1].",
           "Revenue for the nine months was $1.65 billion [F3]."]
for s in samples:
    print(f"  {str(verify.phrase_period(s)):7s} {str(periods.parse_period(s)):7s} {s}")

print("\nFIX  night 2 again with periods.parse_period in the verifier")
desk.parse_period = periods.parse_period
r3 = night(label="dbg3", v2_share=0.33)
print({k: r3[k] for k in ("published", "drafts_with_removed", "removed_sentences",
                          "check_retries", "wrong_numbers_shown")})

print("\nGATE  replay 50 golden filings before any model switch: removed sentences per 100 drafts")
for name, share, reader in [("mock-fin-1, phrase list", 0.0, verify.phrase_period),
                            ("mock-fin-2, phrase list", 0.33, verify.phrase_period),
                            ("mock-fin-2, parser     ", 0.33, periods.parse_period)]:
    desk.parse_period = reader
    g = night(n=50, workers=1, seed=77, v2_share=share, label="gate")
    rate = 100 * g["removed_sentences"] / g["published"]
    print(f"  {name}: {rate:5.1f}  -> {'PASS' if rate <= 2.0 else 'BLOCK the switch'}")
