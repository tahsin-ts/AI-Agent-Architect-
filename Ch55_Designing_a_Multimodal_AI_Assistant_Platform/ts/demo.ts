// One technician's ask, end to end, with a retry on a bad network.
import { AskApi } from "./ask_api.js";
import { verify, service, newId, H, PHOTO } from "./fake.js";

const log: string[] = [];
const api = new AskApi({ verify, answer: service(log, 40), newId,
                         timeoutMs: 4000 });
const ask = { text: "factory charge for this unit", media: [PHOTO] };
const show = (s: string, r: { code: number; body: unknown }) =>
  console.log(s.padEnd(28), r.code, JSON.stringify(r.body));
const r1 = await api.post(H("tok-ana", "a1f3"), ask);
show("POST /ask", r1);
show("POST /ask (app retried)", await api.post(H("tok-ana", "a1f3"),
  ask));
const id = (r1.body as { job: string }).job;
show(`GET /jobs/${id} at once`, await api.get(H("tok-ana"), id));
await api.running.get(id);
show(`GET /jobs/${id} later`, await api.get(H("tok-ana"), id));
show(`GET /jobs/${id} Northgate`, await api.get(H("tok-ng"), id));
show("POST /ask AH-250", await api.post(H("tok-raj", "b7"),
  { text: "torque on the AH-250", media: [] }));
await Promise.all(api.running.values());
show("GET /jobs/job-002", await api.get(H("tok-raj"), "job-002"));
console.log("answer service calls:", log.length, log.join(" | "));
