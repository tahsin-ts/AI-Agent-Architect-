# Scenario 4 numbers: a developer copilot for 340 engineers.
# [A] assumed, [D] derived from the others, [S] simulated replay, [M] measured.

ENGINEERS, CONTRACTORS = 340, 60      # [A]
REPOS, RESTRICTED = 420, 14           # [A] restricted: pricing, fraud, payments
PILOT_ENG, PILOT_DAYS = 40, 10        # [A] 8 of them contractors

# what the pilot logs showed [M]
SHOWN = 48_000                        # inline suggestions shown
ACCEPTED = 14_880                     # pressed Tab
KEPT_30MIN = 8_333                    # still in the file 30 minutes later
FOUND = {
    "suggestions to contractors quoting restricted repos": 23,
    "suggestions holding a credential-shaped string": 4,
    "accepted suggestions calling a retired internal API": 2_680,
    "review comments posted": 1_140,
    "  on pull requests": 212,
    "  comments that led to a code change": 137,
    "  real bugs flagged, then missed by the reviewer": 2,
}
LAT_P95_MS = 1_900                    # [M] inline suggestion, end to end

# the same pilot replayed through the design [S]
REPLAY = {"restricted": 0, "credential": 0, "retired_api": 120,
          "accept": 0.34, "kept": 0.78,
          "comments": 236, "changed": 137}

# 5.6: where the 2,680 retired-API suggestions took their snippet from [M]
RETIRED_SOURCE = [("old release branches (9 indexed)", 1_635),
                  ("vendored copy of the old client", 724),
                  ("default branch: a 2023 example in docs/", 321)]
INDEXED_BRANCHES, DEFAULT_ONLY_FILES = 3_870_000, 610_000   # [M] files indexed

# 5.7: an off-the-shelf copilot with no company context [S]
PLAIN = {"accept": 0.24, "kept": 0.72, "restricted": 0, "retired_api": 0,
         "internal_names_wrong": 0.38, "build_weeks": 1}
OURS_BUILD_WEEKS = 12                 # [A]

# context budget for an inline suggestion, tokens [A]
CONTEXT = [("code before the cursor", 900), ("code after the cursor", 300),
           ("definitions of names used nearby", 450), ("one similar snippet", 250),
           ("instructions", 100)]
LATENCY = [("editor to gateway", 40), ("access check (cached)", 5),
           ("build context and search", 45), ("small model, 60 tokens", 210),
           ("filters: secrets, licence", 15), ("back to the editor", 40)]

# use per engineer per working day [A]
INLINE_REQ, INLINE_IN, INLINE_OUT = 400, 2_000, 60
CHAT_REQ, CHAT_IN, CHAT_OUT = 25, 8_000, 500
PR_PER_ENG, REVIEW_IN, REVIEW_OUT = 0.6, 20_000, 800
SMALL = (0.20, 0.80)                  # [A] USD per million tokens in, out
LARGE = (3.00, 15.00)
DAYS = 21
SAVED_MIN, RATE = 25, 70              # [A] minutes saved a day, USD an hour


def cost_day(n=ENGINEERS):
    inline = n * INLINE_REQ * (INLINE_IN * SMALL[0] + INLINE_OUT * SMALL[1]) / 1e6
    chat = n * CHAT_REQ * (CHAT_IN * LARGE[0] + CHAT_OUT * LARGE[1]) / 1e6
    review = n * PR_PER_ENG * (REVIEW_IN * LARGE[0] + REVIEW_OUT * LARGE[1]) / 1e6
    return inline, chat, review


def peak_rps(n=ENGINEERS):
    # 40% of inline requests land in the busiest 3 hours [A]
    return n * INLINE_REQ * 0.40 / (3 * 3600)


def index_updates(n=ENGINEERS):
    # one merge a day per 2 engineers, each re-indexing about 6 files [A]
    return n / 2 * 6


