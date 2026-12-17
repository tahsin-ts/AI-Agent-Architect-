// 10 checks for the planner stream reader. tsc -p . && node dist/sse_client.test.js
import { SseParser, safePrefix, readPlan } from "./sse_client.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const ev = (id: number, kind: string, data: unknown) => `id: ${id}\nevent: ${kind}\ndata: ${JSON.stringify(data)}\n\n`;
const TOK = ["## Day 1", "\n\n", "**Old", " town.**", " Walk", " the hills."];
const stream = (from: number, upto = TOK.length, done = true) => {
  let s = "";
  for (let i = from; i < upto; i++) s += ev(i + 1, "token", TOK[i]);
  return done && upto === TOK.length ? s + ev(TOK.length + 1, "done", {}) : s;
};
async function* chunks(s: string, size = 7) { for (let i = 0; i < s.length; i += size) yield s.slice(i, i + size); }

const tests: [string, () => Promise<void>][] = [
  ["parses an event split across chunks", async () => {
    const p = new SseParser(); const a = p.feed("id: 4\nevent: tok"); const b = p.feed("en\ndata: \"hi\"\n\n");
    check(a.length === 0 && b.length === 1 && b[0].id === 4 && b[0].kind === "token" && b[0].data === "\"hi\"", "split"); }],
  ["ignores heartbeat comments", async () => {
    check(new SseParser().feed(": ping\n\n").length === 0, "ping"); }],
  ["joins multi-line data", async () => {
    check(new SseParser().feed("data: a\ndata: b\n\n")[0].data === "a\nb", "multi"); }],
  ["keeps colons inside data", async () => {
    check(new SseParser().feed("data: {\"t\":\"10:30\"}\n\n")[0].data === "{\"t\":\"10:30\"}", "colon"); }],
  ["holds back an unclosed bold", async () => {
    check(safePrefix("## Day 1\n\n**Old") === "## Day 1\n\n", safePrefix("## Day 1\n\n**Old")); }],
  ["holds back a half table row and an open code block", async () => {
    check(safePrefix("| a | b |\n| 1 |") === "| a | b |\n", "row");
    check(safePrefix("text\n```\ncode") === "text\n", "fence"); }],
  ["holds back a link until its address arrives", async () => {
    check(safePrefix("Book [at least a day ahead](book") === "Book ", "link"); }],
  ["reads a whole plan in one go", async () => {
    const shown: string[] = [];
    const text = await readPlan(() => chunks(stream(0)), (m) => shown.push(m));
    check(text === TOK.join("") && shown[shown.length - 1] === text, text); }],
  ["reconnects with Last-Event-ID and shows no repeats", async () => {
    const asked: number[] = [];
    const open = (last: number) => { asked.push(last);
      return asked.length === 1 ? chunks(stream(0, 3, false)) : chunks(stream(0)); };  // server replays all
    const text = await readPlan(open, () => {});
    check(text === TOK.join("") && asked.join(",") === "0,3", `${asked} ${text}`); }],
  ["gives up after three reconnects with no end event", async () => {
    let n = 0;
    try { await readPlan(() => { n++; return chunks(stream(0, 2, false)); }, () => {}); check(false, "no throw"); }
    catch (e) { check((e as Error).message.startsWith("no end event") && n === 4, `${n}`); } }],
];
let passed = 0;
for (const [name, fn] of tests) {
  try { await fn(); passed++; console.log(`ok   ${name}`); } catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
if (passed !== tests.length) process.exitCode = 1;
