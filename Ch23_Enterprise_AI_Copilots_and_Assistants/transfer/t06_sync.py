"""Lab 06: hospital guideline search. A withdrawn guideline kept
showing. Check each sync against the source, and rank current first."""
NIGHTS = [  # night, job status, changes applied, changes at source
    (1, "ok", 37, 37), (2, "ok", 41, 41), (3, "ok", 0, 52),
    (4, "ok", 0, 48), (5, "ok", 0, 0), (6, "ok", 0, 61)]

def health(status, applied, source, working_day=True):
    if status != "ok":
        return "FAIL: job error"
    if applied != source:
        return f"FAIL: applied {applied} of {source}"
    if applied == 0 and working_day:
        return "WARN: zero changes on a working day"
    return "ok"

DOCS = [  # id, title, version state, owner, matches query words
    ("G-12 v3", "Sepsis: adult antibiotics", "current", "ICU", 3),
    ("G-12 v2", "Sepsis: adult antibiotics", "withdrawn", "ICU", 3),
    ("G-12 copy", "Sepsis antibiotics (ward copy)", "copy", None, 3),
    ("G-40", "Sepsis screening in A&E", "current", "ED", 2)]

def rank(docs):
    keep = [d for d in docs if d[2] != "withdrawn"]
    weight = {"current": 1.0, "copy": 0.4}
    return sorted(keep, key=lambda d: -(d[4] * weight[d[2]]
                                        + (0.5 if d[3] else 0)))

for n, st, a, s in NIGHTS:
    print(f"night {n}: job {st}, {a:>2} applied -> "
          f"{health(st, a, s, working_day=(n != 5))}")
missed = sum(s - a for _, _, a, s in NIGHTS)
print(f"changes missed while the job said ok: {missed}")
print("search 'sepsis antibiotics':")
for i, d in enumerate(rank(DOCS), 1):
    print(f"  {i}. {d[0]:9} {d[2]:8} owner {d[3] or '-'}")
