// Q3: how the pool stays inside each model provider's limits:
// a shared counter of permits per provider, and retries that
// spread out instead of arriving together.
import { Provider } from "./data.js";

export class Limits {
  private used: Record<string, number> = {};
  private waiting: Record<string, (() => void)[]> = {};
  constructor(public caps: Record<Provider, number>) {
    for (const p in caps) { this.used[p] = 0; this.waiting[p] = []; }
  }

  /** Take a permit now, or null if none is free. */
  tryAcquire(p: Provider): (() => void) | null {
    if (this.used[p] >= this.caps[p]) return null;
    this.used[p]++;
    let held = true;
    return () => {                     // release exactly once
      if (!held) return;
      held = false;
      const next = this.waiting[p].shift();
      if (next) next(); else this.used[p]--;
    };
  }

  /** Wait in line for a permit (the slot waits with it). */
  async acquire(p: Provider): Promise<() => void> {
    const now = this.tryAcquire(p);
    if (now) return now;
    await new Promise<void>(r => this.waiting[p].push(r));
    let held = true;                   // handed over by a release
    return () => {
      if (!held) return;
      held = false;
      const next = this.waiting[p].shift();
      if (next) next(); else this.used[p]--;
    };
  }

  /** Providers with a free permit, for the claim query. */
  free(): string {
    return Object.keys(this.caps).filter(
      p => this.used[p] < this.caps[p as Provider]).join(",");
  }
}

/** Exponential backoff with full jitter, capped. */
export function backoff(tries: number, rand: () => number,
                        base = 1000, cap = 300_000): number {
  return Math.round(rand() * Math.min(cap, base * 2 ** tries));
}
