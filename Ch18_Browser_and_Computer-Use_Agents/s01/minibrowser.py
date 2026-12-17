# A tiny simulated browser for teaching: a DOM parsed from HTML, a virtual clock, and page
# behaviour driven by data- attributes. No real browser runs; the interface mirrors one.
#   data-appear=ms   element shows up after ms        data-gone=ms   element disappears at ms
#   data-overlay     a dialog that blocks clicks       data-do=...    what a button does on the server
#   data-format=dmy  a date field that rewrites what is typed (2026-05-16 -> 16/05/2026)
import re, zlib
from html.parser import HTMLParser

class NotFound(Exception): pass
class NotInteractable(Exception): pass
class Intercepted(Exception): pass

class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.a, self.parent, self.kids, self.text = tag, dict(attrs), parent, [], ""
        self.value = self.a.get("value", "")
    def walk(self):
        yield self
        for k in self.kids: yield from k.walk()
    def label(self):
        return " ".join((self.text + " " + " ".join(k.label() for k in self.kids)).split())
    def inside(self, other):
        n = self
        while n and n is not other: n = n.parent
        return n is other

class _Parser(HTMLParser):
    VOID = {"input", "br", "img"}
    def __init__(self):
        super().__init__(); self.root = Node("root", {}, None); self.cur = self.root
    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur); self.cur.kids.append(n)
        if tag not in self.VOID: self.cur = n
    def handle_endtag(self, tag):
        if self.cur.parent: self.cur = self.cur.parent
    def handle_data(self, d): self.cur.text += d

class Server:
    """The carrier's side: bookings and cancellations survive page reloads."""
    def __init__(self):
        self.log, self.bookings = [], []

class Browser:
    def __init__(self, html, server=None, render=None):
        self.server = server or Server()
        self.render = render                       # fn(server) -> html, used by reload()
        self.now, self.pending, self.closed = 0, [], set()
        self._load(html)
        self.html_chars = len(html)
    def _load(self, html):
        p = _Parser(); p.feed(html); self.root = p.root; self.loaded = self.now
    def reload(self):
        self.pending = []; self.closed = set()
        self._load(self.render(self.server)); self.sleep(300)
    def sleep(self, ms):                       # advance the virtual clock, run due page events
        end = self.now + ms
        for due, fn in sorted(self.pending, key=lambda x: x[0]):
            if due <= end: self.now = max(self.now, due); fn(); self.pending.remove((due, fn))
        self.now = end
    def visible(self, n):
        t = self.now - self.loaded
        while n:
            if "hidden" in n.a or id(n) in self.closed: return False
            if int(n.a.get("data-appear", 0)) > t: return False
            if "data-gone" in n.a and int(n.a["data-gone"]) <= t: return False
            n = n.parent
        return True
    def overlay(self):                         # an open dialog that blocks the rest of the page
        return next((n for n in self.root.walk() if "data-overlay" in n.a and self.visible(n)), None)
    def find_id(self, i):
        return next((n for n in self.root.walk() if n.a.get("id") == i), None)

    # ---- CSS subset: tag, #id, [attr=value], :nth-of-type(n), descendants with spaces
    def select(self, css):
        found = [self.root]
        for part in css.split():
            m = re.fullmatch(r"(\w*)(?:#([\w-]+))?(?:\[(\w+)=([\w-]+)\])?"
                             r"(?::nth-of-type\((\d+)\))?", part)
            tag, id_, ak, av, nth = m.groups(); nxt = []
            for f in found:
                hits = [n for n in f.walk() if n is not f and (not tag or n.tag == tag) and
                        (not id_ or n.a.get("id") == id_) and (not ak or n.a.get(ak) == av)]
                if nth:
                    same = lambda n: [s for s in n.parent.kids if s.tag == n.tag]
                    hits = [n for n in hits if same(n).index(n) + 1 == int(nth)]
                nxt += [h for h in hits if h not in nxt]
            found = nxt
        if not found: raise NotFound(css)
        return found[0]

    # ---- actions
    def _check(self, n):
        if not self.visible(n): raise NotInteractable(n.tag)
        ov = self.overlay()
        if ov and not n.inside(ov): raise Intercepted(ov.label()[:40])
    def type(self, n, text):
        self._check(n)
        text = str(text)
        if n.a.get("data-format") == "dmy" and re.fullmatch(r"\d{4}-\d\d-\d\d", text):
            y, m, d = text.split("-"); text = f"{d}/{m}/{y}"
        n.value = text
    def click(self, n):
        self._check(n)
        do = n.a.get("data-do")
        if do == "close": self.closed.add(id(self.overlay()))
        elif do == "cancel": self.server.log.append("CANCELLED " + n.a["data-id"])
        elif do == "book":
            form = n.parent
            while form.tag != "form": form = form.parent
            vals = {i.a["name"]: i.value for i in form.walk() if i.tag == "input"}
            if all(vals.values()):
                n_ = len([b for b in self.server.bookings if b[1] == vals["ref"]])
                ref = f"BF-{zlib.crc32((vals['ref'] + str(n_)).encode()) % 90000 + 10000}"
                self.server.log.append("BOOKED " + ref + " " + vals["ref"])
                self.server.bookings.append((ref, vals["ref"]))
                out = self.find_id(n.a["data-target"])
                def show(o=out, r=ref): o.text = "Pickup booked: " + r
                self.pending.append((self.now + int(n.a.get("data-delay", 300)), show))
