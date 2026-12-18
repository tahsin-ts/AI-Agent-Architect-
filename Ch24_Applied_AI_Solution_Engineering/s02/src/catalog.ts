// Q2: the CRM catalog. Every price and every item status comes from
// these tables; a retired item is swapped for its successor.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { catalog, accountPrices, Product } from "./data.js";

const HERE = new URL("../", import.meta.url);
const SIZE = /^(\d+(\.\d+)?(mm|a|m)|\d+ ?way)$/;

export function openCrm(): DatabaseSync {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(new URL("schema.sql", HERE), "utf8"));
  const p = db.prepare("INSERT INTO products VALUES (?,?,?,?,?)");
  for (const x of catalog().sort((a, b) =>
    Number(a.status === "discontinued") - Number(b.status ===
      "discontinued")))
    p.run(x.sku, x.name, x.status, x.successor, x.list);
  const a = db.prepare("INSERT INTO account_prices VALUES (?,?,?)");
  for (const [acc, sku, pr] of accountPrices()) a.run(acc, sku, pr);
  return db;
}

export function words(s: string): string[] {
  return s.toLowerCase().replace(/(\d+) way/g, "$1way")
    .split(/[^a-z0-9.]+/).filter(w => w && !["x", "off", "qty",
      "of", "and"].includes(w)).map(w => w.replace(/s$/, ""));
}

export interface Match { p: Product; conf: number }

export function match(db: DatabaseSync, text: string): Match | null {
  const asked = new Set(words(text));
  const rows = db.prepare("SELECT * FROM products").all() as
    unknown as Product[];
  let best: Match | null = null;
  for (const p of rows) {
    if (p.name.endsWith(" v2")) continue;      // matched via successor
    const w = words(p.name);
    const sizes = w.filter(t => SIZE.test(t.replace("way", " way")));
    if (!sizes.every(s => asked.has(s))) continue;  // size must agree
    const conf = w.filter(t => asked.has(t)).length / w.length;
    if (!best || conf > best.conf) best = { p, conf };
  }
  return best && best.conf >= 0.6 ? best : null;
}

const Q1 = readFileSync(new URL("queries.sql", HERE), "utf8")
  .split("-- q2")[0];

export function price(db: DatabaseSync, account: string, sku: string)
    : { name: string; price: number; own: boolean } {
  const r = db.prepare(Q1).get(account, sku) as
    { name: string; price: number; account_price: number };
  return { name: r.name, price: r.price, own: !!r.account_price };
}
