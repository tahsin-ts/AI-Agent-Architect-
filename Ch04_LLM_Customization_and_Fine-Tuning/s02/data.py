# Synthetic support logs for Kestrel Freight (invented). Each row is one customer message and the
# tool the fine-tuned router should call. Seeded, so every run makes the same data.
import random

TOOLS = ["track_shipment", "reschedule_delivery", "change_address",
         "file_damage_claim", "refund_status", "talk_to_human"]
SYN = {"PKG": ["parcel", "package", "box", "order", "shipment", "consignment"],
       "WHERE": ["where is", "any update on", "status of", "can you track", "what happened to"],
       "MOVE": ["move", "reschedule", "push back", "change the day of", "rebook"],
       "BROKE": ["broken", "damaged", "crushed", "smashed", "wet and ruined"],
       "HUMAN": ["a real person", "an agent", "someone from your team", "a supervisor"]}
TEMPLATES = {
 "track_shipment": ["{WHERE} my {PKG} {T}", "{PKG} {T} still not here, {WHERE} it", "is {T} out for delivery",
                    "tracking {T} has not moved in 3 days", "{WHERE} {T}? it said delivered but nothing",
                    "when will {PKG} {T} arrive"],
 "reschedule_delivery": ["please {MOVE} delivery of {T} to {D}", "i am away, can you {MOVE} {PKG} {T}",
                         "{MOVE} {T} to {D} please, nobody home", "deliver {T} on {D} instead",
                         "deliver {T} to my address on {D}", "not home today, {MOVE} the {PKG} {T}"],
 "change_address": ["send {T} to {A} instead", "wrong address on {T}, it should be {A}",
                    "i moved, update address for {T} to {A}", "redirect {PKG} {T} to {A}",
                    "deliver {T} to my office at {A} not home", "address typo on {PKG} {T}: {A}"],
 "file_damage_claim": ["{PKG} {T} arrived {BROKE}", "the {PKG} {T} came {BROKE}, i want a refund",
                       "item inside {T} is {BROKE}, how do i claim", "{BROKE} box {T}, photos attached",
                       "{T} was {BROKE} when delivered, refund or replace", "claim for {BROKE} {PKG} {T}"],
 "refund_status": ["where is my refund for {T}", "refund for {T} not received yet",
                   "you approved a refund for {T}, when will it arrive", "status of refund on {PKG} {T}",
                   "still waiting on the money back for {T}", "refund {T} was due {D}, nothing yet"],
 "talk_to_human": ["i want to speak to {HUMAN}", "connect me with {HUMAN} about {T}",
                   "this bot is useless, get me {HUMAN}", "can {HUMAN} call me about {PKG} {T}",
                   "stop, i need {HUMAN} now", "escalate {T} to {HUMAN} please"]}
NEW = {"PKG": ["pkg", "delivery"], "WHERE": ["trace", "no sign of"], "MOVE": ["shift", "postpone"],
       "BROKE": ["dented", "leaking"], "HUMAN": ["a manager", "customer care"]}   # new market's words
STORY = ["the last refund took weeks", "you have my address on file", "your team was great last time",
         "my previous box came broken", "i run a small shop", "the driver left it at the gate before",
         "i ordered it for my daughter", "this is the third time", "it was meant as a gift",
         "i need it for work", "my neighbour usually takes parcels", "i am not happy",
         "i paid for express", "the app shows nothing", "your agent promised a call back",
         "i already sent photos", "we are moving next month", "it is quite urgent",
         "i have been a customer for years", "the label was printed wrong", "please sort it today",
         "i got a refund once before", "last week it was delivered to the wrong house",
         "i work night shifts", "the courier was rude"]
VAGUE = ["help with {T}", "{T}??", "about my {PKG} {T}", "please check {T} asap",
         "re: {T}, see my last message", "{T} is a mess"]        # the tool cannot be read from the text
DAYS = ["monday", "tuesday", "friday", "the 14th", "next week", "saturday morning"]
CITIES = ["12 park road dhaka", "4 mill lane leeds", "88 king st toronto", "unit 5 dock rd cork"]
GREET = ["", "", "hi, ", "hello team, ", "good morning. ", "urgent: "]
SIGN = ["", "", " thanks", " thx", " regards, {N}", " - {N}", " call me on {P}", " email {E}"]
NAMES = ["rahim", "ana", "li wei", "tom", "priya", "omar", "sara", "jon"]

