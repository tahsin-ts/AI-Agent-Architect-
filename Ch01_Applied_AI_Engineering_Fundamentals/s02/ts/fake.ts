// Test helpers: two carriers with made-up secrets, a fake clock and a signed request builder.
import { sign } from "./webhook.js";
export const SECRETS: Record<string, string> = { C07: "s3cret-c07", C41: "s3cret-c41" };
export class Clock { t = 1_765_000_000; now = () => this.t; }
export async function req(carrier: string, body: object | string, ts: number, secret?: string) {
  const b = typeof body === "string" ? body : JSON.stringify(body);
  const sig = await sign(secret ?? SECRETS[carrier] ?? "x", ts, b);
  return { h: { "x-carrier": carrier, "x-timestamp": String(ts), "x-signature": sig }, body: b };
}
