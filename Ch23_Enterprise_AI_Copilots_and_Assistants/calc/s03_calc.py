# Scenario 3 numbers: a customer assistant for 1.9 million policyholders.
# [A] assumed, [D] derived from the others, [M] measured in the pilot review.

DAY = 9_000                 # [A] conversations a day at full roll-out
PILOT_DAYS, PILOT_SHARE = 14, 0.04    # [A] 4% of web and app traffic
REVIEWED = 600              # [M] pilot conversations read by QA

# what QA found in the 600 reviewed vendor-pilot conversations [M]
FOUND = {
    "action taken that the customer did not ask for": 9,
    "write action with no confirmation shown": 128,
    "sensitive moment present (bereavement, debt, complaint)": 54,
    "  of which handled well (tone changed, person offered)": 17,
    "promised cover or a claim outcome": 11,
    "off-brand voice (QA score under 3 of 5)": 96,
    "handed to a person": 72,
    "  of which the customer had to repeat everything": 61,
}

# intents: share of conversations [M], tier, self-serve rate in the design [A]
# tier 0 answer, 1 read action, 2 confirmed write, 3 a person
INTENTS = [
    ("What does my policy cover?", .24, 0, .80),
    ("Send me a document", .15, 1, .95),
    ("Where is my claim?", .14, 1, .90),
    ("Change my address or contact", .10, 2, .85),
    ("Start a claim", .09, 2, .60),
    ("Change my payment date", .07, 2, .90),
    ("Cancel my policy", .05, 3, .00),
    ("Make a complaint", .04, 3, .00),
    ("Bereavement or hardship", .03, 3, .00),
    ("Anything else", .09, 0, .40),
]
AGENT_COST = 6.20           # [A] GBP to handle a contact by phone or chat
HANDLE_WARM, HANDLE_COLD = 7.5, 9.0     # [A] minutes with and without a summary
TOKENS = 6_000              # [A] tokens per conversation, all model calls
PRICE = 3.0 / 1e6 * 0.79    # [A] USD 3 per million tokens, in GBP
PEAK = 0.12                 # [A] share of a day's conversations in the busiest hour
SURGE, SURGE_FNOL = 5, 0.45 # [A] after a storm: 5x volume, 45% start a claim


def pilot():
    n = DAY * PILOT_SHARE * PILOT_DAYS
    return n, n / REVIEWED


def self_serve(intents=INTENTS):
    return sum(s * r for _, s, _, r in intents)


def escalations(day=DAY, intents=INTENTS):
    return day * (1 - self_serve(intents))


def agents_at_peak(day, minutes):
    return escalations(day) * PEAK * minutes / 60


def daily(day=DAY, intents=INTENTS):
    saved = day * self_serve(intents) * AGENT_COST
    model = day * TOKENS * PRICE
    return saved, model


# 5.6: the satisfaction score [M]
SURVEY = dict(shown_only_after="customer pressed 'that solved it'",
              conversations=5_040, pressed=1_310, answered=454,
              score=4.6, repeat_7d_all=0.31, repeat_7d_answered=0.08)

# 5.7: guided flows and search, no model: self-serve rates [A]
GUIDED = [(n, s, t, {0: .55, 1: .95, 2: .80, 3: .0}[t] if n != "Anything else"
           else .10) for n, s, t, _ in INTENTS]
GUIDED[4] = (GUIDED[4][0], GUIDED[4][1], 2, .55)    # claim form, no help
BUILD = {"assistant": 26, "guided flows": 14}       # [A] engineer-weeks

# the same 600 reviewed conversations replayed through the new design [S]
REPLAY = {
    "action taken that the customer did not ask for": 0,
    "write action with no confirmation shown": 0,
    "sensitive moment present (bereavement, debt, complaint)": 54,
    "  of which handled well (tone changed, person offered)": 51,
    "promised cover or a claim outcome": 0,
    "off-brand voice (QA score under 3 of 5)": 21,
    "handed to a person": 88,
    "  of which the customer had to repeat everything": 4,
}
LIVE_AGENTS = 60            # [A] chat and phone agents at the peak hour

