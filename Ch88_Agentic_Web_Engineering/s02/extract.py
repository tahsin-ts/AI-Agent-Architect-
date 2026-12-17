# Price extraction from untrusted HTML. Three rungs: JSON-LD, microdata,
# then the visible price block. Hidden text, banners, carousels, struck
# prices and options are never read. Page text is data, never orders.
import json
import re
from html.parser import HTMLParser

SKIP = {"promo-banner", "carousel", "was", "review"}
SKIP_TAGS = {"s", "del", "aside", "select", "script", "style"}
AMOUNT = re.compile(r"([$£€])\s?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)")
SYMBOL = {"$": "USD", "£": "GBP", "€": "EUR"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ld, self.micro, self.visible = [], {}, []
        self.stack, self.in_ld, self.title = [], False, ""
        self.data_price = None

    def skipping(self):
        return any(s for s in self.stack)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = set((a.get("class") or "").split())
        style = (a.get("style") or "").replace(" ", "")
        hidden = "display:none" in style
        skip = tag in SKIP_TAGS or bool(cls & SKIP) or hidden
        self.in_ld = (tag == "script"
                      and a.get("type") == "application/ld+json")
        if a.get("itemprop") in ("price", "priceCurrency", "gtin13"):
            self.micro[a["itemprop"]] = a.get("content")
        if "product-price" in cls and "data-price-endpoint" in a:
            self.data_price = a["data-price-endpoint"]
        if tag not in ("meta", "input", "br", "img"):
            self.stack.append(skip)

    def handle_endtag(self, tag):
        if tag not in ("meta", "input", "br", "img") and self.stack:
            self.stack.pop()
        self.in_ld = False

    def handle_data(self, data):
        if self.in_ld:
            self.ld.append(data)
        elif self.lasttag == "title":
            self.title += data
        elif not self.skipping():
            self.visible.append(data)


def extract(html):
    """-> dict(price, currency, method, confidence, in_stock, gtin)."""
    p = Page(); p.feed(html)
    text = " ".join(p.visible)
    stock = "out of stock" not in text.lower()
    for blob in p.ld:                                # rung 1: JSON-LD
        try:
            d = json.loads(blob)
        except ValueError:
            continue
        o = (d.get("offers") or {}) if isinstance(d, dict) else {}
        if valid(o) and d.get("@type") == "Product":  # still a claim
            return {"price": float(o["price"]), "method": "jsonld",
                    "currency": o.get("priceCurrency"),
                    "confidence": 0.98, "gtin": d.get("gtin13"),
                    "in_stock": "InStock" in o.get("availability", "")}
    if valid(p.micro):                               # rung 2: microdata
        return {"price": float(p.micro["price"]), "method": "micro",
                "currency": p.micro.get("priceCurrency"),
                "confidence": 0.95, "gtin": p.micro.get("gtin13"),
                "in_stock": stock}
    if p.data_price:                                 # needs JavaScript
        return {"price": None, "method": "needs_js", "currency": None,
                "confidence": 0.0, "gtin": None, "in_stock": stock,
                "endpoint": p.data_price}
    found = AMOUNT.findall(text)                     # rung 3: visible
    if len(found) != 1:
        return {"price": None, "method": "ambiguous", "currency": None,
                "confidence": 0.0, "gtin": None, "in_stock": stock}
    sym, num = found[0]
    return {"price": float(num.replace(",", "")), "method": "visible",
            "currency": SYMBOL[sym], "confidence": 0.8, "gtin": None,
            "in_stock": stock}


def valid(o):
    """Structured data is the page's claim, not a fact: the price
    must be a positive number and the currency a code we know, or
    the rung is skipped. visit() still checks product and range."""
    try:
        price = float(o.get("price"))
    except (AttributeError, TypeError, ValueError):
        return False
    return 0 < price < 1e6 and o.get("priceCurrency") in SYMBOL.values()
