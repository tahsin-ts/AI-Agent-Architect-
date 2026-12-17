from shop.billing import tax as t
from shop.inventory import calc_total as stock_total

def checkout(cart, country):
    subtotal = sum(i["price"] * i["qty"] for i in cart)
    return {"total": t.calc_total(subtotal, country), "units": stock_total(cart)}
