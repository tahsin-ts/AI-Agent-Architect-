import { shotFor, toLogical, chooseMethod } from "./toolserver.js";
const D = { office: { w: 1280, h: 800, scale: 1 },
  laptop: { w: 1920, h: 1080, scale: 1 },
  windows: { w: 1536, h: 864, scale: 1.25 },
  macbook: { w: 1440, h: 900, scale: 2 } };
for (const [name, d] of Object.entries(D)) {
  const s = shotFor(d), p = toLogical(s, 640, 400);
  console.log(`${name.padEnd(8)} image ${s.w}x${s.h} k=${s.k.toFixed(3)}`
    + `  (640,400) -> (${p.x.toFixed(1)},${p.y.toFixed(1)}) pt`
    + `  14pt box: ${chooseMethod(s, 14, 14, true)}`
    + `  22pt box: ${chooseMethod(s, 22, 22, true)}`);
}
