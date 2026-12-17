"""Scenario 01 worked numbers: load, context cost, storage, scaling and sensitivity.

Every input is an assumption for the interview [A]; every printed result is derived [D].
Run: python3 calc_state.py
"""
CONV_DAY = 40_000          # conversations a day [A]
TURNS = 6                  # turns per conversation on average [A]
PEAK = 5                   # busiest hour is 5x the hourly mean [A]
PLAN_SHARE = 0.15          # share of turns that are full plans [A]
PLAN_S, SHORT_S = 30, 4    # seconds per plan / per short answer [A]
SYS = 1_000                # system prompt + tool schemas, tokens [A]
USER, ASSIST, TOOL = 120, 400, 1_200   # tokens per user msg, answer, tool results [A]
STATE, SUMMARY = 300, 400  # trip state fields, rolling summary [A]
KEEP = 4                   # last turns kept in full when assembling [A]
P_IN, P_OUT = 2.50, 10.00  # $ per 1M tokens [A]
WINDOW = 32_000            # context window of the chosen model [A]


def full_tokens(t):
    """Input tokens on turn t when every earlier turn is sent again."""
    return SYS + USER + TOOL + (t - 1) * (USER + ASSIST + TOOL)


def assembled_tokens(t):
    """Trip state + summary of older turns + last KEEP turns without old tool output."""
    older = max(0, t - 1 - KEEP)
    return (SYS + USER + TOOL + STATE + (SUMMARY if older else 0)
            + min(t - 1, KEEP) * (USER + ASSIST))


def cost(tokens_in):
    return (tokens_in * P_IN + ASSIST * P_OUT) / 1e6


def per_conv(fn, turns):
    return sum(cost(fn(t)) for t in range(1, turns + 1))


def load(x=1):
    turns = CONV_DAY * TURNS * x
    avg = turns / 86_400
    peak = avg * PEAK
    plans = peak * PLAN_SHARE * PLAN_S
    short = peak * (1 - PLAN_SHARE) * SHORT_S
    return turns, avg, peak, plans, short


def main():
    turns, avg, peak, plans, short = load()
    print("1. Load [D]")
    print(f"   turns a day          {turns:,}")
    print(f"   turns a second       {avg:.2f} average, {peak:.1f} at peak")
    print(f"   plans in flight      {plans:.1f} at peak  -> 70 worker slots")
    print(f"   short answers        {short:.1f} in flight at peak")
    print()
    print("2. Context per turn [D]")
    print("   turn   full history   assembled")
    for t in (1, 2, 3, 4, 5, 6, 10, 20):
        f, a = full_tokens(t), assembled_tokens(t)
        flag = "  over the window" if f > WINDOW else ""
        print(f"   {t:>4} {f:>13,} {a:>11,}{flag}")
    fa = sum(full_tokens(t) for t in range(1, TURNS + 1)) / TURNS
    aa = sum(assembled_tokens(t) for t in range(1, TURNS + 1)) / TURNS
    cf, ca = cost(fa), cost(aa)
    print(f"   average over {TURNS} turns: full {fa:,.0f}, assembled {aa:,.0f}")
    print(f"   cost per turn: full ${cf:.4f}, assembled ${ca:.4f}")
    print(f"   per day: full ${cf * turns:,.0f}, assembled ${ca * turns:,.0f},"
          f" saves ${(cf - ca) * turns:,.0f}")
    first = next(t for t in range(1, 99) if full_tokens(t) > WINDOW)
    print(f"   full history passes the {WINDOW:,}-token window at turn {first}")
    print()
    print("3. Storage [D]")
    redis_mb = CONV_DAY * 8 / 1024          # 8 KB session per live conversation [A]
    log_gb = turns * 6 / 1024 / 1024        # 6 KB per logged turn incl. tool calls [A]
    trip_gb = CONV_DAY * 2 / 1024 / 1024    # 2 KB trip state per conversation [A]
    print(f"   Redis sessions (24 h)   {redis_mb:,.0f} MB")
    print(f"   Postgres log            {log_gb:.2f} GB a day, {log_gb * 90:,.0f} GB for 90 days")
    print(f"   trip state              {trip_gb * 1024:,.0f} MB a day, {trip_gb * 90:.1f} GB for 90 days")
    print(f"   Postgres writes         {peak * 2:.0f} a second at peak (turn + state)")
    print()
    print("4. Scaling [D]")
    print("   x      turns/s peak  plans in flight  slots  Redis MB  log GB 90d  $ a day")
    for x in (1, 10, 100):
        _, _, pk, pl, _ = load(x)
        slots = round(pl * 1.12 / 10) * 10
        print(f"   {x:<4} {pk:>13.1f} {pl:>16.1f} {slots:>6} {redis_mb * x:>9,.0f}"
              f" {log_gb * 90 * x:>11,.0f} {ca * turns * x:>8,.0f}")
    print()
    print("5. Sensitivity: cost per conversation [D]")
    print("   turns   full history   assembled   ratio")
    for n in (4, 6, 12, 20):
        f, a = per_conv(full_tokens, n), per_conv(assembled_tokens, n)
        print(f"   {n:>5} {f:>13.4f} {a:>11.4f} {f / a:>7.1f}x")


if __name__ == "__main__":
    main()
