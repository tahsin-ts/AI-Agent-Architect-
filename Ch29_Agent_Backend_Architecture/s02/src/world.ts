// The month-end, simulated: hosts that stall and die, two model
// providers with limits, the ledger, customers' callback endpoints.
// A design only decides how its workers use them.
import { Clock } from "./clock.js";
import { BIG, Job, MIN, Provider, Step, openDb, rng } from "./data.js";
import { JobQueue } from "./queue.js";
import { Limits } from "./limits.js";

export class HostDead extends Error {}
export class RateLimited extends Error {}
export const CAPS: Record<Provider, number> =
  { atlas: 32, borealis: 16 };
export const HOSTS = 8, SLOTS = 8;

export interface Faults {
  crashes: [number, number][];            // [ms, host index]
  slow?: { p: Provider; from: number; to: number; x: number };
  down?: { tenant: string; from: number; to: number };
}
export interface Design {
  name: string;
  start(w: World): void;                  // spawn workers, sweepers
  hostUp(w: World, h: Host): void;        // a host came back
}

export class Host {
  epoch = 0; dead = false; stalledUntil = 0;
  constructor(public id: string, private w: World) {}

  /** Sleep on this host's event loop: a stall delays the wake-up,
   *  and a crash in the meantime ends the task. */
  async sleep(ms: number, epoch: number): Promise<void> {
    const c = this.w.clock;
    await c.sleep(ms);
    while (c.now < this.stalledUntil)
      await c.sleep(this.stalledUntil - c.now);
    this.check(epoch);
  }
  check(epoch: number): void {
    if (this.dead || epoch !== this.epoch) throw new HostDead();
  }
  stall(ms: number): void {               // e.g. a 300-page scan
    this.stalledUntil = Math.max(this.stalledUntil,
                                 this.w.clock.now + ms);
  }
  crash(why: string): void {
    if (this.dead) return;
    this.dead = true; this.epoch++;
    this.w.crashes.push(`${this.id} ${why}`);
    this.w.clock.sleep(2 * MIN).then(() => {
      this.dead = false;
      this.w.design.hostUp(this.w, this);
    });
  }
}

export class World {
  clock = new Clock();
  db = openDb();
  q = new JobQueue(this.db);
  limits = new Limits(CAPS);
  hosts: Host[] = [];
  rand = rng(7);
  over = false;
  // what happened, for the evaluation
  first = new Map<number, number>();      // job -> first claim
  posts = new Map<number, number>();      // job -> journals posted
  keys = new Set<string>();               // ledger idempotency keys
  calls = 0; limited = 0;
  owed = new Set<number>(); told = new Set<number>();
  crashes: string[] = [];
  inflight: Record<string, number> = { atlas: 0, borealis: 0 };

  constructor(public jobs: Job[], public f: Faults,
              public design: Design) {
    for (let i = 0; i < HOSTS; i++)
      this.hosts.push(new Host(`h${i + 1}`, this));
  }

  /** One model call. Over the provider's limit it answers 429. */
  async call(h: Host, epoch: number, s: Step): Promise<void> {
    this.calls++;
    if (this.inflight[s.provider] >= CAPS[s.provider]) {
      this.limited++;
      await h.sleep(200, epoch);
      throw new RateLimited();
    }
    const sl = this.f.slow, now = this.clock.now;
    const x = sl && sl.p === s.provider && now >= sl.from
      && now < sl.to ? sl.x : 1;
    this.inflight[s.provider]++;
    try { await h.sleep(s.ms * x, epoch); }
    finally { this.inflight[s.provider]--; }
  }

  /** The ledger: a keyed post is applied once per key. */
  post(job: number, key?: string): void {
    if (key && this.keys.has(key)) return;
    if (key) this.keys.add(key);
    this.posts.set(job, (this.posts.get(job) ?? 0) + 1);
  }

  /** A customer's callback endpoint: true if it took the call. */
  deliver(job: number): boolean {
    const d = this.f.down, t = this.jobs[job - 1].tenant;
    const now = this.clock.now;
    if (d && d.tenant === t && now >= d.from && now < d.to)
      return false;
    this.told.add(job);
    return true;
  }

  claimed(id: number): void {
    if (!this.first.has(id)) this.first.set(id, this.clock.now);
  }

  async run(until = 240 * MIN): Promise<World> {
    for (const [at, i] of this.f.crashes)
      this.clock.sleep(at).then(() => this.hosts[i].crash("crashed"));
    this.design.start(this);
    (async () => {                        // customers submit
      for (const j of this.jobs) {
        await this.clock.sleep(j.submit - this.clock.now);
        this.q.enqueue(j, this.clock.now);
      }
      while (!this.over) {                // stop once all is settled
        await this.clock.sleep(MIN);
        const open = this.db.prepare("SELECT COUNT(*) AS n FROM jobs"
          + " WHERE status IN ('ready', 'leased')").get() as
          { n: number };
        const box = this.db.prepare("SELECT COUNT(*) AS n FROM "
          + "outbox WHERE delivered IS NULL").get() as { n: number };
        this.over = open.n === 0 && box.n === 0;
      }
    })();
    await this.clock.run(until);
    this.over = true;
    return this;
  }
}

export function isBig(j: Job): boolean {
  return BIG.includes(j.tenant);
}
