// Shared timing maths. Every curve here is taken from a reference measurement or a frame-sheet reading
// (see ELEMENTS.md); none of it is a preset name from an editing app.

export const clamp = (x: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const easeOutCubic = (t: number) => 1 - Math.pow(1 - clamp(t), 3);
export const easeInQuad = (t: number) => clamp(t) * clamp(t);
export const easeInOutSine = (t: number) => -(Math.cos(Math.PI * clamp(t)) - 1) / 2;

// Piecewise-linear lookup in a keyframe table.
export function table(ts: number[], vs: number[], t: number): number {
  if (t <= ts[0]) return vs[0];
  for (let i = 1; i < ts.length; i++) {
    if (t <= ts[i]) return lerp(vs[i - 1], vs[i], (t - ts[i - 1]) / (ts[i] - ts[i - 1]));
  }
  return vs[vs.length - 1];
}

// Elastic word pop measured on a ShonenAman caption (Toriyama reconstruction report, p.24):
// 38% -> 134% overshoot -> 87% undershoot -> settle at 100% by 0.53 s.
const POP_T = [0, 0.033, 0.067, 0.1, 0.133, 0.167, 0.2, 0.267, 0.3, 0.533];
const POP_S = [0.38, 0.99, 1.34, 1.33, 1.12, 0.94, 0.87, 0.98, 1.03, 1.0];

// t: seconds since the word appeared. hold: how long the word stays up. A short word gets a compressed
// envelope so it is readable before it is replaced. boost scales the overshoot (emphasis words peak ~150%).
export function popScale(t: number, hold = 1, boost = 1): number {
  const k = clamp(hold / 0.45, 0.55, 1);
  const s = table(POP_T, POP_S, t / k);
  return s >= 1 ? 1 + (s - 1) * boost : s;
}

// Same envelope, reused for cards and stickers (starting smaller).
export function popIn(t: number, from = 0.38): number {
  const s = table(POP_T, POP_S, t);
  return from + (s - 0.38) * ((1 - from) / (1 - 0.38));
}

// A one-off bump: 0 -> 1 in `rise` s, back to 0 over `fall` s. Used for zoom punches.
export function bump(t: number, rise = 0.05, fall = 0.28): number {
  if (t < 0) return 0;
  if (t < rise) return t / rise;
  return Math.max(0, 1 - (t - rise) / fall) ** 2;
}

// Deterministic noise so renders are repeatable.
export function hash(n: number): number {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}

export const sec = (frame: number, fps: number) => frame / fps;
export const frames = (s: number, fps: number) => Math.round(s * fps);
