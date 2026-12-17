from shop.checkout import checkout

def order_json(cart, country):
    """Public response read by the mobile app; field names are a contract."""
    r = checkout(cart, country)
    return {"calc_total": r["total"], "units": r["units"]}
