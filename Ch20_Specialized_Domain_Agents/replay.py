# Support for Step 7: the same 200 filings through the old free-text agent and the production desk.
import random
from sim import make_filing, old_draft, RECO
from nightlib import night

N, SEED = 200, 31
numbers = wrong = drafts_bad = recos = 0
for i in range(N):
    facts = make_filing(random.Random(SEED * 1000 + i))
    text, errs = old_draft(facts, random.Random(SEED + i))
    numbers += len(errs); wrong += sum(e is not None for e in errs)
    drafts_bad += any(errs); recos += RECO in text
new = night(n=N, workers=4, seed=SEED, label="replay")
print(f"{'':34s}{'old agent':>12s}{'production':>12s}")
print(f"{'numbers shown':34s}{numbers:>12d}{N * 7 - new['removed_sentences']:>12d}")
print(f"{'wrong numbers shown':34s}{wrong:>12d}{new['wrong_numbers_shown']:>12d}")
print(f"{'drafts with a wrong number':34s}{drafts_bad:>12d}{0 if not new['wrong_numbers_shown'] else '?':>12}")
print(f"{'drafts with a rating sentence':34s}{recos:>12d}{0:>12d}")
print(f"{'rating sentences blocked by guard':34s}{'-':>12s}{new['blocked_sentences']:>12d}")
print(f"{'sentences removed, not shown':34s}{'-':>12s}{new['removed_sentences']:>12d}")
print(f"{'check retries':34s}{'-':>12s}{new['check_retries']:>12d}")
print(f"{'model calls':34s}{N:>12d}{new['model_calls']:>12d}")
print(f"{'finish time, 4 workers (min)':34s}{'-':>12s}{new['finish_minutes']:>12}")
