# 5.7 debugging: the first threshold report said 99% precision on
# order-status sends; the first fresh week said otherwise. The bug:
# the threshold was chosen and scored on the same emails.
from data import load_db, make_inbox
from evalset import build
from mock_model import classify
from poc import strip_quoted
from policy import threshold, SEND_BAR

K = "order_status"


def scored(rows):
    out = []
    for r in rows:
        p, c, _ = classify(strip_quoted(r["body"]))
        out.append((p, c, p == r["intent"]))
    return out


def precision(sc, t):
    kept = [ok for p, c, ok in sc if p == K and c >= t]
    return len(kept), (sum(kept) / len(kept) if kept else 0.0)


def naive(sc, bar, min_n=10):
    """Bug: plain precision, lowest passing threshold, same rows."""
    mine = sorted((c, ok) for p, c, ok in sc if p == K)
    for i in range(len(mine)):
        kept = [k for _, k in mine[i:]]
        if len(kept) >= min_n and sum(kept) / len(kept) >= bar:
            return mine[i][0]


if __name__ == "__main__":
    ev = build(load_db())
    fresh = scored(make_inbox(weeks=1, seed=99))      # unseen week
    all_sc = scored(ev)
    t = naive(all_sc, SEND_BAR)
    n, p = precision(all_sc, t)
    nf, pf = precision(fresh, t)
    print(f"bug : threshold {t}  eval precision {p:.3f} (n={n})"
          f"  fresh week {pf:.3f} (n={nf})")
    print(f"      wrong intent in sends, fresh week: {nf*(1-pf):.0f}")
    tune = scored([r for r in ev if r["id"] % 2])
    test = scored([r for r in ev if not r["id"] % 2])
    t2 = threshold(tune, K, SEND_BAR)[0]
    n, p = precision(test, t2)
    nf, pf = precision(fresh, t2)
    print(f"fix : threshold {t2}  test precision {p:.3f} (n={n})"
          f"  fresh week {pf:.3f} (n={nf})")
    print(f"      wrong intent in sends, fresh week: {nf*(1-pf):.0f}")
