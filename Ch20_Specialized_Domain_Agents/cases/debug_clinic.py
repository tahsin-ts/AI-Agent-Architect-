"""Scenario 02 debugging exercise: a seeded simulation of 4,000 identity checks on a voice
scheduling agent (fictional data). Version 1 matched callers by phone number plus a fuzzy name
score >= 0.85 and booked the best match; version 2 needs exact date of birth, the normalised
name and one more fact, and fuzzy matching only proposes a hand-off. Run:
python3 debug_clinic.py > ../out/debug_clinic.txt"""
import random, difflib, unicodedata

random.seed(20)
FIRST = ["Aisha", "Ayesha", "Jon", "John", "Maria", "Mariah", "Liam", "Liam", "Sara", "Sarah",
         "Omar", "Noah", "Emma", "Ella", "Lucas", "Mia", "Zara", "Ali", "Hana", "Hannah"]
LAST = ["Khan", "Smith", "Garcia", "Okafor", "Nguyen", "Brown", "Rahman", "Silva", "Lee", "Patel"]

TWIN = {"Aisha": "Ayesha", "Ayesha": "Aisha", "Jon": "John", "John": "Jon", "Sara": "Sarah",
        "Sarah": "Sara", "Hana": "Hannah", "Hannah": "Hana", "Maria": "Mariah", "Mariah": "Maria"}

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return " ".join(s.replace("-", " ").split())

def make_patients(n_house=900):
    pts, pid = [], 0
    for h in range(n_house):
        phone = f"555-{h:04d}"
        last = random.choice(LAST)
        zipc = f"{random.randint(10000, 10099)}"
        size = random.choice([1, 1, 2, 2, 3, 4])
        start = len(pts)
        for k in range(size):
            used = {q["first"] for q in pts[start:]}
            first = random.choice([f for f in FIRST if f not in used])
            if k == 1 and random.random() < 0.25:        # siblings with near-identical names
                first = {"Aisha": "Ayesha", "Jon": "John", "Maria": "Mariah", "Sara": "Sarah",
                         "Hana": "Hannah", "Emma": "Ella"}.get(pts[-1]["first"], first)
            junior = k == 1 and random.random() < 0.06        # parent and child with the same name
            if junior:
                first = pts[-1]["first"]
            dob = f"{random.randint(1950, 2020)}-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
            if junior:                                         # a generation younger
                dob = f"{int(pts[-1]['dob'][:4]) + 28}" + dob[4:]
            elif k >= 1 and random.random() < 0.35:            # sibling born the same year
                dob = pts[-1]["dob"][:5] + f"{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
            if not junior and k >= 1 and random.random() < 0.08:   # twins: same date of birth
                dob = pts[-1]["dob"]
            pts.append(dict(id=pid, first=first, last=last, phone=phone, dob=dob, zip=zipc,
                            member=f"{random.randint(0, 9999):04d}"))
            pid += 1
    return pts

def spoken(p):
    """What the caller says: speech-to-text noise on names, sometimes a wrong or partial DOB."""
    first = p["first"]
    if first in TWIN and random.random() < 0.30:         # speech-to-text picks the other spelling
        first = TWIN[first]
    name = f"{first} {p['last']}"
    dob = p["dob"]
    if random.random() < 0.04:
        dob = dob[:8] + f"{(int(dob[8:]) % 28) + 1:02d}"   # caller or transcription slip
    return name, dob

