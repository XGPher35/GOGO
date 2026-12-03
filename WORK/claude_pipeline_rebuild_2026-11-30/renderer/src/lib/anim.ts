// Pure animation maths. All inputs are plan data + a (possibly fractional) source frame.
import type {Accent, Entrance, Exit, Layer, Motion, Treatment} from '../types';

export const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
export const easeOutCubic = (v: number) => 1 - Math.pow(1 - clamp01(v), 3);
export const easeInOut = (v: number) => {
  const t = clamp01(v);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};

export type Fx = {x: number; y: number; scale: number; rotate: number; blur: number; brightness: number; opacity: number};
export const identityFx = (): Fx => ({x: 0, y: 0, scale: 1, rotate: 0, blur: 0, brightness: 1, opacity: 1});

const pushOffset = (direction: string | null, W: number, H: number) => {
  const d = direction ?? 'left';
  const sign = d === 'left' || d === 'up' ? -1 : 1;
  const vertical = d === 'up' || d === 'down';
  return {sign, vertical, span: vertical ? H : W};
};

// Entrance effect at local frame `t` (frames since layer.from).
export const entranceFx = (e: Entrance, t: number, W: number, H: number): Fx => {
  const fx = identityFx();
  if (e.type === 'cut' || e.frames <= 0 || t >= e.frames) return fx;
  const p = clamp01(t / Math.max(1, e.frames - 1));
  const k = easeOutCubic(p);
  switch (e.type) {
    case 'fade':
      fx.opacity = p;
      break;
    case 'pop-in': {
      // fully visible from frame 0: 0.92 -> 1.06 -> 1.0 (no offset, no fade)
      const peak = Math.max(1, Math.round(e.frames * 0.6));
      fx.scale = t < peak ? 0.92 + (0.14 * easeOutCubic(t / peak)) : 1.06 - 0.06 * easeOutCubic((t - peak) / Math.max(1, e.frames - peak));
      break;
    }
    case 'whip-pan': {
      // short, fast lateral move with heavy directional blur, settling from a slight punch-in
      const {sign, vertical} = pushOffset(e.direction, W, H);
      const off = -sign * (vertical ? H : W) * 0.35 * (1 - k);
      if (vertical) fx.y = off;
      else fx.x = off;
      fx.blur = 18 * (1 - k);
      fx.scale = 1.1 - 0.1 * k;
      break;
    }
    case 'slide-up': // DF hook card: visible low on screen (+36% H) on frame 1, slides up to its anchor, no scale change
      fx.y = H * 0.36 * (1 - k);
      break;
    case 'rise': // from below the frame, growing as it lands
      fx.y = H * 0.7 * (1 - k);
      fx.scale = 0.77 + 0.23 * k;
      break;
    case 'grow': // grows over an enlarged darkened bg
      fx.scale = 0.62 + 0.38 * k;
      fx.opacity = clamp01(p * 2.5);
      break;
    case 'pop': {
      // KQ popScale generalised: 0.55 -> 1.08 -> 1.0
      const f = t;
      const n = e.frames;
      const a = Math.round(n * 0.57);
      fx.scale = f < a ? 0.55 + (0.53 * f) / a : 1.08 - (0.08 * (f - a)) / Math.max(1, n - a);
      break;
    }
    case 'punch-in': // fast push in from slightly smaller with motion blur
      fx.scale = 0.8 + 0.2 * k;
      fx.blur = 6 * (1 - k);
      break;
    case 'zoom-blur': // KQ "zoomout": starts punched in, bright and blurred, then settles
      fx.scale = 1.6 - 0.6 * k;
      fx.blur = 12 * (1 - k);
      fx.brightness = 1 + 0.8 * (1 - k);
      break;
    case 'push': {
      const {sign, vertical, span} = pushOffset(e.direction, W, H);
      const off = -sign * span * (1 - k);
      if (vertical) fx.y = off;
      else fx.x = off;
      fx.blur = 7 * Math.sin(Math.PI * p);
      break;
    }
    case 'tilt-in': // enters from the upper right, tilted, growing
      fx.x = 620 * (1 - k);
      fx.y = -420 * (1 - k);
      fx.rotate = 14 * (1 - k);
      fx.scale = 0.7 + 0.3 * k;
      break;
    case 'drop': // placed above: slightly large and transparent, settles onto the frame
      fx.scale = 1.18 - 0.18 * k;
      fx.rotate = -5 * (1 - k);
      fx.opacity = clamp01(p * 2);
      break;
    case 'scale-reveal': // small tilted card grows to dominant
      fx.scale = 0.45 + 0.55 * k;
      fx.rotate = -8 * (1 - k);
      fx.opacity = clamp01(p * 3);
      break;
  }
  return fx;
};

