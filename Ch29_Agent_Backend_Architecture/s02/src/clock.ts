// A virtual clock: await sleep(ms) resolves when the simulation
// reaches that time, so a three-hour month-end runs in seconds.
interface Timer { at: number; seq: number; wake: () => void }

export class Clock {
  now = 0;
  private heap: Timer[] = [];
  private seq = 0;

  sleep(ms: number): Promise<void> {
    return new Promise(wake => this.push(
      { at: this.now + Math.max(0, ms), seq: this.seq++, wake }));
  }

  private push(t: Timer): void {               // binary min-heap
    const h = this.heap;
    h.push(t);
    for (let i = h.length - 1; i > 0;) {
      const p = (i - 1) >> 1;
      if (this.less(h[p], h[i])) break;
      [h[p], h[i]] = [h[i], h[p]];
      i = p;
    }
  }

  private pop(): Timer {
    const h = this.heap, top = h[0], last = h.pop()!;
    if (h.length) {
      h[0] = last;
      for (let i = 0; ;) {
        const l = 2 * i + 1, r = l + 1;
        let m = i;
        if (l < h.length && this.less(h[l], h[m])) m = l;
        if (r < h.length && this.less(h[r], h[m])) m = r;
        if (m === i) break;
        [h[m], h[i]] = [h[i], h[m]];
        i = m;
      }
    }
    return top;
  }

  private less(a: Timer, b: Timer): boolean {
    return a.at < b.at || (a.at === b.at && a.seq < b.seq);
  }

  /** Let every ready task run, then jump to the next timer. */
  async run(until: number): Promise<void> {
    while (this.heap.length && this.heap[0].at <= until) {
      await new Promise(r => setImmediate(r));
      const t = this.pop();
      this.now = t.at;
      t.wake();
    }
    await new Promise(r => setImmediate(r));
  }
}
