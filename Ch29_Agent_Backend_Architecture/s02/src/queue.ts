// Q2: the job queue. A claim takes a lease and a new fence; only the
// holder of the current fence may beat, save, finish or retry.
import { DatabaseSync, StatementSync } from "node:sqlite";
import { Job, Q } from "./data.js";

export interface Claim {
  id: number; tenant: string; fence: number; attempts: number;
  step: number;
}

export class JobQueue {
  protected s: Record<string, StatementSync> = {};
  constructor(public db: DatabaseSync) {
    for (const [k, sql] of Object.entries(Q))
      this.s[k] = db.prepare(sql);
  }

  enqueue(j: Job, now: number): void {
    this.db.prepare("INSERT INTO jobs (id, tenant, lane, provider, "
      + "run_at, created) VALUES (?, ?, ?, ?, ?, ?)")
      .run(j.id, j.tenant, j.lane, j.steps[0].provider, now, now);
  }

  /** Interactive lane first, then the least busy tenant. */
  claim(owner: string, now: number, lease: number,
        free = "atlas,borealis"): Claim | null {
    for (const lane of [0, 1]) {
      const pick = this.s.q_pick.get({ lane, now, free }) as
        { id: number; tenant: string } | undefined;
      if (!pick) continue;
      const got = this.s.q_take.get({ id: pick.id, owner, now,
        lease }) as unknown as Claim | undefined;
      if (!got) return null;            // someone else took it
      this.s.q_busy.run({ tenant: got.tenant, now });
      return got;
    }
    return null;
  }

  beat(c: Claim, now: number, lease: number): boolean {
    return this.s.q_beat.run({ id: c.id, fence: c.fence, now,
      lease }).changes === 1;
  }

  save(c: Claim, step: number, provider: string): boolean {
    return this.s.q_save.run({ id: c.id, fence: c.fence, step,
      provider }).changes === 1;
  }

  done(c: Claim): boolean { return this.end(c, "q_done", {}); }

  retry(c: Claim, at: number): boolean {
    return this.end(c, "q_retry", { at });
  }

  /** Back to the queue without using up an attempt. */
  park(c: Claim, at: number): boolean {
    return this.end(c, "q_park", { at });
  }

  dead(c: Claim, reason: string): boolean {
    return this.end(c, "q_dead", { reason });
  }

  private end(c: Claim, q: string, extra: object): boolean {
    const ok = this.s[q].run({ id: c.id, fence: c.fence, ...extra })
      .changes === 1;
    if (ok) this.s.q_idle.run({ tenant: c.tenant });
    return ok;
  }

  /** Leases nobody renewed: back to the queue. */
  expire(now: number, q = "q_expired"): number {
    const rows = this.s[q].all({ now }) as { tenant: string }[];
    for (const r of rows) this.s.q_idle.run({ tenant: r.tenant });
    return rows.length;
  }

  status(id: number): string {
    return (this.db.prepare("SELECT status FROM jobs WHERE id = ?")
      .get(id) as { status: string }).status;
  }
}
