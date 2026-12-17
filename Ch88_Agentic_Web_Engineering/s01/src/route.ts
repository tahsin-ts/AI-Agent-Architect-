// Q2 · app/api/restock-alerts/route.ts, shaped as a Next.js App
// Router handler: POST(Request) -> Response, Web standard objects.
import type { DatabaseSync } from "node:sqlite";
import { RESTOCK, validate } from "./contract.js";

export type Handler = (req: Request) => Promise<Response>;

export function json(status: number, body: object): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { "content-type": "application/json" } });
}

export function makePOST(db: DatabaseSync,
    now = () => new Date().toISOString()): Handler {
  const product = db.prepare("SELECT sku FROM products WHERE sku = ?");
  const insert = db.prepare(
    "INSERT INTO restock_alerts (sku, email, created_at) " +
    "VALUES (?, ?, ?) ON CONFLICT (sku, email) DO NOTHING");
  const log = db.prepare(
    "INSERT INTO request_log (at, path, body) VALUES (?, ?, ?)");

  return async function POST(req: Request): Promise<Response> {
    const raw = await req.text();
    log.run(now(), RESTOCK.path, raw);
    let body: unknown;
    try { body = JSON.parse(raw); }
    catch { return json(400, { error: "invalid",
                               details: ["body: not JSON"] }); }
    const errs = validate(RESTOCK.request, body);
    if (errs.length)
      return json(400, { error: "invalid", details: errs });
    const { sku, email } = body as { sku: string; email: string };
    if (!product.get(sku)) return json(404, { error: "unknown_sku" });
    const r = insert.run(sku, email, now());
    return r.changes === 1
      ? json(201, { status: "subscribed", sku })
      : json(200, { status: "already_subscribed", sku });
  };
}
