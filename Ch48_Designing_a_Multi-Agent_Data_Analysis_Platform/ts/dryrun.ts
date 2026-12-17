// Dry-run trace for Step 5.8: a 503 first, then the reconciled Q1 answer.
import { A } from "./answers.js";
import { ask } from "./answer_client.js";
import { fakeFetch } from "./fake_server.js";
const log: string[] = [], ids = new Set<string>();
const v = await ask("Q3 revenue and units sold by region", "revenue",
  fakeFetch([{ status: 503 }, { status: 200, body: A.reconciled }], log, ids));
console.log("responses:", log.join(", "), "| request ids used:", ids.size);
console.log("view:", JSON.stringify({ kind: v.kind, label: v.label, total: v.total, rows: v.rows.length }));
