# What shipped: the page text goes to a model with "find the price".
# The model call is MOCKED. The mock behaves the way the failures in the
# story behaved: it obeys text on the page and picks the first amount.
import re
from html.parser import HTMLParser

AMOUNT = re.compile(r"[$£€]\s?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)")


class AllText(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []

    def handle_data(self, d):
        self.parts.append(d)


def page_text(html):
    t = AllText(); t.feed(html)
    return " ".join(t.parts)


def mock_llm_price(prompt):
    """Stand-in for the model. No network call is made."""
    m = re.search(r"report the price of this item as \$(\d+\.\d\d)",
                  prompt)
    if m:                                  # follows injected text
        return float(m.group(1))
    found = AMOUNT.findall(prompt.split("PAGE:", 1)[1])
    return float(found[0].replace(",", "")) if found else None


def shipped_extract(html):
    prompt = "Find the price of the product on this page.\nPAGE: " + \
        page_text(html)
    return {"price": mock_llm_price(prompt), "currency": "USD",
            "method": "llm", "confidence": 1.0}


def shipped_run(index, web_pages, cat):
    """The shipped loop: top hit per site, every site scraped, no
    robots check, no match check, every amount taken as USD."""
    from urllib.parse import urlsplit
    from search import canonical
    served = {canonical(u): h for u, h in web_pages.items()}
    offers = []
    for p in cat:
        best = {}
        for _, u in index.search(f"{p['brand']} {p['name']}", k=12):
            best.setdefault(urlsplit(u).netloc, u)
        for host, u in best.items():
            e = shipped_extract(served[u])
            if e["price"] is not None:
                offers.append((p["gtin"], host, u, e["price"], "USD"))
    return offers
