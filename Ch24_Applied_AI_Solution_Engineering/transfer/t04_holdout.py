"""Lab 04: the baggage voice bot. Value from a holdout, not a claim."""
CALLS = 52_000                 # baggage calls a month [A]
CLAIM_SHARE = 0.55             # vendor: 55% "handled by bot"
COST_CALL = 4.90               # agent cost per call [A]
RUN = 21_000                   # bot cost a month: licence+upkeep [A]
# holdout: 10% of callers never get the bot (seeded pilot) [S]
WITH_BOT = dict(callers=46_800, reached_agent=39_780)
WITHOUT = dict(callers=5_200, reached_agent=4_576)
REPEAT = 0.06                  # bot callers who call back [S]

claimed = CALLS * CLAIM_SHARE * COST_CALL
rate_bot = WITH_BOT["reached_agent"] / WITH_BOT["callers"]
rate_no = WITHOUT["reached_agent"] / WITHOUT["callers"]
avoided = (rate_no - rate_bot) * CALLS
callbacks = REPEAT * WITH_BOT["callers"] * COST_CALL
value = avoided * COST_CALL - callbacks
print(f"claimed saving   ${claimed:>9,.0f}/month")
print(f"agent rate       {rate_no:.1%} without bot, "
      f"{rate_bot:.1%} with bot")
print(f"calls avoided    {avoided:>9,.0f}/month")
print(f"real value       ${value:>9,.0f}/month after callbacks")
print(f"net              ${value - RUN:>9,.0f}/month")
need = (RUN + callbacks) / COST_CALL / CALLS
print(f"break-even needs {need:.1%} fewer agent calls "
      f"(today {rate_no - rate_bot:.1%})")
