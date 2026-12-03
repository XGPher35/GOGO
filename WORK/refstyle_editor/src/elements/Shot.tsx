import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { easeInOutSine } from '../lib/anim';
import type { Shot as ShotSpec } from '../types';
import { GlitchWrap, punchScale, shakeOffset } from './Fx';
import { GradeWrap } from './Grade';
import { Picture } from './Picture';

// E2. Two framings seen in both references:
//  - cover: the picture fills the 9:16 frame (manga panels, close-ups), with a steady push-in.
//    Refs: OKKqkUPWaog 5.0-5.5 s, 12.25-13.5 s; XYLb2kOevWg 2.5-3.5 s, 12.2-13.4 s.
//  - band:  a 16:9 clip zoomed into a centre band (~60% of the height) over a blurred, darkened copy
//    of itself, so the top and bottom never go black. Refs: OKKqkUPWaog 1.5-3.5 s, 14.25-16.0 s,
//    24.6-26.3 s; XYLb2kOevWg 11.0-12.0 s.
// Rendered inside a <Sequence> that starts at shot.start, so the frame here is shot-local.

export const Shot: React.FC<{ shot: ShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const local = frame / fps;
  const t = shot.start + local;
  const len = Math.max(0.001, shot.end - shot.start);
  const [z0, z1] = shot.zoom ?? [1.0, 1.1];
  const zoom = (z0 + (z1 - z0) * easeInOutSine(local / len)) * punchScale(shot.punches, t);
  const [sx, sy] = shakeOffset(shot.shake, t, frame);
  const anchor = shot.anchor ?? [0.5, 0.5];
  const origin = `${anchor[0] * 100}% ${anchor[1] * 100}%`;

  const picture = (
    <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: origin }}>
      <Picture media={shot.media} anchor={anchor} />
    </AbsoluteFill>
  );

  let framed: React.ReactNode;
  if ((shot.layout ?? 'cover') === 'cover') {
    framed = picture;
  } else {
    const bandH = (shot.bandHeight ?? 0.6) * height;
    framed = (
      <AbsoluteFill style={{ backgroundColor: '#000' }}>
        <AbsoluteFill style={{ transform: `scale(${1.15 * zoom})`, filter: 'blur(26px) brightness(0.42) saturate(1.1)' }}>
          <Picture media={shot.media} anchor={anchor} />
        </AbsoluteFill>
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: (height - bandH) / 2,
            height: bandH,
            overflow: 'hidden',
            boxShadow: '0 0 40px rgba(0,0,0,0.6)',
          }}
        >
          {picture}
        </div>
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill style={{ overflow: 'hidden', backgroundColor: '#000' }}>
      <AbsoluteFill
        style={{
          filter: shot.blur ? `blur(${shot.blur}px)` : undefined,
          transform: sx || sy ? `translate(${sx}px, ${sy}px) scale(1.04)` : undefined,
        }}
      >
        <GlitchWrap glitch={shot.glitch} t={t}>
          <GradeWrap grades={shot.grades} t={t} shotStart={shot.start} shotEnd={shot.end}>
            {framed}
          </GradeWrap>
        </GlitchWrap>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
