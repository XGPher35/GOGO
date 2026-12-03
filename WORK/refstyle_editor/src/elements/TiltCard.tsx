import React from 'react';
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import type { TiltOverlay } from '../types';
import { Picture } from './Picture';

// E5. Tilted cards that slide in from a side, overshoot and settle, overlapping earlier cards so a
// collage builds up one card per cue word. Refs: XYLb2kOevWg 10.2-10.8 s (second Gyro card slides in
// tilted over the Zeppeli card); OKKqkUPWaog 24.6-26.3 s (tilted tweet card enters from the right).
// After settling the card keeps a slow drift so nothing on screen is ever frozen.

export const TiltCard: React.FC<{ card: TiltOverlay }> = ({ card }) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const t = frame / fps;
  const len = Math.max(0.001, card.end - card.start);
  const s = spring({ frame, fps, config: { damping: 11, stiffness: 190, mass: 0.6 } });

  const from = card.from ?? (card.x < 0.5 ? 'left' : 'right');
  const off = { left: [-0.9 * W, 0], right: [0.9 * W, 0], top: [0, -0.7 * H], bottom: [0, 0.7 * H] }[from];
  const spin = from === 'left' || from === 'bottom' ? -16 : 16;
  const x = card.x * W + off[0] * (1 - s);
  const y = card.y * H + off[1] * (1 - s);
  const rot = card.angle + spin * (1 - s);
  const drift = 1 + 0.045 * (t / len);
  const border = card.border ?? 0;

  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          left: x,
          top: y,
          width: card.width * W,
          transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${drift})`,
          border: border ? `${border}px solid #fff` : undefined,
          boxShadow: '0 18px 44px rgba(0,0,0,0.6)',
          overflow: 'hidden',
          aspectRatio: card.aspect ? String(card.aspect) : undefined,
          backgroundColor: '#111',
        }}
      >
        {card.aspect ? (
          <Picture media={card.media} anchor={card.anchor} />
        ) : (
          <Picture media={card.media} style={{ position: 'static', display: 'block', height: 'auto' }} />
        )}
      </div>
    </AbsoluteFill>
  );
};
