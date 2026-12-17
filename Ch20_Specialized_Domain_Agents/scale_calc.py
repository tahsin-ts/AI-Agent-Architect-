"""Step 8 worked numbers for scaling the Filing Desk. Labels: [S] simulated with the mock model
(compare_designs.py, desk_demo.py), [A] assumed, [D] derived from those."""
import math

NIGHT = 600                     # [A] filings on the peak night today
WINDOW_H = 3.0                  # [A] last filing lands 02:00, drafts due 05:00 (1 h review buffer to 06:00)
CALLS, TIN, TOUT = 8.86, 5511, 318      # [S] tool loop, per draft (compare_designs.py)
SEC = 10.4                      # [S] model seconds per draft, one worker, faults included
S_CALLS, S_TIN, S_TOUT, S_SEC = 1.3, 1174, 184, 1.5   # [S] structured alternative, per draft
USD_IN, USD_OUT = 3e-6, 15e-6   # [A] mock prices per token
RPM_CAP, TPM_CAP = 2_000, 1_000_000     # [A] provider limits on the firm's key
WRITES = 10                     # [A] DB writes per draft: claim, 7 checkpoints, publish, log
HEADROOM = 0.7                  # [A] plan workers to 70% busy

def row(n, calls, tin, tout, sec):
    lam = n / (WINDOW_H * 3600)                  # [D] drafts per second if all wait for the window
    inflight = lam * sec                         # [D] Little's law L = lambda x W
    workers = max(1, math.ceil(inflight / HEADROOM))
    rpm = lam * calls * 60; tpm = lam * (tin + tout) * 60
    cost = n * (tin * USD_IN + tout * USD_OUT)
    return lam, inflight, workers, rpm, tpm, cost, lam * WRITES

print(f"W = {SEC} s per draft (tool loop), {S_SEC} s (structured)")
print("design      x  filings  drafts/s  in-flight workers     RPM       TPM   $/night  DB writes/s")
for name, p in (("tool loop", (CALLS, TIN, TOUT, SEC)), ("structured", (S_CALLS, S_TIN, S_TOUT, S_SEC))):
    for x in (1, 10, 100):
        n = NIGHT * x
        lam, L, w, rpm, tpm, cost, wr = row(n, *p)
        flag = " over RPM" if rpm > RPM_CAP else ""
        flag += " over TPM" if tpm > TPM_CAP else ""
        print(f"{name:10s} {x:>3} {n:8,} {lam:9.2f} {L:10.1f} {w:7} {rpm:7,.0f} {tpm:9,.0f} {cost:9,.0f} {wr:10.1f}{flag}")

lam1 = NIGHT / (WINDOW_H * 3600)
print(f"tool loop hits RPM at {RPM_CAP / (lam1 * CALLS * 60):.1f}x and TPM at "
      f"{TPM_CAP / (lam1 * (TIN + TOUT) * 60):.1f}x")
print(f"structured hits RPM at {RPM_CAP / (lam1 * S_CALLS * 60):.1f}x and TPM at "
      f"{TPM_CAP / (lam1 * (S_TIN + S_TOUT) * 60):.1f}x")
print(f"one worker, tool loop: {3600 / SEC:.0f} drafts per hour; 600 drafts take {600 * SEC / 3600:.2f} worker-hours")

print("\nsensitivity at 10x (6,000 filings), fleet planned for 9 workers")
print("model s/call   fault rate   calls/draft  s/draft  workers needed  hours with 9   in window")
for t_call in (1.0, 2.0, 4.0):
    for fault in (0.06, 0.15, 0.30):
        calls = 8.0 * (1 + fault * 1.4)          # [A] each fault costs about 1.4 extra calls
        sec = calls * t_call + 8.0 * fault * 2   # [A] plus backoff, about 2 s per fault
        lam = 6000 / (WINDOW_H * 3600)
        w = math.ceil(lam * sec / HEADROOM); hours = 6000 * sec / 9 / 3600
        print(f"{t_call:13.1f} {fault:12.0%} {calls:12.1f} {sec:8.1f} {w:15} {hours:13.1f}   "
              f"{'yes' if hours <= WINDOW_H else 'NO'}")

print("\nrestatement: 120 filings get version 2 at 04:00, drafts due 05:00")
for workers in (4, 9):
    print(f"  {workers} workers: {120 * SEC / workers / 60:.1f} min for 120 new drafts")
