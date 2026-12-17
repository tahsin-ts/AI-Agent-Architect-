// Q6 · The production route: what the first month changed (5.4).
import type { DatabaseSync } from "node:sqlite";
import { RESTOCK, validate, type Contract } from "./contract.js";
import { json, type Handler } from "./route.js";

export const RESTOCK_V2: Contract = { ...RESTOCK, version: 2,
  responses: { ...RESTOCK.responses,
    409: { error: { type: "enum", values: ["in_stock"] } },
    429: { error: { type: "enum", values: ["rate_limited"] } } } };

type Opts = { now?: () => number; limit?: number; windowMs?: number };

export function makeProdPOST(db: DatabaseSync, o: Opts = {}): Handler {
  const now = o.now ?? Date.now, limit = o.limit ?? 5;
  const windowMs = o.windowMs ?? 60_000;
  const product = db.prepare(
    "SELECT stock FROM products WHERE sku = ?");
  const insert = db.prepare(
    "INSERT INTO restock_alerts (sku, email, created_at) " +
    "VALUES (?, ?, ?) ON CONFLICT (sku, email) DO NOTHING");
  const log = db.prepare(
    "INSERT INTO request_log (at, path, body) VALUES (?, ?, ?)");
  const hits = new Map<string, number[]>();         // ip -> recent

  return async function POST(req: Request): Promise<Response> {
    const t = now();
    const ip = (req.headers.get("x-forwarded-for") ?? "?")
      .split(",")[0];
    const recent = (hits.get(ip) ?? []).filter((x) => t - x < windowMs);
    if (recent.length >= limit)                       // I2: bursts
      return json(429, { error: "rate_limited" });
    hits.set(ip, [...recent, t]);
    const isForm = (req.headers.get("content-type") ?? "")
      .startsWith("application/x-www-form-urlencoded");
    const raw = await req.text();
    log.run(new Date(t).toISOString(), RESTOCK.path, raw);
    let body: Record<string, unknown>;
    try {                                             // I3: no-JS form
      body = isForm ? Object.fromEntries(new URLSearchParams(raw))
                    : JSON.parse(raw);
    } catch { return json(400, { error: "invalid",
                                 details: ["body: not JSON"] }); }
    if (typeof body.email === "string")               // I1: case
      body.email = body.email.trim().toLowerCase();
    const errs = validate(RESTOCK_V2.request, body);
    if (errs.length)
      return json(400, { error: "invalid", details: errs });
    const { sku, email } = body as { sku: string; email: string };
    const p = product.get(sku) as { stock: number } | undefined;
    if (!p) return json(404, { error: "unknown_sku" });
    if (p.stock > 0) return json(409, { error: "in_stock" });   // I4
    const r = insert.run(sku, email, new Date(t).toISOString());
    const status = r.changes === 1 ? "subscribed"
                                   : "already_subscribed";
    if (isForm) return new Response(null, { status: 303,
      headers: { location: `/products/${sku}?restock=${status}` } });
    return json(r.changes === 1 ? 201 : 200, { status, sku });
  };
}