// Exit effect at absolute source frame f.
export const exitFx = (x: Exit, f: number, W: number, H: number): Fx => {
  const fx = identityFx();
  if (x.type === 'cut' || x.frames <= 0 || f < x.start) return fx;
  const p = clamp01((f - x.start) / Math.max(1, x.frames - 1));
  const k = easeOutCubic(p);
  switch (x.type) {
    case 'fade':
      fx.opacity = 1 - p;
      break;
    case 'shrink':
      fx.scale = 1 - 0.3 * k;
      fx.opacity = 1 - p;
      break;
    case 'zoom-blur':
      fx.scale = 1 + 0.6 * k;
      fx.blur = 12 * k;
      fx.opacity = 1 - p;
      break;
    case 'whip-pan': {
      const {sign, vertical} = pushOffset(x.direction, W, H);
      const off = sign * (vertical ? H : W) * 0.35 * k;
      if (vertical) fx.y = off;
      else fx.x = off;
      fx.blur = 18 * k;
      fx.opacity = 1 - p;
      break;
    }
    case 'push': {
      const {sign, vertical, span} = pushOffset(x.direction, W, H);
      const off = sign * span * k;
      if (vertical) fx.y = off;
      else fx.x = off;
      fx.blur = 7 * Math.sin(Math.PI * p);
      break;
    }
  }
  return fx;
};

export const combineFx = (a: Fx, b: Fx): Fx => ({
  x: a.x + b.x,
  y: a.y + b.y,
  scale: a.scale * b.scale,
  rotate: a.rotate + b.rotate,
  blur: a.blur + b.blur,
  brightness: a.brightness * b.brightness,
  opacity: a.opacity * b.opacity,
});

// Sustained motion across the hold [from, to].
export const motionAt = (m: Motion, layer: Pick<Layer, 'from' | 'to'>, f: number) => {
  // optional holdFrames: motion stays at scaleFrom for the first N frames (e.g. while a card rises), then runs.
  const hold = Math.max(0, (m as Motion & {holdFrames?: number}).holdFrames ?? 0);
  const span = Math.max(1, layer.to - 1 - layer.from - hold);
  const raw = clamp01((f - layer.from - hold) / span);
  // easeOut: fast grow then settle (ShonenAman hook card); optional easeSpan = fraction of the hold the ease uses.
  const es = (m as Motion & {easeSpan?: number}).easeSpan ?? 1;
  const t = m.ease === 'easeInOut' ? easeInOut(raw) : m.ease === 'easeOut' ? easeOutCubic(clamp01(raw / es)) : m.ease === 'easeIn' ? raw * raw : raw;
  return {scale: m.scaleFrom + (m.scaleTo - m.scaleFrom) * t, panX: m.panX * t, panY: m.panY * t};
};

// Background treatment (blur + dim) at frame f: strongest active window wins.
export const treatmentAt = (list: Treatment[], f: number) => {
  let blur = 0;
  let dim = 0;
  for (const tr of list) {
    if (f < tr.from || f >= tr.to) continue;
    const r = Math.max(0, tr.ramp);
    const kin = r > 0 ? clamp01((f - tr.from + 1) / r) : 1;
    const kout = r > 0 ? clamp01((tr.to - f) / r) : 1;
    const k = easeOutCubic(Math.min(kin, kout));
    blur = Math.max(blur, tr.blur * k);
    dim = Math.max(dim, tr.dim * k);
  }
  return {blur, dim};
};

// Accents: whole-frame shake / scale bump and colour overlay at frame f.
export const accentsAt = (accents: Accent[], f: number) => {
  let x = 0;
  let y = 0;
  let scale = 1;
  const overlays: {color: string; opacity: number}[] = [];
  for (const a of accents) {
    const t = f - a.frame;
    if (t < 0 || t >= a.frames) continue;
    const decay = Math.pow(1 - t / a.frames, 2);
    if (a.kind === 'build') {
      // ramps UP into the next cut (DF white build-in), the reverse of a flash
      overlays.push({color: a.color, opacity: a.intensity * Math.pow((t + 1) / a.frames, 2)});
      continue;
    }
    if (a.kind === 'shake') {
      x += a.intensity * decay * Math.sin(t * 2.7 + 0.6);
      y += a.intensity * 0.7 * decay * Math.cos(t * 3.4);
    } else {
      overlays.push({color: a.color, opacity: a.intensity * decay});
      if (a.kind === 'pulse') scale *= 1 + a.scaleBump * decay;
    }
  }
  return {x, y, scale, overlays};
};
