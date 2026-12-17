"""Scenario 01, Step 5.6: the guest who logged in and lost the trip.

Release 1.4 keyed the session and trip state by (user_id, conversation_id).
A guest who logs in mid-conversation gets a new user_id, so the next turn finds
nothing. Release 1.5 keys state by conversation id and moves ownership at login.
One seeded day [S]. Run: python3 debug_guest.py
"""
import random

SEED = 14
CONV = 40_000
GUEST = 0.22         # conversations started as a guest [A]
LOGIN = 0.18         # of guests, share who log in mid-conversation [A]


class Store14:
    """Release 1.4: one key for session and trip state."""
    def __init__(self):
        self.rows = {}

    def load(self, user, conv):
        return self.rows.get((user, conv))

    def save(self, user, conv, state):
        self.rows[(user, conv)] = state

    def login(self, guest, account, conv):
        pass                          # nothing moves at login


class Store15:
    """Release 1.5: state by conversation id; owner checked and moved."""
    def __init__(self):
        self.rows, self.owner = {}, {}

    def load(self, user, conv):
        if self.owner.get(conv, user) != user:
            raise PermissionError("not the owner")
        return self.rows.get(conv)

    def save(self, user, conv, state):
        self.owner.setdefault(conv, user)
        self.rows[conv] = state

    def login(self, guest, account, conv):
        if self.owner.get(conv) == guest:   # request carries the guest token
            self.owner[conv] = account


def day(store, log=None):
    rng = random.Random(SEED)
    lost = affected = guests = logins = 0
    show = -1
    for c in range(CONV):
        guest = rng.random() < GUEST
        user = f"guest-{c:05d}" if guest else f"u-{c:05d}"
        turns = rng.randint(2, 10)
        at = rng.randint(1, turns - 1) if guest and rng.random() < LOGIN else None
        guests += guest
        logins += at is not None
        hit = False
        if log is not None and at is not None and show < 0:
            show = c
        for k in range(turns):
            if k == at:
                acct = f"u-{c:05d}"
                store.login(user, acct, f"c{c}")
                if log is not None and c == show:
                    log.append(f"10:{39 + k}:30 conv=c{c} login {user} -> {acct}")
                user = acct
            state = store.load(user, f"c{c}")
            ok = state is not None or k == 0
            if not ok:
                lost += 1
                hit = True
            if log is not None and c == show:
                log.append(f"10:{40 + k}:0{k} conv=c{c} turn={k + 1} user={user}"
                           f" state={'found' if state else 'none'}"
                           f"{' dest=' + state['dest'] if state else ''}")
            state = dict(state or {}, dest="Lisbon" if k == 0 or state else "?")
            store.save(user, f"c{c}", state)
        affected += hit
    return guests, logins, affected, lost


def fuzz(store):
    """Another user asks for a conversation they do not own."""
    store.save("u-1", "c-x", {"dest": "Lisbon"})
    denied = 0
    for i in range(1000):
        try:
            store.load(f"u-{i + 2}", "c-x")
        except PermissionError:
            denied += 1
    return denied


def main():
    for name, store in (("release 1.4", Store14()), ("release 1.5", Store15())):
        log = []
        g, li, a, lost = day(store, log)
        print(f"== {name}")
        print(f"guest conversations {g:,}; logged in mid-conversation {li:,}")
        print(f"conversations that lost the trip {a:,}; turns answered without it {lost:,}")
        for line in log:
            print("  " + line)
        print()
    print("cross-user reads refused by release 1.5:", fuzz(Store15()), "of 1000")


if __name__ == "__main__":
    main()
