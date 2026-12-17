# Scenario 04, Step 5.6 debugging exercise. The khttp v1 -> v2 codemod (a syntax-tree rewrite)
# turns timeouts from seconds into milliseconds. Release 1.0 wrapped every literal timeout as
# `<value> * 1000`. A (connect, read) tuple literal then became a tuple repeated 1,000 times,
# which v2 rejects at run time. Release 1.1 converts each number in the tuple. Behaviour is
# checked by computing the effective timeout in seconds before and after.
import ast

SITES = ["khttp.get(url, timeout=5)", "khttp.get(url, timeout=2.5)", "khttp.post(url, data=d, timeout=(3, 30))",
         "khttp.get(url, timeout=cfg.timeout)", "khttp.get(url)", "s = khttp.Session()"]


class V10(ast.NodeTransformer):
    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Attribute) and node.func.attr == "Session":
            node.func.attr = "Client"                                   # renamed in v2
        for kw in node.keywords:
            if kw.arg == "timeout" and isinstance(kw.value, (ast.Constant, ast.Tuple)):
                kw.value = ast.BinOp(kw.value, ast.Mult(), ast.Constant(1000))   # BUG for tuples
        if self.is_request(node) and not any(k.arg == "retries" for k in node.keywords):
            node.keywords.append(ast.keyword("retries", ast.Constant(3)))     # v1 retried 3 times
        return node

    @staticmethod
    def is_request(node):
        return isinstance(node.func, ast.Attribute) and node.func.attr in ("get", "post")


class V11(V10):
    def visit_Call(self, node):
        for kw in node.keywords:
            if kw.arg == "timeout" and isinstance(kw.value, ast.Tuple):
                kw.value.elts = [ast.BinOp(e, ast.Mult(), ast.Constant(1000)) for e in kw.value.elts]
                kw.arg = "_done_timeout"                                # skip the parent rule
        node = super().visit_Call(node)
        for kw in node.keywords:
            if kw.arg == "_done_timeout":
                kw.arg = "timeout"
        return node


def rewrite(src, cls):
    return ast.unparse(ast.fix_missing_locations(cls().visit(ast.parse(src))))


def effective(src, version):
    """Timeout in seconds the call would really use; v1 takes seconds, v2 milliseconds."""
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.keyword) and node.arg == "timeout":
            try:
                v = eval(compile(ast.Expression(node.value), "t", "eval"))
            except NameError:
                return "from config (agent lane)"
            if isinstance(v, tuple):
                if version == 2 and len(v) != 2:
                    return f"TypeError: v2 wants 2 numbers, got {len(v)}"
                return tuple(x / (1000 if version == 2 else 1) for x in v)
            return v / (1000 if version == 2 else 1)
    return "default"


if __name__ == "__main__":
    bad = {}
    for name, cls in (("release 1.0", V10), ("release 1.1", V11)):
        print(f"== {name}")
        bad[name] = 0
        for s in SITES:
            out = rewrite(s, cls)
            before, after = effective(s, 1), effective(out, 2)
            same = before == after
            bad[name] += not same
            shown = out if len(out) < 70 else out[:60] + " ... " + out[-12:]
            print(f"   {s:44} -> {shown}")
            if before != "default":
                print(f"   {'':44}    timeout before {before}, after {after if len(str(after)) < 60 else str(after)[:57] + '...'}"
                      f"  {'same' if same else 'CHANGED'}")
    print(f"sites whose effective timeout changed: release 1.0 {bad['release 1.0']}, release 1.1 {bad['release 1.1']}")
