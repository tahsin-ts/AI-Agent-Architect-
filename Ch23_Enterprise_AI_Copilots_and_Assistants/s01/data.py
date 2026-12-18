# Seeded library for Scenario 01: Ashgrove Mutual's claims
# documents, their access groups and a labelled question set.
# Invented company, documents and figures. Same output every run.
import random
import sqlite3

V1, V2 = "2023-04-01", "2026-01-01"   # two wording editions

# (doc id, title, kind, groups, owner, reviewed,
#  [(eff_from, eff_to, [paragraph text, ...]), ...])
CORE = [
 ("WRD-HOMEPLUS", "Home Plus policy wording", "wording",
  ["claims"], "Product Home", "2026-01-01", [
  (V1, V2, ["Escape of water. The excess for escape of water "
            "claims under Home Plus is £350.",
            "Unoccupied homes. Cover for escape of water and theft "
            "stops after the home is unoccupied for 30 "
            "consecutive days.",
            "Alternative accommodation. Home Plus pays up to "
            "£20,000 for somewhere to stay while the home is "
            "repaired.",
            "Theft from the garden. Items stolen from the garden "
            "are covered up to £1,500."]),
  (V2, None, ["Escape of water. The excess for escape of water "
              "claims under Home Plus is £500.",
              "Unoccupied homes. Cover for escape of water and "
              "theft stops after the home is unoccupied for 60 "
              "consecutive days.",
              "Alternative accommodation. Home Plus pays up to "
              "£30,000 for somewhere to stay while the home is "
              "repaired.",
              "Theft from the garden. Items stolen from the garden "
              "are covered up to £2,000."])]),
 ("WRD-HOMESTD", "Home Standard policy wording", "wording",
  ["claims"], "Product Home", "2026-01-01", [
  (V1, V2, ["Flood. Home Standard covers flood damage up to "
            "£50,000 for buildings.",
            "Accidental damage. Home Standard does not cover "
            "accidental damage unless the add-on was bought.",
            "Subsidence. The subsidence excess is £1,000."]),
  (V2, None, ["Flood. Home Standard covers flood damage up to "
              "£75,000 for buildings.",
              "Accidental damage. Home Standard does not cover "
              "accidental damage unless the add-on was bought.",
              "Subsidence. The subsidence excess is £1,000."])]),
 ("WRD-MOTORCOMP", "Motor Comprehensive policy wording",
  "wording", ["claims"], "Product Motor", "2026-01-01", [
  (V1, V2, ["Windscreen. The windscreen excess under Motor "
            "Comprehensive is £95.",
            "Courtesy car. A courtesy car is given while the car "
            "is repaired at an approved repairer.",
            "Driving other cars. Cover for driving other cars is "
            "third party only."]),
  (V2, None, ["Windscreen. The windscreen excess under Motor "
              "Comprehensive is £115.",
              "Courtesy car. A courtesy car is given while the car "
              "is repaired at an approved repairer.",
              "Driving other cars. Driving other cars is not "
              "covered."])]),
 ("PRC-AUTHORITY", "Settlement authority procedure",
  "procedure", ["claims"], "Claims Ops", "2026-07-14", [
  (V1, None, ["Settlement authority. A claims handler may settle "
              "up to £5,000; a team leader up to £25,000; larger "
              "settlements go to a claims manager.",
              "Reserves. Every open claim reserve is reviewed at "
              "least every 30 days."])]),
 ("PRC-CONTACT", "Customer contact standards", "procedure",
  ["claims"], "Claims Ops", "2026-05-02", [
  (V1, None, ["First contact. Call the customer within 1 working "
              "day of the first notice of loss.",
              "Vulnerable customers. Record the vulnerability flag "
              "and offer a callback at a time that suits them.",
              "Complaints. Log a complaint within 1 working day; "
              "the final response is due within 8 weeks."])]),
 ("RUN-PAYFILE", "Runbook: payment file rejected", "runbook",
  ["claims"], "Payments Ops", "2025-08-19", [
  (V1, None, ["Payment file rejected. Check the sort code format "
              "in the rejected rows, then re-run the file from the "
              "payments console.",
              "Escalation. If the file is rejected twice, call the "
              "Payments Ops duty phone."])]),
 ("RUN-OUTAGE", "Runbook: claims system outage", "runbook",
  ["claims"], "Claims IT", "2026-10-03", [
  (V1, None, ["Claims system outage. Take new claims on the "
              "offline first notice form and key them in within 24 "
              "hours of the system returning.",
              "Status. The outage status page is updated every 30 "
              "minutes by Claims IT."])]),
 ("WIKI-ONBOARD", "New handler onboarding", "runbook",
  ["claims"], "Claims Academy", "2026-06-11", [
  (V1, None, ["Onboarding. New handlers shadow an experienced "
              "handler for 10 working days before taking claims.",
              "Authority for new starters. New handlers settle up "
              "to £1,000 for their first 3 months."])]),
 ("PRC-TOTALLOSS", "Motor total loss procedure", "procedure",
  ["motor"], "Motor Claims", "2026-03-20", [
  (V1, None, ["Total loss valuation. Value a total loss with two "
              "trade guides and offer the higher value.",
              "Salvage. Salvage category is recorded before the "
              "settlement offer."])]),
 ("PRC-DRYING", "Home drying and repairs procedure",
  "procedure", ["home"], "Home Claims", "2026-02-09", [
  (V1, None, ["Drying company. Book the drying company within 48 "
              "hours of an escape of water claim being accepted.",
              "Repair network. Use the approved repair network for "
              "repairs over £2,500."])]),
 ("SIU-EOW", "SIU: escape of water fraud indicators",
  "siu_note", ["siu"], "Special Investigations", "2026-04-30", [
  (V1, None, ["Escape of water claims under Home Plus made within "
              "60 days of inception are a fraud indicator; refer "
              "the claim to SIU when two indicators are present.",
              "Escape of water excess waivers requested by a "
              "loss adjuster are an indicator for SIU review.",
              "Unoccupied home escape of water claims reported by "
              "a third party are reviewed by SIU."])]),
 ("SIU-MOTOR", "SIU: motor claims surveillance", "siu_note",
  ["siu"], "Special Investigations", "2026-04-30", [
  (V1, None, ["Windscreen claims more than 3 in 12 months under "
              "Motor Comprehensive are referred to SIU.",
              "Total loss claims within 30 days of a courtesy car "
              "hire are checked by SIU for staged accidents."])]),
 ("HR-PAY", "HR: pay bands for claims staff", "hr", ["hr"],
  "People Team", "2026-03-01", [
  (V1, None, ["Pay bands. Claims handler pay band C runs from "
              "£27,000 to £33,500; team leaders are band D.",
              "Performance plans. A performance improvement plan "
              "lasts 8 weeks with a review every 2 weeks."])]),
 ("RI-TREATY", "Reinsurance treaty summary", "treaty",
  ["reins"], "Reinsurance", "2026-01-15", [
  (V1, None, ["Treaty retention. Ashgrove keeps the first £2 "
              "million of any one event; the treaty pays above "
              "that.",
              "Flood events. Flood claims from one storm are one "
              "event for the treaty."])]),
]

