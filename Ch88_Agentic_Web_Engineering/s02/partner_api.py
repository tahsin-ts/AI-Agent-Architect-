# A local stand-in for a partner's REST price API (no real network):
# GET /v1/offers?gtin=..&cursor=..  X-Api-Key required, two offers per
# page, ETag on every page, scripted 429 and 503 faults for the tests.
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import hashlib

KEY = "test-key-not-secret"


def make_handler(offers, faults):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body=None, headers=()):
            self.send_response(code)
            for k, v in headers:
                self.send_header(k, v)
            data = json.dumps(body).encode() if body is not None else b""
            self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)

        def do_GET(self):
            faults["calls"] += 1
            if self.headers.get("X-Api-Key") != KEY:
                return self.send(401, {"error": "bad key"})
            if faults["script"]:
                code = faults["script"].pop(0)
                if code == 429:
                    return self.send(429, {"error": "slow down"},
                                     [("Retry-After", "0.05")])
                return self.send(code, {"error": "unavailable"})
            q = parse_qs(urlsplit(self.path).query)
            rows = offers.get(q.get("gtin", [""])[0], [])
            start = int(q.get("cursor", ["0"])[0])
            page = rows[start:start + 2]
            nxt = start + 2 if start + 2 < len(rows) else None
            body = {"offers": page, "next_cursor": nxt}
            tag = '"' + hashlib.sha1(json.dumps(body).encode()
                                     ).hexdigest()[:12] + '"'
            if self.headers.get("If-None-Match") == tag:
                return self.send(304, None, [("ETag", tag)])
            self.send(200, body, [("ETag", tag)])
    return H


def serve(offers, script=()):
    faults = {"calls": 0, "script": list(script)}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(offers,
                                                             faults))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}", faults
