# Q1: turn "answer customer emails with AI" into tasks a system can do
# and a test can score. check() refuses a task with no metric, no
# fallback, no owner, or generated text that states unchecked facts.
from dataclasses import dataclass, field


@dataclass
class Task:
    name: str
    kind: str          # classify | extract | lookup | generate | rule
    decides: str       # the business decision this task feeds
    metric: str = ""   # how a test scores it
    fallback: str = "" # what happens when it is unsure or fails
    owner: str = ""    # the person who answers for it
    facts_from: list = field(default_factory=list)  # generate only


POC = [Task("answer email", "generate", "reply and close the email",
            metric="demo looked right")]

SYSTEM = [
 Task("safety screen", "rule", "send to a person now",
      "recall on safety emails = 1.0", "always a person",
      "CS team lead"),
 Task("route by intent", "classify", "which queue, auto or person",
      "precision per intent", "person queue below threshold",
      "CS team lead"),
 Task("find order or invoice", "extract", "which record to look up",
      "exact match rate", "ask the customer", "CS team lead"),
 Task("look up status", "lookup", "what is true right now",
      "ERP is the source", "person if record missing", "IT"),
 Task("draft reply", "generate", "what we say to the customer",
      "edit rate; wrong commitments", "person writes it",
      "CS team lead",
      facts_from=["erp.status", "erp.eta", "erp.invoice_total"]),
]

AI_KINDS = {"classify", "extract", "generate"}


def check(spec):
    problems = []
    for t in spec:
        if t.kind in AI_KINDS:
            if not t.metric or "looked" in t.metric:
                problems.append(f"{t.name}: no measurable metric")
            if not t.fallback:
                problems.append(f"{t.name}: no fallback when unsure")
        if not t.owner:
            problems.append(f"{t.name}: nobody owns it")
        if t.kind == "generate" and not t.facts_from:
            problems.append(f"{t.name}: facts not tied to a system")
    return problems


if __name__ == "__main__":
    for label, spec in (("POC", POC), ("SYSTEM", SYSTEM)):
        print(f"== {label}: {len(spec)} task(s)")
        for t in spec:
            print(f"  {t.kind:<8} {t.name:<22} -> {t.decides}")
        probs = check(spec)
        print("  problems:", len(probs) or "none")
        for pr in probs:
            print("   -", pr)
