# Search over the crawled pages: BM25 on title + text, one result per
# canonical URL (tracking parameters stripped), product pages only.
import math
import re
from collections import Counter
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

TRACKING = ("utm_", "gclid", "fbclid", "ref")
WORD = re.compile(r"[a-z0-9]+")


def canonical(url):
    s = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(s.query)
         if not k.startswith(TRACKING)]
    return urlunsplit((s.scheme, s.netloc.lower(), s.path.rstrip("/"),
                       urlencode(q), ""))


def words(text):
    return WORD.findall(re.sub(r"<[^>]+>", " ", text).lower())


class Index:
    def __init__(self, pages, k1=1.2, b=0.75):
        self.docs = {}
        for url, html in pages.items():
            self.docs.setdefault(canonical(url), (url, words(html)))
        self.df = Counter(w for _, ws in self.docs.values()
                          for w in set(ws))
        self.n = len(self.docs)
        self.avg = sum(len(ws) for _, ws in self.docs.values()) / self.n
        self.k1, self.b = k1, b

    def score(self, q, ws):
        tf, s = Counter(ws), 0.0
        for w in q:
            if w not in tf:
                continue
            idf = math.log(1 + (self.n - self.df[w] + .5) /
                           (self.df[w] + .5))
            f = tf[w]
            norm = 1 - self.b + self.b * len(ws) / self.avg
            s += idf * f * (self.k1 + 1) / (f + self.k1 * norm)
        return s

    def search(self, query, k=8, product_only=True):
        q = words(query)
        hits = []
        for canon, (url, ws) in self.docs.items():
            if product_only and "/p/" not in canon:
                continue
            s = self.score(q, ws)
            if s > 0:
                hits.append((round(s, 3), canon))
        return sorted(hits, reverse=True)[:k]
