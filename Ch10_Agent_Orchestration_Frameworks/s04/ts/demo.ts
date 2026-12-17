// Dry run for Step 5.8: the manager taps Approve on a train. The
// first POST dies, the second gets 503, the third is recorded.
import { decide, Deps } from "./approve.js";

let t = 0;
const replies: (number | "net")[] = ["net", 503, 200];
const deps: Deps = {
  newId: () => "d-7f3c",
  sleep: async (ms) => { console.log(`t=${t} ms  wait ${ms} ms`); t += ms; },
  fetch: async (url, init) => {
    console.log(`t=${t} ms  POST ${url} ${init.body}`);
    const r = replies.shift()!; t += 400;
    if (r === "net") { console.log(`t=${t} ms  <- network error`); throw new TypeError("net"); }
    const body = r === 200 ? { status: "running" } : { error: "busy" };
    console.log(`t=${t} ms  <- ${r} ${JSON.stringify(body)}`);
    return new Response(JSON.stringify(body), { status: r });
  } };
const res = await decide("req-0700", { ok: true, by: "j.okafor" }, deps);
console.log(`t=${t} ms  screen: ${JSON.stringify(res)}`);
