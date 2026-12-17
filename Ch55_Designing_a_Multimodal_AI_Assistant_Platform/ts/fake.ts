// Fakes for the tests and the demo: a token check and the Python
// answer service (Steps 5.2 and 5.3) behind an HTTP call.
import { AskBody, Result, User } from "./ask_api.js";

export const USERS: Record<string, User> = {
  "tok-ana": { id: "ana", tenant: "aurora" },
  "tok-raj": { id: "raj", tenant: "aurora" },
  "tok-ng": { id: "kim", tenant: "northgate" } };
export const verify = async (t: string) => USERS[t] ?? null;
export const PHOTO = { kind: "photo" as const, mime: "image/jpeg",
  bytes: 2_400_000, sha256: "ab".repeat(32), ref: "upload://p0412" };
export const H = (tok: string, key = "k1") =>
  ({ authorization: `Bearer ${tok}`, "idempotency-key": key });

export function service(log: string[], delayMs = 5,
                        fail = false) {
  return (b: AskBody, u: User, s: AbortSignal) =>
    new Promise<Result>((ok, no) => {
      log.push(`answer(${u.id}: ${b.text || "[media]"})`);
      const t = setTimeout(() => fail ? no(new Error("500"))
        : ok(/AH-250/.test(b.text)
          ? { status: "refused", why: "no manual for AH-250" }
          : { status: "answered", answer: "3.8 kg",
              cite: "AH-200-SM.B-p11-e2-r0" }), delayMs);
      s.addEventListener("abort", () => clearTimeout(t));
    });
}
let n = 0;
export const newId = () => `job-${String(++n).padStart(3, "0")}`;
