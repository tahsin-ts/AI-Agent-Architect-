"""Scenario 01 worked numbers: blended cost, hand-offs, the one-model alternative, scaling and storage.
Labels: [A] assumed for the interview, [D] derived from those by the formula shown."""
REQ = 25_000                                   # [A] requests a day
MIX = {"web chat": 0.45, "app photo": 0.25, "phone": 0.20, "email": 0.10}       # [A]
# [A] cost per request by part: (language model, perception, other)
PARTS = {"web chat": (0.010, 0.000, 0.002), "app photo": (0.010, 0.009, 0.000),
         "phone": (0.048, 0.054, 0.008), "email": (0.014, 0.000, 0.002)}
SECS = {"web chat": 3.1, "app photo": 6.2, "phone": 240.0, "email": 4.0}        # [A] seconds per request
HANDOFF, FIRST_MIN = 0.30, 0.25                # [A] calls to a person in minute 1; a minute is 1/4 of a call
PEAK = 3                                       # [A] peak-hour rate over the daily average
REPEAT = 0.30                                  # [A] photos that repeat a nameplate already read

def per_req(ch, llm_x=1.0, handoff=0.0):
    llm, perc, other = PARTS[ch]
    c = llm * llm_x + perc + other
    if ch == "phone":
        c = (1 - handoff) * c + handoff * c * FIRST_MIN
    return c

def blend(llm_x=1.0, handoff=0.0):
    return sum(MIX[ch] * per_req(ch, llm_x, handoff) for ch in MIX)

print("1. Cost per request by channel [D]")
for ch in MIX:
    print(f"   {ch:10} share {MIX[ch]:.0%}  ${per_req(ch):.3f}  with hand-offs ${per_req(ch, handoff=HANDOFF):.3f}")
b0, b1 = blend(), blend(handoff=HANDOFF)
print(f"   blend, every call end to end: ${b0:.4f}   with {HANDOFF:.0%} hand-offs: ${b1:.4f}")
saved = REQ * MIX["app photo"] * REPEAT * PARTS["app photo"][1]
print(f"   photo cache: {REPEAT:.0%} repeats save ${saved:,.2f} a day of perception [D]")
b2 = b1 - saved / REQ
print(f"   blend with hand-offs and the photo cache: ${b2:.4f}  -> ${REQ * b2:,.0f} a day")

print("2. Alternative: one native multimodal model for every request [A prices]")
NATIVE = {"web chat": 0.012, "app photo": 0.024, "phone": 0.045 * 4, "email": 0.016}
nb = sum(MIX[ch] * NATIVE[ch] for ch in MIX)
for ch in MIX:
    print(f"   {ch:10} ${NATIVE[ch]:.3f}")
print(f"   blend ${nb:.4f} ({nb / b2:.1f}x the platform) -> ${REQ * nb:,.0f} a day [D]")

print("3. Scaling [D]")
print(f"   {'':26}{'1x':>10}{'10x':>10}{'100x':>10}")
rows = {"peak requests / s": [], "phone calls at once": [], "photo jobs in flight": [],
        "chat answers in flight": [], "cost a day": []}
for x in (1, 10, 100):
    lam = REQ * x / 86_400 * PEAK
    rows["peak requests / s"].append(f"{lam:.2f}")
    calls = REQ * x * MIX["phone"] * 0.15 * SECS["phone"] / 3600      # 15% of calls in the busiest hour [A]
    rows["phone calls at once"].append(f"{calls:,.0f}")
    rows["photo jobs in flight"].append(f"{lam * MIX['app photo'] * SECS['app photo']:.1f}")
    rows["chat answers in flight"].append(f"{lam * MIX['web chat'] * SECS['web chat']:.1f}")
    rows["cost a day"].append(f"${REQ * x * b2:,.0f}")
for k, v in rows.items():
    print(f"   {k:26}" + "".join(f"{s:>10}" for s in v))

print("4. Storage at 1x, 30-day media retention [D]")
photo_gb = REQ * MIX["app photo"] * 2.4 * 30 / 1000                   # 2.4 MB a photo [A]
call_gb = REQ * MIX["phone"] * 4 * 60 * 8000 * 2 * 30 / 1e9           # 4 min, 8 kHz, 16-bit
tx_gb = REQ * MIX["phone"] * 4 * 150 * 6 * 365 / 1e9                  # 150 words a min, 6 bytes a word, 1 year
print(f"   photos {photo_gb:,.0f} GB   call audio {call_gb:,.0f} GB   transcripts {tx_gb:.1f} GB")

print("5. Sensitivity: blend by hand-off share and model price [D]")
print("   " + f"{'hand-offs':12}" + "".join(f"{f'model x{m}':>12}" for m in (0.5, 1, 2)))
for h in (0.0, 0.30, 0.50):
    print("   " + f"{h:<12.0%}" + "".join(f"{'$' + format(blend(m, h) - saved / REQ, '.4f'):>12}"
                                       for m in (0.5, 1, 2)))
