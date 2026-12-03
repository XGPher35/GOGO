import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { Grade as GradeSpec } from '../types';

// E4. Mood grades that snap on with a word and never fade:
//  - gray: desaturate + a touch of contrast for the twist / doubt beat. Refs: OKKqkUPWaog 3.0-3.5 s
//    ("too good"), 13.75-14.0 s ("it.. but.."), 23.4 s gray -> colour snap ("wait.. real fans?");
//    XYLb2kOevWg 13.6-15.8 s.
//  - tint: a one-hue duotone (shadows stay dark, highlights take the colour). Refs: OKKqkUPWaog
//    1.0-1.25 s red "ANGRY", 5.75-7.25 s blue, 12.0-13.5 s amber.
//  - dim: plain darkening.
// Captions and overlays are outside this wrapper, so they stay sharp and saturated.

function active(g: GradeSpec, t: number, shotStart: number, shotEnd: number) {
  return t >= (g.from ?? shotStart) && t < (g.to ?? shotEnd);
}

export const GradeWrap: React.FC<{
  grades?: GradeSpec[];
  t: number; // absolute seconds
  shotStart: number;
  shotEnd: number;
  children: React.ReactNode;
}> = ({ grades, t, shotStart, shotEnd, children }) => {
  const on = (grades ?? []).filter((g) => active(g, t, shotStart, shotEnd));
  if (on.length === 0) return <>{children}</>;

  const filters: string[] = [];
  const washes: React.ReactNode[] = [];
  on.forEach((g, i) => {
    if (g.type === 'gray') {
      filters.push(`grayscale(${g.amount ?? 1})`, 'contrast(1.15)');
    } else if (g.type === 'dim') {
      filters.push(`brightness(${1 - g.amount})`);
    } else {
      filters.push('grayscale(1)', 'contrast(1.3)', 'brightness(1.08)');
      washes.push(
        <AbsoluteFill
          key={i}
          style={{ backgroundColor: g.color, mixBlendMode: 'multiply', opacity: g.amount ?? 0.92 }}
        />,
      );
    }
  });

  return (
    <AbsoluteFill style={{ isolation: 'isolate' }}>
      <AbsoluteFill style={{ filter: filters.join(' ') }}>{children}</AbsoluteFill>
      {washes}
    </AbsoluteFill>
  );
};
