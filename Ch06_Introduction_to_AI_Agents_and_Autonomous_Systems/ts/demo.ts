// Old panel vs the typed client on seven server answers.
import { runJuno } from "./juno_client.js";
import { fakeFetch, EVENT, SLOT, Step } from "./fake_server.js";

const booked = { status: 200, body: { status: "done",
  reply: "Booked Meeting with Priya on friday at 09:00 (event E1).",
  calls: [SLOT, EVENT] } };
const cases: [string, Step[]][] = [
  ["1 booked, with receipt", [booked]],
  ["2 no slot, nothing written", [{ status: 200, body: {
    status: "done", reply: "Friday is fully booked, so I didn't "
      + "book it.", calls: [{ tool: "find_free_slot", ok: false,
        error: "no free slot on friday" }] } }]],
  ["3 job requeued", [{ status: 200, body: { status: "requeued" } }]],
  ["4 503, then booked", [{ status: 503 }, booked]],
  ["5 401 expired login", [{ status: 401 }, booked]],
  ["6 calls is a string", [{ status: 200, body: { status: "done",
    reply: "Booked it.", calls: "E1" } }]],
  ["7 server hangs", ["hang"]]];

function oldPanel(body: any): string {     // the code before Step 5.8
  try {
    const tick = /booked|added|moved/i.test(body.reply) ? "tick" : "";
    return `${tick || "no tick"}, ${body.calls.map(
      (c: any) => c.tool).length} calls`;
  } catch (e) {
    return `crash: ${(e as Error).message}`;
  }
}

for (const [name, script] of cases) {
  const log: string[] = [];
  const v = await runJuno("Book 30 min with Priya friday",
                          fakeFetch(script, log), 50);
  const first = script[0];
  const old = first === "hang" ? "spinner forever"
    : oldPanel(first.body ?? {});
  console.log(`${name}\n  old panel: ${old}\n  new: fetch ${log.join(
    " -> ")}, ${v.kind}, receipts [${v.receipts}]\n    "${v.text}"`);
}
