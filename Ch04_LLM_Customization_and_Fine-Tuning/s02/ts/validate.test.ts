// 10 checks for the JSONL validator. tsc -p . && node dist/validate.test.js
import { checkLine, validate } from "./validate_jsonl.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const line = (user = "where is KF123456", call: unknown = { tool: "track_shipment", args: { tracking: "KF123456" } },
              roles = ["system", "user", "assistant"]) =>
  JSON.stringify({ messages: [["sys"], [user], [typeof call === "string" ? call : JSON.stringify(call)]]
    .map(([c], i) => ({ role: roles[i], content: c })) });

const tests: [string, () => void][] = [
  ["good line passes", () => check(checkLine(line()).length === 0, "good")],
  ["bad JSON", () => check(checkLine("{\"messages\":")[0] === "not valid JSON", "json")],
  ["roles out of order", () => check(checkLine(line(undefined, undefined, ["system", "assistant", "user"]))
    .includes("roles or contents out of order"), "roles")],
  ["unknown tool name", () => check(checkLine(line(undefined, { tool: "refund", args: {} }))[0] === "unknown tool refund", "tool")],
  ["UK phone with spaces is PII", () => check(checkLine(line("ring +44 7700 900123")).includes("PII in user"), "phone")],
  ["tracking number is not a phone", () => check(checkLine(line("KF1234567890 late")).length === 0, "kf")],
  ["bad tracking format", () => check(checkLine(line(undefined, { tool: "track_shipment", args: { tracking: "KF1" } }))[0]
    === "bad tracking KF1", "trk")],
  ["over-long line", () => check(checkLine(line("x".repeat(7000)))[0].startsWith("longer than"), "long")],
  ["duplicate after masking tracking numbers", () => {
    const r = validate(line("where is KF111111") + "\n" + line("WHERE is  KF222222") + "\n");
    check(r.problems.length === 1 && r.problems[0].reason === "duplicate of line 1", "dup"); }],
  ["rare tool warns, counts per tool", () => {
    const r = validate(line() + "\n");
    check(r.perTool["track_shipment"] === 1 && r.warnings.length === 5, "warn"); }],
];
let passed = 0;
for (const [name, fn] of tests) {
  try { fn(); passed++; console.log(`ok   ${name}`); } catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${passed}/${tests.length} passed`);
if (passed !== tests.length) process.exitCode = 1;
