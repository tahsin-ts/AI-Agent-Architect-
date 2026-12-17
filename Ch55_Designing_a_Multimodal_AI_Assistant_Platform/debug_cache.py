"""Scenario 01 debugging exercise: after release 2.3 added an answer cache to the phone path, phone callers kept
getting a value that a bulletin had replaced. Seeded simulation of one day of capacitor questions. [S]"""
import random

OLD, NEW, BULLETIN = "5 uF", "6 uF", 10 * 60          # bulletin SB-2026-07 published at 10:00
TTL = 24 * 60                                          # cache entries live 24 h

def hhmm(m): return f"{m // 60:02d}:{m % 60:02d}"

def day(validate):
    rng = random.Random(7)
    active = {"AH-200-SM": "A"}
    cache, log, stale, served, hits = {}, [], 0, 0, 0
    after = {"phone": [0, 0], "text": [0, 0]}          # after the bulletin: [answers, with the retired value]
    asks = sorted((rng.randrange(6 * 60, 20 * 60), rng.choice(["web", "phone", "phone", "app"]))
                  for _ in range(60))
    published = False
    for t, ch in asks:
        if t >= BULLETIN and not published:
            active["AH-200-SM"] = "B"; published = True
            log.append(f"{hhmm(BULLETIN)} INFO publish AH-200-SM rev B (A retired)")
        truth = NEW if active["AH-200-SM"] == "B" else OLD
        key = (ch, "fan motor capacitor ah-200")
        hit = None
        if ch == "phone" and key in cache:
            e = cache[key]
            fresh = t - e["at"] < TTL
            if validate:
                fresh = fresh and active[e["doc"]] == e["rev"]   # the fix: entry valid only for its revision
            if fresh:
                hit = e
        if hit:
            value, how, hits = hit["value"], f"cache hit, stored {hhmm(hit['at'])} rev {hit['rev']}", hits + 1
        else:
            value, how = truth, f"index rev {active['AH-200-SM']}"
            if ch == "phone":
                cache[key] = {"value": value, "at": t, "doc": "AH-200-SM", "rev": active["AH-200-SM"]}
        served += 1
        wrong = value != truth
        stale += wrong
        if t >= BULLETIN:
            a = after["phone" if ch == "phone" else "text"]; a[0] += 1; a[1] += wrong
        first_text = ch != "phone" and t >= BULLETIN and not any(" web " in l or " app " in l for l in log)
        if ch == "phone" and t >= BULLETIN - 90 and len([l for l in log if "phone" in l]) < 6 or first_text:
            log.append(f"{hhmm(t)} {'WARN' if wrong else 'INFO'} {ch:5} capacitor AH-200 -> {value} ({how})")
    return log, served, stale, hits, after

for name, validate in (("release 2.3: key = channel + question", False),
                       ("release 2.4: entry checked against the active revision", True)):
    log, served, stale, hits, after = day(validate)
    print(f"== {name}")
    print("\n".join("  " + l for l in log))
    print(f"  {served} capacitor questions, {hits} phone cache hits, {stale} answers with the retired value")
    print(f"  after 10:00: web and app {after['text'][0]} answers, {after['text'][1]} retired;"
          f" phone {after['phone'][0]} answers, {after['phone'][1]} retired")
