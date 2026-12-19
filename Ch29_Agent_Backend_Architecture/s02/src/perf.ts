// Step 8: our own code per call, on this machine. [M]
import { performance } from "node:perf_hooks";
import { openDb, workload } from "./data.js";
import { JobQueue } from "./queue.js";
import { Dispatcher } from "./alt_dispatch.js";

function timed(label: string, n: number, fn: (i: number) => void) {
  const t0 = performance.now();
  for (let i = 0; i < n; i++) fn(i);
  console.log(`${label.padEnd(34)} ${((performance.now() - t0) / n
    * 1000).toFixed(1)} µs`);
}

const jobs = workload();
for (const Q of [JobQueue, Dispatcher]) {
  const q = new Q(openDb());
  for (const j of jobs) q.enqueue(j, 0);
  const got: ReturnType<JobQueue["claim"]>[] = [];
  const name = Q === JobQueue ? "SQL claim (q_pick + q_take)"
    : "dispatcher claim";
  timed(name, 3000, i => got.push(q.claim(`w${i}`, 1, 60_000)));
  if (Q === JobQueue) {
    timed("heartbeat (q_beat)", 3000, i => q.beat(got[i]!, 2,
                                                 60_000));
    timed("save a step (q_save)", 3000, i => q.save(got[i]!, 1,
                                                    "atlas"));
    timed("finish (q_done)", 3000, i => q.done(got[i]!));
  } else {
    const d = q as Dispatcher, t0 = performance.now();
    const n = d.rebuild();
    console.log(`dispatcher rebuild after a restart  ${n} jobs in `
      + `${(performance.now() - t0).toFixed(1)} ms`);
  }
}
