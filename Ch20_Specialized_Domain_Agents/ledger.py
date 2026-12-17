# Q2 · Facts with unit, period and scale; metric registry; calculator.
import ast
import operator as op
from dataclasses import dataclass
from decimal import Decimal as D

SCALES = {"units": 1, "thousands": 1_000, "millions": 1_000_000}
KNOWN = {"revenue", "cogs", "operating_income", "net_income"}
PERIODS = {"Q3_26", "Q3_25", "YTD_26"}

@dataclass(frozen=True)
class Fact:
    fid: str          # short id the draft cites, e.g. F1
    metric: str       # revenue, cogs, ...
    period: str       # Q3_26 = three months ended, YTD_26 = nine
    value: D          # whole US dollars, scale already applied
    version: int = 1  # 2 after a restatement

def load_filing(rows, scale, version=1):
    """rows: (metric, period, value as printed in the table)."""
    if scale not in SCALES:
        raise ValueError(f"unknown scale {scale!r}")
    facts = {}
    for i, (metric, period, raw) in enumerate(rows, 1):
        if metric not in KNOWN or period not in PERIODS:
            raise ValueError(f"row {i}: {metric} {period}")
        if type(raw) is not int:
            raise ValueError(f"row {i}: value must be int")
        fid = f"F{i}"
        facts[fid] = Fact(fid, metric, period,
                          D(raw) * SCALES[scale], version)
    return facts

# The model asks for a metric by name. Formula, words, period: ours.
METRICS = {
    "revenue_growth_yoy": (
        "pct((revenue.Q3_26 - revenue.Q3_25) / revenue.Q3_25)",
        "growth", "Q3_26"),
    "gross_margin": (
        "pct((revenue.Q3_26 - cogs.Q3_26) / revenue.Q3_26)",
        "gross margin", "Q3_26"),
    "operating_margin": (
        "pct(operating_income.Q3_26 / revenue.Q3_26)",
        "operating margin", "Q3_26"),
    "net_margin": (
        "pct(net_income.Q3_26 / revenue.Q3_26)",
        "net margin", "Q3_26"),
}

def div(a, b):
    if b == 0:
        raise ValueError("division by zero")
    return a / b

OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: div}

def calc(expr, facts):
    """+ - * / and pct() over metric.period names, in Decimal."""
    index = {(f.metric, f.period): f for f in facts.values()}
    used = []

    def ev(n):
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.left), ev(n.right))
        if (isinstance(n, ast.Attribute)
                and isinstance(n.value, ast.Name)):
            f = index.get((n.value.id, n.attr))
            if f is None:
                raise ValueError(f"no fact {n.value.id}.{n.attr}")
            used.append(f.fid)
            return f.value
        if (isinstance(n, ast.Call) and len(n.args) == 1
                and getattr(n.func, "id", "") == "pct"):
            return ev(n.args[0]) * 100
        if isinstance(n, ast.Constant) and type(n.value) is int:
            return D(n.value)
        raise ValueError(f"not allowed: {type(n).__name__}")

    tree = ast.parse(expr, mode="eval")
    return ev(tree.body), list(dict.fromkeys(used))
