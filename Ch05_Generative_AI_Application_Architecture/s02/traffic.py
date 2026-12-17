# Seeded traffic for one simulated hour at Kestrel: 500 calls a minute across four features
# and 40 tenants. Nimbus is down from minute 15 to 30; in minutes 40-44 tenant t-099's script
# sends 600 extra trip-planner calls a minute.
import random

RPM = {"support_chat": 200, "trip_planner": 80, "email_triage": 150, "review_summary": 70}
MODEL = {"support_chat": "nimbus-large", "trip_planner": "nimbus-large",
         "email_triage": "nimbus-mini", "review_summary": "nimbus-mini"}
SYSTEM = {"role": "system", "content": "You are Kestrel's travel assistant. " * 8}
USER = {"role": "user", "content": "Help with my booking, please. " * 10}
MSGS = [SYSTEM, USER]
RUNAWAY, FLOOD = "t-099", range(40, 45)

def traffic(seed=3, minutes=60, rpm=RPM, flood=FLOOD):
    rng, ev = random.Random(seed), []
    for minute in range(minutes):
        for f, n in rpm.items():
            ev += [(minute * 60 + rng.random() * 60, f, f"t-{rng.randint(1, 40):03d}")
                   for _ in range(n)]
        if minute in flood:
            ev += [(minute * 60 + rng.random() * 60, "trip_planner", RUNAWAY)
                   for _ in range(600)]
    return sorted(ev)
