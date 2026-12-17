// Q5: the tool server's two rules, in TypeScript (the desktop
// app's tool server is a TS service). Pure functions, no I/O.
export interface Display { w: number; h: number; scale: number }
export interface Shot { ratio: number; k: number; w: number; h: number }
export const MAX_W = 1280, MAX_H = 800;   // model image cap [A]
export const SMALL_PT = 16;               // marks below this

export function shotFor(d: Display): Shot {
  const pw = d.w * d.scale, ph = d.h * d.scale;  // physical px
  const ratio = Math.max(pw / MAX_W, ph / MAX_H, 1);
  return { ratio, k: d.scale / ratio,
           w: Math.round(pw / ratio), h: Math.round(ph / ratio) };
}

// Image pixels the model named -> logical points the OS takes.
export function toLogical(s: Shot, x: number, y: number) {
  if (x < 0 || y < 0 || x > s.w || y > s.h)
    throw new RangeError(`point ${x},${y} outside ${s.w}x${s.h}`);
  return { x: x / s.k, y: y / s.k };
}

export type Method = "point" | "mark";
// Small on the IMAGE is what makes the model miss, so the rule
// uses the size the model sees: points * k.
export function chooseMethod(s: Shot, wPt: number, hPt: number,
                             marksOk: boolean): Method {
  const seen = Math.min(wPt, hPt) * s.k;
  return seen < SMALL_PT && marksOk ? "mark" : "point";
}
