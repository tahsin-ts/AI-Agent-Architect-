// Dry run for Step 5.8: the connection drops after token 3, the reader reconnects with
// Last-Event-ID: 3 and the server (Q3/Q5) sends only tokens 4 to 6, then done.
import { readPlan } from "./sse_client.js";

const TOK = ["## Day 1", "\n\n", "**Old", " town.**", " Walk", " the hills."];
const ev = (id: number, kind: string, data: unknown) => `id: ${id}\nevent: ${kind}\ndata: ${JSON.stringify(data)}\n\n`;
let calls = 0;
async function* open(last: number) {
  calls++;
  console.log(`connect #${calls} with Last-Event-ID: ${last}`);
  const end = calls === 1 ? 3 : TOK.length;
  for (let i = last; i < end; i++) yield ev(i + 1, "token", TOK[i]);
  if (calls === 1) { console.log("  connection dropped"); return; }
  yield ": ping\n\n";
  yield ev(7, "done", { tokens: 6 });
}
const text = await readPlan(open, (md) => console.log(`  screen: ${JSON.stringify(md)}`));
console.log(`final text: ${JSON.stringify(text)}`);
