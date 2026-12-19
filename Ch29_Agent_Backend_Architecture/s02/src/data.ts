// Seeds Halyard Ledger's month-end: 40 customer accounts, their
// close jobs and live questions, and the queue database.
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";

const HERE = new URL("..", import.meta.url);
export type Provider = "atlas" | "borealis";
export interface Step { provider: Provider; ms: number; pdf?: boolean }
export interface Job {
  id: number; tenant: string; lane: 0 | 1; submit: number;
  steps: Step[]; poison?: boolean;
}
export const BIG = ["t01", "t02"];               // two large accounts
export const TENANTS = Array.from({ length: 40 },
  (_, i) => `t${String(i + 1).padStart(2, "0")}`);
export const MIN = 60_000;                       // ms in a minute

export function rng(seed: number): () => number {
  let a = seed >>> 0;                            // mulberry32
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export interface Mix { pdf: boolean; poison: boolean; scale: number }

export function workload(seed = 29, mix: Mix =
  { pdf: false, poison: false, scale: 1 }): Job[] {
  const r = rng(seed), jobs: Job[] = [];
  const add = (tenant: string, lane: 0 | 1, submit: number,
               steps: Step[]) => jobs.push(
    { id: 0, tenant, lane, submit: Math.round(submit), steps });
  const batch = (): Step[] => Array.from(
    { length: 3 + Math.floor(r() * 4) }, () => ({
      provider: r() < 0.7 ? "atlas" : "borealis",
      ms: Math.round(2000 + r() * 6000) }));
  for (const t of BIG)                           // one upload at 00:00
    for (let i = 0; i < 2500 * mix.scale; i++)
      add(t, 1, r() * 10 * MIN, batch());
  for (const t of TENANTS.slice(2))              // spread over an hour
    for (let i = 0; i < 40 * mix.scale; i++)
      add(t, 1, r() * 60 * MIN, batch());
  for (let at = 0; at < 120 * MIN; at += -Math.log(1 - r()) * 6000)
    add(TENANTS[Math.floor(r() * 40)], 0, at, [{ provider: "atlas",
      ms: Math.round(1500 + r() * 2500) }]);     // a person waits
  jobs.sort((a, b) => a.submit - b.submit);
  jobs.forEach((j, i) => { j.id = i + 1; });
  if (mix.pdf)                                   // 1%: a huge scan
    for (const j of jobs) if (j.lane === 1 && r() < 0.01)
      j.steps[0].pdf = true;
  if (mix.poison)                                // 3 crash a worker
    for (const id of [2900, 4100, 5300]) jobs[id].poison = true;
  return jobs;
}

export function openDb(): DatabaseSync {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(new URL("schema.sql", HERE), "utf8"));
  const add = db.prepare("INSERT INTO tenants (id) VALUES (?)");
  for (const t of TENANTS) add.run(t);
  return db;
}

export const Q: Record<string, string> = Object.fromEntries(
  readFileSync(new URL("queries.sql", HERE), "utf8")
    .split(/^-- (?=q_)/m).slice(1).map(b => [b.split(":")[0],
      b.replace(/^.*\n(-- .*\n)*/, "").trim()]));

if (import.meta.url === `file://${process.argv[1]}`) {
  const jobs = workload();
  const n = (f: (j: Job) => boolean) => jobs.filter(f).length;
  console.log(`accounts ${TENANTS.length}, jobs ${jobs.length}: `
    + `large accounts ${n(j => j.lane === 1 && BIG.includes(
      j.tenant))}, small `
    + `${n(j => j.lane === 1 && !BIG.includes(j.tenant))}, live `
    + `questions ${n(j => j.lane === 0)}`);
  const steps = jobs.reduce((s, j) => s + j.steps.length, 0);
  const bor = jobs.reduce((s, j) => s + j.steps.filter(
    x => x.provider === "borealis").length, 0);
  console.log(`model steps ${steps} (borealis ${(bor / steps * 100)
    .toFixed(0)}%), first job ${JSON.stringify(jobs[0])}`);
  console.log("queries:", Object.keys(Q).join(", "));
}
