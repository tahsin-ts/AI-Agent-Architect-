# 5.6 Debugging exercise. A response cache was added to the partner
# client to save API quota. After release every product showed the same
# partner prices. Reproduce, find it with SQL, fix it, prove the fix.
import asyncio

from orchestrate import Watch, open_db
from partner_api import serve, KEY
from rest_client import PartnerClient
from web import build


class CachedClient(PartnerClient):
    """The release: cache answers for ttl seconds to save quota."""
    def __init__(self, *a, key_fn, ttl=300, **k):
        super().__init__(*a, **k)
        self.cache, self.key_fn, self.ttl = {}, key_fn, ttl

    def get(self, path, params):
        key = self.key_fn(path, params)
        if key in self.cache:
            return self.cache[key]
        body = super().get(path, params)
        self.cache[key] = body
        return body


BUGGY = lambda path, params: path                       # noqa: E731
FIXED = lambda path, params: (path, tuple(sorted(params.items())))

SUSPECT = """SELECT site, price, COUNT(DISTINCT gtin) AS products
FROM offers WHERE method = 'api'
GROUP BY site, price HAVING COUNT(DISTINCT gtin) > 1"""

pages, truth, api, cat = build()
srv, base, f = serve(api)
for label, key_fn in [("release", BUGGY), ("fixed", FIXED)]:
    pc = CachedClient(base, KEY, key_fn=key_fn)
    w = Watch(pages, pc, open_db())
    asyncio.run(w.run(cat))
    rows = w.db.execute(SUSPECT).fetchall()
    n = w.db.execute("SELECT COUNT(DISTINCT price) FROM offers "
                     "WHERE method='api'").fetchone()[0]
    print(f"{label}: API calls {pc.calls}, distinct API prices {n}")
    print("  same price on many products:", rows or "none")
pc = CachedClient(base, KEY, key_fn=FIXED)
pc.offers(cat[0]["gtin"]); before = pc.calls
pc.offers(cat[0]["gtin"])
print(f"fixed cache, same product twice: calls {before} then "
      f"{pc.calls}")
srv.shutdown()
