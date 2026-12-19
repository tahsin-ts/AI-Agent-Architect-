// 5.7: the lease test passes, yet after the host-crash drill some
// jobs are still "leased" at the end of the night. Find out why.
import { MIN } from "./data.js";
import { REHEARSAL, rehearsal, score } from "./evaluate.js";
import { Q5, pool } from "./pool.js";
import { World } from "./world.js";

const LEASE_S = 60;                       // the config file: seconds
const variants = [
  ["converted to ms twice", { ...Q5, lease: LEASE_S * 1000 * 1000 }],
  ["seconds turned into ms once", { ...Q5, lease: LEASE_S * 1000 }],
] as const;

for (const [label, o] of variants) {
  const w = new World(rehearsal(), REHEARSAL, pool(o));
  // the unit test: claim a job, beat, and the lease is in the future
  w.q.enqueue(w.jobs[0], 0);
  const c = w.q.claim("test/0", 0, o.lease)!;
  const ok = w.q.beat(c, 1000, o.lease);
  const until = (w.db.prepare("SELECT lease_until AS u FROM jobs")
    .get() as { u: number }).u;
  w.db.exec("DELETE FROM jobs; UPDATE tenants SET inflight = 0");
  const r = score(await w.run());
  const stuck = w.db.prepare("SELECT id, owner, lease_until AS u FROM"
    + " jobs WHERE status = 'leased' LIMIT 3").all() as
    { id: number; owner: string; u: number }[];
  console.log(`${label}: lease = ${o.lease} ms`);
  console.log(`  unit test: beat ok ${ok}, lease ends at `
    + `${(until / MIN).toFixed(1)} min after a claim at 0`);
  console.log(`  drill: lost ${r.lost}; still leased: `
    + (stuck.map(s => `job ${s.id} by ${s.owner} until minute `
      + `${(s.u / MIN).toFixed(0)}`).join("; ") || "none"));
}
