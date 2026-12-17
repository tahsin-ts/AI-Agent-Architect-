# Step 5.7 alternative: no index. Replace the name only as a
# code token (never in strings or comments), and only in files
# that import the target module.
import io, re, tokenize


def imports_module(text, mod):
    pkg, leaf = mod.rsplit(".", 1)
    return bool(re.search(
        rf"^\s*(from {re.escape(mod)} import|import "
        rf"{re.escape(mod)}\b|from {re.escape(pkg)} import "
        rf".*\b{leaf}\b|from \.{leaf} import)", text, re.M))


def scoped_replace(files, target, new):
    mod, old = target.rsplit(".", 1)
    home = mod.replace(".", "/") + ".py"
    out = dict(files)
    for f, text in files.items():
        if not f.endswith(".py"):
            continue
        if f != home and not imports_module(text, mod):
            continue
        toks = list(tokenize.generate_tokens(
            io.StringIO(text).readline))
        lines = text.split("\n")
        for t in reversed(toks):
            if t.type == tokenize.NAME and t.string == old:
                (r, c), _ = t.start, t.end
                s = lines[r - 1]
                lines[r - 1] = s[:c] + new + s[c + len(old):]
        out[f] = "\n".join(lines)
    return out
