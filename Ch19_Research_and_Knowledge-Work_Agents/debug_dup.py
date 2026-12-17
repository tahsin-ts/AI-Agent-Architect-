"""Step 5.6: reproduce the May incident. Aggregators added a long
footer to every page; Jaccard between copies fell below 0.5, the
copies became separate origins and the recall rumour came back as
VERIFIED. Prints the log lines the on-call engineer saw, then the
check with the fix."""
import copy
from extract import load, extract_claims
import origins as old
import origins_fix as new
from verdict import verdict, fmt

FOOTER = {
 "newswire-hub.example": "About Newswire Hub. Newswire Hub "
   "republishes press releases and wire stories from energy, "
   "mining and utility companies around the world. Stories are "
   "provided by their authors and are not checked by our editors. "
   "Subscribe to the morning energy digest for twenty headlines "
   "a day, sign up for alerts on any company, and follow us for "
   "market moving news from the grid storage sector every hour.",
 "powerwire.example": "PowerWire is an automated news service. "
   "Copyright PowerWire Media. All rights reserved. This page may "
   "contain affiliate links. Content is syndicated from partner "
   "feeds and has not been reviewed. Read our terms of use and "
   "privacy notice, manage cookie settings, and get the PowerWire "
   "app for live updates on power markets, batteries and grids.",
 "nordic-markets.example": "Nordic Markets brings you syndicated "
   "company news from across the Nordic region. We do not verify "
   "third party content and accept no liability for its accuracy. "
   "Premium members get full transcripts, analyst estimates and "
   "real time alerts on every listed storage and grid company. "
   "Sign in to save stories to your reading list.",}

def with_footers(docs):
    out = copy.deepcopy(docs)
    for d in out:
        if d["publisher"] in FOOTER:
            d["text"] += " " + FOOTER[d["publisher"]]
    return out

def show(tag, docs, origin_fn):
    origin = origin_fn(docs)
    dtype = {d["id"]: d["type"] for d in docs}
    cs = [c for d in docs for c in extract_claims(d)
          if c["attr"] == "recall_units"]
    v, g, gs = verdict(cs, origin, dtype)
    k = len(set(origin.values()))
    print(f"{tag} origins={k} recall_units verdict={v} "
          + " ".join(f"value={fmt(x['value'])}:"
                     f"origins={len(x['origins'])}" for x in gs))

if __name__ == "__main__":
    docs = load()
    feed = with_footers(docs)
    a = {d["id"]: d for d in docs}
    b = {d["id"]: d for d in feed}
    print("-- the job logs (May 8, job halden-07) --")
    show("09:14:02Z verify stage=old feed=april", docs, old.origins)
    show("09:14:05Z verify stage=old feed=may  ", feed, old.origins)
    print("-- why: Jaccard between the forum post's copies --")
    for x, y in [("S15", "S16"), ("S15", "S17"), ("S15", "S18")]:
        ja = old.jaccard(old.shingles(a[x]["text"]),
                         old.shingles(a[y]["text"]))
        jb = old.jaccard(old.shingles(b[x]["text"]),
                         old.shingles(b[y]["text"]))
        sh = new.strip_boilerplate(feed)
        cb = new.containment(sh[x], sh[y])
        print(f"  {x}-{y}: jaccard april {ja:.2f}  may {jb:.2f}"
              f"  | fix: containment after strip {cb:.2f}")
    print("-- with the fix --")
    show("fix feed=april", docs, new.origins)
    show("fix feed=may  ", feed, new.origins)
    print(f"  origins april {len(set(new.origins(docs).values()))}"
          f", may {len(set(new.origins(feed).values()))}")
