// 10 checks for the review screen logic. tsc -p . && node dist/review.test.js
import { minor, problems, queue, Store } from "./review.js";
import { inv } from "./fake.js";

function check(ok: boolean, msg: string) { if (!ok) throw new Error(msg); }
const tests: [string, () => void][] = [
  ["pounds, brackets and EU format to minor units", () => {
    check(minor("£1,234.56") === 123456 && minor("(£1,234.56)") === -123456 && minor("-1.234,56 €") === -123456, "fmt"); }],
  ["one decimal and no decimals", () => { check(minor("£12.5") === 1250 && minor("£12") === 1200, "dec"); }],
  ["junk is null, not zero", () => { check(minor("about £12") === 1200 && minor("n/a") === null, "junk"); }],
  ["floats get this wrong, minor units do not", () => {
    check(0.1 + 0.2 !== 0.3, "float"); check(minor("£0.10")! + minor("£0.20")! === minor("£0.30"), "minor"); }],
  ["a good invoice has no problems", () => { check(problems(inv()).length === 0, "ok"); }],
  ["c/f total read as the answer is caught by the lines", () => {
    const p = problems(inv({ subtotal: "£2,025.18", total: "£2,025.18" }));
    check(p.length === 1 && p[0].startsWith("lines 382110"), p.join()); }],
  ["queue: bank change first, then larger amounts", () => {
    const q = queue([inv({ id: "a", total: "£90,000.00", reasons: ["numbers or date do not check"] }), inv({ id: "b", reasons: ["bank details differ from master"] }),
                     inv({ id: "c", total: "£5,000.00", reasons: ["numbers or date do not check"] })]);
    check(q.map((x) => x.id).join() === "b,a,c", q.map((x) => x.id).join()); }],
  ["save with the version seen is 200", () => {
    const s = new Store(); s.put(inv()); check(s.save("INV66061", { tax: "£0.00" }, 1).code === 200, "200"); }],
  ["second clerk with an old version gets 409", () => {
    const s = new Store(); s.put(inv()); s.save("INV66061", {}, 1);
    check(s.save("INV66061", { total: "£1.00" }, 1).code === 409, "409"); }],
  ["an edit that breaks the sums is 422 and not saved", () => {
    const s = new Store(); s.put(inv());
    check(s.save("INV66061", { total: "£3,821.00" }, 1).code === 422 && s.get("INV66061")!.version === 1, "422"); }],
];
let pass = 0;
for (const [name, f] of tests) {
  try { f(); pass++; console.log(`ok   ${name}`); } catch (e) { console.log(`FAIL ${name}: ${(e as Error).message}`); }
}
console.log(`${pass}/${tests.length} passed`);
