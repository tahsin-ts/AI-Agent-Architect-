// Step 8: the panel at 1x, 3x and 10x quote volume. [D] our data,
// [M] measured by perf/sim, [A] assumption, [S] sum or product.
const QUOTES = 370;          // quote emails a week [D]
const TOKENS = 376;          // mean tokens per draft [M]
const PRICE = 0.003;         // USD per 1,000 tokens [A]
const PEAK = 0.2;            // share of a day in the top hour [A]
const P95_S = 2.0;           // model p95 seconds [M]
const MATCH_MS = 0.16;       // catalog match per quote [M]
const SKUS = 23;             // catalog size in this book [D]
const REAL_SKUS = 48000;     // Tidewater's full catalog [D]
const SAVED_MIN = 14.8;      // minutes saved per quote, panel [M]

const rows: [string, (k: number) => number, string][] = [
  ["quotes a week", k => QUOTES * k, "[D]"],
  ["model cost a week, USD", k => QUOTES * k * TOKENS / 1000 * PRICE,
   "[S]"],
  ["drafts in flight at peak",
   k => QUOTES * k / 5 * PEAK / 3600 * P95_S, "[S]"],
  ["match ms/quote, 48k SKUs, scan", () => MATCH_MS * REAL_SKUS / SKUS,
   "[S]"],
  ["rep hours saved a week", k => QUOTES * k * SAVED_MIN / 60, "[S]"],
];
console.log("".padEnd(34) + ["1x", "3x", "10x"].map(s => s.padStart(10))
  .join(""));
for (const [n, f, tag] of rows)
  console.log(n.padEnd(34) + [1, 3, 10].map(k => {
    const v = f(k);
    return (v < 1 ? v.toFixed(2) : v.toFixed(1)).padStart(10);
  }).join("") + "  " + tag);
