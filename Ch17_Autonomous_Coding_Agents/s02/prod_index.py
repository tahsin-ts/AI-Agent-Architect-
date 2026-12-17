# Q5 (part 1): the production index. Adds star imports,
# re-export chains, receivers it cannot resolve, file hashes.
import ast, hashlib
from symindex import Index, modname


def sha(text):
    return hashlib.sha1(text.encode()).hexdigest()[:12]


class ProdIndex(Index):
    def __init__(self, files):
        self.alias, self.unresolved = {}, []
        self.hash = {f: sha(s) for f, s in files.items()}
        self.prefill(files)
        super().__init__(files)

    def prefill(self, files):
        """M.name -> what it is bound to, for every module."""
        for f, s in files.items():
            if not f.endswith(".py"):
                continue
            mod = modname(f)
            for n in ast.parse(s).body:
                if isinstance(n, ast.ImportFrom):
                    src = self.resolve(mod, n)
                    for a in n.names:
                        if a.name != "*":
                            key = f"{mod}.{a.asname or a.name}"
                            self.alias[key] = f"{src}.{a.name}"

    def real(self, fq):
        seen = set()
        while fq in self.alias and fq not in seen:
            seen.add(fq)
            fq = self.alias[fq]
        return fq

    def scope(self, f, tree):
        names = super().scope(f, tree)
        for n in tree.body:
            if (isinstance(n, ast.ImportFrom)
                    and n.names[0].name == "*"):
                src = self.resolve(modname(f), n)
                for fq in self.defs:
                    if fq.rsplit(".", 1)[0] == src:
                        names[fq.rsplit(".", 1)[1]] = fq
        return {k: self.real(v) for k, v in names.items()}

    def add(self, fq, f, line, col, kind, unit):
        super().add(self.real(fq), f, line, col, kind, unit)

    def walk(self, f, tree):
        self.cur = f
        super().walk(f, tree)

    def meaning(self, n):
        fq, col = super().meaning(n)
        if (fq is None and isinstance(n, ast.Attribute)
                and not (isinstance(n.value, ast.Name)
                         and n.value.id in self.names)):
            self.unresolved.append((self.cur, n.lineno, n.attr))
        return fq, col
