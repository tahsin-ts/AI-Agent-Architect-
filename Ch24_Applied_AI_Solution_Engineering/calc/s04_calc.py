# Scenario 4 numbers: the website chatbot that "saved $41,000".
# [A] assumed, [D] derived, [M] measured in the holdout test.
MONTHS = 6
CHATS = 11_400               # [M] conversations in six months
RESOLVED = 0.62              # [M] vendor's "resolved" share
COST_CONTACT = 5.80          # [A] cost of one email or call handled

# What it cost, six months [A] from invoices and timesheets
SPEND = {"platform licence": 4_000 * 6, "model usage": 1_150 * 6,
         "datasheet upkeep (0.5 FTE)": 31_000,
         "integration and fixes": 34_100}

# Holdout: 10% of web visitors got no chatbot for eight weeks [M]
VISITORS_BOT, VISITORS_HOLD = 81_000, 9_000
CONTACTS_BOT, CONTACTS_HOLD = 6_480, 774   # emails+calls to the team
CALLBACK_48H = 0.23          # [M] "resolved" chats that called within 48h
WRONG_SPEC = 0.031           # [M] audited answers with a wrong spec
WRONG_COST = 90              # [A] cost of one wrong-spec return or visit


def claimed():
    return CHATS * RESOLVED * COST_CONTACT


def deflection():
    """Contacts per visitor avoided, from the holdout [D]."""
    with_bot = CONTACTS_BOT / VISITORS_BOT
    without = CONTACTS_HOLD / VISITORS_HOLD
    return without - with_bot, with_bot, without


def real_value():
    d, *_ = deflection()
    visitors_6m = (VISITORS_BOT + VISITORS_HOLD) / 8 * 26  # 26 weeks
    avoided = d * visitors_6m
    back = CHATS * RESOLVED * CALLBACK_48H
    wrong = CHATS * WRONG_SPEC
    return avoided, back, wrong


def table_claim():
    print("The vendor's claim")
    print(f"  {CHATS:,} chats x {RESOLVED:.0%} resolved x "
          f"${COST_CONTACT:.2f} = ${claimed():,.0f}")


def table_holdout():
    d, a, b = deflection()
    print("\nHoldout test (8 weeks)")
    print(f"  contacts per 100 visitors: with bot {100*a:.2f}, "
          f"without {100*b:.2f}, avoided {100*d:.2f}")


def table_ledger():
    avoided, back, wrong = real_value()
    spend = sum(SPEND.values())
    hidden = {"callbacks after 'resolved'": back * COST_CONTACT,
              "wrong-spec answers": wrong * WRONG_COST}
    print("\nSix-month ledger")
    for k, v in SPEND.items():
        print(f"  spend  {k:28s} ${v:>8,.0f}")
    print(f"  spend  {'total':28s} ${spend:>8,.0f}")
    for k, v in hidden.items():
        print(f"  hidden {k:28s} ${v:>8,.0f}")
    cost = spend + sum(hidden.values())
    value = avoided * COST_CONTACT
    print(f"  value  {'contacts really avoided':28s} ${value:>8,.0f}"
          f"  ({avoided:,.0f} contacts)")
    print(f"  net over six months             ${value - cost:>8,.0f}")
    print(f"  cost per contact avoided        ${cost / avoided:>8.2f}")
    return cost, value


# Next six months: (name, one-off build, run cost, share of today's
# avoided contacts kept, wrong-spec answers kept) [A]
def options():
    avoided, back, wrong = real_value()
    run = (SPEND["platform licence"] + SPEND["model usage"] +
           SPEND["datasheet upkeep (0.5 FTE)"])
    hidden = back * COST_CONTACT + wrong * WRONG_COST
    return [
     ("A switch off", 0, 0, 0.0, 0.0),
     ("B keep as is", 0, run + hidden, 1.0, 1.0),
     ("C bot for order status only", 6_000,
      SPEND["platform licence"] + 0.4 * SPEND["model usage"] +
      0.3 * back * COST_CONTACT, 0.70, 0.0),
     ("D order-status page, no bot", 12_000, 1_200, 0.70, 0.0),
    ]


def table_options(value):
    print("\nNext six months")
    print(f"  {'option':30s}{'build':>8s}{'run':>9s}{'value':>8s}"
          f"{'net':>9s}{'payback':>9s}")
    for name, build, run, keep, w in options():
        v = value * keep
        net = v - build - run
        monthly = (v - run) / MONTHS
        pay = ("never" if monthly <= 0 else
               f"{build / monthly:.0f} mo" if build else "now")
        if keep == 0:
            pay = "-"
        print(f"  {name:30s}{build:>8,.0f}{run:>9,.0f}{v:>8,.0f}"
              f"{net:>9,.0f}{pay:>9s}")


def table_sensitivity(value):
    print("\nWhat deflection would make the bot (B) pay?")
    avoided, back, wrong = real_value()
    name, build, run, keep, w = options()[1]
    need = run / COST_CONTACT
    d, *_ = deflection()
    visitors_6m = (VISITORS_BOT + VISITORS_HOLD) / 8 * 26
    print(f"  needs {need:,.0f} contacts avoided in six months = "
          f"{100*need/visitors_6m:.2f} per 100 visitors; "
          f"holdout shows {100*d:.2f}")


if __name__ == "__main__":
    table_claim()
    table_holdout()
    cost, value = table_ledger()
    table_options(value)
    table_sensitivity(value)
