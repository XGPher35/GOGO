import React from 'react';
import { Img, OffthreadVideo, staticFile, useVideoConfig } from 'remotion';
import type { Media } from '../types';

// A still or a clip, cropped to its box with object-fit: cover around a focus point.
// Clips are muted: the voice, music and SFX tracks carry all sound.
export const Picture: React.FC<{
  media: Media;
  anchor?: [number, number];
  fit?: 'cover' | 'contain';
  style?: React.CSSProperties;
}> = ({ media, anchor = [0.5, 0.5], fit = 'cover', style }) => {
  const { fps } = useVideoConfig();
  const css: React.CSSProperties = {
    position: 'absolute',
    inset: 0,
    width: '100%',
    height: '100%',
    objectFit: fit,
    objectPosition: `${anchor[0] * 100}% ${anchor[1] * 100}%`,
    ...style,
  };
  if (media.kind === 'video') {
    return (
      <OffthreadVideo
        src={staticFile(media.src)}
        trimBefore={Math.round((media.clipIn ?? 0) * fps)}
        playbackRate={media.rate ?? 1}
        muted
        style={css}
      />
    );
  }
  return <Img src={staticFile(media.src)} style={css} />;
};
