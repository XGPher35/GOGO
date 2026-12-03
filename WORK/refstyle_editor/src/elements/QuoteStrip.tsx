import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { clamp, easeOutCubic } from '../lib/anim';
import type { QuoteOverlay } from '../types';

// E7. Source on screen: a plain white text strip at the top with a yellow highlighter sweeping over the
// exact phrase the voice is about. Ref: XYLb2kOevWg 6.5-9.3 s (wiki text, "square patches of facial
// hair lining his jaw" highlighted). Quote the source verbatim; the label says where it is from.

const SWEEP = 0.4;

export const QuoteStrip: React.FC<{ quote: QuoteOverlay }> = ({ quote }) => {
  const frame = useCurrentFrame();
  const { fps, width: W, height: H } = useVideoConfig();
  const t = frame / fps;
  const enter = easeOutCubic(t / 0.18);
  const at = (quote.highlightAt ?? quote.start + 0.35) - quote.start;
  const p = clamp((t - at) / SWEEP) * 100;

  const hl = quote.highlight ?? '';
  const i = hl ? quote.text.indexOf(hl) : -1;
  if (hl && i < 0) throw new Error(`highlight not in quote text: ${hl}`);
  const before = i >= 0 ? quote.text.slice(0, i) : quote.text;
  const after = i >= 0 ? quote.text.slice(i + hl.length) : '';

  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          left: 44,
          right: 44,
          top: (quote.y ?? 0.07) * H,
          transform: `translateY(${(1 - enter) * -60}px)`,
          opacity: enter,
          backgroundColor: '#fff',
          padding: '22px 30px 20px',
          boxShadow: '0 10px 30px rgba(0,0,0,0.45)',
          fontFamily: '"Noto Sans", "DejaVu Sans", Arial, sans-serif',
          color: '#111',
          maxWidth: W - 88,
        }}
      >
        <div style={{ fontSize: 40, lineHeight: 1.32, fontWeight: 500 }}>
          {before}
          {i >= 0 ? (
            <span
              style={{
                background: `linear-gradient(90deg, #FFE600 ${p}%, rgba(255,230,0,0) ${p}%)`,
                boxDecorationBreak: 'clone',
                WebkitBoxDecorationBreak: 'clone',
                padding: '0 4px',
              }}
            >
              {hl}
            </span>
          ) : null}
          {after}
        </div>
        {quote.label ? <div style={{ fontSize: 26, color: '#777', marginTop: 10 }}>{quote.label}</div> : null}
      </div>
    </AbsoluteFill>
  );
};
