import unittest
from shop.billing.invoice import invoice_line
from shop.checkout import checkout
from shop.reports import daily
from shop.plugins import pricing_hook
from shop.api import order_json

CART = [{"price": 100, "qty": 2}, {"price": 50, "qty": 1}]

class TestShop(unittest.TestCase):
    def test_invoice(self):
        self.assertEqual(invoice_line({"name": "fan", "price": 100}, 2, "BD"), "fan x2: 230.0")
    def test_checkout(self):
        self.assertEqual(checkout(CART, "GB"), {"total": 300.0, "units": 3})
    def test_daily(self):
        self.assertEqual(daily([{"subtotal": 100, "country": "BD"}, {"subtotal": 10, "country": "GB"}]), 127.0)
    def test_pricing_hook(self):
        self.assertEqual(pricing_hook(200, "BD"), 230.0)
    def test_api_contract(self):
        self.assertEqual(set(order_json(CART, "BD")), {"calc_total", "units"})
    def test_units(self):
        self.assertEqual(checkout([{"price": 1, "qty": 4}], "BD")["units"], 4)
