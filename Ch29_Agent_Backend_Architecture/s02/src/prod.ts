// Q6: the production pool. Only what the four pilot incidents need
// changes; the claim, lease, fence and saved steps stay as in Q5.
import { MIN } from "./data.js";
import { backoff } from "./limits.js";
import { Opts, Q5, pool } from "./pool.js";
import { World } from "./world.js";

export const PROD: Opts = { ...Q5,
  beatOnThread: true,   // I1: a stalled event loop can't lose a lease
  keyedPost: true,      // I1: the ledger applies journal-<id> once
  maxAttempts: 3,       // I2: a job that kills 3 workers is parked
  park: true,           // I3: claim only what has a free permit
  outbox: true };       // I4: callbacks are owed until delivered

/** I4: deliver owed callbacks, backing off per row, for a day. */
async function dispatcher(w: World): Promise<void> {
  const due = w.db.prepare("SELECT id, job, tries FROM outbox WHERE "
    + "delivered IS NULL AND next_at <= ? ORDER BY next_at LIMIT 50");
  const ok = w.db.prepare("UPDATE outbox SET delivered = ? WHERE "
    + "id = ?");
  const later = w.db.prepare("UPDATE outbox SET tries = tries + 1, "
    + "next_at = ? WHERE id = ?");
  while (!w.over) {
    await w.clock.sleep(1000);
    const now = w.clock.now;
    for (const r of due.all(now) as
         { id: number; job: number; tries: number }[]) {
      if (w.deliver(r.job)) ok.run(now, r.id);
      else if (now - w.jobs[r.job - 1].submit < 24 * 60 * MIN)
        later.run(now + backoff(r.tries + 1, w.rand, 2000,
                                10 * MIN), r.id);
    }
  }
}

export function prodExtras(w: World): void { dispatcher(w); }
export const prod = pool(PROD, "Production pool (Q6)", prodExtras);

if (import.meta.url === `file://${process.argv[1]}`) {
  const { PILOT, REHEARSAL, pilot, play, rehearsal, show } =
    await import("./evaluate.js");
  show("Production, rehearsal", await play(prod, rehearsal(),
                                           REHEARSAL));
  show("Production, month-end pilot", await play(prod, pilot(),
                                                 PILOT));
}
