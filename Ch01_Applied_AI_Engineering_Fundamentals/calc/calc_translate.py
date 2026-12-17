"""Scenario 05 worked numbers: Lumen Stays, build vs buy vs customise for listing translation.

Every input is an assumption for the interview [A]; results are derived [D].
Run: python3 calc_translate.py   (output saved to out/calc_translate.txt)
"""
import math

VOL = 18_000_000                 # [A] translations a month (2M listings x 9 languages, with updates)
TIN, TOUT = 550, 300             # [A] tokens in and out per translation
MONTHS = 36
PEOPLE_API, PEOPLE_HOST = 4_000, 16_000      # [A] quarter of an engineer vs one engineer, dollars a month
GPU_MONTH = 5_500                # [A] 3 GPUs at today's volume
OPTIONS = {   # name: (price in, price out per M tokens, fixed people, gpus at 1x, retrain a month, one-off, quality)
    "A large API": (5.00, 15.00, PEOPLE_API, 0, 0, 0, 0.96),
    "B mid API": (0.60, 2.40, PEOPLE_API, 0, 0, 0, 0.92),
    "C open 8B self-host": (0, 0, PEOPLE_HOST, GPU_MONTH, 0, 60_000, 0.84),
    "D fine-tuned 8B": (0, 0, PEOPLE_HOST, GPU_MONTH, 2_000, 80_000, 0.94)}


def monthly(name, v=1.0):
    pin, pout, people, gpu, retrain, _, _ = OPTIONS[name]
    per = (TIN * pin + TOUT * pout) / 1e6
    return VOL * v * per + people + gpu * v + retrain


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return mid - half, mid + half


def main():
    print("== 1. Cost per translation and three-year cost of ownership [D]")
    for name, (pin, pout, people, gpu, retrain, oneoff, q) in OPTIONS.items():
        per = (TIN * pin + TOUT * pout) / 1e6
        m = monthly(name)
        print(f"  {name:20s} per translation ${per:.5f}; a month ${m:,.0f}; one-off ${oneoff:,}; "
              f"3 years ${m*MONTHS + oneoff:,.0f}; quality {q:.0%}")
    save = monthly("A large API") - monthly("B mid API")
    print(f"  switching A -> B saves ${save:,.0f} a month, ${save*MONTHS:,.0f} over 3 years")

    print("\n== 2. Break-even between B and D (people in, one-off out) [D]")
    fb, vb = PEOPLE_API, VOL * (TIN * 0.60 + TOUT * 2.40) / 1e6
    fd, vd = PEOPLE_HOST + 2_000, GPU_MONTH
    v = (fd - fb) / (vb - vd)
    print(f"  B = ${fb:,} + ${vb:,.0f} x v;  D = ${fd:,} + ${vd:,} x v  ->  v = {fd-fb:,} / {vb-vd:,.0f} = {v:.2f}")
    for vv in (1.0, 1.55, 3.0):
        print(f"  at {vv:.2f}x: B ${monthly('B mid API', vv):,.0f}, D ${monthly('D fine-tuned 8B', vv):,.0f} a month")
    oneoff_payback = 80_000 / (monthly("B mid API", 1.55) - monthly("D fine-tuned 8B", 1.55))
    print(f"  at 1.55x D's one-off $80,000 pays back in {oneoff_payback:.1f} months")

    print("\n== 3. Can 600 ratings tell the options apart? Wilson 95% intervals [D]")
    for name, (*_, q) in OPTIONS.items():
        k = round(q * 600)
        lo, hi = wilson(k, 600)
        print(f"  {name:20s} {k}/600 = {q:.0%}  ({lo:.1%} - {hi:.1%})")
    p1, p2 = 0.92, 0.94
    n = (1.96 + 0.84) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2
    print(f"  ratings per option to tell 92% from 94% (95% confidence, 80% power): {math.ceil(n):,}")
    print("  paired design: rate the same 600 source texts under both; count where they disagree")

    print("\n== 4. GPUs for the self-hosted model [D]")
    out_tokens = VOL * TOUT
    avg = out_tokens / (30 * 86400)
    print(f"  output tokens a month {out_tokens/1e9:.1f} B; average {avg:,.0f} tokens/s; peak 3x {3*avg:,.0f}/s")
    print(f"  one GPU serves about 2,500 tokens/s batched [A] -> {math.ceil(3*avg/2500)} GPUs at 1x")

    print("\n== 5. Scaling: 1x, 1.55x (14 languages), 10x [D]")
    print(f"  {'':30s}{'1x':>12s}{'1.55x':>12s}{'10x':>12s}")
    for lab, f in [("translations a month", lambda k: VOL * k),
                   ("A large API $ a month", lambda k: monthly("A large API", k)),
                   ("B mid API $ a month", lambda k: monthly("B mid API", k)),
                   ("D fine-tuned $ a month", lambda k: monthly("D fine-tuned 8B", k)),
                   ("D GPUs", lambda k: math.ceil(3 * avg * k / 2500)),
                   ("B requests a second, peak 3x", lambda k: VOL * k / (30 * 86400) * 3)]:
        print(f"  {lab:30s}" + "".join(f"{f(k):>12,.0f}" for k in (1, 1.55, 10)))

    print("\n== 6. Sensitivity: cheaper option a month, B's price x volume [D]")
    print("  " + "B price".ljust(12) + "".join(f"{v:>24s}" for v in ("1x", "1.55x", "3x")))
    for mult in (0.5, 1.0, 2.0):
        row = []
        for vv in (1.0, 1.55, 3.0):
            b = PEOPLE_API + vb * mult * vv
            d = monthly("D fine-tuned 8B", vv)
            row.append(f"{'B' if b < d else 'D'} (B ${b/1000:.1f}k, D ${d/1000:.1f}k)")
        print(f"  x{mult:<11}" + "".join(f"{r:>24s}" for r in row))


if __name__ == "__main__":
    main()
