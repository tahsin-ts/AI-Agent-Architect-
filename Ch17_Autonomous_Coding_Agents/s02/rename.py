# Q3: rename by symbol, keep run-time callers working, and
# verify the result before anyone sees it.
import re
from navigate import dyn_callers
from repo_io import run_checks

CONTRACT = ("import json; from shop.api import order_json; "
            "print(json.dumps(order_json([{'price': 1, "
            "'qty': 1}], 'BD'), sort_keys=True))")


def naive(files, old, new):
    """Today's agent: replace the word in every .py file."""
    return {f: re.sub(rf"\b{old}\b", new, t)
            if f.endswith(".py") else t
            for f, t in files.items()}


def symbol_rename(files, ix, target, new):
    """Edit only spots the index resolved to target."""
    old = target.rsplit(".", 1)[1]
    out, spots = dict(files), {}
    for f, line, col, kind, _ in ix.refs[target]:
        spots.setdefault(f, set()).add((line, col))
    for f, where in spots.items():
        lines = out[f].split("\n")
        for line, col in sorted(where, reverse=True):
            s = lines[line - 1]
            if s[col:col + len(old)] == old:  # `as gross` stays
                lines[line - 1] = s[:col] + new + s[col + len(old):]
        out[f] = "\n".join(lines)
    home = ix.defs[target][0]
    if dyn_callers(ix, target):               # getattr users
        out[home] += f"\n\n{old} = {new}  # run-time alias\n"
    review = [f"{f}:{i}" for f, t in files.items()
              for i, l in enumerate(t.split("\n"), 1)
              if re.search(rf"[\"']{old}[\"']", l)]
    return out, review


def verify(before, after):
    """Compile, tests, and the public contract, unchanged."""
    ok, ran, bad, api = run_checks(after, CONTRACT)
    *_, api0 = run_checks(before, CONTRACT)
    return {"compiles": ok, "tests": f"{ran - len(bad)}/{ran}",
            "failing": [t for _, t in bad],
            "contract_same": api == api0, "contract": api}
