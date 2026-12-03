import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { popScale } from '../lib/anim';
import { CAPTION_FAMILY, measure, useCaptionFont } from '../lib/fonts';
import type { Captions as CaptionsSpec, Word } from '../types';

// E1. One word at a time, centred, yellow with a heavy black stroke and soft shadow, elastic pop on
// every word. Refs: OKKqkUPWaog and XYLb2kOevWg throughout (e.g. 0.25-3.5 s), measured envelope in anim.ts.
// Captions always sit above every picture effect (flashes, grades, glitches).

const GAP_HOLD = 0.6; // a word stays up until the next one unless the pause is longer than this
const TAIL = 0.3; // after the last word of a phrase

export function displayText(raw: string): string {
  let t = raw.replace(/[“”"]/g, '').trim();
  if (/\.{2,}$/.test(t)) return t.replace(/\.{2,}$/, '..');
  t = t.replace(/[,.;:]+$/, '');
  return t;
}

// Word changes are snapped to frames with the same rounding as shot cuts (RefStyle.tsx), so a caption
// and the cut it belongs to always land on the same frame.
function activeWord(words: Word[], frame: number, fps: number): { w: Word; until: number } | null {
  const f = (s: number) => Math.round(s * fps);
  let i = -1;
  for (let k = 0; k < words.length; k++) {
    if (f(words[k].start) <= frame) i = k;
    else break;
  }
  if (i < 0) return null;
  const w = words[i];
  const next = words[i + 1];
  const until = next && next.start - w.end < GAP_HOLD ? next.start : w.end + TAIL;
  return frame < f(until) ? { w, until } : null;
}

export const Captions: React.FC<{ spec: CaptionsSpec; font: string }> = ({ spec, font }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const ready = useCaptionFont(font);
  if (!ready) return null;

  const t = frame / fps;
  const hit = activeWord(spec.words, frame, fps);
  if (!hit) return null;

  const { w, until } = hit;
  const text = displayText(w.text);
  const base = spec.size ?? 122;
  const maxW = spec.maxWidth ?? 900;
  const emphMul = w.emph ? 1.14 : 1;
  const natural = measure(text, base) * emphMul;
  const size = natural > maxW ? (base * maxW) / natural : base;
  const shown = Math.round(w.start * fps) / fps;
  const scale = popScale(t - shown, until - shown, w.emph ? 1.45 : 1) * emphMul;

  const common: React.CSSProperties = {
    position: 'absolute',
    left: width / 2,
    top: (spec.y ?? 0.49) * height,
    transform: `translate(-50%, -50%) scale(${scale})`,
    fontFamily: CAPTION_FAMILY,
    fontSize: size,
    lineHeight: 1,
    whiteSpace: 'nowrap',
    letterSpacing: 1,
  };

  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {/* stroke + shadow layer underneath, fill on top: keeps the full fill visible inside a thick edge */}
      <div
        style={{
          ...common,
          color: '#000',
          WebkitTextStroke: `${Math.round(size * 0.2)}px #000`,
          textShadow: `0 ${Math.round(size * 0.07)}px ${Math.round(size * 0.14)}px rgba(0,0,0,0.65)`,
        }}
      >
        {text}
      </div>
      <div style={{ ...common, color: spec.color ?? '#F2FF0E' }}>{text}</div>
    </AbsoluteFill>
  );
};
