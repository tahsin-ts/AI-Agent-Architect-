"""Scenario 03 worked numbers: the notebook sandbox. Labels: [A] assumed, [D] derived."""
import math

NEW = 0.25            # [A] new sessions per second at peak (900 an hour)
ACTIVE = 8 * 60       # [A] seconds a session is in use
IDLE = 15 * 60        # [A] idle timeout, seconds
MEM, VCPU = 4, 2      # [A] GB and vCPU per session (default size)
HOST_MEM, HOST_CPU, USABLE = 256, 64, 0.85   # [A] per host, share usable
OVERCOMMIT = 4        # [A] vCPU overcommit: notebooks are idle most of the time
HOST_HOUR = 3.20      # [A] $ per host-hour
BOOT, WARM = 3.0, 0.4 # [A] cold microVM boot and settle; start from the warm pool, s
CELLS_H = 6_000       # [A] cell runs an hour at peak, mean 8 s each [A]

def poisson_quantile(mean, p):
    k, term = 0, math.exp(-mean)
    cdf = term
    while cdf < p:
        k += 1; term *= mean / k; cdf += term
    return k

def sizing(new, idle, mem):
    sessions = new * (ACTIVE + idle)                         # Little's law
    gb = sessions * mem
    by_mem = gb / (HOST_MEM * USABLE)
    by_cpu = sessions * VCPU / (HOST_CPU * OVERCOMMIT)
    hosts = math.ceil(max(by_mem, by_cpu))
    return sessions, gb, hosts

s, gb, h = sizing(NEW, IDLE, MEM)
print(f"sessions held = {NEW} x ({ACTIVE} + {IDLE}) s = {s:.0f} [D]")
print(f"memory = {s:.0f} x {MEM} GB = {gb / 1000:.2f} TB -> {h} hosts "
      f"(memory binds; cpu needs {s * VCPU / (HOST_CPU * OVERCOMMIT):.1f}) [D]")
print(f"cost = {h} hosts x ${HOST_HOUR}/h x 24 = ${h * HOST_HOUR * 24:,.0f} a day [D]")
busy = CELLS_H / 3600 * 8
print(f"cells running at once = {CELLS_H}/3600 x 8 s = {busy:.1f}; "
      f"share of held sessions computing {busy / s:.1%} [D]")
steady = poisson_quantile(NEW * BOOT, 0.99)
print(f"warm pool, steady peak: starts during one boot ~ Poisson({NEW * BOOT:.2f}); "
      f"99th percentile {steady} [D]")
burst = 2.5                                                  # [A] Monday 09:00, 300 in 2 min
need = poisson_quantile(burst * BOOT, 0.99)
print(f"warm pool, Monday burst {burst}/s: Poisson({burst * BOOT:.1f}) 99th percentile {need}, "
      f"and boots must keep up: {burst} x {BOOT} s = {burst * BOOT:.1f} in flight [D]")

print("\nscaling [D]")
print(f"{'x':>4}{'new/s':>7}{'sessions':>10}{'memory TB':>11}{'hosts':>7}{'pool 99%':>10}{'$/day':>9}")
for x in (1, 10, 100):
    s, gb, h = sizing(NEW * x, IDLE, MEM)
    pool = poisson_quantile(NEW * x * BOOT, 0.99)
    print(f"{x:>4}{NEW * x:>7.2f}{s:>10,.0f}{gb / 1000:>11.2f}{h:>7}{pool:>10}"
          f"{h * HOST_HOUR * 24:>9,.0f}")

print("\nsensitivity: hosts at 1x by idle timeout and session memory [D]")
print("  idle timeout     2 GB     4 GB     8 GB")
for idle in (5, 15, 30):
    print(f"  {idle:>9} min" + "".join(f"{sizing(NEW, idle * 60, m)[2]:>9}" for m in (2, 4, 8)))
