// Q3 · 19 days of shipped traffic replayed into the legacy table,
// then measured and recovered with queries.sql on the fixed schema.
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { openDb } from "./db.js";
import { rng } from "./util.js";

const STORES = ["fernhill", "pottery-row", "linen-and-oak", "kiln-house",
                "north-loom", "tidy-nest", "copper-pot", "wren-lane"];

const NAMES = ["Linen throw", "Arc lamp", "Jute rug", "Oak stool",
  "Speckled mug", "Wool cushion", "Cane chair", "Glass vase"];

export function catalogue(db: DatabaseSync, n = 60, r = rng(88)) {
  const ins = db.prepare("INSERT INTO products (id, sku, store, name, " +
    "stock) VALUES (?, ?, ?, ?, ?)");
  for (let i = 1; i <= n; i++)
    ins.run(i, `ITM-${1000 + i}`, STORES[i % STORES.length],
            `${NAMES[i % NAMES.length]} ${i}`, r() < 0.3 ? Math.floor(r() * 20) + 1 : 0);
}

// 1,912 requests over 19 days: repeats, mixed-case emails, hot items
export function traffic(db: DatabaseSync, total = 1912, r = rng(1184)) {
  const log = db.prepare(
    "INSERT INTO request_log (at, path, body) VALUES (?, ?, ?)");
  const alert = db.prepare("INSERT INTO restock_alerts (sku, email, " +
    "created_at) VALUES (?, ?, ?)");
  const sent: { pid: number; email: string }[] = [];
  for (let i = 0; i < total; i++) {
    const at = new Date(Date.UTC(2026, 10, 3) + i * 858_000).toISOString();
    let pid = 1 + Math.floor(Math.pow(r(), 2.2) * 60);
    let email = `shopper${Math.floor(r() * 1500)}@example.com`;
    if (sent.length && r() < 0.06) ({ pid, email } =
      sent[Math.floor(r() * sent.length)]);           // a second click
    if (r() < 0.05) email = email[0].toUpperCase() + email.slice(1);
    sent.push({ pid, email });
    log.run(at, "/api/restock-alerts", JSON.stringify(
      { productId: pid, email }));
    alert.run(null, email, at);                       // what shipped did
  }
}

const sections = readFileSync(new URL("../queries.sql", import.meta.url),
  "utf8").split(/^-- (?=q\d)/m).filter((s) => s.startsWith("q"));
export const Q = Object.fromEntries(sections.map((s) =>
  [s.slice(0, 2), s.slice(s.indexOf("\n") + 1)]));

if (process.argv[1]?.endsWith("store.js")) {
  const legacy = openDb("legacy_schema.sql"); catalogue(legacy);
  traffic(legacy);
  const lost = legacy.prepare("SELECT COUNT(*) AS n, " +
    "SUM(sku IS NULL) AS no_sku FROM restock_alerts").get();
  console.log("legacy restock_alerts:", JSON.stringify(lost));
  const db = openDb(); catalogue(db);
  const copy = db.prepare(
    "INSERT INTO request_log (at, path, body) VALUES (?, ?, ?)");
  for (const r of legacy.prepare("SELECT at, path, body FROM request_log")
    .all() as { at: string; path: string; body: string }[])
    copy.run(r.at, r.path, r.body);
  console.log("q1 requests by store (top 5):");
  for (const r of db.prepare(Q.q1).all()) console.log("  " +
    JSON.stringify(r));
  const ch = db.prepare(Q.q2).run();
  console.log(`q2 recovered alerts: ${ch.changes} ` +
    `(from 1912 requests; repeats and case variants merged)`);
  console.log("q3 owed an email now (top 5):");
  for (const r of db.prepare(Q.q3).all()) console.log("  " +
    JSON.stringify(r));
  const tot = db.prepare("SELECT COUNT(*) AS n FROM restock_alerts a " +
    "JOIN products p USING (sku) WHERE p.stock > 0").get() as { n: number };
  console.log(`people owed an email today: ${tot.n}`);
}
