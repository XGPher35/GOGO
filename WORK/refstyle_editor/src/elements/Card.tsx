import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { easeInQuad, easeOutCubic, popIn } from '../lib/anim';
import type { CardOverlay } from '../types';
import { Picture } from './Picture';

// E3. A picture card over a darkened backdrop that never stops moving:
//  - pop:  appears at ~30% size in the centre, elastic overshoot to its settled width, then keeps
//          growing until the cut. Refs: OKKqkUPWaog 0.25-0.75 s, 3.75-4.75 s, 16.25-17.25 s.
//  - rise: enters from the bottom (y ~87%) and decelerates into place in ~0.23 s, then grows with
//          acceleration. Refs: XYLb2kOevWg 2.0-2.5 s; measured on the ShonenAman Toriyama opening
//          (540 px at y 1677 -> 564 px at y 959 in 0.23 s -> 1008 px at 0.7 s).
// Cards cut out hard with the next beat, as in both references.

const RISE = 0.233;

export const Card: React.FC<{ card: CardOverlay }> = ({ card }) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const t = frame / fps;
  const len = Math.max(0.001, card.end - card.start);
  const [w0, w1] = card.width ?? [0.8, 0.92];
  const yT = (card.y ?? 0.47) * H;

  let w: number;
  let y: number;
  if ((card.enter ?? 'pop') === 'rise') {
    const k = easeOutCubic(t / RISE);
    y = 0.87 * H + (yT - 0.87 * H) * k;
    const grow = easeInQuad((t - RISE) / Math.max(0.001, len - RISE));
    w = (t < RISE ? w0 * (0.96 + 0.04 * k) : w0 + (w1 - w0) * grow) * W;
  } else {
    y = yT;
    w = popIn(t, 0.3) * (w0 + (w1 - w0) * (t / len)) * W;
  }

  const dim = (card.dimBehind ?? 0) * Math.min(1, t / 0.1);
  const isVideo = card.media.kind === 'video';
  const border = card.border ?? 0;

  return (
    <AbsoluteFill>
      {dim > 0 ? <AbsoluteFill style={{ backgroundColor: `rgba(0,0,0,${dim})` }} /> : null}
      <div
        style={{
          position: 'absolute',
          left: W / 2,
          top: y,
          width: w,
          transform: 'translate(-50%, -50%)',
          border: border ? `${border}px solid #fff` : undefined,
          boxShadow: '0 14px 40px rgba(0,0,0,0.55)',
          overflow: 'hidden',
          aspectRatio: card.aspect ? String(card.aspect) : isVideo ? '16 / 9' : undefined,
        }}
      >
        {isVideo || card.aspect ? (
          <Picture media={card.media} anchor={card.anchor} />
        ) : (
          <Picture media={card.media} style={{ position: 'static', display: 'block', height: 'auto' }} />
        )}
      </div>
    </AbsoluteFill>
  );
};
