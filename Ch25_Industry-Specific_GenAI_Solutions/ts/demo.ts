// Old panel vs the typed client on six gate answers (not a listing).
import { parseGate, toPanel, approve, User } from "./review_client.js";
import { fakeFetch, READY } from "./fake_server.js";

const rahim: User = { name: "rahim", role: "senior" };
const nadia: User = { name: "nadia", role: "senior" };
const cases: [string, unknown, User, number[]][] = [
  ["1 ready, peer approves", READY, nadia, [200]],
  ["2 ready, requester clicks", READY, rahim, [200]],
  ["3 escalated", { id: "C-1044", verdict: "escalate",
    why: "no progress", findings: ["ERROR PROTECTED Vlan10"] },
    nadia, [200]],
  ["4 stale base", { id: "C-1043", verdict: "stale",
    findings: [] }, nadia, [200]],
  ["5 503 then ok", READY, nadia, [503, 200]],
  ["6 diff missing", { id: "C-1045", verdict: "ready",
    level: "LOW", score: 1, requester: "rahim",
    baseHash: "07c60e63" }, nadia, [200]]];

function oldPanel(body: any): string {      // before Step 5.8
  return body && body.id ? "Approve shown" : "blank panel";
}

for (const [name, body, user, script] of cases) {
  let line: string;
  try {
    const g = parseGate(body);
    const p = toPanel(g, user);
    const log: string[] = [];
    const sent = p.approve
      ? await approve(g, user, fakeFetch(script, log)) : "-";
    line = `${p.approve ? "Approve" : "no Approve"}, "${p.banner}"`
      + `, send: ${sent}${log.length ? ` [${log.join(" -> ")}]` : ""}`;
  } catch (e) {
    line = `rejected: ${(e as Error).message}`;
  }
  console.log(`${name}\n  old: ${oldPanel(body)}\n  new: ${line}`);
}
