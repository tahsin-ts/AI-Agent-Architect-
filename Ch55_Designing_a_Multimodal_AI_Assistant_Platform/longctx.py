# 5.7 Alternative: no search. Put the unit's whole manual in the
# prompt and let the model read it. Same unit check, same verify.
import rag

TOKENS = lambda text: len(text) // 4       # ~4 characters a token

def answer(store, ask, budget=128_000, tenant="*"):
    unit, clash = rag.unit_from(ask.get("text", ""), ask.get("photo"),
                                ask.get("voice"))
    if clash:
        return {"status": "ask", "why": clash}
    pages = sorted((c for c in store.live(tenant)
                    if unit is None or c.model == unit),
                   key=lambda c: (c.page, c.id))
    if not pages:
        return {"status": "refused", "why": f"no manual for {unit}"}
    ctx, used = [], 0
    for c in pages:                         # in page order
        t = TOKENS(c.text)
        if used + t > budget:
            break                           # the rest is cut off
        ctx.append(c)
        used += t
    out = rag.read(ask, ctx)
    cited, why = rag.verify(out, ctx, unit)
    res = {"tokens": used, "cut": len(pages) - len(ctx)}
    if why:
        return dict(res, status="refused", why=why)
    return dict(res, status="answered", answer=out["value"],
                cite=cited.id)