if __name__ == "__main__":
    print("== Pilot logs")
    print(f"engineers {PILOT_ENG} for {PILOT_DAYS} days; suggestions shown {SHOWN:,}")
    print(f"accepted {ACCEPTED:,} ({ACCEPTED / SHOWN:.0%}); still there after 30 min "
          f"{KEPT_30MIN:,} ({KEPT_30MIN / ACCEPTED:.0%} of accepted, "
          f"{KEPT_30MIN / SHOWN:.1%} of shown)")
    for what, c in FOUND.items():
        print(f"  {what:<52}{c:>6,}")
    print(f"comments per pull request {FOUND['review comments posted'] / 212:.1f}; "
          f"led to a change {137 / 1140:.0%}")
    print(f"inline suggestion p95 {LAT_P95_MS:,} ms")
    print("\n== Replay through the design [S]")
    r = REPLAY
    print(f"restricted quotes {FOUND['suggestions to contractors quoting restricted repos']}"
          f" -> {r['restricted']}; credentials 4 -> {r['credential']}; "
          f"retired API 2,680 -> {r['retired_api']}")
    print(f"accepted {ACCEPTED / SHOWN:.0%} -> {r['accept']:.0%}; kept after 30 min "
          f"{KEPT_30MIN / ACCEPTED:.0%} -> {r['kept']:.0%}; kept of shown "
          f"{KEPT_30MIN / SHOWN:.1%} -> {r['accept'] * r['kept']:.1%}")
    print(f"review comments 1,140 -> {r['comments']} ({r['comments'] / 212:.1f} a PR); "
          f"led to a change {137 / 1140:.0%} -> {r['changed'] / r['comments']:.0%}")
    print("\n== Where the retired-API snippets came from")
    for what, c in RETIRED_SOURCE:
        print(f"  {what:<44}{c:>6,}  {c / 2680:5.0%}")
    print(f"files indexed: all branches {INDEXED_BRANCHES:,}; default branch only "
          f"{DEFAULT_ONLY_FILES:,} ({DEFAULT_ONLY_FILES / INDEXED_BRANCHES:.0%})")
    print("\n== Off-the-shelf copilot against the design [S]")
    for name, a, k, w in (("off-the-shelf, no context", PLAIN["accept"], PLAIN["kept"],
                           PLAIN["build_weeks"]),
                          ("design with company context", REPLAY["accept"],
                           REPLAY["kept"], OURS_BUILD_WEEKS)):
        print(f"{name:<28} accepted {a:.0%}, kept {k:.0%}, kept of shown {a * k:.1%}, "
              f"build {w} weeks")
    print(f"off-the-shelf: suggestions that guess an internal name wrongly "
          f"{PLAIN['internal_names_wrong']:.0%} of those using one")
    print("\n== Inline context and latency")
    for what, t in CONTEXT:
        print(f"  {what:<36}{t:>6} tokens")
    print(f"  {'total':<36}{sum(t for _, t in CONTEXT):>6} tokens")
    for what, ms in LATENCY:
        print(f"  {what:<36}{ms:>6} ms")
    print(f"  {'total, typical':<36}{sum(ms for _, ms in LATENCY):>6} ms (budget 400)")
    print("\n== Cost and time")
    i, c, rv = cost_day()
    tot = i + c + rv
    print(f"a day: inline ${i:,.0f}, chat ${c:,.0f}, review ${rv:,.0f}; total ${tot:,.0f}")
    print(f"a month ({DAYS} days) ${tot * DAYS:,.0f}; per engineer "
          f"${tot * DAYS / ENGINEERS:,.0f}")
    saved = ENGINEERS * SAVED_MIN / 60 * RATE
    print(f"time saved at {SAVED_MIN} min a day: ${saved:,.0f} a day "
          f"({saved / tot:.0f}x the model cost)")
    print(f"break-even: {tot / (ENGINEERS * RATE / 60):.1f} minutes a day each")
    print("\n== Scale")
    for x in (1, 3, 10):
        n = ENGINEERS * x
        i, c, rv = cost_day(n)
        print(f"{x}x: {n:,} engineers; inline {peak_rps(n):.1f}/s at peak; "
              f"re-index {index_updates(n):,.0f} files a day; "
              f"${(i + c + rv) * DAYS:,.0f} a month")
