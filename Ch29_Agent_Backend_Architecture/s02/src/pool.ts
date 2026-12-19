// Q5: the rebuilt worker pool. Leased claims with heartbeats, fair
// lanes, a permit per model call, backoff on 429, saved steps, and
// a callback when the job ends.
import { MIN, Provider } from "./data.js";
import { Claim } from "./queue.js";
import { backoff } from "./limits.js";
import { Design, Host, HostDead, RateLimited, SLOTS, World }
  from "./world.js";

export interface Opts {
  lease: number; beatEvery: number;
  beatOnThread: boolean;        // Q6: heartbeat off the event loop
  keyedPost: boolean;           // Q6: the ledger dedupes by job
  maxAttempts: number;          // Q6: then dead-letter
  park: boolean;                // Q6: no permit, no waiting
  outbox: boolean;              // Q6: callbacks retried for a day
}
export const Q5: Opts = { lease: MIN, beatEvery: 15_000,
  beatOnThread: false, keyedPost: false, maxAttempts: Infinity,
  park: false, outbox: false };

export function pool(o: Opts = Q5, name = "Rebuilt pool (Q5)",
                     extra?: (w: World) => void): Design {
  return {
    name,
    start(w) {
      for (const h of w.hosts) this.hostUp(w, h);
      (async () => {                      // visibility timeout sweep
        while (!w.over) {
          await w.clock.sleep(10_000);
          w.q.expire(w.clock.now);
        }
      })();
      extra?.(w);
    },
    hostUp(w, h) {
      for (let s = 0; s < SLOTS; s++)
        slot(w, h, h.epoch, `${h.id}/${s}`, o).catch(e => {
          if (!(e instanceof HostDead)) throw e;
        });
    },
  };
}

async function slot(w: World, h: Host, epoch: number, me: string,
                    o: Opts): Promise<void> {
  while (!w.over) {
    h.check(epoch);
    const free = o.park ? w.limits.free() : "atlas,borealis";
    const c = w.q.claim(me, w.clock.now, o.lease, free);
    if (!c) { await h.sleep(3000, epoch); continue; }
    w.claimed(c.id);
    await run(w, h, epoch, c, o);
  }
}

async function run(w: World, h: Host, epoch: number, c: Claim,
                   o: Opts): Promise<void> {
  const spec = w.jobs[c.id - 1];
  if (c.attempts > o.maxAttempts) {       // Q6: poison job
    if (w.q.dead(c, `failed ${o.maxAttempts} attempts`)) {
      w.owed.add(c.id);
      owe(w, c.id);                       // the customer is told
    }
    return;
  }
  let alive = true;
  heartbeat(w, h, epoch, c, o, () => alive);
  try {
    for (let s = c.step; s < spec.steps.length; s++) {
      const st = spec.steps[s];
      if (spec.poison) { h.crash(`job ${c.id}`); h.check(epoch); }
      if (st.pdf && c.attempts === 1)     // parsing a huge scan;
        h.stall(90_000);                  // later tries use a cache
      const release = o.park ? w.limits.tryAcquire(st.provider)
        : await w.limits.acquire(st.provider);
      if (!release) {                     // Q6: park, free the slot
        w.q.park(c, w.clock.now + 2000);
        return;
      }
      try { await w.call(h, epoch, st); } finally { release(); }
      if (s === spec.steps.length - 1)    // the last step posts
        w.post(c.id, o.keyedPost ? `journal-${c.id}` : undefined);
      const next: Provider = spec.steps[s + 1]?.provider ?? st.provider;
      if (!w.q.save(c, s + 1, next)) return;   // lease lost: stop
    }
    if (!w.q.done(c)) return;
    w.owed.add(c.id);
    if (o.outbox) owe(w, c.id);
    else await callback(w, h, epoch, c.id);
  } catch (e) {
    if (!(e instanceof RateLimited)) throw e;
    w.q.retry(c, w.clock.now + backoff(c.attempts, w.rand));
  } finally {
    alive = false;
  }
}

async function heartbeat(w: World, h: Host, epoch: number, c: Claim,
                         o: Opts, alive: () => boolean) {
  try {
    while (alive()) {
      if (o.beatOnThread) await w.clock.sleep(o.beatEvery);
      else await h.sleep(o.beatEvery, epoch);
      if (!alive() || h.dead || h.epoch !== epoch) return;
      if (!w.q.beat(c, w.clock.now, o.lease)) return;
    }
  } catch (e) {
    if (!(e instanceof HostDead)) throw e;
  }
}

async function callback(w: World, h: Host, epoch: number,
                        id: number): Promise<void> {
  for (let i = 0; i < 3; i++) {           // three tries, 1 s apart
    if (w.deliver(id)) return;
    await h.sleep(1000, epoch);
  }
}

function owe(w: World, id: number): void {   // used by Q6
  w.db.prepare("INSERT INTO outbox (job, tenant, next_at) VALUES "
    + "(?, ?, ?)").run(id, w.jobs[id - 1].tenant, w.clock.now);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const { PILOT, REHEARSAL, pilot, play, rehearsal, show } =
    await import("./evaluate.js");
  show("Q5, rehearsal", await play(pool(), rehearsal(), REHEARSAL));
  show("Q5, month-end pilot", await play(pool(), pilot(), PILOT));
}
