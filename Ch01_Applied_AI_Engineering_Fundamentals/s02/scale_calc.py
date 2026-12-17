# Step 7: what the cascade needs at 1x, 10x and 100x Kestrel's volume. Labels: [A] assumption,
# [D] derived, [S] from the scenario's own runs (out/*.txt), [M] measured on this machine (out/perf.txt).
VOLUME = 3_500_000          # notes a month [A]
PEAK = 3.0                  # busiest hour vs the average hour [A]
SHARE = 0.135               # LLM share on the month mix after retrain [S] (compare_designs.txt)
TOK_IN, TOK_OUT = 1_910, 6  # tokens a call [S] (mock_llm: prompt + note)
P_IN, P_OUT = 3.00, 15.00   # $ per million tokens [A]
LAT = 0.85                  # s a call [A]
NB_MS = 0.03                # ms a cascade decision [M] rounded up from perf.txt
RPM, TPM = 4_000, 2_000_000 # provider limits for our tier [A]

def row(scale, share=SHARE, price=1.0):
    per_s = VOLUME * scale / (30 * 86_400)            # [D]
    peak = per_s * PEAK                               # [D]
    calls = peak * share                              # [D]
    inflight = calls * LAT                            # Little's law [D]
    tpm = calls * 60 * (TOK_IN + TOK_OUT)             # [D]
    month = VOLUME * scale * share * (TOK_IN * P_IN + TOK_OUT * P_OUT) / 1e6 * price
    cpu = peak * NB_MS / 1000                         # cores busy [D]
    return per_s, peak, calls, inflight, tpm, month, cpu

if __name__ == "__main__":
    print("scale  notes/s avg  peak/s  LLM calls/s  in flight  tokens/min   $/month  NB cores  fits limits")
    for s in (1, 10, 100):
        a, p, c, f, t, m, cpu = row(s)
        ok = "yes" if c * 60 <= RPM and t <= TPM else "no: " + ("tokens" if t > TPM else "requests")
        print(f"{s:>4}x  {a:11.1f}  {p:6.1f}  {c:11.2f}  {f:9.2f}  {t:10,.0f}  {m:8,.0f}  {cpu:8.4f}  {ok}")
    print("sensitivity at 1x ($/month):")
    base = row(1)[5]
    for name, kw in [("LLM share 13.5% -> 25% (two new carriers live)", {"share": 0.25}),
                     ("LLM share 13.5% -> 40% (a carrier changes its codes)", {"share": 0.40}),
                     ("price doubles", {"price": 2.0}),
                     ("prompt cut to 600 tokens (no examples)", {"price": (600 * P_IN + TOK_OUT * P_OUT) / (TOK_IN * P_IN + TOK_OUT * P_OUT)})]:
        print(f"  {name:<52} ${row(1, **kw)[5]:>8,.0f}  ({row(1, **kw)[5] / base:.1f}x)")
    t100 = row(100)[4]
    print(f"at 100x the token limit is passed by {t100 / TPM:.1f}x: ask for a higher tier, cut the prompt,"
          f" or raise the threshold only for carriers whose notes are cheap to fix")
