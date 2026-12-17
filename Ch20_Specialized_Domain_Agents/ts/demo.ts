// Old portal viewer vs the typed client on six server answers (not a listing).
import { loadDraft } from "./desk_client.js";
import { fakeFetch, READY, SOURCES, withSentences, Step } from "./fake_portal.js";

const cases: [string, Step[], number][] = [
  ["1 ready draft", [{ status: 200, body: READY }], 1],
  ["2 restated filing, old draft", [{ status: 200, body: READY }], 2],
  ["3 a number with no tag", [{ status: 200, body: withSentences([{ n: 1, status: "ok",
     text: "Revenue was about $41 million." }]) }], 1],
  ["4 held for compliance", [{ status: 200, body: { status: "held", filing: "ACME-10Q",
     version: 1, reason: "possible non-public information" } }], 1],
  ["5 503, then ready", [{ status: 503 }, { status: 200, body: READY }], 1],
  ["6 server hangs", ["hang"], 1]];

function oldViewer(step: Step): string {           // the viewer before Q6
  if (step === "hang") return "spinner forever";
  if (step.status !== 200) return `blank page (HTTP ${step.status})`;
  const b: any = step.body;
  try { return b.sentences.map((s: any) => s.text).join(" "); }
  catch (e) { return `crash: ${(e as Error).message}`; }
}

for (const [name, script, latest] of cases) {
  const log: string[] = [];
  const v = await loadDraft("ACME-10Q", latest, fakeFetch(script, log), 50);
  console.log(`${name}\n  old viewer: ${oldViewer(script[0])}`);
  console.log(`  new: fetch ${log.join(" -> ")}, badge ${v.badge}${v.note ? ", " + v.note : ""}`);
  for (const l of v.lines)
    console.log(`    ${l.text}${l.flag ? "  <" + l.flag + ">" : ""}${l.links.map(s =>
      `  [${s.tag}: ${s.label}, p.${s.page}]`).join("")}`);
}
