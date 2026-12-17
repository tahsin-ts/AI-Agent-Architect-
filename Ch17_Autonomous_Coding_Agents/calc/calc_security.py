# Scenario 06 sizing. 200 agent runs a week, 15% from outside contributors [A, old story].
runs, outside = 200, .15
scan_ms, policy_us, proxy_ms = 1.0, 0.9, 2.0        # scan, policy [M] perf_security.py; proxy hop [A]
calls_per_run, kb_out = 60, 300                    # tool calls and KB of output per run [A]
print(f"outside-triggered runs: {runs * outside:.0f}/week; each waits for a maintainer label")
added = calls_per_run * (policy_us / 1000 + proxy_ms * .2) + kb_out / 300 * scan_ms
print(f"added time per run: {added:.0f} ms (policy {calls_per_run * policy_us / 1000:.2f} ms, "
      f"proxy on 20% of calls {calls_per_run * proxy_ms * .2:.0f} ms, scanner {kb_out / 300 * scan_ms:.1f} ms)")
gated = runs * .08                                  # 8% of PRs touch deps, CI or permissions [A]
print(f"PRs needing a maintainer gate: {gated:.0f}/week at 6 min each = {gated * 6 / 60:.1f} h/week")
for x in (1, 3, 10):
    print(f"  {x:>2}x runs: {runs * x:>5}/week, gates {gated * x:>4.0f} = {gated * x * 6 / 60:>4.1f} h, "
          f"canary checks {runs * x:>5}, red-team replay {100 * x if x < 10 else 1000} attacks/night")
