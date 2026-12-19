// Lab 02: overnight translation jobs. Each firm gets a turn, a lease
// expires if a worker dies, and a fence stops the old worker saving.
type Job = { id: number; firm: string; state: string; fence: number;
             leaseUntil: number; owner?: string };

class Queue {
  jobs: Job[] = [];
  busy = new Map<string, number>();         // firm -> jobs running
  add(id: number, firm: string) {
    this.jobs.push({ id, firm, state: "ready", fence: 0,
                     leaseUntil: 0 });
  }
  claim(owner: string, now: number, lease = 60): Job | undefined {
    const ready = this.jobs.filter(j => j.state === "ready");
    ready.sort((a, b) => (this.busy.get(a.firm) ?? 0)
      - (this.busy.get(b.firm) ?? 0) || a.id - b.id);
    const j = ready[0];
    if (!j) return undefined;
    Object.assign(j, { state: "leased", owner, fence: j.fence + 1,
                       leaseUntil: now + lease });
    this.busy.set(j.firm, (this.busy.get(j.firm) ?? 0) + 1);
    return { ...j };                         // the worker's copy
  }
  expire(now: number) {
    for (const j of this.jobs)
      if (j.state === "leased" && j.leaseUntil < now) {
        j.state = "ready";
        this.busy.set(j.firm, this.busy.get(j.firm)! - 1);
      }
  }
  finish(c: Job): boolean {                 // only the current fence
    const j = this.jobs.find(x => x.id === c.id)!;
    if (j.fence !== c.fence || j.state !== "leased") return false;
    j.state = "done";
    this.busy.set(j.firm, this.busy.get(j.firm)! - 1);
    return true;
  }
}

const q = new Queue();
for (let i = 1; i <= 6; i++) q.add(i, "BigFirm");
q.add(7, "SmallFirm"); q.add(8, "SmallFirm");
const order = [1, 2, 3].map(() => q.claim("w1", 0)!);
console.log("claim order:", order.map(j => `${j.id}:${j.firm}`)
  .join(", "));
const stale = order[0];                      // w1 stalls on this job
q.expire(61);
const again = q.claim("w2", 61)!;
console.log(`job ${again.id} re-claimed by w2 with fence `
  + `${again.fence}`);
console.log("w1 finishes late:", q.finish(stale) ? "saved" : "refused");
console.log("w2 finishes:     ", q.finish(again) ? "saved" : "refused");
