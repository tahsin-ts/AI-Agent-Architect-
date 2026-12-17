# Step 8: cost of the release machinery on this machine (mocks,
# sqlite in memory). Real time goes to the ERP and the managers.
import time, sys; sys.path.append("../s04")
import deploy_sim, replay, incidents

def best(fn, n=3):
    return min(fn() for _ in range(n))

def migrate_time():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    t = time.perf_counter(); rel.migrate(th)
    return (time.perf_counter() - t) / len(th)

def replay_time():
    recs = replay.recorded()
    t = time.perf_counter(); replay.gate(deploy_sim.to_cents, recs)
    return (time.perf_counter() - t) / len(recs)

def resume_time():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    rel.migrate(th)
    from versioning import VersionedRunner
    vr = VersionedRunner([v1, v2], saver, "pin")
    t = time.perf_counter()
    for x in th:
        r = vr.run(x, resume=deploy_sim.YES)
        if r["status"] == "interrupted": vr.run(x, resume=deploy_sim.YES)
    return (time.perf_counter() - t) / len(th)

if __name__ == "__main__":
    for name, fn in [("migrate one run (checks + snapshot)", migrate_time),
                     ("replay one recorded run on release 2", replay_time),
                     ("resume one migrated run to the end", resume_time)]:
        print(f"{name:<40}{best(fn) * 1e3:>8.3f} ms")
    print("mocks for the model, ERP and mail; sqlite in memory")
