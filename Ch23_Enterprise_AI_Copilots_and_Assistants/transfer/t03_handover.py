"""Lab 03: energy supplier assistant. Tier each request; hand
vulnerable customers to a person with the context already written."""
SENSITIVE = {"medical": ["oxygen", "dialysis", "medical equipment"],
             "money": ["can't pay", "cannot pay", "lost my job"],
             "safety": ["smell gas", "sparking"]}
TIERS = {"balance": "answer", "read meter": "answer",
         "change tariff": "confirm", "payment date": "confirm"}

def sensitive(msg):
    m = msg.lower()
    return [k for k, words in SENSITIVE.items()
            if any(w in m for w in words)]

def route(cust, msg, intent):
    flags = sensitive(msg)
    if "safety" in flags:
        return "show the gas emergency number now; no chat steps"
    if flags:
        packet = {"customer": cust["id"], "flags": flags,
                  "said": msg[:60], "balance": cust["balance"],
                  "priority": "today" if "medical" in flags else "48h"}
        return f"person ({packet['priority']}): {packet}"
    tier = TIERS.get(intent, "person")
    if tier == "confirm":
        return f"card: '{intent}' shown for the customer to press Yes"
    return f"answer: {intent}" if tier == "answer" else "person"

cust = {"id": "C-5531", "balance": -212.40}
for msg, intent in [
        ("What's my balance?", "balance"),
        ("Move my payment date to the 15th", "payment date"),
        ("I can't pay this month, my dad uses oxygen at home",
         "payment date"),
        ("I can smell gas in the kitchen", "other")]:
    print(f"{msg!r}\n  -> {route(cust, msg, intent)}")

# storm day: arrivals per hour vs people on shift [A]
arrive, per_agent, shift = 2400, 9, 40
need = -(-arrive * 0.18 // per_agent)      # 18% go to a person
print(f"storm hour: {arrive} chats, {need:.0f} agents needed, "
      f"{shift} on shift -> {'ok' if need <= shift else 'storm mode'}")
