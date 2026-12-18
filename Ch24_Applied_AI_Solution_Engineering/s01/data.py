# Seeded, invented inbox for Tidewater Supply: 12 weeks of customer
# emails (2,100 a week) with the agent's disposition code, handle time
# and the hard cases a demo never shows. Nothing here is real data.
import random, sqlite3, os

INTENTS = ["order_status", "quote_request", "invoice_query",
           "return_refund", "tech_question", "complaint",
           "delivery_change", "other"]
WEIGHTS = [31, 18, 14, 11, 12, 6, 5, 3]
HANDLE = {"order_status": 6, "quote_request": 22, "invoice_query": 11,
          "return_refund": 14, "tech_question": 18, "complaint": 25,
          "delivery_change": 8, "other": 5}

TEXT = {
 "order_status": [
  "Hi, where is my order {o}? It was due yesterday.",
  "Can you tell me when order {o} will arrive at site?",
  "Still waiting on {o}, any tracking for it?",
  "Has order {o} been dispatched yet? Need it Friday.",
  "Order {o} not here. Is it on the van today?"],
 "quote_request": [
  "Please can you price up 40 x 22mm copper elbows and 10 valves.",
  "Need a quote for 200m of 2.5mm twin and earth cable.",
  "Could you quote me for a boiler and flue kit, account {a}?",
  "Price please for 12 radiators 600x1000, delivered.",
  "What would 30 consumer units cost on our trade account?"],
 "invoice_query": [
  "Invoice {i} has the wrong VAT, please check.",
  "We were charged twice on invoice {i}, can you look?",
  "Can you send a copy of invoice {i} for our accounts?",
  "The price on invoice {i} does not match our quote.",
  "Why is there a late fee on invoice {i}? We paid."],
 "return_refund": [
  "I want to return the unused fittings from order {o}.",
  "Please refund the damaged tap on order {o}.",
  "Can I send back 5 radiators from {o}? Wrong size.",
  "Wrong valve sent on {o}, I need to return it for a refund.",
  "How do I return a faulty pump from order {o}?"],
 "tech_question": [
  "Is the 15mm push-fit elbow rated for 10 bar?",
  "Which isolator suits a 9.5kW shower, 40A or 45A?",
  "Can this pump run on a sealed system at 3 bar?",
  "Does the RCBO you sell trip at 30mA type A?",
  "What is the max cable run for 6mm on a 32A circuit?"],
 "complaint": [
  "Your driver was rude and left the pallet in the road.",
  "Third late delivery this month, this is not good enough.",
  "Very unhappy, the branch gave me the wrong parts twice.",
  "Nobody answers the phone at the branch. Poor service.",
  "I have waited two weeks for a callback, really poor."],
 "delivery_change": [
  "Can you deliver {o} to our other site on Mill Lane?",
  "Please move delivery of {o} to Thursday morning.",
  "Change the drop address for order {o}, new site.",
  "Hold order {o} until Monday please, site is closed.",
  "Can {o} come before 8am? Gate is locked after."],
 "other": [
  "Do you have a branch open on Sundays?",
  "Please update our account contact to Sam Reid.",
  "Can we open a second trade account for our new van?",
  "Unsubscribe me from the newsletter please.",
  "Are you taking on apprentices this year?"]}

# Mixed, the way real mail arrives: one email, two jobs.
SECOND = " Also, {x}"
SAFETY = ["There is a strong smell of gas from the valve you sold us.",
          "The tap you supplied scalded my customer's child.",
          "The consumer unit is sparking and smells of burning."]
WELSH = "Ble mae fy archeb {o}? Roedd i fod i gyrraedd ddoe."
POLISH = "Gdzie jest moje zamowienie {o}? Mialo byc wczoraj."


def _fill(rng, t):
    return t.format(o=f"TW-{rng.randint(400000, 499999)}",
                    i=f"INV-{rng.randint(70000, 79999)}",
                    a=f"AC{rng.randint(1000, 9999)}", x="")


def make_inbox(weeks=12, per_week=2100, seed=24):
    rng = random.Random(seed)
    rows = []
    for n in range(weeks * per_week):
        intent = rng.choices(INTENTS, WEIGHTS)[0]
        body = _fill(rng, rng.choice(TEXT[intent]))
        flags = dict(multi=0, fwd=0, attach=0, lang="en", safety=0)
        second = None
        if rng.random() < 0.14:              # two jobs in one email
            second = rng.choice([x for x in INTENTS[:7] if x != intent])
            body += " Also, " + _fill(rng, rng.choice(TEXT[second]))
            flags["multi"] = 1
        quoted = None
        if rng.random() < 0.22:              # reply chain, older ask quoted
            quoted = rng.choice([x for x in INTENTS[:7] if x != intent])
            q = _fill(rng, rng.choice(TEXT[quoted]))
            body += "\n\n> On Mon, Tidewater wrote:\n> " + q
            flags["fwd"] = 1
        r = rng.random()
        if r < 0.03:
            body = "[image001.jpg]"            # photo of a label, no text
            flags["attach"] = 1
        elif r < 0.04:
            body = _fill(rng, WELSH); flags["lang"] = "cy"
        elif r < 0.05:
            body = _fill(rng, POLISH); flags["lang"] = "pl"
        if intent == "complaint" and rng.random() < 0.07:
            body = rng.choice(SAFETY) + " " + body
            flags["safety"] = 1
        if flags["lang"] != "en":
            intent = "order_status"           # both templates ask that
        # The agent's disposition code: right about 92% of the time.
        code = intent if rng.random() < 0.92 else rng.choice(INTENTS)
        mu = HANDLE[intent]
        handle = max(1, round(rng.gauss(mu, mu / 4)
                              + (6 if flags["multi"] else 0)))
        rows.append(dict(id=n + 1, week=n // per_week + 1,
                         body=body, intent=intent, second=second,
                         quoted=quoted, code=code, handle_min=handle,
                         **flags))
    return rows


def demo_fifty(seed=7):
    """The POC's demo set: 50 short, clean, single-intent emails."""
    rng = random.Random(seed)
    out = []
    for k, intent in enumerate(rng.choices(INTENTS[:7], k=50)):
        out.append(dict(id=900000 + k, body=_fill(rng, rng.choice(
            TEXT[intent])), intent=intent, multi=0, fwd=0, attach=0,
            lang="en", safety=0, second=None, quoted=None))
    return out


def load_db(path=":memory:"):
    db = sqlite3.connect(path)
    here = os.path.dirname(os.path.abspath(__file__))
    db.executescript(open(os.path.join(here, "schema.sql")).read())
    db.executemany(
        "INSERT INTO emails VALUES (:id,:week,:body,:intent,:code,"
        ":handle_min,:multi,:fwd,:attach,:lang,:safety)", make_inbox())
    db.commit()
    return db


def erp_lookup(order_no):
    """Invented ERP: status and ETA for an order, or None if unknown."""
    import hashlib
    h = int(hashlib.md5(order_no.encode()).hexdigest()[:6], 16) % 100
    if h < 5:
        return None
    acct = "AC" + str(1000 + h * 37)
    if h < 60:
        return {"status": "dispatched", "eta": "tomorrow by 12:00",
                "account": acct}
    if h < 85:
        return {"status": "being picked", "eta": "Thursday",
                "account": acct}
    return {"status": "delivered", "eta": None, "account": acct}
