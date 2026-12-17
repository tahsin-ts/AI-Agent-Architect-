// One contract file: the booking UI agent and the API agent both import it.
export type BookingRequest = { patientId: string; slotStartUtc: string; idempotencyKey: string };
export type BookingResult =
  | { status: "booked"; appointmentId: string }
  | { status: "rejected"; reason: string };

export function validate(r: BookingRequest): string | null {
  const utc = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?Z$/;
  if (!utc.test(r.slotStartUtc)) return "slotStartUtc must be UTC, ending in Z";
  if (r.idempotencyKey.length < 16) return "idempotencyKey too short";
  return null;
}

const db = new Map<string, { patientId: string; slot: string }>();   // stand-in for the scheduling system
const byKey = new Map<string, BookingResult>();                      // idempotency key -> first result
let apiCalls = 0;                                                     // calls to the rate-limited API

export function book(r: BookingRequest): BookingResult {
  const bad = validate(r);
  if (bad) return { status: "rejected", reason: bad };
  const seen = byKey.get(r.idempotencyKey);
  if (seen) return seen;               // a retry gets the first answer: no second booking, no API call
  apiCalls++;
  const appointmentId = `apt-${db.size + 1}`;
  db.set(appointmentId, { patientId: r.patientId, slot: r.slotStartUtc });
  const res: BookingResult = { status: "booked", appointmentId };
  byKey.set(r.idempotencyKey, res);
  return res;
}

// "Booked" means the appointment can be read back, not that the UI showed a message.
export const persisted = (res: BookingResult) => res.status === "booked" && db.has(res.appointmentId);

const req = { patientId: "p-17", slotStartUtc: "2027-01-12T03:30:00Z", idempotencyKey: "k-7f3a9c2e1b4d5a60" };
const first = book(req), retry = book(req);
console.log("first:", first, "retry:", retry);
console.log("api calls:", apiCalls, "| persisted:", persisted(first), "| rows:", db.size);
const local = { ...req, slotStartUtc: "2027-01-12 09:30", idempotencyKey: "k-1111111111111111" };
console.log("local time:", book(local));