if __name__ == "__main__":
    n, k = pilot()
    print("== Pilot review")
    print(f"pilot conversations {n:,.0f} [D]; reviewed {REVIEWED} [M]; "
          f"each reviewed one stands for {k:.1f}")
    for what, c in FOUND.items():
        print(f"  {what:<58}{c:>4}  {c / REVIEWED:6.1%}"
              f"  ~{c * k:,.0f} in the pilot")
    print("\n== Replay through the new design [S]")
    for what, c in REPLAY.items():
        print(f"  {what:<58}{FOUND[what]:>4} ->{c:>4}")
    print("\n== Intents and tiers")
    print(f"{'intent':<32}{'share':>6}  tier  self-serve")
    for name, s, t, r in INTENTS:
        print(f"{name:<32}{s:6.0%}{t:>6}{r:>11.0%}")
    print(f"weighted self-serve {self_serve():.1%} [D]; "
          f"to a person {escalations():,.0f} a day [D]")
    print("\n== People and money")
    for label, m in (("cold handover", HANDLE_COLD), ("warm handover", HANDLE_WARM)):
        print(f"agents busy at the peak hour, {label}: "
              f"{agents_at_peak(DAY, m):.1f} [D]")
    saved, model = daily()
    print(f"contacts avoided a day {DAY * self_serve():,.0f}; worth "
          f"GBP {saved:,.0f} [D]; model GBP {model:,.0f} [D]")
    print("\n== Storm surge")
    storm = [(n, s * (1 - SURGE_FNOL) / (1 - .09), t, r) for n, s, t, r in INTENTS]
    storm[4] = (storm[4][0], SURGE_FNOL, 2, storm[4][3])
    for label, fnol_rate in (("claim to a person", 0.0), ("claim form, draft claim", 0.60)):
        ints = [x if i != 4 else (x[0], x[1], 2, fnol_rate) for i, x in enumerate(storm)]
        e = escalations(DAY * SURGE, ints)
        print(f"{label:<26} to a person {e:,.0f} a day, agents at peak "
              f"{e * PEAK * HANDLE_WARM / 60:.0f} [D]")
    live = DAY * SURGE * sum(s for n, s, t, r in storm if n in
                             ("Make a complaint", "Bereavement or hardship"))
    print(f"storm mode: draft claims, callbacks booked, live chat only for "
          f"complaints and hardship: live {live:,.0f} a day, agents at peak "
          f"{live * PEAK * HANDLE_WARM / 60:.0f} of {LIVE_AGENTS} [D]")
    print("\n== Satisfaction score")
    s = SURVEY
    print(f"survey shown only after the customer pressed 'that solved it': "
          f"{s['pressed']:,} of {s['conversations']:,} ({s['pressed'] / s['conversations']:.0%})")
    print(f"answered {s['answered']} ({s['answered'] / s['conversations']:.0%} of all), "
          f"average {s['score']} of 5")
    print(f"contacted us again within 7 days: answered the survey "
          f"{s['repeat_7d_answered']:.0%}, everyone {s['repeat_7d_all']:.0%} [M]")
    print("\n== Guided flows against the assistant")
    for name, ints, wk in (("assistant", INTENTS, BUILD["assistant"]),
                           ("guided flows", GUIDED, BUILD["guided flows"])):
        sv, md = daily(DAY, ints)
        print(f"{name:<13} self-serve {self_serve(ints):.1%}  avoided GBP "
              f"{sv:,.0f}/day  model GBP {md if name == 'assistant' else 0:,.0f}/day  "
              f"build {wk} weeks")
    print("\n== Scale")
    for x in (1, 3, 10):
        d = DAY * x
        sv, md = daily(d)
        print(f"{x}x: {d:,} a day; {d * PEAK / 60:,.0f} a minute at peak; to a person "
              f"{escalations(d):,.0f}; agents at peak {agents_at_peak(d, HANDLE_WARM):.0f}; "
              f"model GBP {md:,.0f}/day; avoided GBP {sv:,.0f}/day")
