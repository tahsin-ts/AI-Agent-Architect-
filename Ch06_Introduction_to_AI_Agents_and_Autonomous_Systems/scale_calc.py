"""Step 8 worked numbers for scaling Juno. Labels: [S] simulated
with the mock (eval.py), [A] assumed, [D] derived from those."""
import math

DAY = 400_000          # [A] requests a day today
PEAK = 3.0             # [A] busiest hour / average hour
CALLS = 2.47           # [S] model API calls per request
TIN, TOUT = 410, 47    # [S] tokens per request, in and out
T_MODEL = 1.66         # [S] model time per request, s (mock)
TOOLS = 1.20           # [S] tool calls per request (264 / 220)
T_TOOL = 0.15          # [A] seconds per tool call
USD_IN, USD_OUT = 3e-6, 15e-6     # [A] $ per token
RPM_CAP, TPM_CAP = 10_000, 2_000_000   # [A] provider limits
PER_POD = 200          # [A] concurrent requests one async pod holds
WRITES, T_WRITE = 6.4, 0.005       # [A] DB writes/request, s each
STATIC = 120           # [A] cacheable prompt prefix per call
CACHE_PRICE = 0.1      # [A] cached tokens cost 10%

def erlang_c(c, a):
    """P(wait) in an M/M/c queue with offered load a = lam * W."""
    s = sum(a ** k / math.factorial(k) for k in range(c))
    top = a ** c / math.factorial(c) * c / (c - a)
    return top / (s + top)

W = T_MODEL + TOOLS * T_TOOL                        # [D]
cost = 0.4262 / 220            # [S] eval.py: $0.4262 for 220 runs
print(f"W = {T_MODEL} + {TOOLS} x {T_TOOL} = {W:.2f} s per request")
print(f"cost per request = {cost * 1000:.3f} m$")
print(" x  peak/s  in-flight  workers  pods   RPM      TPM     "
      "$/day   DB conns")
for x in (1, 10, 100):
    lam = DAY * x / 86400 * PEAK
    L = lam * W
    workers = math.ceil(L / 0.7)
    pods = math.ceil(workers / PER_POD)
    rpm = lam * CALLS * 60
    tpm = lam * (TIN + TOUT) * 60
    conns = lam * WRITES * T_WRITE
    print(f"{x:>3} {lam:7.1f} {L:10.1f} {workers:8} {pods:5} "
          f"{rpm:7,.0f} {tpm:10,.0f} {DAY * x * cost:8,.0f} "
          f"{conns:7.2f}")
lam1 = DAY / 86400 * PEAK
print(f"TPM limit reached at {TPM_CAP / (lam1 * (TIN + TOUT) * 60):.1f}"
      f"x; RPM limit at {RPM_CAP / (lam1 * CALLS * 60):.1f}x")
for c in (26, 30, 37):
    a = lam1 * W
    pw = erlang_c(c, a)
    wq = pw * W / (c - a)
    print(f"1x, {c} workers: load {a / c:.0%}, P(wait) {pw:.1%}, "
          f"mean wait {wq * 1000:.0f} ms")
cin = TIN - CALLS * STATIC + CALLS * STATIC * CACHE_PRICE
cc = cost - (TIN - cin) * USD_IN
print(f"prompt cache: input {TIN} -> {cin:.0f} eff. tokens; "
      f"{cost * 1000:.3f} -> {cc * 1000:.3f} m$ ({1 - cc / cost:.0%} less)")
print("sensitivity: traffic multiple at the first provider limit")
for calls in (2.47, 3.5, 5.0):
    row = []
    for peak in (2, 3, 5):
        lam = DAY / 86400 * peak
        rpm = lam * calls * 60
        tpm = lam * (TIN + TOUT) * calls / CALLS * 60
        row.append(f"{min(RPM_CAP / rpm, TPM_CAP / tpm):5.1f}x")
    print(f"  calls {calls:4}  peak 2, 3, 5: " + "  ".join(row))
