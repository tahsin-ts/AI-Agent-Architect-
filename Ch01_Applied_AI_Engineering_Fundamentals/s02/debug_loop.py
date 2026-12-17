# Step 5.6 debugging exercise. Five days after Ridgeway Freight (C41) goes live. Day 1 the provider is
# down from 08:00 to 18:00, so every unsure C41 note gets a naive Bayes fallback label. Each night a job
# retrains naive Bayes on the old data plus what the training query returns.
#   BUGGY: the first draft of the job, written before the source column existed: route = 'llm'.
#   FIXED: the saved training_set query (a person's label, or the LLM's own), a per-carrier guard on the
#   cascade's accuracy, and a replay of fallback notes before the retrain.
# The LLM is the mock in mock_llm.py. Teams re-route every wrong label and confirm half of the rest.
import os, random, sqlite3
from notes import TRAIN, TEST, CARRIERS, NEW, make, tag
from classic import NaiveBayes
from cascade import route, multi_clause
from store import queries
import mock_llm
from retrain_job import BUGGY, guard

HERE = os.path.dirname(os.path.abspath(__file__))
TEAM = {"DAMAGED": "claims", "ADDRESS": "address", "CUSTOMS": "brokerage", "WEATHER": "delays",
        "REFUSED": "returns", "OTHER": "operations"}


def day_notes(day):
    reg = tag(make(300, 500 + day, test=True), 600 + day, CARRIERS, day * 10000)
    c41 = tag(make(150, 700 + day, drift=True), 800 + day, [NEW], day * 10000 + 5000)
    return reg + c41

def simulate(mode, use_guard=False, days=5, replay=False, log=None):
    db = sqlite3.connect(":memory:")
    db.executescript(open(os.path.join(HERE, "schema.sql")).read())
    db.executemany("INSERT INTO carriers VALUES (?,?,?)", [(c, c, "2024-01-01") for c in CARRIERS + [NEW]])
    r = random.Random(9); nb = NaiveBayes().fit(TRAIN); q = queries(); out = []
    for day in range(1, days + 1):
        rows = day_notes(day); ver = f"nb-d{day}"
        for i, n in enumerate(rows):
            hour = 6 + (i * 13) % 14
            down = day == 1 and 8 <= hour < 18
            lab, who, conf = route(n, nb)
            src, cost = "nb", 0.0
            if who == "llm":
                if down:
                    lab, src = nb.predict(n["text"])[0], "nb_fallback"
                else:
                    lab, src, cost = mock_llm.classify(n), "llm", mock_llm.cost(n)
            db.execute("INSERT INTO notes VALUES (?,?,?,?)", (n["id"], n["carrier"], f"2026-11-{9 + day:02d} {hour:02d}:00", n["text"]))
            db.execute("INSERT INTO labels VALUES (?,?,?,?,?,?,?)", (n["id"], ver, lab, who, src, round(conf, 4), cost))
            if lab != n["label"] or r.random() < 0.5:
                db.execute("INSERT INTO actions VALUES (?,?,?,?)", (n["id"], TEAM[n["label"]], n["label"], "x"))
        c41 = [n for n in rows if n["carrier"] == NEW]
        got = {k: (lab, rt, src) for k, lab, rt, src in db.execute(
            "SELECT note_id, label, route, source FROM labels WHERE model_ver=?", (ver,))}
        acc = sum(got[n["id"]][0] == n["label"] for n in c41) / len(c41)
        llm = sum(got[n["id"]][1] == "llm" for n in c41) / len(c41)
        fb = sum(got[n["id"]][2] == "nb_fallback" for n in c41)
        acted = db.execute("SELECT COUNT(*), SUM(a.final <> l.label) FROM actions a JOIN labels l USING (note_id)"
                           " JOIN notes n ON n.id = a.note_id WHERE n.carrier_id = ? AND l.model_ver = ?",
                           (NEW, ver)).fetchone()
        over = acted[1] / acted[0]
        if replay and day == 1:                        # provider back at 18:00: ask again before the retrain
            for n in rows:
                if got[n["id"]][2] == "nb_fallback":
                    db.execute("UPDATE labels SET label=?, source='llm' WHERE note_id=?", (mock_llm.classify(n), n["id"]))
        train = db.execute(BUGGY if mode == "buggy" else q["training_set"]).fetchall()
        extra = [{"text": t[1], "label": t[2]} for t in train]
        new = NaiveBayes().fit(TRAIN + extra)
        held = sum(new.predict(n["text"])[0] == n["label"] for n in TEST if not multi_clause(n["text"]))
        held /= sum(1 for n in TEST if not multi_clause(n["text"]))
        bad = guard(nb, new, db, ver) if use_guard else None
        verdict = "KEEP" if bad is None else f"BLOCK ({bad[0]} {bad[1]:+.1%})"
        if bad is None: nb = new
        out.append((day, acc, llm, fb, over, len(train), held, verdict))
        if log is not None:
            log.append(f"02:00 day{day} retrain {ver}->nb-d{day + 1}: {len(train)} rows from query; "
                       f"one-cause held-out {held:.1%}; {verdict}")
    return out

def show(title, res):
    print(title)
    print("   day  C41 acc  C41 to LLM  C41 fallback  C41 overrides  rows learned  held-out  retrain")
    for d, acc, llm, fb, ov, k, h, v in res:
        print(f"   {d:>3}  {acc:7.1%}  {llm:10.1%}  {fb:12d}  {ov:13.1%}  {k:12d}  {h:8.1%}  {v}")

if __name__ == "__main__":
    log = []
    show("BUGGY job: training rows = route 'llm' (fallback labels included)", simulate("buggy", log=log))
    print("   nightly job log:"); [print("    ", x) for x in log]
    show("BUGGY query + per-carrier cascade guard", simulate("buggy", use_guard=True))
    show("FIXED: training_set query (team or source 'llm') + per-carrier guard", simulate("fixed", use_guard=True))
    show("FIXED + replay of fallback notes before the retrain", simulate("fixed", use_guard=True, replay=True))
