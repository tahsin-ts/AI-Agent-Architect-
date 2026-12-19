// Step 7: the checks that must pass before every release.
import { Job, MIN, openDb, rng, workload } from "./data.js";
import { JobQueue } from "./queue.js";
import { Limits, backoff } from "./limits.js";
import { Dispatcher } from "./alt_dispatch.js";
import { PILOT, REHEARSAL, pilot, play, rehearsal }
  from "./evaluate.js";
import { prod } from "./prod.js";

let n = 0, bad = 0;
function check(name: string, ok: boolean) {
  n++; if (!ok) bad++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}`);
}
const job = (id: number, tenant: string, lane: 0 | 1 = 1): Job => ({ id,
  tenant, lane, submit: 0, steps: [{ provider: "atlas", ms: 1000 }] });
const fresh = (jobs: Job[], Q = JobQueue) => {
  const q = new Q(openDb()); for (const j of jobs) q.enqueue(j, 0);
  return q; };

let q = fresh([job(1, "t01"), job(2, "t01"), job(3, "t02")]);
const a = q.claim("h1", 1, MIN)!, b = q.claim("h1", 1, MIN)!;
check("claim takes the least busy account first",
      a.tenant === "t01" && b.tenant === "t02");
q = fresh([job(1, "t01"), job(2, "t02", 0)]);
check("live lane is claimed before batch", q.claim("h", 1, MIN)!.id
      === 2);
q = fresh([job(1, "t01")]);
const c1 = q.claim("h1", 1, MIN)!;
check("a leased job is not claimed twice", q.claim("h2", 2, MIN)
      === null);
check("heartbeat extends the lease", q.beat(c1, 30_000, MIN));
check("expired lease goes back to the queue",
      q.expire(30_000 + MIN + 1) === 1 && q.status(1) === "ready");
const c2 = q.claim("h2", 30_000 + MIN + 2, MIN)!;
check("new claim gets a higher fence", c2.fence === c1.fence + 1);
check("old holder cannot save (fenced out)",
      !q.save(c1, 1, "atlas") && q.save(c2, 1, "atlas"));
check("old holder cannot finish", !q.done(c1) && q.done(c2));
q = fresh([job(1, "t01")]);
const c3 = q.claim("h", 1, MIN)!;
q.park(c3, 5);
const c4 = q.claim("h", 6, MIN)!;
check("parking does not use up an attempt", c4.attempts === 1);
q = fresh([{ ...job(1, "t01"), steps: [{ provider: "borealis",
  ms: 1 }] }]);
check("no claim when the job's provider has no permit",
      q.claim("h", 1, MIN, "atlas") === null);

const L = new Limits({ atlas: 2, borealis: 1 });
const r1 = L.tryAcquire("atlas")!, r2 = L.tryAcquire("atlas")!;
check("permits stop at the cap", L.tryAcquire("atlas") === null);
r1(); r1();
check("releasing twice frees only one permit",
      L.tryAcquire("atlas") !== null && L.tryAcquire("atlas") === null);
r2();
const rand = rng(1), waits = [0, 1, 2, 3, 20].map(t =>
  backoff(t, rand));
check("backoff stays under its cap", waits.every(w => w <= 300_000));
check("backoff has jitter", new Set(Array.from({ length: 20 }, () =>
  backoff(3, rand))).size > 10);

const d = fresh([job(1, "t01"), job(2, "t01"), job(3, "t02")],
                Dispatcher) as Dispatcher;
check("dispatcher alternates accounts", d.claim("h", 1, MIN)!.tenant
      !== d.claim("h", 1, MIN)!.tenant);
check("dispatcher rebuild finds ready jobs", d.rebuild() === 1);
check("same workload every run (seeded)",
      JSON.stringify(workload().slice(0, 50))
      === JSON.stringify(workload().slice(0, 50)));

const rh = await play(prod, rehearsal(), REHEARSAL);
check("production pool passes the rehearsal",
      rh.dup === 0 && rh.lost === 0 && rh.p95Live <= 20_000);
const pl = await play(prod, pilot(), PILOT);
check("production pool: pilot, no double post, nothing lost",
      pl.dup === 0 && pl.lost === 0);
check("production pool: poison jobs dead-lettered", pl.dead === 3);
console.log(`\n${n - bad}/${n} checks pass`);
