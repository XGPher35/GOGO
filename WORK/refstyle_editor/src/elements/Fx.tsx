import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { bump, hash } from '../lib/anim';
import type { FlashOverlay } from '../types';

// E9. Hit effects, each pinned to a word:
//  - punch: 1-2 frame zoom jump that decays (every number in a count, a reveal word).
//  - shake: a quarter-second jitter for a payoff word.
//  - glitch: RGB channels pulled apart plus horizontal slices shoved sideways for ~6 frames on a cut.
//    Ref: XYLb2kOevWg 16.0-16.3 s (split/slice transition into the outro montage), OKKqkUPWaog
//    8.25-9.0 s (streaked glitch over the tweet card).
//  - flash: a 2-4 frame white frame on the key word, under the captions (captions stay readable).
// Times are absolute seconds.

const GLITCH = 0.2;
const SHAKE = 0.25;

export function punchScale(punches: number[] | undefined, t: number): number {
  let s = 1;
  for (const p of punches ?? []) s += 0.1 * bump(t - p, 0.034, 0.3);
  return s;
}

export function shakeOffset(shakes: number[] | undefined, t: number, frame: number): [number, number] {
  for (const s of shakes ?? []) {
    const k = (t - s) / SHAKE;
    if (k >= 0 && k < 1) {
      const a = 26 * (1 - k);
      return [(hash(frame) - 0.5) * 2 * a, (hash(frame + 77) - 0.5) * 2 * a];
    }
  }
  return [0, 0];
}

// SVG filters that keep one colour channel each; screen-blending the three copies rebuilds the picture.
export const ChannelFilters: React.FC = () => (
  <svg width={0} height={0} style={{ position: 'absolute' }}>
    <defs>
      <filter id="ch-r" colorInterpolationFilters="sRGB">
        <feColorMatrix type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" />
      </filter>
      <filter id="ch-g" colorInterpolationFilters="sRGB">
        <feColorMatrix type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" />
      </filter>
      <filter id="ch-b" colorInterpolationFilters="sRGB">
        <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" />
      </filter>
    </defs>
  </svg>
);

function rgb(children: React.ReactNode, dx: number) {
  return (
    <AbsoluteFill style={{ backgroundColor: '#000', isolation: 'isolate' }}>
      <AbsoluteFill style={{ filter: 'url(#ch-r)', transform: `translateX(${dx}px)`, mixBlendMode: 'screen' }}>
        {children}
      </AbsoluteFill>
      <AbsoluteFill style={{ filter: 'url(#ch-g)', mixBlendMode: 'screen' }}>{children}</AbsoluteFill>
      <AbsoluteFill style={{ filter: 'url(#ch-b)', transform: `translateX(${-dx}px)`, mixBlendMode: 'screen' }}>
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
}

export const GlitchWrap: React.FC<{ glitch?: number[]; t: number; children: React.ReactNode }> = ({
  glitch,
  t,
  children,
}) => {
  const frame = useCurrentFrame();
  const g = (glitch ?? []).find((s) => t >= s && t < s + GLITCH);
  if (g === undefined) return <>{children}</>;
  const k = (t - g) / GLITCH;
  const dx = 38 * (1 - k) + 6;
  const bands = 5;
  return (
    <AbsoluteFill>
      {Array.from({ length: bands }, (_, i) => {
        const top = (i / bands) * 100;
        const shove = (hash(frame * 13 + i) - 0.5) * 140 * (1 - k);
        return (
          <AbsoluteFill
            key={i}
            style={{
              clipPath: `inset(${top}% 0 ${100 - top - 100 / bands}% 0)`,
              transform: `translateX(${shove}px)`,
            }}
          >
            {rgb(children, dx)}
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};

export const Flash: React.FC<{ flash: FlashOverlay }> = ({ flash }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const start = Math.round(flash.at * fps);
  const n = flash.frames ?? 4;
  const i = frame - start;
  if (i < 0 || i >= n) return null;
  const opacity = 1 - i / n;
  return <AbsoluteFill style={{ backgroundColor: flash.color ?? '#fff', opacity }} />;
};
