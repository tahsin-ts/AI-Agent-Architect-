# 5.6: production fell from 85% to 69% after a rebuild, while dev
# still said 86%. The export took each row's label from a dict
# built over rows sorted newest first, so the OLDEST label won.

def export_buggy(db, train_id):
    rows = db.execute(
        "SELECT r.example_id, x.text, l.tool FROM dataset_rows r"
        " JOIN examples x USING (example_id)"
        " JOIN labels l USING (example_id)"
        " WHERE r.dataset_id = ?"
        " ORDER BY r.example_id, l.version DESC", (train_id,))
    out = {}
    for eid, text, tool in rows:
        out[eid] = (text, tool)          # BUG: last write wins
    return out

def export_fixed(db, train_id):
    rows = db.execute(
        "SELECT r.example_id, x.text, c.tool FROM dataset_rows r"
        " JOIN examples x USING (example_id)"
        " JOIN current_label c USING (example_id)"
        " WHERE r.dataset_id = ?", (train_id,))
    return {eid: (text, tool) for eid, text, tool in rows}

def label_gate(db, train_id, exported):
    """Stops the build if the export disagrees with the label
    table: every reviewed row must carry its reviewed label."""
    want = dict(db.execute(
        "SELECT c.example_id, c.tool FROM current_label c"
        " JOIN dataset_rows r USING (example_id)"
        " WHERE r.dataset_id = ? AND c.label_src = 'review'",
        (train_id,)).fetchall())
    wrong = [e for e, t in want.items() if exported[e][1] != t]
    return len(want), len(wrong)
