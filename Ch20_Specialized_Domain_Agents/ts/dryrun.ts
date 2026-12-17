// Prints the state behind the Q6 dry run (not a listing).
import { parseDraft, toView } from "./desk_client.js";
import { READY } from "./fake_portal.js";
const d = parseDraft(READY);
console.log("parsed:", d.status, "version", d.version, "sentences", "sentences" in d ? d.sentences.length : 0);
const s = (READY.sentences[0] as any).text;
console.log("tags:", [...s.matchAll(/\[([FM]\d+)\]/g)].map((m: any) => m[1]),
            "numbers:", s.match(/\$?\d[\d,.]*\s?(million|billion|%|bps)/g));
for (const latest of [1, 2]) console.log(`latest=${latest}:`, JSON.stringify(toView(d, latest)));
