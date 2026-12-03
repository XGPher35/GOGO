import React, {useState} from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {loadFont} from '@remotion/fonts';
import type {Layer, Plan} from './types';
import {LayerView} from './components/LayerView';
import {StripView} from './components/StripView';
import {Captions} from './components/Captions';
import {accentsAt} from './lib/anim';

export const SCHEMA_VERSION = 'fermi-plan/1';

const loadedFonts = new Set<string>();
const useFonts = (plan: Plan) => {
  useState(() => {
    for (const ft of plan.captions.fonts) {
      const key = `${ft.family}|${ft.src}|${ft.weight}|${ft.style}`;
      if (loadedFonts.has(key)) continue;
      loadedFonts.add(key);
      loadFont({family: ft.family, url: staticFile(ft.src), weight: ft.weight, style: ft.style});
    }
    return true;
  });
};

const layerEnd = (L: Layer) => Math.max(L.to, L.exit.type === 'cut' ? L.to : L.exit.start + L.exit.frames);

// thumbnail.frames = 0 (custom thumbnail uploaded instead, creator 2026-12-03): render nothing; a 0-frame Sequence throws.
const Thumbnail: React.FC<{plan: Plan}> = ({plan}) => plan.thumbnail.toFrame <= plan.thumbnail.fromFrame ? null : (
  <Sequence name="thumbnail" from={plan.thumbnail.fromFrame}
    durationInFrames={plan.thumbnail.toFrame - plan.thumbnail.fromFrame} style={{zIndex: 40}}>
    <AbsoluteFill style={{backgroundColor: 'black', overflow: 'hidden'}}>
      <Img src={staticFile(plan.thumbnail.src)} style={{width: plan.width, height: plan.height,
        objectFit: 'cover', objectPosition: plan.thumbnail.objectPosition ?? '50% 50%'}} />
      {plan.thumbnail.text?.length ? (
        <div style={{position: 'absolute', top: plan.thumbnail.textCenterY ?? 1460,
          transform: 'translateY(-50%)', width: '100%', textAlign: 'center',
          fontFamily: 'Montserrat', fontWeight: 800, fontSize: plan.thumbnail.fontSize ?? 150,
          lineHeight: 1.12, color: '#FF0000', WebkitTextStroke: '32px #3C151C',
          paintOrder: 'stroke fill', letterSpacing: 0}}>
          {plan.thumbnail.text.map((line, i) => <div key={i}>{line}</div>)}
        </div>
      ) : null}
    </AbsoluteFill>
  </Sequence>
);

// Everything visual runs on the SOURCE clock (frames of the 1.0x edit). The parent
// <Sequence playbackRate={plan.speed}> advances this clock; no Freeze anywhere.
const SourceVisuals: React.FC<{plan: Plan}> = ({plan}) => {
  const f = useCurrentFrame();
  const acc = accentsAt(plan.accents, f);
  const layers = plan.beats
    .flatMap((b) => b.layers)
    .map((L, i) => ({L, i}))
    .sort((a, b) => a.L.z - b.L.z || a.L.from - b.L.from || a.i - b.i)
    .map((x) => x.L);
  const credit = plan.creditLines.find((c) => f >= c.from && f < c.to);
  return (
    <AbsoluteFill style={{backgroundColor: 'black', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `translate(${acc.x}px, ${acc.y}px) scale(${acc.scale})`, transformOrigin: '50% 50%'}}>
        {layers.map((L) => (
          <Sequence key={L.id} name={L.id} from={L.from} durationInFrames={layerEnd(L) - L.from} style={{zIndex: L.z}}>
            <LayerView layer={L} />
          </Sequence>
        ))}
      </AbsoluteFill>
      {plan.strips.map((s) => (
        <Sequence key={s.id} name={s.id} from={s.from} durationInFrames={s.to - s.from} style={{zIndex: 20}}>
          <StripView strip={s} />
        </Sequence>
      ))}
      {acc.overlays.map((o, i) => (
        <AbsoluteFill key={i} style={{backgroundColor: o.color, opacity: o.opacity, zIndex: 25}} />
      ))}
      {credit ? (
        <div
          style={{
            position: 'absolute',
            bottom: 80,
            width: plan.width,
            textAlign: 'center',
            fontFamily: 'Montserrat',
            fontWeight: 800,
            fontSize: 20,
            color: 'white',
            textShadow: '2px 2px black',
            zIndex: 28,
          }}
        >
          {credit.text}
        </div>
      ) : null}
      <Captions data={plan.captions} />
      {plan.thumbnail.clock !== 'output' ? <Thumbnail plan={plan} /> : null}
    </AbsoluteFill>
  );
};

export const FermiPlan: React.FC<Plan> = (plan) => {
  if (plan.schemaVersion !== SCHEMA_VERSION) {
    throw new Error(`Plan schemaVersion ${plan.schemaVersion} != ${SCHEMA_VERSION}`);
  }
  useFonts(plan);
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <Sequence name="source-clock" playbackRate={plan.speed} durationInFrames={plan.sourceFrames} layout="none">
        <SourceVisuals plan={plan} />
      </Sequence>
      {/* Audio stays OUTSIDE the sped clock, at 1x: the speed change is already baked into the file. */}
      {plan.audio.src ? <Audio src={staticFile(plan.audio.src)} volume={plan.audio.volume} /> : null}
      {plan.thumbnail.clock === 'output' ? <Thumbnail plan={plan} /> : null}
    </AbsoluteFill>
  );
};