# (gold paragraph key, question variants). Key = doc + "|" + the
# start of the paragraph; the version is chosen by the as-of date.
QUESTIONS = [
 ("WRD-HOMEPLUS|Escape of water", [
  "What is the escape of water excess on Home Plus?",
  "Home Plus escape of water claim: how much is the excess?",
  "customer has a leak, home plus, what excess applies"]),
 ("WRD-HOMEPLUS|Unoccupied", [
  "How many days can a Home Plus home be unoccupied before "
  "escape of water cover stops?",
  "unoccupied home plus property, when does theft cover stop"]),
 ("WRD-HOMEPLUS|Alternative", [
  "How much does Home Plus pay for alternative accommodation?",
  "limit for somewhere to stay during repairs on home plus"]),
 ("WRD-HOMEPLUS|Theft from", [
  "What is the limit for theft from the garden on Home Plus?",
  "garden items stolen, how much cover"]),
 ("WRD-HOMESTD|Flood", [
  "What is the flood limit for buildings on Home Standard?",
  "home standard flood damage cover limit"]),
 ("WRD-HOMESTD|Accidental", [
  "Does Home Standard cover accidental damage?",
  "accidental damage on a home standard policy, covered?"]),
 ("WRD-HOMESTD|Subsidence", [
  "What is the subsidence excess?",
  "subsidence claim excess amount"]),
 ("WRD-MOTORCOMP|Windscreen", [
  "What is the windscreen excess on Motor Comprehensive?",
  "windscreen claim motor comprehensive excess"]),
 ("WRD-MOTORCOMP|Courtesy", [
  "When does a customer get a courtesy car?",
  "courtesy car while repaired, who gets one"]),
 ("WRD-MOTORCOMP|Driving other", [
  "Is driving other cars covered on Motor Comprehensive?",
  "can the customer drive other cars on comprehensive"]),
 ("PRC-AUTHORITY|Settlement", [
  "How much can a claims handler settle without approval?",
  "settlement authority limit for a team leader"]),
 ("PRC-AUTHORITY|Reserves", [
  "How often must a claim reserve be reviewed?",
  "reserve review frequency for open claims"]),
 ("PRC-CONTACT|First contact", [
  "How soon must we call the customer after first notice of "
  "loss?", "first contact deadline after a new claim"]),
 ("PRC-CONTACT|Vulnerable", [
  "What do I do when a customer is vulnerable?",
  "vulnerable customer, what to record"]),
 ("PRC-CONTACT|Complaints", [
  "When is the final response to a complaint due?",
  "how fast must a complaint be logged"]),
 ("RUN-PAYFILE|Payment file", [
  "The payment file was rejected, what do I do?",
  "payments console rejected file, how to re-run"]),
 ("RUN-OUTAGE|Claims system", [
  "The claims system is down, how do I take new claims?",
  "outage, how to log a first notice of loss"]),
 ("WIKI-ONBOARD|Onboarding", [
  "How long do new handlers shadow before taking claims?",
  "new starter shadowing period"]),
 ("PRC-TOTALLOSS|Total loss", [
  "How do I value a motor total loss?",
  "total loss valuation, which guide value do we offer"]),
 ("PRC-DRYING|Drying", [
  "How soon must the drying company be booked?",
  "escape of water accepted, drying company deadline"]),
 ("SIU-EOW|Escape of water claims", [
  "When should an escape of water claim be referred to SIU?",
  "fraud indicators for escape of water claims"]),
 ("SIU-MOTOR|Windscreen", [
  "How many windscreen claims trigger an SIU referral?"]),
 ("HR-PAY|Pay bands", [
  "What is the pay band for a claims handler?"]),
 ("RI-TREATY|Treaty", [
  "What is the reinsurance retention per event?"]),
]

