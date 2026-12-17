# Step 8: scaling the streaming path. [A] assumption, [D] documented limit, [S] from our runs
# (perf.py, dryrun.py, measure.py), [M] measured by Kestrel.
from model import TOKENS, MockModel
from sse import event, SSE_HEAD
from coalesce import coalesce

answer_s = MockModel.FIRST_TOKEN_S + len(TOKENS) * MockModel.PER_TOKEN_S
bytes_per = len(SSE_HEAD) + sum(len(event(i + 1, "token", t)) for i, t in enumerate(TOKENS))
T = [(MockModel.FIRST_TOKEN_S + i * MockModel.PER_TOKEN_S, t) for i, t in enumerate(TOKENS)]
co_bytes = len(SSE_HEAD) + sum(len(event(i, "token", c)) for i, c in coalesce(T))
rows = []
def line(label, value, tag):
    rows.append((label, value, tag)); print(f"  {label:62} {value:>20} {tag}")

line("planner turns per day (40,000 conversations x 6 turns)", "240,000", "[M]")
line("peak turns per second", "14", "[M]")
line("seconds one answer streams", f"{answer_s:.2f}", "[S]")
line("streams open at peak = 14 x answer time", f"{14 * answer_s:.0f}", "[S]")
line("token events per second at peak = open streams x 55", f"{14 * answer_s * 55:,.0f}", "[S]")
line("store writes per second if tokens are batched every 50 ms", f"{14 * answer_s * 20:,.0f}", "[S]")
line("bytes per answer on the wire (one event per token)", f"{bytes_per:,}", "[S]")
line("bytes per answer with 50 ms coalescing (108 events)", f"{co_bytes:,}", "[S]")
line("Q5 streams per core before answers slow down (perf.py)", "~100", "[S]")
line("pods at peak, one core each, 50% headroom", f"{14 * answer_s / 100 / 0.5:.1f} -> 3", "[S]")
line("store held for resume, 1 hour at peak (14 x 3,600 x bytes)", f"{14 * 3600 * bytes_per / 1e6:,.0f} MB", "[S]")
line("load balancer idle timeout", "10 s", "[D]")
line("longest tool call before a token", "12 s", "[M]")
line("heartbeat interval: half the idle timeout", "5 s", "[A]")
line("cancelled answers: tokens saved per abandoned stream (324 - 56)", "268", "[S]")
line("abandoned share of streams (stream_store ttft query: 198 of 2,000)", "10%", "[S]")
line("tokens saved per day = 240,000 x 10% x 268", f"{240000 * 0.10 * 268 / 1e6:.1f} M", "[S]")
line("next year at 3x: streams open at peak", f"{3 * 14 * answer_s:.0f}", "[A]")
line("next year at 3x: pods (store polling) / with LISTEN-NOTIFY at 400 a core", f"{3 * 14 * answer_s / 100 / 0.5:.0f} / 3 (failover floor)", "[A]")

import math
print("Scaling table at the peak: 1x / 3x / 10x [A]")
for m in (1, 3, 10):
    op = m * 14 * answer_s
    line(f"{m}x: streams open at peak", f"{op:,.0f}", "[S]")
    line(f"{m}x: token events per second", f"{op * 55:,.0f}", "[S]")
    line(f"{m}x: pods, store polling at 100 a core, 50% headroom", f"{max(3, math.ceil(op / 50))}", "[A]")
    line(f"{m}x: pods with LISTEN-NOTIFY at 400 a core", f"{max(3, math.ceil(op / 200))}", "[A]")
    line(f"{m}x: store writes per second, batched every 50 ms", f"{op * 20:,.0f}", "[S]")
    line(f"{m}x: store held for resume, 1 hour", f"{m * 14 * 3600 * bytes_per / 1e9:,.2f} GB", "[S]")
print("Sensitivity at 1x [S]")
for toks in (162, 324, 648):
    a = MockModel.FIRST_TOKEN_S + toks * MockModel.PER_TOKEN_S
    line(f"answer of {toks} tokens: seconds / streams open at peak", f"{a:.2f} / {14 * a:.0f}", "[S]")
for share in (0.05, 0.10, 0.20):
    line(f"abandoned share {share:.0%}: tokens saved per day", f"{240000 * share * 268 / 1e6:.1f} M", "[S]")
for hb in (2, 5, 9):
    line(f"heartbeat every {hb} s: pings per stream in a 12 s tool call", f"{12 // hb}", "[S]")
