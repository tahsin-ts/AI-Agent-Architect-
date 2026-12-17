// Prints the state behind the Step 5.8 dry run (not a listing).
import { AskApi, parseAsk } from "./ask_api.js";
import { verify, service, newId, H, PHOTO } from "./fake.js";

const log: string[] = [];
const api = new AskApi({ verify, answer: service(log, 10), newId,
                         timeoutMs: 4000 });
const ask = { text: "factory charge for this unit", media: [PHOTO] };
console.log("parseAsk:", JSON.stringify(parseAsk(ask)).length,
  "chars, media", parseAsk(ask) && (ask.media[0].bytes / 1e6), "MB");
console.log("who:", JSON.stringify(await verify("tok-ana")));
const r = await api.post(H("tok-ana", "a1f3"), ask);
console.log("post:", r.code, JSON.stringify(r.body), "keys:",
  [...api.keys.entries()].map(([k, v]) => `${k}->${v}`).join());
console.log("job now:", api.jobs.get("job-001")!.status);
await api.running.get("job-001");
console.log("job after:", JSON.stringify(
  (await api.get(H("tok-ana"), "job-001")).body));
const again = await api.post(H("tok-ana", "a1f3"), ask);
console.log("retry:", again.code, JSON.stringify(again.body),
  "service calls:", log.length);
console.log("northgate:", (await api.get(H("tok-ng"), "job-001")).code);