USERS = {   # persona -> groups in the directory
 "siu_investigator": ["staff", "claims", "home", "motor", "siu"],
 "team_leader": ["staff", "claims", "home", "motor"],
 "motor_handler": ["staff", "claims", "motor"],
 "home_handler": ["staff", "claims", "home"],
 "hr_partner": ["staff", "hr"],
 "admin_svc": ["staff", "claims", "home", "motor", "siu", "hr",
               "reins"],
}
DATES = [("2025-11-03", V1), ("2026-09-14", V2)]

FILLER_WORDS = ("claim policy customer cover limit excess repair "
                "home motor contact day form team manager review "
                "process update note record payment report office "
                "branch letter call email system case file week "
                "supplier invoice adjuster schedule").split()


def _filler(rng, i):
    paras = [" ".join(rng.choice(FILLER_WORDS)
                      for _ in range(rng.randint(14, 26))) + "."
             for _ in range(rng.randint(2, 5))]
    grp = rng.choice(["claims", "claims", "claims", "motor",
                      "home", "staff"])
    return (f"GEN-{i:04d}", f"General note {i}", "filler", [grp],
            "Claims Ops", "2026-0%d-01" % rng.randint(1, 9),
            [(V1, None, paras)])


def library(n_filler=1186):
    rng = random.Random(23)
    return CORE + [_filler(rng, i) for i in range(n_filler)]


def load_db(n_filler=1186):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(open("schema.sql").read())
    for key, title, kind, groups, owner, rev, versions in \
            library(n_filler):
        for eff_from, eff_to, paras in versions:
            did = key if len(versions) == 1 else \
                f"{key}-{eff_from[:4]}"
            db.execute("INSERT INTO docs VALUES (?,?,?,?,?,?,?,?)",
                       (did, title, kind, key, eff_from, eff_to,
                        owner, rev))
            for g in groups:
                db.execute("INSERT INTO acl VALUES (?,?)", (did, g))
            for j, t in enumerate(paras, 1):
                db.execute("INSERT INTO paras VALUES (?,?,?)",
                           (f"{did}§{j}", did, t))
    for user, groups in USERS.items():
        for g in groups:
            db.execute("INSERT INTO members VALUES (?,?)", (user, g))
    return db


def gold_para(db, key, as_of):
    """The paragraph that answers the question on that date."""
    fam, start = key.split("|")
    row = db.execute(
        "SELECT p.id FROM paras p JOIN docs d ON d.id = p.doc "
        "WHERE d.family = ? AND p.text LIKE ? AND d.eff_from <= ? "
        "AND (d.eff_to IS NULL OR d.eff_to > ?)",
        (fam, start + "%", as_of, as_of)).fetchone()
    return row["id"]


def question_set(db):
    """Every question for every persona and date, with the gold
    paragraph and whether this persona may read it."""
    groups = {u: set(g) for u, g in USERS.items()}
    acl = {}
    for r in db.execute("SELECT doc, grp FROM acl"):
        acl.setdefault(r["doc"], set()).add(r["grp"])
    out = []
    for key, variants in QUESTIONS:
        for v in variants:
            for as_of, _ in DATES:
                gold = gold_para(db, key, as_of)
                doc = gold.split("§")[0]
                for user in USERS:
                    if user == "admin_svc":
                        continue
                    out.append(dict(q=v, user=user, as_of=as_of,
                                    gold=gold, key=key,
                                    allowed=bool(acl[doc] &
                                                 groups[user])))
    return out


if __name__ == "__main__":
    db = load_db()
    for t in ("docs", "paras", "acl", "members"):
        n = db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"{t:<8} {n:>6}")
    qs = question_set(db)
    print("questions", len(qs), "allowed",
          sum(q["allowed"] for q in qs))
