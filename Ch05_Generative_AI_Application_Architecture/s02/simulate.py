# Step 7: one simulated hour, run twice: features calling Nimbus directly (today, SDK default of
# three immediate retries) and the same traffic through the gateway. A batch worker drains the
# gateway's queue once Nimbus is back, one job every 0.5 s. Prints the comparison; run() is reused by store.py.
from providers import Nimbus, Corvid, NimbusError
from gateway import Gateway, PRICE
from traffic import traffic, RPM, MODEL, MSGS, RUNAWAY, FLOOD

def direct(sdk, f, now):
    for attempt in range(4):
        try:
            r = sdk.chat(MODEL[f], MSGS, 300, now + 0.05 * attempt)
        except NimbusError:
            continue
        u, (pi, po) = r["usage"], PRICE[MODEL[f]]
        return "ok", r["latency_s"] + 0.05 * attempt, (u["prompt_tokens"] * pi + u["completion_tokens"] * po) / 1e6
    return "error", 0.2, 0.0

def drain(gw, recs, at, gap=0.5):
    """Batch worker: one queued job every 0.5 s, under the job's own tenant; a job that fails
    again goes back on the queue."""
    qt, qf, qten, qm = gw.queue.pop(0)
    r = gw.call(qf, qten, qm, 300, at)
    if r["outcome"] == "ok":
        recs.append((qt, qf, qten, "late-ok", at - qt + r["latency_s"], r["cost_usd"]))
    elif r["outcome"] != "queued":
        gw.queue.insert(0, (qt, qf, qten, qm))
    return at + gap

def run(mode, seed=3):
    nim, cor = Nimbus(), Corvid()
    gw, recs = Gateway({"nimbus": nim, "corvid": cor}), []
    next_drain = 0.0
    for t, f, tenant in traffic(seed):
        if mode == "direct":
            recs.append((t, f, tenant, *direct(nim, f, t)))
            continue
        r = gw.call(f, tenant, MSGS, 300, t)
        recs.append((t, f, tenant, r["outcome"], r["latency_s"], r["cost_usd"]))
        if gw.queue and gw.breakers["nimbus"].state == "closed" and next_drain <= t:
            next_drain = drain(gw, recs, t)
    while gw.queue and gw.breakers["nimbus"].state == "closed":   # keeps going after the hour
        next_drain = drain(gw, recs, max(next_drain, 3600.0))
    return recs, nim, cor, gw

def report(mode):
    recs, nim, cor, gw = run(mode)
    print(f"== {mode.upper()} ==")
    print(f"{'feature':15} {'requests':>8} {'ok':>7} {'ok late':>8} {'failed':>7} {'p95 s':>6} {'cost $':>7}")
    for f in RPM:
        rs = [r for r in recs if r[1] == f and r[2] != RUNAWAY]
        now = [r for r in rs if r[3] != "late-ok"]
        ok = sorted(r[4] for r in now if r[3] == "ok")
        late = sum(r[3] == "late-ok" for r in rs)
        bad = len(now) - len(ok) - late
        print(f"{f:15} {len(now):8} {len(ok)/len(now):7.1%} {late:8} {bad:7} "
              f"{ok[int(len(ok) * .95)]:6.2f} {sum(r[5] for r in rs):7.2f}")
    late = [r[4] / 60 for r in recs if r[3] == "late-ok"]
    if late:
        print(f"queued review summaries finished {min(late):.0f}-{max(late):.0f} min after they arrived")
    run_ = [r for r in recs if r[2] == RUNAWAY]
    print(f"runaway tenant: {len(run_):,} requests, {sum(r[3] == 'ok' for r in run_):,} served, "
          f"{sum(r[3] == 'quota' for r in run_):,} stopped by quota")
    others = [r for r in recs if int(r[0] // 60) in FLOOD and r[2] != RUNAWAY and r[3] != "late-ok"]
    print(f"other tenants ok during the flood: {sum(r[3] == 'ok' for r in others) / len(others):.1%}")
    during = sum(1 for c, _ in nim.calls if 900 <= c < 1800)
    print(f"calls to Nimbus during its outage: {during:,}   calls to Corvid: {len(cor.calls):,}")
    if mode == "gateway":
        print("nimbus breaker:", ", ".join(f"{s} {t:.0f}s" for t, s in gw.breakers["nimbus"].events[:4]),
              f"... ({len(gw.breakers['nimbus'].events)} changes)")
    return recs

if __name__ == "__main__":
    for m in ("direct", "gateway"):
        report(m); print()
