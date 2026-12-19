// The four pilot incidents, one at a time, through the Q5 pool and
// the production pool. Everything else is the rehearsal.
import { MIN, workload } from "./data.js";
import { PILOT, REHEARSAL, score } from "./evaluate.js";
import { pool } from "./pool.js";
import { prod } from "./prod.js";
import { Design, Faults, World } from "./world.js";

async function trial(d: Design, f: Faults, pdf = false,
                     poison = false) {
  const w = new World(workload(29, { pdf, poison, scale: 1 }), f, d);
  let probe = "";
  w.clock.sleep(30 * MIN).then(() => {    // look at minute 30
    const l = w.limits as unknown as { used: Record<string, number>;
      waiting: Record<string, unknown[]> };
    probe = `at 30 min: atlas permits in use ${l.used.atlas}/32, `
      + `slots waiting for borealis ${l.waiting.borealis.length}`;
  });
  await w.run();
  return { r: score(w), w, probe };
}

const both = [pool(), prod];
console.log("I1 a huge scan blocks a host's event loop for 90 s");
for (const d of both) {
  const { r } = await trial(d, REHEARSAL, true);
  console.log(`  ${d.name.padEnd(22)} journals posted twice ${r.dup}`);
}
console.log("I2 three jobs crash whichever worker runs them");
for (const d of both) {
  const { r, w } = await trial(d, REHEARSAL, false, true);
  const dead = w.db.prepare("SELECT id, reason FROM jobs WHERE "
    + "status = 'dead'").all() as { id: number; reason: string }[];
  console.log(`  ${d.name.padEnd(22)} host crashes ${r.crashes}, `
    + `never finished ${r.jobs - r.done - r.dead}, dead-lettered `
    + `${dead.map(x => `${x.id} (${x.reason})`).join(", ") || "none"}`);
}
console.log("I3 borealis answers 4x slower from minute 15 to 45");
for (const d of both) {
  const { r, probe } = await trial(d, { ...REHEARSAL,
                                        slow: PILOT.slow });
  console.log(`  ${d.name.padEnd(22)} ${probe}; last batch job `
    + `started at ${(r.finish / MIN).toFixed(0)} min`);
}
console.log("I4 t07's callback endpoint is down from minute 10 to 40");
for (const d of both) {
  const { r, w } = await trial(d, { ...REHEARSAL, down: PILOT.down });
  const late = w.db.prepare("SELECT COUNT(*) AS n, MAX(delivered) AS"
    + " t FROM outbox WHERE tries > 0").get() as { n: number;
      t: number | null };
  console.log(`  ${d.name.padEnd(22)} callbacks lost ${r.lost}`
    + (late.t ? `; ${late.n} retried and delivered, the last at `
      + `minute ${(late.t / MIN).toFixed(0)}` : ""));
}
