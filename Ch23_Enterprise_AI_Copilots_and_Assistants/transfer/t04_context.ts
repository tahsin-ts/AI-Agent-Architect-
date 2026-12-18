// Lab 04: reply copilot in the helpdesk. Build the context for one
// ticket inside a token and a time budget, never sending secrets.
type Piece = { name: string; tokens: number; priority: number;
  ms: number; text: string };

const BUDGET_TOKENS = 1500;
const BUDGET_MS = 300;                       // to fetch context [A]
const SECRET = /(api[_-]?key|password|\b\d{16}\b)/i;

export function build(pieces: Piece[]) {
  const sent: string[] = [], dropped: string[] = [];
  let tokens = 0, ms = 0;
  for (const p of [...pieces].sort((a, b) => a.priority - b.priority)) {
    if (SECRET.test(p.text)) {
      dropped.push(`${p.name} (secret)`); continue; }
    if (tokens + p.tokens > BUDGET_TOKENS) {
      dropped.push(`${p.name} (tokens)`); continue; }
    if (ms + p.ms > BUDGET_MS) {
      dropped.push(`${p.name} (time)`); continue; }
    tokens += p.tokens; ms += p.ms; sent.push(p.name);
  }
  return { sent, dropped, tokens, ms };
}

const ticket: Piece[] = [
  { name: "ticket text", tokens: 220, priority: 1, ms: 5,
    text: "Router drops every evening" },
  { name: "last 3 replies", tokens: 480, priority: 2, ms: 40,
    text: "Tried restarting" },
  { name: "agent note", tokens: 60, priority: 3, ms: 5,
    text: "customer password is hunter2" },
  { name: "known-issue article", tokens: 610, priority: 4, ms: 90,
    text: "Evening drops: firmware 4.2" },
  { name: "device log", tokens: 900, priority: 5, ms: 30,
    text: "wifi reconnect x41" },
  { name: "billing history", tokens: 150, priority: 6, ms: 260,
    text: "paid monthly" },
];

const r = build(ticket);
console.log(`sent: ${r.sent.join(", ")}`);
console.log(`dropped: ${r.dropped.join(", ")}`);
console.log(`${r.tokens} of ${BUDGET_TOKENS} tokens, ` +
  `${r.ms} of ${BUDGET_MS} ms`);
