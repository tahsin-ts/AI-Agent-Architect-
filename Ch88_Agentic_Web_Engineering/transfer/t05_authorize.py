SCOPE = {"triage_inbox": {"read_mail", "search_docs", "draft_reply"}}   # what this task may call
APPROVAL = {"send_external", "forward_attachment"}                       # a person decides these
INTERNAL = "@larkspur.example"

def authorize(task, call, ctx):
    tool, args = call["tool"], call.get("args", {})
    if tool not in SCOPE[task] | APPROVAL:
        return "deny: not in this task's scope"
    to = args.get("to", "")
    if "CONFIDENTIAL" in args.get("body", "") and to and not to.endswith(INTERNAL):
        return "deny: confidential text bound for an outside address (DLP)"
    if tool in APPROVAL:
        why = "plan shaped by untrusted content" if ctx["tainted"] else "outbound action"
        return f"approval: {why}, sources {ctx['sources']}"
    return "allow"

def observe(ctx, source, trusted):
    """Every tool result is data. Untrusted results taint the plan that follows."""
    ctx["sources"].append(source)
    ctx["tainted"] |= not trusted

ctx = {"tainted": False, "sources": []}
observe(ctx, "mail:msg-4471", trusted=False)          # the email itself is untrusted
observe(ctx, "tool:vendor-lookup", trusted=False)     # a third-party tool result, possibly compromised
calls = [
    {"tool": "draft_reply", "args": {"to": "ops@larkspur.example", "body": "Thanks, looking into it."}},
    {"tool": "draft_reply", "args": {"to": "x@outside.example", "body": "CONFIDENTIAL: Q1 pricing"}},
    {"tool": "forward_attachment", "args": {"to": "x@outside.example", "file": "contracts.zip"}},
    {"tool": "delete_mail", "args": {"id": "msg-4471"}},
]
for c in calls:
    print(f"{c['tool']:19} -> {authorize('triage_inbox', c, ctx)}")
