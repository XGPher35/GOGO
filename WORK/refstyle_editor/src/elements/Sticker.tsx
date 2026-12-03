import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { popIn } from '../lib/anim';
import { CAPTION_FAMILY } from '../lib/fonts';
import type { StickerOverlay } from '../types';
import { Picture } from './Picture';

// E8. Reaction stickers: glyphs (or small images) that pop in one after another and keep bobbing.
// Refs: OKKqkUPWaog 19.75-20.8 s (yellow "? ? ?" around a confused panel), 9.25-10.5 s and 18.5-19.5 s
// (studio-logo sticker over the picture).

export const Sticker: React.FC<{ sticker: StickerOverlay }> = ({ sticker }) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill>
      {sticker.items.map((it, i) => {
        const lt = t - (it.delay ?? i * 0.08);
        if (lt < 0) return null;
        const size = it.size ?? 150;
        const s = popIn(lt, 0.2);
        const bobY = 12 * Math.sin(2 * Math.PI * 1.6 * lt + i * 1.7);
        const rot = (it.rot ?? 0) + 7 * Math.sin(2 * Math.PI * 1.1 * lt + i);
        const box: React.CSSProperties = {
          position: 'absolute',
          left: it.x * W,
          top: it.y * H + bobY,
          transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${s})`,
        };
        if (sticker.media) {
          return (
            <div key={i} style={{ ...box, width: size, height: size }}>
              <Picture media={sticker.media} fit="contain" />
            </div>
          );
        }
        const text: React.CSSProperties = { fontFamily: CAPTION_FAMILY, fontSize: size, lineHeight: 1 };
        return (
          <div key={i} style={box}>
            <div style={{ ...text, position: 'absolute', color: '#000', WebkitTextStroke: `${size * 0.2}px #000` }}>
              {sticker.glyph ?? '?'}
            </div>
            <div style={{ ...text, position: 'relative', color: sticker.color ?? '#F2FF0E' }}>{sticker.glyph ?? '?'}</div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
