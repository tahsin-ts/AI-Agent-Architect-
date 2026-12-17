# Scenario 01 worked numbers: Skylark Air, fine-tune vs RAG vs prompting. Every input is assumed [A]; the
# arithmetic on them is exact [D]. Run: python3 calc_policy.py
MIX = {"knowledge": 0.70, "behaviour": 0.21, "format": 0.09}                      # [A] 400 failures by cause
FIX = {"P": {"knowledge": .05, "behaviour": .40, "format": .90},                  # [A] share of each kind fixed
       "R": {"knowledge": .80, "behaviour": 0, "format": 0},
       "S": {"knowledge": .10, "behaviour": .75, "format": .95},
       "D": {"knowledge": .30, "behaviour": .10, "format": 0}}
RULES, CHANGES = 1800, 40                                                         # [A] rules; changes a week
CONV, ESC = 180_000, 0.06                                                         # [A] conversations; escalation rate
FAIL_ESC = 0.55                                                                   # [A] escalations caused by a fixable failure

def combo(*opts, d_knowledge=None):
    """Best fix per kind across the options used together (the larger share wins, no double counting)."""
    tot = 0
    for k, m in MIX.items():
        best = max((d_knowledge if (o == "D" and k == "knowledge" and d_knowledge is not None) else FIX[o][k])
                   for o in opts)
        tot += m * best
    return tot

print("SHARE OF FAILURES FIXED [D]")
for name, opts in [("P prompt + schema", "P"), ("D fine-tune on the manual, launch", "D"),
                   ("P + R", "PR"), ("P + R + S", "PRS"), ("P + D", "PD")]:
    print(f"  {name:<36}{combo(*opts):6.1%}")
print("\nD GOES STALE: rules unchanged after w weeks = (1 - 40/1800)^w; D's knowledge fix = 30% x that [D]")
for w in (0, 4, 12, 26, 52):
    keep = (1 - CHANGES / RULES) ** w
    print(f"  week {w:>2}: rules still as trained {keep:6.1%}   D fixes {combo('D', d_knowledge=.30 * keep):6.1%}"
          f"   P+D {combo('P', 'D', d_knowledge=.30 * keep):6.1%}")
print("  retrain every 4 weeks: average knowledge share right =",
      f"{sum((1 - CHANGES / RULES) ** (w / 7) for w in range(28)) / 28:.1%} of what launch had")
esc = CONV * ESC
print(f"\nESCALATIONS a month {esc:,.0f} [D]; avoidable (x{FAIL_ESC}) {esc * FAIL_ESC:,.0f} [D]")
for name, opts in [("P", "P"), ("D at launch", "D"), ("P + R", "PR"), ("P + R + S", "PRS")]:
    print(f"  {name:<14} escalations avoided a month {esc * FAIL_ESC * combo(*opts):6,.0f}")
TOK_IN, RETR, RULE_TOK, PRICE = 1.0, 3, 700, 1.0                                  # [A] $/M input tokens
rag_tok = CONV * RETR * RULE_TOK
print(f"\nCOSTS A MONTH [D]")
print(f"  RAG tokens: {CONV:,} x {RETR} rules x {RULE_TOK} tokens = {rag_tok / 1e6:,.0f}M tokens -> ${rag_tok / 1e6 * PRICE:,.0f}")
print(f"  RAG index and pipeline [A] $1,500 -> RAG total ${rag_tok / 1e6 * PRICE + 1500:,.0f}")
print(f"  LoRA SFT hosting [A] $600; one training run [A] $400")
print(f"  D kept fresh: retrain weekly 52 x $2,000 [A] / 12 = ${52 * 2000 / 12:,.0f} a month + $600 hosting")
TURNS, PROMPT_TOK, SHORT_TOK = 6, 1200, 300                                       # [A]
saved = CONV * TURNS * (PROMPT_TOK - SHORT_TOK) / 1e6 * PRICE
print(f"\nPROMPT BREAK-EVEN: a behaviour adapter could cut the 900-word prompt ({PROMPT_TOK} tokens) to {SHORT_TOK}")
print(f"  tokens saved: {CONV:,} x {TURNS} turns x {PROMPT_TOK - SHORT_TOK} = "
      f"{CONV * TURNS * (PROMPT_TOK - SHORT_TOK) / 1e6:,.0f}M -> ${saved:,.0f} a month vs $600 hosting")
for k in (1, 10, 100):
    s = saved * k
    print(f"  at {k:>3}x conversations: saved ${s:>9,.0f} vs hosting $600 -> {'adapter pays' if s > 600 else 'prompt cheaper'}")
print("\nSCALING (P + R) [D]")
for k in (1, 10, 100):
    print(f"  {k:>3}x: {CONV * k:>10,} conversations, RAG tokens ${rag_tok * k / 1e6 * PRICE:>8,.0f} + index "
          f"${1500 * (1 if k == 1 else 3 if k == 10 else 12):>6,} [A], queries a second at peak "
          f"{CONV * k * 4 / 30 / 86400 * 3:>6.1f}")
print("\nSENSITIVITY: P + R share fixed, by knowledge share of failures and R's knowledge fix [D]")
print("  knowledge share ->   50%     70%     85%")
for rk in (.6, .8, .9):
    row = []
    for ks in (.5, .7, .85):
        rest = 1 - ks; b, f = rest * 0.7, rest * 0.3
        row.append(ks * max(rk, .05) + b * .40 + f * .90)
    print(f"  R fixes {rk:.0%} of knowledge " + "  ".join(f"{v:6.1%}" for v in row))
print("  D at launch if its knowledge fix were 50% (not 30%):", f"{combo('D', d_knowledge=.5):.1%}")