def customer(rng, cid):
    """A customer keeps their own words: one choice per synonym group and two templates per tool."""
    return {"id": cid, "syn": {k: rng.choice(v) for k, v in SYN.items()},
            "tpl": {t: rng.sample(TEMPLATES[t], 2) for t in TOOLS},
            "greet": rng.choice(GREET), "sign": rng.choice(SIGN), "name": rng.choice(NAMES),
            "story": rng.sample(STORY, 3),            # what this customer tends to add
            "mix": rng.sample(TOOLS, 2)}              # the tools this customer asks about most

def message(rng, c, tool, rare=False):
    syn = {k: rng.choice(SYN[k] + NEW[k] * 2) for k in SYN} if rare else c["syn"]
    vague = rng.random() < 0.15
    tpl = rng.choice(VAGUE if vague else TEMPLATES[tool] if rare else c["tpl"][tool])
    num = f"KF{rng.randint(100000, 999999)}"
    text = tpl.format(T=num, D=rng.choice(DAYS), A=rng.choice(CITIES), **syn)
    sign = c["sign"].format(N=c["name"], P=f"07{rng.randint(10**8, 10**9 - 1)}",
                            E=f"{c['name'].replace(' ', '')}{rng.randint(1, 99)}@mail.com")
    extra = [rng.choice(c["story"] if rng.random() < 0.7 else STORY) for _ in range(rng.choice([0, 1, 1, 2]))]
    text = ". ".join([text] + extra) if rng.random() < 0.5 else ". ".join(extra + [text])
    return {"customer": c["id"], "text": c["greet"] + text + sign, "tool": tool, "tracking": num, "vague": vague}

def logs(seed=7):
    """2023-24 chat logs, labelled by the old keyword router, plus an API client's auto-messages."""
    rng = random.Random(seed); rows = []
    for i in range(260):
        c = customer(rng, f"C{i:03d}")
        for _ in range(rng.randint(3, 9)):
            m = message(rng, c, rng.choice(c["mix"] * 3 + TOOLS))
            rows += [m] + [dict(m, text=m["text"].replace(m["tracking"], f"KF{rng.randint(100000, 999999)}"))
                           for _ in range(rng.choice([0, 0, 0, 1, 2]))]          # re-sends
    rows += [{"customer": "API01", "text": f"AUTO: consignment KF{rng.randint(100000, 999999)} exception 41, advise",
              "tool": "track_shipment", "tracking": "", "vague": False} for _ in range(220)]
    for r in rows:                                     # labels come from the old keyword router
        r["true"], r["tool"] = r["tool"], old_router(r["text"], r["tool"], rng)
    return rows

def old_router(text, true, rng):
    """First matching keyword wins; otherwise the label is right, apart from 4% clicked wrongly."""
    for words, tool in [(("agent", "person", "supervisor"), "talk_to_human"),
                        (("refund",), "refund_status"), (("address",), "change_address")]:
        if any(w in text for w in words): return tool
    return rng.choice(TOOLS) if rng.random() < 0.04 else true

def golden(rows, seed=8):
    """300 hand-labelled eval questions; 40 were pasted from the logs when the set was built."""
    rng = random.Random(seed)
    ev = [dict(message(rng, customer(rng, f"G{i:03d}"), rng.choice(TOOLS))) for i in range(260)]
    ev += [dict(r, tool=r["true"]) for r in rng.sample([r for r in rows if r["customer"] != "API01"], 40)]
    return ev

def production(seed=9):
    """600 messages from 120 new customers in the first month of the new router."""
    rng = random.Random(seed); rows = []
    for i in range(120):
        c = customer(rng, f"N{i:03d}")
        rows += [message(rng, c, rng.choice(TOOLS), rare=rng.random() < 0.3) for _ in range(5)]
    return rows

if __name__ == "__main__":
    L = logs(); G = golden(L); Pd = production()
    print(f"logs {len(L)} rows from {len({r['customer'] for r in L})} customers; golden {len(G)}; production {len(Pd)}")
    print(f"rows whose old-router label is wrong: {sum(r['tool'] != r['true'] for r in L)}")
    print(f"auto-messages from API01: {sum(r['customer'] == 'API01' for r in L)}; vague rows: {sum(r['vague'] for r in L)}")
    print("customer  old label            true label           text")
    for r in L[:4] + L[-1:]:
        print(f"{r['customer']:<9} {r['tool']:<20} {r['true']:<20} {r['text'][:48]}")
