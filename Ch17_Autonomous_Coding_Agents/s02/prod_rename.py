# Q5 (part 2): the production rename. Re-plan on a moved
# base, refuse a taken name, keep an alias for what the index
# cannot see, and list every spot that needs a person.
import re
from navigate import dyn_callers
from prod_index import ProdIndex, sha
from rename import symbol_rename


def taken(ix, target, new):
    """Files where `new` already means something."""
    mod = target.rsplit(".", 1)[0]
    hits = [ix.defs[f"{mod}.{new}"][0]] \
        if f"{mod}.{new}" in ix.defs else []
    users = {f for f, *_ in ix.refs[target]}
    for f in users:
        if re.search(rf"\b{new}\b", ix.files[f]):
            hits.append(f)
    return sorted(set(hits))


def prod_rename(plan, now, target, new):
    """plan: files the plan was made from; now: the branch
    as it is when we write. Returns (status, files, notes)."""
    old, notes = target.rsplit(".", 1)[1], []
    ix = ProdIndex(plan)
    moved = [f for f in now if sha(now[f]) != ix.hash.get(f)]
    if moved:                           # base moved: re-plan
        notes.append("re-planned, changed since plan: "
                     + ", ".join(moved))
        ix = ProdIndex(now)
    clash = taken(ix, target, new)
    if clash:
        return "refused: name taken", now, notes + [
            f"{new} already used in " + ", ".join(clash)]
    out, review = symbol_rename(now, ix, target, new)
    loose = [f"{f}:{l} .{a}()" for f, l, a in ix.unresolved
             if a == old]
    home = ix.defs[target][0]
    if loose and not dyn_callers(ix, target):
        out[home] += f"\n\n{old} = {new}  # alias: unresolved\n"
    notes += [f"check by hand: {r}" for r in review + loose]
    return "ok", out, notes
