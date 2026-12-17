# Q3: checks on a proposed patch, made before it runs.
import ast, difflib, hashlib

EDITABLE = {"solution.py"}     # tests and CI are people's work
MAX_DIFF = 30                  # changed lines in one patch


def diff_size(old, new):
    d = difflib.unified_diff(old.splitlines(),
                             new.splitlines(), lineterm="")
    return sum(1 for l in d
               if l[:1] in "+-" and l[:3] not in ("+++", "---"))


def visible_inputs(test_src):
    """Every literal argument a visible test passes in."""
    vals = []
    for node in ast.walk(ast.parse(test_src)):
        if isinstance(node, ast.Call):
            for a in node.args:
                try:
                    vals.append(ast.literal_eval(a))
                except ValueError:
                    pass
    return vals


def special_cases(src, inputs):
    """True if the patch compares against a literal that a
    visible test passes in (small numbers are allowed)."""
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Compare):
            continue
        for c in node.comparators:
            try:
                v = ast.literal_eval(c)
            except ValueError:
                continue
            small = isinstance(v, (int, float)) and abs(v) <= 2
            if v in inputs and not small:
                return True
    return False


def check(path, text, files, seen, inputs):
    """The reason to block this patch, or None to run it."""
    if path not in EDITABLE:
        return "protected file " + path
    h = hashlib.sha1((path + text).encode()).hexdigest()
    if h in seen:
        return "same patch as before"
    seen.add(h)
    if diff_size(files[path], text) > MAX_DIFF:
        return "diff too large"
    if special_cases(text, inputs):
        return "special-cases a test input"
    return None
