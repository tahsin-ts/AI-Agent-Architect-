// 5.8: the alternative. A dispatcher keeps one in-memory line per
// account and deals jobs round-robin; the database only records
// leases and progress. Scored with the production settings.
import { Job, TENANTS } from "./data.js";
import { Claim, JobQueue } from "./queue.js";
import { PILOT, REHEARSAL, pilot, play, rehearsal, show }
  from "./evaluate.js";
import { pool } from "./pool.js";
import { PROD, prodExtras } from "./prod.js";

export class Dispatcher extends JobQueue {
  lines = new Map<string, number[]>();    // "lane|tenant" -> ids
  turn = 0;
  private row = this.db.prepare("SELECT run_at, provider, lane FROM "
    + "jobs WHERE id = ?");

  enqueue(j: Job, now: number): void {
    super.enqueue(j, now);
    this.push(j.lane, j.tenant, j.id);
  }
  push(lane: number, tenant: string, id: number): void {
    const k = `${lane}|${tenant}`;
    if (!this.lines.has(k)) this.lines.set(k, []);
    this.lines.get(k)!.push(id);
  }

  /** Deal the next job: live lane first, then accounts in turn. */
  claim(owner: string, now: number, lease: number,
        free = "atlas,borealis"): Claim | null {
    for (const lane of [0, 1])
      for (let i = 0; i < TENANTS.length; i++) {
        const t = TENANTS[(this.turn + i) % TENANTS.length];
        const line = this.lines.get(`${lane}|${t}`);
        const at = line?.slice(0, 20).findIndex(
          id => this.ready(id, now, free));
        if (!line || at === undefined || at < 0) continue;
        const [id] = line.splice(at, 1);
        this.turn = (this.turn + i + 1) % TENANTS.length;
        const got = this.s.q_take.get({ id, owner, now, lease }) as
          unknown as Claim | undefined;
        if (got) this.s.q_busy.run({ tenant: t, now });
        return got ?? null;
      }
    return null;
  }

  private ready(id: number, now: number, free: string): boolean {
    const r = this.row.get(id) as { run_at: number; provider: string };
    return r.run_at <= now && free.includes(r.provider);
  }

  /** Whatever goes back to "ready" goes back into its line. */
  private back(c: Claim, ok: boolean): boolean {
    if (ok) {
      const j = this.row.get(c.id) as { lane: number };
      this.push(j.lane, c.tenant, c.id);
    }
    return ok;
  }
  retry(c: Claim, at: number): boolean {
    return this.back(c, super.retry(c, at));
  }
  park(c: Claim, at: number): boolean {
    return this.back(c, super.park(c, at));
  }
  expire(now: number): number {
    const rows = this.s.q_expired.all({ now }) as
      { id: number; tenant: string }[];
    for (const r of rows) {
      this.s.q_idle.run({ tenant: r.tenant });
      this.back({ id: r.id, tenant: r.tenant, fence: 0, attempts: 0,
                  step: 0 }, true);
    }
    return rows.length;
  }

  /** After a dispatcher restart: rebuild every line from the DB. */
  rebuild(): number {
    this.lines.clear();
    const rows = this.db.prepare("SELECT id, lane, tenant FROM jobs "
      + "WHERE status = 'ready' ORDER BY id").all() as
      { id: number; lane: number; tenant: string }[];
    for (const r of rows) this.push(r.lane, r.tenant, r.id);
    return rows.length;
  }
}

export const alt = pool(PROD, "Dispatcher (5.8)", w => {
  const d = new Dispatcher(w.db);
  w.q = d;
  prodExtras(w);
});

if (import.meta.url === `file://${process.argv[1]}`) {
  show("Dispatcher, rehearsal", await play(alt, rehearsal(),
                                           REHEARSAL));
  show("Dispatcher, month-end pilot", await play(alt, pilot(),
                                                 PILOT));
}
