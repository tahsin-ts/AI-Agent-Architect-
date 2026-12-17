RATES = {"BD": 0.15, "GB": 0.20}

def calc_total(subtotal, country):
    """Subtotal plus VAT for the country, in the shop's currency."""
    return round(subtotal * (1 + RATES[country]), 2)
