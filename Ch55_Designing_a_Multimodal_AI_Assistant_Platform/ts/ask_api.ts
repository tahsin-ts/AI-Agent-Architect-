// Q5. The backend the app and web chat call: POST /ask starts a
// job, GET /jobs/:id reads it. Photos and voice notes arrive as
// references to uploads, never as base64 in the JSON body.
export type Media = { kind: "photo" | "voice"; mime: string;
  bytes: number; sha256: string; ref: string };
export type AskBody = { text: string; media: Media[] };
export type User = { id: string; tenant: string };
export type Result =
  | { status: "answered"; answer: string; cite: string }
  | { status: "refused"; why: string };
export type Job = { id: string; tenant: string; user: string;
  hash: string } & (
  | { status: "queued" | "running" }
  | Result
  | { status: "failed"; why: string });
export type Reply = { code: number; body: unknown };
export interface Deps {
  verify(token: string): Promise<User | null>;
  answer(b: AskBody, u: User, s: AbortSignal): Promise<Result>;
  newId(): string;
  timeoutMs: number;
}
const MIME: Record<string, ["photo" | "voice", number]> = {
  "image/jpeg": ["photo", 8e6], "image/png": ["photo", 8e6],
  "audio/wav": ["voice", 2e6], "audio/mpeg": ["voice", 2e6] };
const err = (code: number, why: string): Reply =>
  ({ code, body: { error: why } });

export function parseAsk(raw: any): AskBody | Reply {
  if (typeof raw !== "object" || raw === null) return err(400, "body");
  const text = typeof raw.text === "string" ? raw.text.trim() : "";
  const media: unknown[] = Array.isArray(raw.media) ? raw.media : [];
  if (!text && !media.length) return err(400, "empty question");
  if (text.length > 2000) return err(413, "text over 2000 chars");
  if (media.length > 2) return err(400, "at most 2 files");
  for (const m of media as any[]) {
    if ("data" in m) return err(400, "send a reference, not bytes");
    const rule = MIME[m.mime];
    if (!rule || rule[0] !== m.kind) return err(415, `${m.mime}`);
    if (!(m.bytes > 0 && m.bytes <= rule[1]))
      return err(413, `${m.kind} over ${rule[1] / 1e6} MB`);
    if (!/^[0-9a-f]{64}$/.test(m.sha256)) return err(400, "sha256");
    if (!/^upload:\/\/[\w-]+$/.test(m.ref)) return err(400, "ref");
  }
  return { text, media: media as Media[] };
}

export class AskApi {
  jobs = new Map<string, Job>();
  keys = new Map<string, string>();       // user + key -> job id
  running = new Map<string, Promise<void>>();
  constructor(private deps: Deps) {}

  private async who(h: Record<string, string>) {
    const m = /^Bearer (\S+)$/.exec(h["authorization"] ?? "");
    return m ? this.deps.verify(m[1]) : null;
  }

  async post(h: Record<string, string>, raw: unknown): Promise<Reply> {
    const user = await this.who(h);
    if (!user) return err(401, "sign in again");
    const key = h["idempotency-key"];
    if (!key || key.length > 64) return err(400, "Idempotency-Key");
    const body = parseAsk(raw);
    if ("code" in body) return body;
    const hash = JSON.stringify(body);
    const seen = this.keys.get(`${user.id}:${key}`);
    if (seen) {                             // a retry of the same ask
      const job = this.jobs.get(seen)!;
      return job.hash === hash ? { code: 202, body: { job: seen } }
        : err(409, "key reused for a different question");
    }
    const id = this.deps.newId();
    this.jobs.set(id, { id, tenant: user.tenant, user: user.id,
      hash, status: "queued" });
    this.keys.set(`${user.id}:${key}`, id);
    this.running.set(id, this.work(id, body, user));
    return { code: 202, body: { job: id } };
  }

  private async work(id: string, b: AskBody, u: User) {
    const job = this.jobs.get(id)!, stop = new AbortController();
    this.jobs.set(id, { ...job, status: "running" });
    let t: ReturnType<typeof setTimeout> | undefined;
    const timer = new Promise<"timeout">(ok => { t = setTimeout(
      () => { stop.abort(); ok("timeout"); }, this.deps.timeoutMs); });
    try {
      const r = await Promise.race(
        [this.deps.answer(b, u, stop.signal), timer]);
      this.jobs.set(id, r === "timeout"
        ? { ...job, status: "failed", why: "timed out" }
        : { ...job, ...r });
    } catch {
      this.jobs.set(id, { ...job, status: "failed",
        why: "answer service error" });     // no stack to the client
    } finally {
      clearTimeout(t);
    }
  }

  async get(h: Record<string, string>, id: string): Promise<Reply> {
    const user = await this.who(h);
    if (!user) return err(401, "sign in again");
    const job = this.jobs.get(id);
    if (!job || job.tenant !== user.tenant)
      return err(404, "no such job");       // same reply: no probing
    const { hash, tenant, user: _, ...view } = job;
    return { code: 200, body: view };
  }
}
