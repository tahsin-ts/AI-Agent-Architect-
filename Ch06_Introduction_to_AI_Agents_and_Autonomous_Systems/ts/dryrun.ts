// Prints the state behind the Step 5.8 dry run (not a listing).
import { parseRun, toView, runJuno } from "./juno_client.js";
import { fakeFetch, EVENT, SLOT } from "./fake_server.js";

const body = { status: "done", calls: [SLOT, EVENT],
  reply: "Booked Meeting with Priya on friday at 09:00 (event E1)." };
const log: string[] = [], keys = new Set<string>();
const v = await runJuno("Book 30 min with Priya friday",
  fakeFetch([{ status: 503 }, { status: 200, body }], log, keys), 4000);
console.log("attempts:", log.join(" -> "), "| keys used:", keys.size);
const r = parseRun(body);
console.log("parsed:", r.status, "calls" in r ? r.calls.map(
  c => `${c.tool}:${c.ok}`).join(", ") : "");
console.log("view:", JSON.stringify(v));
console.log("same as toView:", JSON.stringify(toView(r)) ===
  JSON.stringify(v));
