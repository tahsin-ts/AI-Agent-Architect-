// 5.8: check a chat-format training file line by line before it is
// uploaded to a fine-tuning job. One bad line can fail the job after
// it has queued, or worse, train on a tool name that does not exist.
export const TOOLS = ["track_shipment", "reschedule_delivery",
  "change_address", "file_damage_claim", "refund_status",
  "talk_to_human"] as const;
const ROLES = ["system", "user", "assistant"];
const EMAIL = /[\w.+-]+@[\w-]+(\.[\w-]+)+/;
const PHONE = /(?<![\w#])\+?\(?\d[\d ()-]{8,}\d/g;
const TRACKING = /^KF\d{6}$/;

export interface Problem { line: number; reason: string }
export interface Report {
  lines: number; ok: number; problems: Problem[];
  perTool: Record<string, number>; warnings: string[];
}

function hasPhone(t: string): boolean {
  return (t.match(PHONE) ?? []).some(
    (m) => m.replace(/\D/g, "").length >= 10);
}
const skeleton = (t: string) =>
  t.toLowerCase().replace(/kf\d+/g, "kf#").split(/\s+/).join(" ");

export function checkLine(raw: string, maxChars = 6000): string[] {
  if (raw.length > maxChars) return [`longer than ${maxChars} chars`];
  let doc: any;
  try { doc = JSON.parse(raw); } catch { return ["not valid JSON"]; }
  const msgs = doc?.messages;
  if (!Array.isArray(msgs) || msgs.length !== 3) {
    return ["messages must be system, user, assistant"];
  }
  const errs: string[] = [];
  if (msgs.some((m: any, i: number) => m?.role !== ROLES[i]
      || typeof m?.content !== "string" || !m.content.trim())) {
    errs.push("roles or contents out of order");
  }
  const user = String(msgs[1]?.content ?? "");
  if (EMAIL.test(user) || hasPhone(user)) errs.push("PII in user");
  let call: any;
  try { call = JSON.parse(msgs[2]?.content); }
  catch { return [...errs, "assistant is not a JSON tool call"]; }
  if (!TOOLS.includes(call?.tool)) {
    errs.push(`unknown tool ${call?.tool}`);
  }
  const tr = call?.args?.tracking;
  if (tr !== undefined && !TRACKING.test(tr)) {
    errs.push(`bad tracking ${tr}`);
  }
  return errs;
}

export function validate(text: string): Report {
  const rows = text.split("\n");
  if (rows[rows.length - 1] === "") rows.pop();
  const seen = new Map<string, number>();
  const rep: Report = { lines: rows.length, ok: 0, problems: [],
    perTool: {}, warnings: [] };
  rows.forEach((raw, i) => {
    const n = i + 1;
    const errs = checkLine(raw);
    if (!errs.length) {
      const m = JSON.parse(raw).messages;
      const key = skeleton(m[1].content);
      const first = seen.get(key);
      if (first) {
        errs.push(`duplicate of line ${first}`);
      } else {
        seen.set(key, n);
        const tool = JSON.parse(m[2].content).tool;
        rep.perTool[tool] = (rep.perTool[tool] ?? 0) + 1;
      }
    }
    errs.forEach((reason) => rep.problems.push({ line: n, reason }));
    if (!errs.length) rep.ok++;
  });
  for (const t of TOOLS) {
    const share = (rep.perTool[t] ?? 0) / Math.max(1, rep.ok);
    if (share < 0.02) rep.warnings.push(`${t} is ${(share * 100)
      .toFixed(1)}% of lines`);
  }
  return rep;
}
