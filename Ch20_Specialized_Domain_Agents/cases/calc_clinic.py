"""Scenario 02 worked numbers (Riverbend Health, fictional). [A] assumed, [D] derived by the formula shown.
Run: python3 calc_clinic.py > ../out/clinic.txt"""
import math
from erlang import erlang_c, service_level, staff_for

CALLS = 2100            # [A] calls a day, 14 clinics
PEAK_SHARE = 0.35       # [A] share of calls in the 8-10 a.m. peak
PEAK_MIN = 120
AHT = 4.0               # [A] minutes a front-desk call takes
STAFF_PEAK = 22         # [A] staff on phones at peak today
SCHED = 0.60            # [A] scheduling share of calls (front-desk tally)
CONTAIN = 0.70          # [A] scheduling calls the agent finishes without a person
AGENT_MIN = 2.5         # [A] minutes the voice agent spends on a call
MSGS, CLIN = 900, 0.55  # [A] portal messages a day; share that are clinical
NURSE_MIN, DRAFT_MIN = 6.0, 3.5   # [A] nurse minutes per clinical reply, without and with a draft
CLINICIANS, VISITS = 120, 20      # [A] clinicians; visits each a day
NOTE_MIN, REVIEW_MIN = 5.4, 2.5   # [D] 1.8 h / 20 visits = 5.4 min a note today; [A] review of a draft
CONSENT = 0.85          # [A] visits where the patient agrees to recording
NOSHOW, CUT, NOTICE, FILL = 0.17, 0.25, 0.06, 0.40  # [A] no-show rate; relative cut by reminders;
                        # share of appointments cancelled with 2 h notice after reminders; waitlist fill rate
TOK = {"call": (2600, 350), "msg": (1800, 300), "note": (9000, 900)}  # [A] tokens in, out per job
USD_IN, USD_OUT = 3e-6, 15e-6     # [A] price per token
SCREEN, TRUE_RF, ALARM_MIN = 0.04, 0.005, 2.0     # [A] screen fires on 4%; 0.5% are real; 2 staff min each

lam = CALLS * PEAK_SHARE / PEAK_MIN
a_before = lam * AHT
print("== 1. Phones at the 8-10 a.m. peak")
print(f"arrivals {lam:.3f} calls/min, offered load {a_before:.1f} Erlangs with {STAFF_PEAK} staff [D]")
print(f"  before: load above staff ({a_before:.1f} > {STAFF_PEAK}): the queue only grows; callers give up")
n80 = staff_for(a_before, AHT, 1.0, 0.80)
print(f"  staff needed for 80% answered in 60 s: {n80}")
to_staff = 1 - SCHED * CONTAIN
a_after = lam * to_staff * AHT
print(f"after the agent: {to_staff:.0%} of calls still reach staff, load {a_after:.1f} Erlangs")
for n in (16, 18, STAFF_PEAK):
    print(f"  {n} staff: P(wait) {erlang_c(a_after, n):.1%}, answered in 60 s {service_level(a_after, n, AHT, 1.0):.1%}")
conc = lam * AGENT_MIN
print(f"voice agent: every call answered first, {conc:.1f} calls at once (Little's law), plan {math.ceil(conc / 0.7)} lines at 70%")

print("\n== 2. No-shows and the waitlist")
appts = CLINICIANS * VISITS
ns0 = appts * NOSHOW; ns1 = appts * NOSHOW * (1 - CUT)
freed = appts * NOTICE; filled = freed * FILL
print(f"appointments {appts:,}/day; no-shows {ns0:.0f} -> {ns1:.0f} with reminders (-{ns0 - ns1:.0f})")
print(f"cancelled with 2 h notice {freed:.0f}; waitlist fills {filled:.0f}; visits recovered a day {ns0 - ns1 + filled:.0f}")

print("\n== 3. Staff and clinician time")
clin_msgs = MSGS * CLIN
h0, h1 = clin_msgs * NURSE_MIN / 60, clin_msgs * DRAFT_MIN / 60
print(f"clinical portal replies {clin_msgs:.0f}/day: nurse hours {h0:.1f} -> {h1:.1f} (saves {h0 - h1:.1f})")
n0 = CLINICIANS * VISITS * NOTE_MIN / 60
n1 = CLINICIANS * VISITS * (CONSENT * REVIEW_MIN + (1 - CONSENT) * NOTE_MIN) / 60
print(f"note hours {n0:.0f} -> {n1:.0f} a day (saves {n0 - n1:.0f}, {(n0 - n1) / n0:.0%}); per clinician "
      f"{n0 / CLINICIANS:.2f} h -> {n1 / CLINICIANS:.2f} h")

print("\n== 4. Red-flag screen workload")
contacts = CALLS + MSGS
fires = contacts * SCREEN; real = contacts * TRUE_RF
print(f"contacts {contacts:,}/day; screen fires {fires:.0f}; real red flags {real:.0f}; false alarms {fires - real:.0f}")
print(f"staff time on false alarms {(fires - real) * ALARM_MIN / 60:.1f} h/day")
for rate in (0.02, 0.04, 0.08):
    print(f"  fire rate {rate:.0%}: false alarms {contacts * (rate - TRUE_RF):.0f}, staff {contacts * (rate - TRUE_RF) * ALARM_MIN / 60:.1f} h/day")

print("\n== 5. Scaling the agents (model cost and the human review that scales with it)")
print(f"{'x':>4} {'clinics':>8} {'peak calls/min':>15} {'agent calls at once':>20} {'model RPM':>10} {'TPM':>10} "
      f"{'$/day':>8} {'review h/day':>13}")
for x in (1, 10, 100):
    calls, msgs, notes = CALLS * x, MSGS * x, CLINICIANS * VISITS * CONSENT * x
    pk = lam * x
    turns = 6                                   # [A] model calls per voice call
    rpm = pk * turns
    tpm = pk * (TOK["call"][0] + TOK["call"][1])
    cost = sum(n * (TOK[k][0] * USD_IN + TOK[k][1] * USD_OUT) for k, n in
               (("call", calls), ("msg", msgs), ("note", notes)))
    review = (msgs * CLIN * DRAFT_MIN + notes * REVIEW_MIN) / 60
    print(f"{x:>4} {14 * x:>8,} {pk:>15.1f} {math.ceil(pk * AGENT_MIN):>20} {rpm:>10.0f} {tpm:>10,.0f} "
          f"{cost:>8,.0f} {review:>13,.0f}")

print("\n== 6. Sensitivity: how many front-desk staff the peak needs (80% in 60 s)")
print("containment  calls to staff  staff needed")
for c in (0.0, 0.5, 0.7, 0.85):
    a = lam * (1 - SCHED * c) * AHT
    print(f"{c:>11.0%} {1 - SCHED * c:>15.0%} {staff_for(a, AHT, 1.0, 0.80):>13}")

print("\n== 7. Pressure test: calls double next winter")
lam2 = lam * 2
a2 = lam2 * to_staff * AHT
print(f"arrivals {lam2:.2f} calls/min; staff load {a2:.1f} Erlangs; staff for 80% in 60 s: {staff_for(a2, AHT, 1.0, 0.80)}")
print(f"voice agent calls at once {lam2 * AGENT_MIN:.1f}; lines at 70% {math.ceil(lam2 * AGENT_MIN / 0.7)}")
