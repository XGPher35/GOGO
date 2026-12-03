import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import type {Captions as CaptionsData} from '../types';

// Generalised from KQ/src/components/Captions.tsx: one word at a time.
// intro = uppercase black italic (yellow / red); body = white bold with black outline,
// highlight words yellow. Loaded words (pop=true) get a scale pop that decays.
export const Captions: React.FC<{data: CaptionsData}> = ({data}) => {
  const frame = useCurrentFrame();
  const {width: W, height: H} = useVideoConfig();
  const style = data.style;
  const w = data.words.find((c) => frame >= c.from && frame < c.to);
  if (!w) return null;
  const intro = w.style === 'intro';
  const s = intro ? style.intro : style.body;
  const wordScale = style.wordScale?.[w.text] ?? 1;
  const fill = intro
    ? style.intro.colors[w.color as 'yellow' | 'red'] ?? style.intro.colors.yellow
    : w.color?.startsWith('#')
      ? w.color // per-word hex colour (brief captions.colorWords, creator 2026-12-03)
      : w.color === 'yellow'
      ? style.body.highlight
      : style.body.fill;
  const baseline = intro ? style.intro.baselineY : style.baselineY;
  const pop = w.pop ? 1 + data.pop.scale * Math.exp(-(frame - w.from) * data.pop.decay) : 1;
  const common: React.SVGProps<SVGTextElement> = {
    x: 0,
    y: 0,
    textAnchor: 'middle',
    fontFamily: s.font,
    fontWeight: s.weight,
    fontStyle: intro ? 'italic' : 'normal',
    fontSize: s.size * wordScale,
    letterSpacing: s.letterSpacing * wordScale,
  };
  return (
    <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, zIndex: 30}}>
      <g transform={`translate(${style.centerX} ${baseline}) scale(${(intro ? style.intro.scaleX : 1) * pop} ${pop})`}>
        <text {...common} fill="rgba(0,0,0,0.35)" stroke="rgba(0,0,0,0.35)" strokeWidth={s.stroke} strokeLinejoin="round" transform="translate(3 5)">
          {w.text}
        </text>
        <text {...common} fill="black" stroke="black" strokeWidth={s.stroke} strokeLinejoin="round">
          {w.text}
        </text>
        <text {...common} fill={fill}>
          {w.text}
        </text>
      </g>
    </svg>
  );
};
