// The plan as proposed: one FIFO table, workers that poll it, no
// leases (a cron frees jobs after 30 minutes), no provider limits,
// fixed one-second retries and one callback attempt.
import { MIN } from "./data.js";
import { Design, Host, HostDead, RateLimited, SLOTS, World }
  from "./world.js";
import { Claim } from "./queue.js";

export const plan: Design = {
  name: "Plan as proposed",
  start(w) {
    for (const h of w.hosts) this.hostUp(w, h);
    (async () => {                        // the 5-minute cron
      while (!w.over) {
        await w.clock.sleep(5 * MIN);
        w.q.expire(w.clock.now, "q_stale");
      }
    })();
  },
  hostUp(w, h) {
    for (let s = 0; s < SLOTS; s++)
      worker(w, h, h.epoch, `${h.id}/${s}`).catch(e => {
        if (!(e instanceof HostDead)) throw e;
      });
  },
};

async function worker(w: World, h: Host, epoch: number, me: string) {
  const db = w.q.db;
  while (!w.over) {
    const pick = db.prepare("SELECT id FROM jobs WHERE status = "
      + "'ready' ORDER BY id LIMIT 1").get() as
      { id: number } | undefined;
    if (!pick) {                          // nothing: poll again
      await h.sleep(3000 + w.rand() * 1000, epoch);
      continue;
    }
    await h.sleep(5, epoch);              // the round trip to the DB
    db.prepare("UPDATE jobs SET status = 'leased', owner = ?, "
      + "lease_until = ? WHERE id = ?").run(me, w.clock.now, pick.id);
    w.claimed(pick.id);
    const spec = w.jobs[pick.id - 1];
    if (spec.poison) { h.crash(`job ${pick.id}`); h.check(epoch); }
    for (const st of spec.steps) {
      if (st.pdf) h.stall(90_000);        // parsing a huge scan
      for (;;) {                          // retry 429s every second
        try { await w.call(h, epoch, st); break; }
        catch (e) {
          if (!(e instanceof RateLimited)) throw e;
          await h.sleep(1000, epoch);
        }
      }
    }
    w.post(pick.id);                      // the last step posts
    const c: Claim = { id: pick.id, tenant: spec.tenant, fence: 0,
                       attempts: 1, step: 0 };
    db.prepare("UPDATE jobs SET status = 'done' WHERE id = ?")
      .run(c.id);
    w.owed.add(c.id);
    w.deliver(c.id);                      // one try, then forget
  }
}
