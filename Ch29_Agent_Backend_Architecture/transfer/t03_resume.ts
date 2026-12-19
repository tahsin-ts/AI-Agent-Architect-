// Lab 03: live tracking for a courier's dispatch agent. Every event
// gets a number; a browser that reconnects says the last number it
// saw and gets the rest. The current state comes first, always.
type Ev = { seq: number; kind: string; text: string };

class RunLog {
  events: Ev[] = [];
  state = { stage: "planning", needsYou: false };
  add(kind: string, text: string) {
    this.events.push({ seq: this.events.length + 1, kind, text });
    if (kind === "stage") this.state.stage = text;
    if (kind === "ask") this.state.needsYou = true;
  }
  // what a (re)connecting browser receives
  connect(lastSeen = 0): string[] {
    const snap = `state: ${this.state.stage}`
      + (this.state.needsYou ? " · needs your approval" : "");
    return [snap, ...this.events.filter(e => e.seq > lastSeen)
      .map(e => `id: ${e.seq} ${e.kind}: ${e.text}`)];
  }
}

// pub/sub without a log: only what arrives while connected
function live(all: Ev[], connected: (seq: number) => boolean) {
  return all.filter(e => connected(e.seq)).map(e => e.seq);
}

const run = new RunLog();
run.add("stage", "routing 14 parcels");
run.add("text", "Van 3 takes the north loop");
run.add("text", "Van 5 takes the river side");
run.add("ask", "Swap two drops to van 5?");
run.add("stage", "waiting for dispatcher");

const gone = (s: number) => s < 2 || s > 4; // offline for events 2-4
console.log("pub/sub only, received:", live(run.events, gone)
  .join(", "));
console.log("with a log, reconnect after id 1:");
for (const line of run.connect(1)) console.log("  " + line);
