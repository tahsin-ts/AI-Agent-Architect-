// Validates the real training file and the bad batch. node dist/demo.js
import { readFileSync } from "node:fs";
import { validate } from "./validate_jsonl.js";

for (const f of ["../out/train_v2.jsonl", "../out/bad_batch.jsonl"]) {
  const r = validate(readFileSync(f, "utf8"));
  console.log(`${f.split("/").pop()}: ${r.lines} lines, ${r.ok} ok, ${r.problems.length} problems`);
  console.log("   per tool:", JSON.stringify(r.perTool));
  for (const p of r.problems) console.log(`   line ${p.line}: ${p.reason}`);
  for (const w of r.warnings) console.log(`   warning: ${w}`);
  console.log(`   upload: ${r.problems.length ? "BLOCKED" : "allowed"}`);
}
