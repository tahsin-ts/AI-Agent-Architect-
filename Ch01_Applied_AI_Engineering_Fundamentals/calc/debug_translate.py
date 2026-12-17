"""Scenario 05 debugging exercise: Japanese and Chinese listings that stopped mid-sentence.

A seeded simulation of 20,000 translations from the first week on the mid API (option B) [S].
Release 1 copied max_tokens = 450 from the large API's configuration. That limit was set when the large API's
tokenizer counted Japanese at about 1.2 times English; the mid API's tokenizer counts it at about 1.9 times,
so long listings into Japanese and Chinese are cut off. The eval set (600 ratings) was built last year from
short listings, in proportion to volume. Release 2 sets the limit per language from the source length,
retries any reply that stops on the limit with a larger one, and rates 100 listings per language,
long ones included.
Run: python3 debug_translate.py   (output saved to out/debug_translate.txt)
"""
import math
import random

SHARE = {"de": .18, "fr": .16, "es": .15, "it": .11, "nl": .09, "pt": .09, "pl": .08, "ja": .06, "zh": .08}   # [A]
RATIO = {"de": 1.25, "fr": 1.20, "es": 1.15, "it": 1.15, "nl": 1.20, "pt": 1.15, "pl": 1.35, "ja": 1.90,
         "zh": 1.70}             # [A] output tokens per source token, mid API tokenizer
MAX_OLD = 450


def week(release, seed=8):
    rng = random.Random(seed)
    langs, weights = zip(*SHARE.items())
    rows = []
    for i in range(20000):
        lang = rng.choices(langs, weights)[0]
        src = int(math.exp(rng.gauss(math.log(170), 0.35)))           # source tokens of the description [A]
        need = int(src * RATIO[lang] * rng.uniform(0.92, 1.08))
        limit = MAX_OLD if release == 1 else int(src * 2.0) + 20
        cut = need > limit
        retried = False
        if cut and release == 2:                     # stop on the limit -> retry once with double the limit
            retried, cut = True, need > 2 * limit
        corrected = rng.random() < (0.55 if cut else 0.02)               # host corrects the translation [A]
        rows.append(dict(lang=lang, src=src, need=need, cut=cut, retried=retried, corrected=corrected))
    return rows


def table(rows):
    print("  lang  share  translations  stopped on limit   host corrections per 1,000")
    for lang in SHARE:
        s = [r for r in rows if r["lang"] == lang]
        c = sum(r["cut"] for r in s)
        k = sum(r["corrected"] for r in s)
        print(f"  {lang:4s}  {SHARE[lang]:4.0%}  {len(s):12,d}  {c:5d} ({c/len(s):5.1%})   {1000*k/len(s):6.1f}")


def main():
    rows = week(1)
    print("== release 1: mid API, max_tokens 450 copied from the large API [S]")
    print("eval set before launch: 600 short listings, in proportion to volume: ja 36, zh 48; "
          "B rated 92%; 0 replies stopped on the limit")
    base = 1000 * sum(r["corrected"] for r in week(2)) / 20000
    now = 1000 * sum(r["corrected"] for r in rows) / len(rows)
    print(f"week 1 alert: host corrections per 1,000 translations {now:.0f}, against {base:.0f} expected")
    table(rows)
    cut = [r for r in rows if r["cut"]]
    print("sample of stopped replies (lang, source tokens, tokens needed, finish reason):")
    for r in cut[:4]:
        print(f"  {r['lang']}  src {r['src']:4d}  needed {r['need']:4d}  finish_reason=length at {MAX_OLD}")
    print(f"overall stopped: {len(cut)} of {len(rows)} ({len(cut)/len(rows):.1%}); "
          f"ja+zh share of them: {sum(r['lang'] in ('ja','zh') for r in cut)/max(1,len(cut)):.0%}")
    print()
    rows2 = week(2)
    print("== release 2: limit per language from source length, retry on finish_reason=length [S]")
    table(rows2)
    print(f"overall stopped: {sum(r['cut'] for r in rows2)}; retried: {sum(r['retried'] for r in rows2)} "
          f"({sum(r['retried'] for r in rows2)/len(rows2):.2%} of calls)")
    k = sum(r["corrected"] for r in rows2)
    print(f"host corrections per 1,000: {1000*k/len(rows2):.1f}")


if __name__ == "__main__":
    main()
