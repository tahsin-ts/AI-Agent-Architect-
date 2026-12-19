# Q6: the production service. Only what the four pilot incidents
# need changes; everything else is the Q5 service as it was.
import hashlib
import hmac
import json
from api import resume
from service import Service

SECRET = b"rotate-me-monthly"           # from the secret store
ESCALATE_H, EXPIRE_H = 72.0, 14 * 24.0  # I3: backup, then expire


def canon_hash(raw):
    """I4: hash the meaning of the body, not its bytes."""
    text = json.dumps(json.loads(raw), sort_keys=True,
                      separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def stable_key(db, run_id, n):
    """I1: one key per step, the same on every attempt."""
    return f"{run_id}:{n}"


def token(run_id, version, approver):
    """I2: a signed, single-use approval token for one person."""
    msg = f"{run_id}|{version}|{approver}".encode()
    return hmac.new(SECRET, msg, hashlib.sha256).hexdigest()[:20]


class Prod(Service):
    name = "Production service (Q6)"
    escalates = True

    def __init__(self, lost=()):
        super().__init__(lost, hash_fn=canon_hash, key_fn=stable_key)

    def approver(self, case, now):
        """I3: after 72 hours the backup approver gets the e-mail."""
        r = self.run(case, "waiting")
        late = r and now - r["updated"] >= ESCALATE_H * 3600
        return "backup" if late else "approver"

    def link(self, case, now=0.0):
        r = self.run(case, "waiting")
        if not r or now - r["updated"] >= EXPIRE_H * 3600:
            return None                  # expired: nothing to tap
        who = self.approver(case, now)
        return r["id"], r["version"], who, token(r["id"],
                                                 r["version"], who)

    def approve(self, case, click, now, by):
        """POST /approvals {run, version, token}: checked, then
        applied once; the version makes the token single-use."""
        ln = self.link(case, now) if click == 0 else case["_link"]
        case["_link"] = ln
        if not ln:
            return 409
        run_id, version, who, tok = ln
        if not hmac.compare_digest(tok, token(run_id, version, who)):
            return 403
        return resume(self.db, case["tenant"], run_id, version,
                      case["decision"], f"{by}:{who}", now)[0]

    def scan(self, case, now):
        """I2: GET only shows the page with an Approve button."""
        return 200


if __name__ == "__main__":
    from evaluate import cases, score, show
    from service import lost_replies, pilot_log
    show("Production, fault set", score(Prod(), cases()))
    log = pilot_log()
    show("Production, pilot replay",
         score(Prod(lost_replies(log)), log))
