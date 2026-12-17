from shop.billing.tax import calc_total

def invoice_line(item, qty, country):
    total = calc_total(item["price"] * qty, country)
    return f"{item['name']} x{qty}: {total}"
