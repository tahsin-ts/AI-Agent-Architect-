// The storefront database (SQLite via node:sqlite) and the schema
// probe the agents read before writing any query.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";

const HERE = new URL("../", import.meta.url);

export function openDb(schema = "schema.sql"): DatabaseSync {
  const db = new DatabaseSync(":memory:");
  db.exec("PRAGMA foreign_keys = ON");
  db.exec(readFileSync(new URL(schema, HERE), "utf8"));
  return db;
}

export function seed(db: DatabaseSync): void {
  const p = db.prepare(
    "INSERT INTO products (id, sku, store, name, stock) " +
    "VALUES (?,?,?,?,?)");
  p.run(7, "LAMP-2041", "fernhill", "Arc floor lamp", 0);
  p.run(8, "RUG-310", "fernhill", "Jute rug 160x230", 0);
  p.run(9, "MUG-1180", "pottery-row", "Speckled mug", 14);
}

type Col = { name: string; type: string; notnull: number; pk: number };
type Fk = { table: string; from: string; to: string };

// Q3 helper: the schema as the agent sees it, one line per table.
export function probeSchema(db: DatabaseSync): string {
  const tables = db.prepare("SELECT name FROM sqlite_master WHERE " +
    "type = 'table' ORDER BY name").all() as { name: string }[];
  return tables.map(({ name }) => {
    const cols = db.prepare(`PRAGMA table_info(${name})`)
      .all() as Col[];
    const fks = db.prepare(`PRAGMA foreign_key_list(${name})`)
      .all() as Fk[];
    const parts = cols.map((c) => {
      const fk = fks.find((k) => k.from === c.name);
      return [c.name, c.type, c.pk ? "PK" : "",
              c.notnull ? "NOT NULL" : "",
              fk ? `-> ${fk.table}.${fk.to}` : ""]
        .filter(Boolean).join(" ");
    });
    return `${name}(${parts.join(", ")})`;
  }).join("\n");
}
