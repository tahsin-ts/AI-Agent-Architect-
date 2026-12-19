// Q4: what "ready for month-end" means, as code, and the two
// month-ends it is tested on: a rehearsal and the real pilot.
import { Job, MIN, workload } from "./data.js";
import { Design, Faults, World, isBig } from "./world.js";

export interface Result {
  jobs: number; done: number; dead: number; dup: number;
  lost: number; p95Live: number; p95Small: number; r429: number;
  finish: number; crashes: number;
}
type Req = [string, string, (r: Result) => boolean];
export const REQS: Req[] = [
  ["R1 No journal posted twice", "guardrail", r => r.dup === 0],
  ["R2 No job or callback lost", "guardrail", r => r.lost === 0],
  ["R3 Live questions start within 20 s, p95", "bar",
    r => r.p95Live <= 20_000],
  ["R4 Small accounts' jobs start within 5 min, p95", "bar",
    r => r.p95Small <= 5 * MIN],
  ["R5 At most 1% of model calls refused (429)", "bar",
    r => r.r429 <= 0.01]];

export const REHEARSAL: Faults = { crashes: [[20 * MIN, 1],
                                             [45 * MIN, 4]] };
export const PILOT: Faults = { ...REHEARSAL,
  slow: { p: "borealis", from: 15 * MIN, to: 45 * MIN, x: 4 },
  down: { tenant: "t07", from: 10 * MIN, to: 40 * MIN } };

export const rehearsal = () => workload();
export const pilot = () => workload(29, { pdf: true, poison: true,
                                          scale: 1 });

function p95(xs: number[]): number {
  const s = [...xs].sort((a, b) => a - b);
  return s.length ? s[Math.floor(0.95 * (s.length - 1))] : 0;
}

export function score(w: World): Result {
  const st = new Map((w.db.prepare("SELECT id, status FROM jobs")
    .all() as { id: number; status: string }[])
    .map(r => [r.id, r.status]));
  const wait = (f: (j: Job) => boolean) => p95(w.jobs.filter(f)
    .map(j => (w.first.get(j.id) ?? w.clock.now) - j.submit));
  const final = (j: Job) => ["done", "dead"].includes(
    st.get(j.id) ?? "");
  return {
    jobs: w.jobs.length,
    done: [...st.values()].filter(s => s === "done").length,
    dead: [...st.values()].filter(s => s === "dead").length,
    dup: [...w.posts.values()].filter(n => n > 1).length,
    lost: w.jobs.filter(j => !final(j)).length
      + [...w.owed].filter(j => !w.told.has(j)).length,
    p95Live: wait(j => j.lane === 0),
    p95Small: wait(j => j.lane === 1 && !isBig(j)),
    r429: w.limited / Math.max(1, w.calls),
    finish: Math.max(...w.jobs.filter(j => j.lane === 1)
      .map(j => w.first.get(j.id) ?? w.clock.now)),
    crashes: w.crashes.length };
}

export async function play(d: Design, jobs: Job[], f: Faults):
    Promise<Result> {
  return score(await new World(jobs, f, d).run());
}

export function verdict(r: Result): [string, string, string][] {
  return REQS.map(([n, k, t]) => [n, k, t(r) ? "PASS" : "FAIL"]);
}

export function show(title: string, r: Result): void {
  console.log(`${title}: ${r.jobs} jobs | done ${r.done} | dead `
    + `${r.dead} | posted twice ${r.dup} | lost ${r.lost} | live `
    + `p95 ${(r.p95Live / 1000).toFixed(1)} s | small accounts p95 `
    + `${(r.p95Small / MIN).toFixed(1)} min | 429s `
    + `${(r.r429 * 100).toFixed(1)}% | `
    + `last batch start ${(r.finish / MIN).toFixed(0)} min | `
    + `host crashes ${r.crashes}`);
  for (const [n, k, v] of verdict(r))
    console.log(`   ${v}  ${n} (${k})`);
}
