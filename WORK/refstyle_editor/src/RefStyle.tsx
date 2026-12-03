import React from 'react';
import { AbsoluteFill, Sequence, useVideoConfig } from 'remotion';
import { Captions } from './elements/Captions';
import { Card } from './elements/Card';
import { ChannelFilters, Flash } from './elements/Fx';
import { Arrow, Spotlight } from './elements/Pointer';
import { QuoteStrip } from './elements/QuoteStrip';
import { Shot } from './elements/Shot';
import { SoundTrack } from './elements/SoundTrack';
import { Sticker } from './elements/Sticker';
import { TiltCard } from './elements/TiltCard';
import type { Edit, Overlay } from './types';

function OverlayView({ o }: { o: Overlay }) {
  switch (o.type) {
    case 'card':
      return <Card card={o} />;
    case 'tilt':
      return <TiltCard card={o} />;
    case 'spotlight':
      return <Spotlight spot={o} />;
    case 'arrow':
      return <Arrow arrow={o} />;
    case 'quote':
      return <QuoteStrip quote={o} />;
    case 'sticker':
      return <Sticker sticker={o} />;
    default:
      throw new Error(`overlay type not implemented yet: ${o.type}`);
  }
}

// Layer order (bottom -> top): shots, overlays in array order, flashes, captions.
export const RefStyle: React.FC<{ edit: Edit }> = ({ edit }) => {
  const { fps } = useVideoConfig();
  const font = edit.font ?? 'fonts/LuckiestGuy-Regular.ttf';
  const f = (s: number) => Math.round(s * fps);
  const span = (a: number, b: number) => Math.max(1, f(b) - f(a));
  const overlays = edit.overlays ?? [];
  return (
    <AbsoluteFill style={{ backgroundColor: '#000' }}>
      <ChannelFilters />
      {edit.shots.map((shot, i) => (
        <Sequence key={`shot${i}`} from={f(shot.start)} durationInFrames={span(shot.start, shot.end)} layout="none">
          <Shot shot={shot} />
        </Sequence>
      ))}
      {overlays.map((o, i) =>
        o.type === 'flash' ? null : (
          <Sequence key={`ov${i}`} from={f(o.start)} durationInFrames={span(o.start, o.end)} layout="none">
            <OverlayView o={o} />
          </Sequence>
        ),
      )}
      {overlays.map((o, i) => (o.type === 'flash' ? <Flash key={`fl${i}`} flash={o} /> : null))}
      {edit.captions ? <Captions spec={edit.captions} font={font} /> : null}
      {edit.audio ? <SoundTrack audio={edit.audio} duration={edit.duration} /> : null}
    </AbsoluteFill>
  );
};
