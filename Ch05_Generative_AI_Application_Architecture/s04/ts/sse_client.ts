// Step 5.8: the planner page's stream reader. Parses SSE from raw
// chunks, reconnects with Last-Event-ID, skips repeats, and renders
// only the markdown that is safe to show so far.
export interface SseEvent { id: number; kind: string; data: string }

export class SseParser {
  private buf = "";
  private cur: Partial<SseEvent> & { data?: string } = {};
  feed(chunk: string): SseEvent[] {      // chunks split anywhere
    this.buf += chunk;
    const out: SseEvent[] = [];
    let nl: number;
    while ((nl = this.buf.indexOf("\n")) >= 0) {
      const line = this.buf.slice(0, nl);
      this.buf = this.buf.slice(nl + 1);
      if (line === "") {                 // blank line ends an event
        if (this.cur.data !== undefined) {
          out.push({ id: this.cur.id ?? 0,
                     kind: this.cur.kind ?? "message",
                     data: this.cur.data });
        }
        this.cur = {};
      } else if (line.startsWith(":")) { // heartbeat comment
      } else {
        const [f, ...rest] = line.split(":");
        const v = rest.join(":").replace(/^ /, "");
        if (f === "id") this.cur.id = Number(v);
        if (f === "event") this.cur.kind = v;
        if (f === "data") this.cur.data =
          this.cur.data === undefined ? v : this.cur.data + "\n" + v;
      }
    }
    return out;
  }
}

export function safePrefix(md: string): string {
  if ((md.match(/```/g) ?? []).length % 2) {
    md = md.slice(0, md.lastIndexOf("```"));  // open code block
  }
  const nl = md.lastIndexOf("\n");
  if (md.slice(nl + 1).startsWith("|")) {
    md = md.slice(0, nl + 1);                 // table row arriving
  }
  const para = md.slice(md.lastIndexOf("\n\n") + 1);
  if ((para.match(/\*\*/g) ?? []).length % 2) {
    md = md.slice(0, md.lastIndexOf("**"));   // bold not closed
  }
  if (md.lastIndexOf("[") > md.lastIndexOf(")")) {
    md = md.slice(0, md.lastIndexOf("["));    // link incomplete
  }
  return md;
}

export type Open = (lastId: number) => AsyncIterable<string>;

export async function readPlan(open: Open, show: (md: string) => void,
                               maxReconnects = 3): Promise<string> {
  let text = "", last = 0;
  for (let attempt = 0; attempt <= maxReconnects; attempt++) {
    const parser = new SseParser();
    try {
      for await (const chunk of open(last)) {
        for (const ev of parser.feed(chunk)) {
          if (ev.id && ev.id <= last) continue;   // already shown
          if (ev.kind === "token") text += JSON.parse(ev.data);
          if (ev.kind === "error") throw new Error(ev.data);
          if (ev.id) last = ev.id;
          if (ev.kind === "done") { show(text); return text; }
          show(safePrefix(text));
        }
      }
    } catch (e) {
      if ((e as Error).message.includes('"retry":false')) throw e;
    }                                   // dropped: reconnect
  }
  throw new Error(`no end event after ${maxReconnects} reconnects`);
}