def score(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()

def v1(pts, phone, name, dob, thr=0.85):
    """Version 1: phone match, best fuzzy name >= thr, DOB checked only for the year."""
    cands = [p for p in pts if p["phone"] == phone]
    best = max(cands, key=lambda p: score(name, f"{p['first']} {p['last']}"), default=None)
    if best and score(name, f"{best['first']} {best['last']}") >= thr and best["dob"][:4] == dob[:4]:
        return "book", best
    return "handoff", None

def v2(pts, phone, name, dob, member):
    """Version 2: exact DOB + normalised name + last 4 of the member number; a fuzzy name
    never books, it only routes the call to a person."""
    exact = [p for p in pts if p["dob"] == dob and norm(f"{p['first']} {p['last']}") == norm(name)
             and p["member"] == member]
    if len(exact) == 1:
        return "book", exact[0]
    return "handoff", None

pts = make_patients()
by_house = {}
for p in pts:
    by_house.setdefault(p["phone"], []).append(p)
calls = []
for i in range(4000):
    caller = random.choice(pts)
    # 30% of calls come from another household member's phone booking for this patient
    calls.append((i, caller, caller["phone"]))

def v3(pts, phone, name, dob, member, true_first):
    """Version 2 plus spell-back: when DOB and member number match one record exactly and the
    heard name is close (>= 0.85), the agent asks the caller to spell the first name."""
    act, who = v2(pts, phone, name, dob, member)
    if act == "book":
        return act, who
    near = [p for p in pts if p["dob"] == dob and p["member"] == member
            and score(name, f"{p['first']} {p['last']}") >= 0.85]
    if len(near) == 1:
        spelled = true_first if random.random() < 0.95 else name.split()[0]
        if norm(spelled) == norm(near[0]["first"]):
            return "book", near[0]
    return "handoff", None

def run(fn, label, logs=False, **kw):
    booked = wrong = hand = 0
    shown = 0
    for i, p, phone in calls:
        name, dob = spoken(p)
        if fn is v1:
            act, who = v1(pts, phone, name, dob, **kw)
        elif fn is v2:
            act, who = v2(pts, phone, name, dob, p["member"])
        else:
            act, who = v3(pts, phone, name, dob, p["member"], p["first"])
        if act == "book":
            booked += 1
            if who["id"] != p["id"]:
                wrong += 1
                if logs and shown < 6:
                    shown += 1
                    print(f"  call {i:04d} phone={phone} heard='{name}' dob={dob} -> booked id {who['id']} "
                          f"'{who['first']} {who['last']}' {who['dob']} (caller was id {p['id']} "
                          f"'{p['first']} {p['last']}' {p['dob']}) score="
                          f"{score(name, who['first'] + ' ' + who['last']):.2f}")
        else:
            hand += 1
    return booked, wrong, hand

random.seed(7)
print("== Logs from version 1 (first six wrong-patient bookings)")
b, w, h = run(v1, "v1", logs=True)
print(f"version 1: calls 4000, booked {b}, wrong patient {w} ({w / b:.2%} of bookings), hand-offs {h} ({h / 4000:.1%})")

print("\n== Investigation: what the wrong bookings share")
random.seed(7)
same_house = near = same_year = 0
for i, p, phone in calls:
    name, dob = spoken(p)
    act, who = v1(pts, phone, name, dob)
    if act == "book" and who["id"] != p["id"]:
        same_house += who["phone"] == p["phone"]
        near += score(name, who["first"] + " " + who["last"]) >= 0.85
        same_year += who["dob"][:4] == p["dob"][:4]
print(f"wrong bookings in the caller's own household: {same_house}/{w}")
print(f"wrong match scored >= 0.85 on the heard name: {near}/{w}")
print(f"wrong match born the same year as the caller: {same_year}/{w}")

print("\n== Threshold sweep for version 1 (raising the bar alone)")
print("threshold  booked  wrong  wrong/booked  hand-off")
for thr in (0.80, 0.85, 0.90, 0.95, 1.00):
    random.seed(7)
    b1, w1, h1 = run(v1, "v1", thr=thr)
    print(f"{thr:>9.2f} {b1:>7} {w1:>6} {w1 / max(b1, 1):>12.2%} {h1 / 4000:>9.1%}")

random.seed(7)
b, w, h = run(v2, "v2")
print(f"\nversion 2: calls 4000, booked {b}, wrong patient {w}, hand-offs {h} ({h / 4000:.1%})")
random.seed(7)
b, w, h = run(v3, "v3")
print(f"version 2 + spell-back: booked {b}, wrong patient {w}, hand-offs {h} ({h / 4000:.1%})")
print(f"patients {len(pts)} in {len(by_house)} households; households sharing a phone with 2+ people "
      f"{sum(1 for v in by_house.values() if len(v) > 1)}")
