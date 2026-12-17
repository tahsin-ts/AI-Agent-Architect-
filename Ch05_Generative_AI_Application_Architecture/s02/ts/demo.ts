// Dry run for Step 5.8: one question while Nimbus is down. The fake BFF answers 503 after
// 2.1 s (the gateway's retries), then 200 from Corvid. Prints each step on the fake clock.
import { askSupport, Deps } from "./client.js";

let t = 0;
const replies = [{ status: 503, after: 2100, body: { error: "upstream unavailable" } },
                 { status: 200, after: 3700, body: { text: "Your refund is on its way.", provider: "corvid" } }];
const deps: Deps = {
  now: () => t, sleep: async (ms) => { t += ms; }, newKey: () => "7f3c-support-42",
  timer: (ms) => { console.log(`t=${t} ms  abort timer set for ${ms} ms`); return () => {}; },
  fetch: async (_u, init) => {
    const h = init.headers as Record<string, string>;
    console.log(`t=${t} ms  POST /ai/chat  Idempotency-Key=${h["Idempotency-Key"]}  X-Deadline-Ms=${h["X-Deadline-Ms"]}`);
    const r = replies.shift()!; t += r.after;
    console.log(`t=${t} ms  <- ${r.status} ${JSON.stringify(r.body)}`);
    return new Response(JSON.stringify(r.body), { status: r.status });
  },
};
const state = await askSupport("Where is my refund?", deps);
console.log(`t=${t} ms  screen state: ${JSON.stringify(state)}`);
