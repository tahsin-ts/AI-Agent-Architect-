from shop.billing.tax import calc_total as gross

def daily(orders):
    return round(sum(gross(o["subtotal"], o["country"]) for o in orders), 2)
