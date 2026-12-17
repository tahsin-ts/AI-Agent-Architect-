// 7 checks. tsc -p . && node dist/toolserver.test.js
import { shotFor, toLogical, chooseMethod } from "./toolserver.js";
function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const mac = shotFor({ w: 1440, h: 900, scale: 2 });
const office = shotFor({ w: 1280, h: 800, scale: 1 });
const win = shotFor({ w: 1536, h: 864, scale: 1.25 });
const tests: [string, () => void][] = [
  ["office is 1:1", () => check(office.k === 1 && office.ratio === 1, "k")],
  ["macbook ratio 2.25", () => check(mac.ratio === 2.25, String(mac.ratio))],
  ["macbook centre maps to centre", () => {
    const p = toLogical(mac, mac.w / 2, mac.h / 2);
    check(Math.abs(p.x - 720) < 1 && Math.abs(p.y - 450) < 1, JSON.stringify(p)); }],
  ["windows uses scale, not size", () => check(Math.abs(win.k - 1.25 / 1.5) < 1e-9, String(win.k))],
  ["point outside image throws", () => {
    let threw = false; try { toLogical(mac, mac.w + 5, 10); } catch { threw = true; }
    check(threw, "no throw"); }],
  ["16pt box on macbook is a mark", () => check(chooseMethod(mac, 16, 16, true) === "mark", "m")],
  ["no marks available falls back to point", () =>
    check(chooseMethod(mac, 10, 10, false) === "point", "p")],
];
let failed = 0;
for (const [name, fn] of tests) {
  try { fn(); console.log(`ok   ${name}`); }
  catch (e) { failed++; console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${tests.length - failed} passed, ${failed} failed`);
if (failed) process.exitCode = 1;
