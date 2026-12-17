# 5.6 fix. The nightly retrain learns only from labels a person
# or the LLM gave, and a per-carrier guard can refuse the model.
from classic import NaiveBayes
from cascade import route
from notes import NEW

BUGGY = """SELECT n.id, n.text, l.label, l.source
FROM notes n JOIN labels l ON l.note_id = n.id
WHERE l.route = 'llm'"""         # also returns nb_fallback rows

def guard(old, new, db, ver, slack=0.02, least=30):
    """Worst (carrier, change) if the cascade with the new
    model is worse by > slack on notes a team acted on."""
    rows = db.execute(
        "SELECT n.carrier_id, n.text, a.final FROM notes n"
        " JOIN actions a ON a.note_id = n.id"
        " JOIN labels l ON l.note_id = n.id"
        " WHERE l.model_ver = ?", (ver,)).fetchall()
    worst = None
    for c in sorted({r[0] for r in rows}):
        rs = [{"text": t, "label": f, "ambiguous": False,
               "drift": c == NEW} for cc, t, f in rows if cc == c]
        if len(rs) < least:
            continue                      # too few to judge
        b = sum(route(n, old)[0] == n["label"] for n in rs)
        a = sum(route(n, new)[0] == n["label"] for n in rs)
        d = (a - b) / len(rs)
        if d < -slack and (worst is None or d < worst[1]):
            worst = (c, d)
    return worst

def nightly(db, nb, base, sql, ver):
    """Retrain on base + what sql returns; keep the old model
    if the guard names a carrier."""
    rows = db.execute(sql).fetchall()
    extra = [{"text": r[1], "label": r[2]} for r in rows]
    new = NaiveBayes().fit(base + extra)
    bad = guard(nb, new, db, ver)
    return (nb, bad) if bad else (new, None)
