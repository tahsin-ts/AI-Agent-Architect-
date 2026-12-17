def calc_total(cart):
    """Units in the cart. Not money: a different function with the same name."""
    return sum(i["qty"] for i in cart)
