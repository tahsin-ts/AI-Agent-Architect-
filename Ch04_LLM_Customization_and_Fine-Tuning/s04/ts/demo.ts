// Routes a few requests and shows where 40 adapters land on 4 replicas. node dist/demo.js
import { Gateway, pickReplica, sign, Entry } from "./gateway.js";

const reg: Record<string, Entry> = {};
for (let i = 0; i < 40; i++) reg[`T${String(i).padStart(2, "0")}`] = { prod: { id: i, hash: `h${i}` } };
reg.T07.canary = { id: 91, hash: "c", percent: 10 };
const replicas = ["r1", "r2", "r3", "r4"];
const g = new Gateway({ secret: "demo", registry: reg, replicas, now: () => 1000, rate: 20, burst: 40 });
for (const [t, conv] of [["T00", "c-1"], ["T07", "c-2"], ["T07", "c-17"], ["T39", "c-3"]]) {
  console.log(t, conv, JSON.stringify(await g.route(await sign("demo", t, 2000), conv)));
}
const forged = (await sign("demo", "T07", 2000)).replace("T07", "T00");
console.log("forged T00 token", JSON.stringify(await g.route(forged, "c-9")));
const count = (rs: string[]) => { const c: Record<string, number> = {};
  for (let a = 0; a < 40; a++) { const r = pickReplica(a, rs); c[r] = (c[r] ?? 0) + 1; } return c; };
console.log("adapters per replica, 4 replicas:", JSON.stringify(count(replicas)));
console.log("after r2 is removed:            ", JSON.stringify(count(["r1", "r3", "r4"])));
