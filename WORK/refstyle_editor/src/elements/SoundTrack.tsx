import React from 'react';
import { Audio, Sequence, interpolate, staticFile, useVideoConfig } from 'remotion';
import type { AudioSpec } from '../types';

// E10. Sound: voice from 0 s untouched, a quiet music bed that fades at the end, and one SFX per visual
// hit (pop on cards, whoosh on slides, glitch on glitches, impact on flashes). The builder shifts each SFX
// by its measured peak offset so the loud part lands on the visual frame, not the file start.

export const SoundTrack: React.FC<{ audio: AudioSpec; duration: number }> = ({ audio, duration }) => {
  const { fps } = useVideoConfig();
  const total = Math.round(duration * fps);
  const music = audio.music;
  return (
    <>
      {audio.voice ? <Audio src={staticFile(audio.voice.src)} volume={audio.voice.gain ?? 1} /> : null}
      {music ? (
        <Audio
          src={staticFile(music.src)}
          trimBefore={Math.round((music.offset ?? 0) * fps)}
          volume={(f) =>
            (music.gain ?? 0.12) *
            interpolate(f, [0, 6, total - Math.round((music.fadeOut ?? 0.6) * fps), total], [0, 1, 1, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            })
          }
        />
      ) : null}
      {(audio.sfx ?? []).map((s, i) => {
        const from = Math.round(s.at * fps);
        // A negative start (peak alignment near 0 s) trims the head of the file instead.
        return (
          <Sequence key={i} from={Math.max(0, from)} layout="none">
            <Audio src={staticFile(s.src)} volume={s.gain ?? 0.5} trimBefore={Math.max(0, -from)} />
          </Sequence>
        );
      })}
    </>
  );
};
