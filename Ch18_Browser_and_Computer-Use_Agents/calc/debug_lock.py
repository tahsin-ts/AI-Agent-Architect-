# Scenario 04 debugging exercise. The portal allows one live session per user: a new login ends
# the old one. Release 3.2 of the session store released the per-account login lock, then wrote
# the saved session file. A run waiting on the lock found no file and logged in again.
# One-second steps; three runs for Harbor Foods start 2 s apart. No portal runs.
LOGIN_S, SAVE_S = 20, 3          # [A] a login takes 20 s, writing the session file 3 s

def replay(save_first, runs=3):
    lock, saved, live, log = None, None, None, []
    run = {i: {"start": 2 * i, "state": "new", "until": 0} for i in range(runs)}
    for t in range(80):
        for i, r in run.items():
            if t < r["start"] or r["state"] == "done": continue
            if r["state"] == "new":
                if saved is not None:
                    log.append((t, i, f"uses saved session s{saved}")); r["state"] = "done"
                elif lock is None:
                    lock = i; r.update(state="login", until=t + LOGIN_S); log.append((t, i, "takes lock, logs in"))
            elif r["state"] == "login" and t >= r["until"]:
                if live is not None: log.append((t, i, f"new login ends session s{live}"))
                live = i; r.update(state="save", until=t + SAVE_S)
                if not save_first: lock = None; log.append((t, i, "releases lock"))
            elif r["state"] == "save" and t >= r["until"]:
                saved = i; log.append((t, i, f"writes session file s{i}")); r["state"] = "done"
                if save_first: lock = None; log.append((t, i, "releases lock"))
    logins = sum("logs in" in m for _, _, m in log)
    ended = sum("ends session" in m for _, _, m in log)
    return log, logins, ended

if __name__ == "__main__":
    for flag, name in ((False, "release 3.2: unlock, then save"), (True, "release 3.2.1: save, then unlock")):
        log, logins, ended = replay(flag)
        print(f"== {name}: logins {logins}, sessions ended by a newer login {ended}")
        for t, i, m in log: print(f"   t={t:>3}s  run {i}  {m}")
