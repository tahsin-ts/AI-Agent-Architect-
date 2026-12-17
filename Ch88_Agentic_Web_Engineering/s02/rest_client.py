# REST client for a partner price API: key in a header, a timeout on
# every call, retry on 429 and 5xx with backoff, ETag revalidation,
# and cursor pagination until next_cursor is null.
import json
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

RETRY = {429, 500, 502, 503, 504}


class PartnerClient:
    def __init__(self, base, key, timeout=2.0, tries=4, backoff=0.05):
        self.base, self.key = base, key
        self.timeout, self.tries, self.backoff = timeout, tries, backoff
        self.etags, self.calls, self.retries = {}, 0, 0

    def get(self, path, params):
        url = f"{self.base}{path}?{urlencode(params)}"
        for attempt in range(self.tries):
            req = urllib.request.Request(url, headers={
                "X-Api-Key": self.key, "Accept": "application/json"})
            if url in self.etags:
                req.add_header("If-None-Match", self.etags[url][0])
            self.calls += 1
            try:
                with urllib.request.urlopen(req,
                                            timeout=self.timeout) as r:
                    body = json.loads(r.read())
                    self.etags[url] = (r.headers["ETag"], body)
                    return body
            except urllib.error.HTTPError as e:
                if e.code == 304:                  # unchanged: reuse
                    return self.etags[url][1]
                if e.code not in RETRY or attempt == self.tries - 1:
                    raise
                wait = float(e.headers.get("Retry-After")
                             or self.backoff * 2 ** attempt)
                self.retries += 1
                time.sleep(wait)

    def offers(self, gtin):
        out, cursor = [], 0
        while cursor is not None:
            page = self.get("/v1/offers", {"gtin": gtin,
                                           "cursor": cursor})
            out += page["offers"]
            cursor = page["next_cursor"]
        return out
