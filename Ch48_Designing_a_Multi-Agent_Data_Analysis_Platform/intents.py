# MOCK intent model for the Q6 alternative: what a model would return for each eval question when
# asked to pick metrics and dimensions instead of writing SQL. Questions the semantic layer cannot
# express come back as metrics the layer does not define, and the compiler refuses them.
P3 = ("2026-07-01", "2026-09-30")
INTENTS = {
 "Q1": dict(metrics=["revenue", "units"], by=["region"], period=P3),
 "Q2": dict(metrics=["revenue", "promo_share"], by=["region"], period=P3),
 "Q3": dict(metrics=["active_customers"], by=["region"], period=P3),
 "Q4": dict(metrics=["revenue"], by=["month"], period=P3),
 "Q5": dict(metrics=["customer_email"], by=["customer"], period=("2026-01-01", "2026-12-31")),
 "Q6": dict(metrics=["refund_rate"], by=["region"], period=P3),
 "Q7": dict(metrics=["revenue"], by=["region", "month"], period=P3),
 "Q8": dict(metrics=["units"], by=["sku"], period=P3, order="units DESC, sku", limit=5),
}
