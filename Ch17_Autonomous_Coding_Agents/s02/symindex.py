# Q1: which calc_total? Definitions, and every name resolved
# through imports and aliases to the definition it means.
import ast, os
from collections import defaultdict


def modname(rel):
    m = rel[:-3].replace(os.sep, ".")
    return m[:-9] if m.endswith(".__init__") else m


def resolve_from(mod, node):
    """Module named by `from X import y` (absolute only)."""
    return node.module


class Index:
    resolve = staticmethod(resolve_from)

    def __init__(self, files):           # {path: source}
        self.files = {f: s for f, s in files.items()
                      if f.endswith(".py")}
        self.trees = {f: ast.parse(s)
                      for f, s in self.files.items()}
        self.mods = {modname(f) for f in self.files}
        self.defs = {}                   # fq -> (file, line, sig)
        self.refs = defaultdict(list)    # fq -> [(file, line,
                                         #   col, kind, unit)]
        self.dynamic = []                # (file, line, module)
        for f, t in self.trees.items():
            for n in t.body:
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    a = getattr(n, "args", None)
                    sig = ", ".join(x.arg for x in a.args) if a else ""
                    fq = f"{modname(f)}.{n.name}"
                    self.defs[fq] = (f, n.lineno, f"{n.name}({sig})")
        for f, t in self.trees.items():
            self.names = self.scope(f, t)
            self.walk(f, t)

    def scope(self, f, tree):
        """Local name -> what it means, from top-level code."""
        mod, names = modname(f), {}
        for n in tree.body:
            if isinstance(n, ast.Import):
                for a in n.names:
                    names[a.asname or a.name] = a.name
            elif isinstance(n, ast.ImportFrom):
                src = self.resolve(mod, n)
                for a in n.names:
                    names[a.asname or a.name] = f"{src}.{a.name}"
                    self.add(f"{src}.{a.name}", f, a.lineno,
                             a.col_offset, "import", None)
            elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                names[n.name] = f"{mod}.{n.name}"
        return names

    def add(self, fq, f, line, col, kind, unit):
        if fq in self.defs:
            self.refs[fq].append((f, line, col, kind, unit))

    def walk(self, f, tree):
        """Every use inside functions and methods."""
        mod, units = modname(f), []
        for n in tree.body:
            if isinstance(n, ast.FunctionDef):
                units.append((f"{mod}.{n.name}", n))
            elif isinstance(n, ast.ClassDef):
                units += [(f"{mod}.{n.name}.{m.name}", m)
                          for m in n.body
                          if isinstance(m, ast.FunctionDef)]
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                line = self.files[f].splitlines()[n.lineno - 1]
                self.add(f"{mod}.{n.name}", f, n.lineno,
                         line.index(n.name), "def", None)
        for unit, top in units:
            calls = {id(c.func) for c in ast.walk(top)
                     if isinstance(c, ast.Call)}
            for n in ast.walk(top):
                fq, col = self.meaning(n)
                if fq:
                    kind = "call" if id(n) in calls else "ref"
                    self.add(fq, f, n.lineno, col, kind, unit)
                if (isinstance(n, ast.Call)
                        and getattr(n.func, "id", "") == "getattr"
                        and not isinstance(n.args[1], ast.Constant)):
                    m = self.names.get(getattr(n.args[0], "id", ""))
                    self.dynamic.append((f, n.lineno, m, unit))

    def meaning(self, n):
        """(fq, column) for a Name or module.attr, else None."""
        if isinstance(n, ast.Name) and n.id in self.names:
            return self.names[n.id], n.col_offset
        if (isinstance(n, ast.Attribute)
                and isinstance(n.value, ast.Name)
                and self.names.get(n.value.id) in self.mods):
            col = n.end_col_offset - len(n.attr)
            return f"{self.names[n.value.id]}.{n.attr}", col
        return None, None
