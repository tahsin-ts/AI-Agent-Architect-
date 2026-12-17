// 5.6 · Debugging exercise: everyone got the restock email twice.
// The job joined alerts to inventory events, one row per warehouse.
import { openDb, seed } from "./db.js";

const db = openDb(); seed(db);
db.exec(`CREATE TABLE inventory_events (
  sku TEXT, warehouse TEXT, delta INTEGER, at TEXT)`);
for (const e of ["ana", "ben", "cy"])
  db.prepare("INSERT INTO restock_alerts (sku, email, created_at) " +
    "VALUES ('RUG-310', ?, 't0')").run(`${e}@example.com`);
db.exec(`UPDATE products SET stock = 12 WHERE sku = 'RUG-310';
  INSERT INTO inventory_events VALUES
    ('RUG-310', 'leeds', 8, '2026-12-02T06:00'),
    ('RUG-310', 'reno', 4, '2026-12-02T06:00');`);

const OLD = `SELECT a.email, a.sku, e.warehouse FROM restock_alerts a
  JOIN inventory_events e ON e.sku = a.sku
  WHERE e.delta > 0 AND e.at >= '2026-12-02' AND a.notified_at IS NULL`;
console.log("-- job log, release 3.1 (the query in the job)");
const sent = db.prepare(OLD).all() as { email: string; sku: string;
  warehouse: string }[];
for (const s of sent) console.log(
  `send restock ${s.sku} -> ${s.email}  (event ${s.warehouse})`);
console.log(`emails sent: ${sent.length} for ${new Set(
  sent.map((s) => s.email)).size} people`);
db.exec("UPDATE restock_alerts SET notified_at = NULL");

const FIX = `UPDATE restock_alerts SET notified_at = ?
  WHERE notified_at IS NULL AND sku IN
    (SELECT sku FROM products WHERE stock > 0)
  RETURNING email, sku`;
console.log("-- release 3.1.1: claim the rows, then send");
const claimed = db.prepare(FIX).all("2026-12-02T06:05") as
  { email: string }[];
console.log(`claimed and sent: ${claimed.length}`);
const again = db.prepare(FIX).all("2026-12-02T06:10");
console.log(`second run of the job claims: ${again.length}`);
