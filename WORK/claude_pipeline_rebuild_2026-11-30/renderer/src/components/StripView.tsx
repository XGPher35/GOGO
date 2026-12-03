import React from 'react';
import {useCurrentFrame} from 'remotion';
import type {Strip} from '../types';
import {clamp01, easeOutCubic} from '../lib/anim';

const norm = (s: string) => s.toLowerCase().replace(/[’‘]/g, "'").replace(/[^a-z0-9']/g, '');

// Text with highlight words drawn on a yellow marker (contiguous words share one marker).
const Highlighted: React.FC<{text: string; words: string[]}> = ({text, words}) => {
  const keys = new Set(words.map(norm));
  const tokens = text.split(/(\s+)/);
  const hl = tokens.map((t) => !/^\s+$/.test(t) && keys.has(norm(t)));
  return (
    <>
      {tokens.map((t, i) => {
        const space = /^\s+$/.test(t);
        const on = space ? hl[i - 1] && hl[i + 1] : hl[i];
        return on ? (
          <span key={i} style={{background: '#FFE500', boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone'}}>
            {t}
          </span>
        ) : (
          <span key={i}>{t}</span>
        );
      })}
    </>
  );
};

// Source/quote strip, rendered inside <Sequence from={strip.from}>.
// 'source' = KQ QuoteOverlay text card (heading / text / credit, yellow rule).
// 'quote'  = KQ gen_card look: large bold quote, highlight words on yellow, grey credit.
export const StripView: React.FC<{strip: Strip}> = ({strip: o}) => {
  const local = useCurrentFrame();
  const f = local + o.from;
  const enter = easeOutCubic((local + 1) / Math.max(1, o.enterFrames));
  const exitStart = o.to - o.exitFrames;
  const out = o.exitFrames > 0 && f > exitStart ? clamp01(1 - (f - exitStart) / o.exitFrames) : 1;
  const common: React.CSSProperties = {
    position: 'absolute',
    left: o.x,
    top: o.y,
    width: o.width,
    opacity: clamp01((local + 1) / Math.max(1, o.enterFrames)) * out,
    transform: `translateY(${32 * (1 - enter)}px) scale(${0.94 + 0.06 * enter})`,
    transformOrigin: 'center top',
    background: '#fff',
    color: '#101010',
    fontFamily: 'Montserrat',
    boxSizing: 'border-box',
    zIndex: 20,
  };
  if (o.kind === 'subtitle') {
    // DF Daily look: plain sans text on a dark translucent bar, tilted with its card; no card chrome.
    return (
      <div style={{...common, background: 'rgba(22,22,22,0.82)', color: '#fff', padding: '10px 20px 12px',
        fontFamily: '"Liberation Sans", "DejaVu Sans", Arial, sans-serif', fontWeight: 400,
        fontSize: o.fontSize ?? 44, lineHeight: 1.25, width: 'auto', maxWidth: o.width,
        transform: `${common.transform} rotate(${o.rotate ?? 0}deg)`, transformOrigin: 'left top'}}>
        {o.text}
      </div>
    );
  }
  if (o.kind === 'source') {
    return (
      <div style={{...common, padding: '24px 28px', borderLeft: '10px solid #F0E400', boxShadow: '0 5px 16px #0008'}}>
        {o.heading ? <div style={{fontWeight: 800, fontSize: 25, marginBottom: 16, color: '#9e1724'}}>{o.heading}</div> : null}
        <div style={{fontWeight: 800, fontSize: 37, lineHeight: 1.23, whiteSpace: 'pre-line'}}>
          <Highlighted text={o.text} words={o.highlightWords} />
        </div>
        {o.credit ? <div style={{fontWeight: 800, fontSize: 21, lineHeight: 1.3, marginTop: 18, whiteSpace: 'pre-line'}}>{o.credit}</div> : null}
      </div>
    );
  }
  return (
    <div style={{...common, padding: '40px 52px 34px', borderRadius: 34, boxShadow: '0 10px 24px #000a'}}>
      {o.heading ? <div style={{fontWeight: 800, fontSize: 25, marginBottom: 14, color: '#9e1724'}}>{o.heading}</div> : null}
      <div style={{fontWeight: 800, fontSize: 50, lineHeight: 1.5}}>
        <Highlighted text={o.text} words={o.highlightWords} />
      </div>
      {o.credit ? <div style={{fontWeight: 800, fontSize: 25, marginTop: 18, color: '#777'}}>{o.credit}</div> : null}
    </div>
  );
};
