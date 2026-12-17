# Q2: answering navigation questions from the index, and the
# repo map that goes into the model's context.
from symindex import Index


def callers(ix, fq):
    """Units that call fq directly."""
    return sorted({u for *_, k, u in ix.refs[fq]
                   if k == "call" and u})


def dyn_callers(ix, fq):
    """Units that look a name up in fq's module at run time."""
    mod = fq.rsplit(".", 1)[0]
    return sorted({u for _, _, m, u in ix.dynamic if m == mod})


def reaches(ix, fq):
    """Every unit that reaches fq: by calls, through other
    units, or by a run-time lookup. Tests are units too."""
    seen, todo = set(), [fq]
    while todo:
        cur = todo.pop()
        for c in callers(ix, cur) + dyn_callers(ix, cur):
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return seen


def repo_map(ix, focus, budget=600):
    """Signatures ranked by call-graph distance from focus."""
    near = {focus: 0}
    for c in callers(ix, focus) + dyn_callers(ix, focus):
        near.setdefault(c, 1)
    for c in list(near):
        for cc in callers(ix, c):
            near.setdefault(cc, 2)
    rows, used = [], 0
    for fq in sorted(ix.defs, key=lambda s: (near.get(s, 9), s)):
        f, line, sig = ix.defs[fq]
        tag = "  [getattr]" if fq in dyn_callers(ix, focus) else ""
        row = f"{f}:{line}  {sig}{tag}"
        if used + len(row) > budget:
            break
        rows.append(row)
        used += len(row) + 1
    return "\n".join(rows)
