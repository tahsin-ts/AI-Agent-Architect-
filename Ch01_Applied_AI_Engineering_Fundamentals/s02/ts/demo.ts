// Dry run of Gateway.handle on six requests, as printed in the book. tsc -p . && node dist/demo.js
import { Gateway, Note } from "./webhook.js";
import { Clock, req } from "./fake.js";

const clock = new Clock(); const q: Note[] = [];
const g = new Gateway({ secrets: { C41: "s3cret-c41" }, now: clock.now, enqueue: (n) => q.push(n), rate: 1, burst: 2 });
const n = (id: string, text = "EXC07 ref 4410") => ({ noteId: id, text, at: "2026-11-10T09:00Z" });
const steps: [string, () => Promise<{ h: Record<string, string>; body: string }>][] = [
  ["C41 sends N-1", () => req("C41", n("N-1"), clock.t)],
  ["C41 retries N-1", () => req("C41", n("N-1"), clock.t)],
  ["C41 sends N-2", () => req("C41", n("N-2"), clock.t)],
  ["C41 sends N-3 at once", () => req("C41", n("N-3"), clock.t)],
  ["replay of N-4 signed 10 min ago", () => req("C41", n("N-4"), clock.t - 600)],
  ["N-5 signed with a guessed key", () => req("C41", n("N-5"), clock.t, "guess")],
];
for (const [what, make] of steps) {
  const r = await make(); const out = await g.handle(r.h, r.body);
  console.log(`${what.padEnd(34)} -> ${out.code} ${out.msg.padEnd(26)} queued ${q.length}`);
}
