# Q3: the outside world, as mocks. Each honours a client key:
# the same key again returns the first result and changes nothing.
class ERP:
    def __init__(self):
        self.pos, self.by_key, self.calls = [], {}, 0
    def create_po(self, vendor, item, qty, amount, key=None):
        self.calls += 1
        if key is not None and key in self.by_key:
            return self.by_key[key]          # repeat: first PO back
        po = f"PO-{1000 + len(self.pos)}"
        self.pos.append(dict(po=po, vendor=vendor, item=item,
                             qty=qty, amount=amount, key=key))
        if key is not None: self.by_key[key] = po
        return po

class Mail:
    def __init__(self):
        self.outbox, self.seen = [], set()
    def send(self, to, text, msg_id=None):
        if msg_id is not None and msg_id in self.seen:
            return "duplicate dropped"
        if msg_id is not None: self.seen.add(msg_id)
        self.outbox.append((to, text))
        return "sent"

def key_for(thread, effect):
    # one key per run and per outside effect
    return f"{thread}:{effect}"

def no_key(thread, effect):
    return None
