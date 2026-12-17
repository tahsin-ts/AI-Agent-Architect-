// What the two agents shipped from the ticket text (LRK-1184).
// Frontend agent: posts productId. Backend agent: reads sku.
import type { DatabaseSync } from "node:sqlite";
import { h, type Fetch, type State, type VNode } from "./ui.js";
import { json, type Handler } from "./route.js";

export function legacyView(productId: number, s: State): VNode {
  return h("div", { class: "restock" },
    h("input", { name: "email", placeholder: "Your email" }),
    h("button", { onclick: "submit" }, "Notify me"),
    s.message ? h("p", { class: "toast" }, s.message) : false);
}

export async function legacySubmit(fetch: Fetch, productId: number,
                                   email: string): Promise<State> {
  await fetch("/api/restock-alerts", { method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ productId, email }) });
  // shown whatever the server said
  return { phase: "done", message: "We’ll email you when it’s back." };
}

export function legacyPOST(db: DatabaseSync, now = () => "t"): Handler {
  const ins = db.prepare("INSERT INTO restock_alerts " +
    "(sku, email, created_at) VALUES (?, ?, ?)");
  const log = db.prepare(
    "INSERT INTO request_log (at, path, body) VALUES (?, ?, ?)");
  return async (req) => {
    const raw = await req.text();
    log.run(now(), "/api/restock-alerts", raw);
    const b = JSON.parse(raw);
    ins.run(b.sku ?? null, b.email ?? null, now());   // sku undefined
    return json(200, { ok: true });
  };
}
