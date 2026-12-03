import React from 'react';
import { Composition } from 'remotion';
import { RefStyle } from './RefStyle';
import type { Edit } from './types';

const placeholder: Edit = {
  fps: 30,
  width: 1080,
  height: 1920,
  duration: 2,
  shots: [],
  captions: { words: [{ text: 'sample', start: 0.1, end: 1.5 }] },
};

export const Root: React.FC = () => (
  <Composition
    id="RefStyle"
    component={RefStyle as unknown as React.FC<Record<string, unknown>>}
    defaultProps={{ edit: placeholder } as Record<string, unknown>}
    fps={30}
    width={1080}
    height={1920}
    durationInFrames={60}
    calculateMetadata={({ props }) => {
      const edit = (props as unknown as { edit: Edit }).edit;
      return {
        fps: edit.fps,
        width: edit.width,
        height: edit.height,
        durationInFrames: Math.ceil(edit.duration * edit.fps),
      };
    }}
  />
);
