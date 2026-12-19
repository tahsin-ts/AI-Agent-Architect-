"""Lab 04: a rota agent acting for hospital staff. The agent never holds
the user's sign-in; it gets a run token for one ward, a few tools and
fifteen minutes, and the tool gateway checks every call."""
import hmac, hashlib, json, base64, time

KEY = b"gateway-signing-key"                  # held by the gateway only
ROLE_TOOLS = {"nurse": {"read_rota", "swap_shift"},
              "manager": {"read_rota", "swap_shift", "approve_leave"}}
AGENT_TOOLS = {"read_rota", "swap_shift"}     # what this agent may use

def sign(claims):
    body = base64.urlsafe_b64encode(json.dumps(claims).encode())
    mac = hmac.new(KEY, body, hashlib.sha256).hexdigest()
    return body.decode() + "." + mac

def exchange(user, role, ward, run, now):    # at run creation
    tools = sorted(ROLE_TOOLS[role] & AGENT_TOOLS)
    return sign({"sub": user, "ward": ward, "run": run,
                 "tools": tools, "exp": now + 900})

def gateway(token, tool, args, now):
    body, mac = token.rsplit(".", 1)
    good = hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, good):
        return "401 bad signature"
    c = json.loads(base64.urlsafe_b64decode(body))
    if now > c["exp"]:
        return "401 expired"
    if tool not in c["tools"]:
        return f"403 {tool} not granted"
    if args.get("ward", c["ward"]) != c["ward"]:
        return "403 other ward"           # ward from token, not model
    return f"200 {tool} on {c['ward']} for {c['sub']}"

t0 = 1_000_000
tok = exchange("amira", "manager", "W4", "run-81", t0)
print("token tools:", json.loads(base64.urlsafe_b64decode(
      tok.split(".")[0]))["tools"])
for tool, args, at in [("read_rota", {}, t0 + 5),
                       ("approve_leave", {}, t0 + 6),
                       ("read_rota", {"ward": "W9"}, t0 + 7),
                       ("swap_shift", {}, t0 + 901)]:
    print(f"{tool:<14} {str(args):<15} ->",
          gateway(tok, tool, args, at))
forged = tok.replace(tok[10], "A" if tok[10] != "A" else "B", 1)
print("edited token   ->", gateway(forged, "read_rota", {}, t0 + 8))
