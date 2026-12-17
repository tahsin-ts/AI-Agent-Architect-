"""Scenario 03 debugging exercise: final reports filed against the wrong asset.

A seeded simulation of one week of hybrid reports (3,000 notes with a defect on a numbered asset) [S].
Release 1: on sync, the cloud step fills the asset id from the asset register, using the phone's last GPS
fix, and takes the nearest asset. In cuttings and tunnels the last fix is minutes old, so the inspector has
walked on. Release 2: the asset id comes from the asset plate scan or the id the inspector spoke; GPS is
used only when the fix is under 60 s old and under 20 m accuracy; otherwise the inspector picks from the
three nearest assets.
Run: python3 debug_assets.py   (output saved to out/debug_assets.txt)
"""
import random

SPACING = 50          # [A] metres between numbered assets along the track (signals, joints, structures)
WALK = 67             # [A] metres a minute, about 4 km/h


def week(release, seed=5):
    rng = random.Random(seed)
    rows = []
    for i in range(3000):
        dead = rng.random() < 0.20                     # cutting or tunnel, no GPS fix [A]
        age = rng.expovariate(1 / 4) * 60 if dead else rng.uniform(1, 20)   # seconds since the last fix [A]
        acc = rng.uniform(4, 12) if not dead else rng.uniform(15, 60)       # metres [A]
        drift = (age / 60) * WALK * rng.uniform(0.0, 0.6) + rng.gauss(0, acc / 2)
        spoken = rng.random() < 0.40                   # inspector says the asset number [A]
        plate = release == 2 and rng.random() < 0.85   # plate scan prompted in release 2 [A]
        gps_wrong = abs(drift) > SPACING / 2
        if release == 1:
            source = "gps"; wrong = gps_wrong
        elif plate or spoken:
            source = "plate" if plate else "spoken"; wrong = rng.random() < 0.003
        elif age <= 60 and acc <= 20:
            source = "gps"; wrong = gps_wrong
        else:
            source = "pick"; wrong = rng.random() < 0.01
        rows.append(dict(id=f"RM-{i:04d}", age=age, acc=acc, dead=dead, source=source, wrong=wrong,
                         spoken=spoken, drift=drift))
    return rows


def by_age(rows):
    print("asset id wrong, by age of the last GPS fix:")
    for lo, hi, name in ((0, 60, "under 1 min"), (60, 300, "1-5 min"), (300, 900, "5-15 min"),
                         (900, 10**9, "over 15 min")):
        s = [r for r in rows if lo <= r["age"] < hi]
        w = sum(r["wrong"] for r in s)
        print(f"  {name:>12s}: {len(s):5d} reports, wrong asset {w:4d} ({w/max(1,len(s)):.1%})")


def main():
    rows = week(1)
    print("== release 1: asset id from the nearest asset to the last GPS fix [S]")
    crews = [r for r in rows if r["wrong"] and int(r["id"][3:]) % 10 < 3]   # 30% of reports send a crew [A]
    print(f"operator complaints this week: {len(crews)} crews sent to the wrong asset, "
          "e.g. 'sent to signal SN 4127, defect was at SN 4129'")
    print("draft vs final check: 0 asset differences flagged (the phone draft leaves the asset id blank)")
    sample = [r for r in rows if r["wrong"] and r["spoken"]][:4]
    print("trace of complaint reports (id, last fix age, accuracy, distance walked since, asset spoken in note):")
    for r in sample:
        print(f"  {r['id']}  fix {r['age']/60:5.1f} min old  acc {r['acc']:4.0f} m  "
              f"off by {abs(r['drift']):4.0f} m  spoken id: yes, ignored")
    by_age(rows)
    w = sum(r["wrong"] for r in rows)
    sp = [r for r in rows if r["spoken"] and r["wrong"]]
    print(f"overall: {w} of {len(rows)} wrong ({w/len(rows):.1%}); "
          f"{len(sp)} of those had the right number spoken in the note")
    print()
    rows2 = week(2)
    print("== release 2: plate scan or spoken id first; GPS only if under 60 s and 20 m; else pick from 3 [S]")
    for src in ("plate", "spoken", "gps", "pick"):
        s = [r for r in rows2 if r["source"] == src]
        print(f"  source {src:6s}: {len(s):5d} reports, wrong {sum(r['wrong'] for r in s):3d}")
    by_age(rows2)
    w = sum(r["wrong"] for r in rows2)
    print(f"overall: {w} of {len(rows2)} wrong ({w/len(rows2):.1%})")


if __name__ == "__main__":
    main()
