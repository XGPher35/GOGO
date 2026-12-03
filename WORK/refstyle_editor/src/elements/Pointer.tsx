import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { popIn } from '../lib/anim';
import type { ArrowOverlay, SpotlightOverlay } from '../types';

// E6. "Look here" pair from the XYLb2kOevWg hook (0.25-1.75 s): the frame is darkened except an
// ellipse on the subject, and a thick curved red arrow points at it, bobbing toward the target.

export const Spotlight: React.FC<{ spot: SpotlightOverlay }> = ({ spot }) => {
  const { width: W, height: H } = useVideoConfig();
  const a = spot.darkness ?? 0.75; // full strength from its first frame: the hook frame must read
  const rx = spot.rx * W;
  const ry = spot.ry * W;
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse ${rx}px ${ry}px at ${spot.cx * W}px ${spot.cy * H}px,
          rgba(0,0,0,0) 0%, rgba(0,0,0,0) 58%, rgba(0,0,0,${a}) 100%)`,
      }}
    />
  );
};

export const Arrow: React.FC<{ arrow: ArrowOverlay }> = ({ arrow }) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const t = frame / fps;
  const L = arrow.length ?? 260;
  const curl = arrow.curl ?? 0.6;
  const color = arrow.color ?? '#E8141B';

  // Local frame: tip at the origin, arrow body toward +x (rotated afterwards to `angle`).
  const beta = (38 * curl * Math.PI) / 180; // head bends down by beta
  const u = [-Math.cos(beta), Math.sin(beta)]; // pointing direction of the head
  const hl = 96; // head length
  const hw = 74; // head half width
  const B = [-u[0] * hl, -u[1] * hl]; // head base centre
  const C = [B[0] - u[0] * L * 0.45, B[1] - u[1] * L * 0.45]; // control: shaft leaves the head along u
  const T = [L * 0.92, -curl * L * 0.85]; // tail: strong hook bend, as in the reference
  const n = [-u[1], u[0]];
  const head = `0,0 ${B[0] + n[0] * hw},${B[1] + n[1] * hw} ${B[0] - n[0] * hw},${B[1] - n[1] * hw}`;
  const shaft = `M ${T[0]} ${T[1]} Q ${C[0]} ${C[1]} ${B[0] + u[0] * 6} ${B[1] + u[1] * 6}`;

  const bob = 18 * (0.5 + 0.5 * Math.sin(2 * Math.PI * 2.4 * t - Math.PI / 2));
  const s = popIn(t, 0.2);
  const g = `translate(${arrow.tx * W} ${arrow.ty * H}) rotate(${arrow.angle}) translate(${bob} 0) scale(${s})`;

  return (
    <AbsoluteFill>
      <svg width={W} height={H} style={{ position: 'absolute', inset: 0, overflow: 'visible' }}>
        <g transform={g} strokeLinecap="round" strokeLinejoin="round">
          <path d={shaft} stroke="#000" strokeWidth={70} fill="none" opacity={0.85} />
          <polygon points={head} fill="#000" stroke="#000" strokeWidth={16} opacity={0.85} />
          <path d={shaft} stroke={color} strokeWidth={54} fill="none" />
          <polygon points={head} fill={color} stroke={color} strokeWidth={4} />
        </g>
      </svg>
    </AbsoluteFill>
  );
};
