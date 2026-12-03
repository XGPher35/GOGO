import React from 'react';
import {CalculateMetadataFunction, Composition} from 'remotion';
import {FermiPlan, SCHEMA_VERSION} from './FermiPlan';
import type {Plan} from './types';

// Placeholder props so the Studio opens without a plan. Renders always pass --props=<plan.json>.
const emptyPlan: Plan = {
  schemaVersion: SCHEMA_VERSION,
  slug: 'empty',
  styleFamily: 'none',
  fps: 30,
  width: 1080,
  height: 1920,
  sourceFrames: 30,
  speed: 1,
  outputFrames: 30,
  publicDir: '',
  audio: {src: '', speedBaked: false, volume: 1, notes: ''},
  wordTimings: {src: '', count: 0, clock: 'source'},
  thumbnail: {src: '', fromFrame: 30, toFrame: 30},
  beats: [],
  captions: {
    source: '',
    style: {
      baselineY: 993,
      centerX: 540,
      body: {font: 'Montserrat', weight: 800, size: 88, letterSpacing: 8, stroke: 12, fill: '#FFFFFF', highlight: '#FFD600'},
      intro: {font: 'Montserrat', weight: 900, italic: true, size: 118, scaleX: 0.84, letterSpacing: 0, stroke: 16, baselineY: 990, colors: {yellow: '#F0E400', red: '#EC1C1C'}},
    },
    pop: {scale: 0, decay: 1},
    fonts: [],
    words: [],
  },
  strips: [],
  accents: [],
  creditLines: [],
  provenance: {compiler: '', recipe: '', brief: '', inputs: []},
  checks: {},
};

// Output duration = ceil(sourceFrames / speed). For KQ: ceil(824 / 1.05) = 785.
const calculateMetadata: CalculateMetadataFunction<Plan> = ({props}) => {
  const durationInFrames = Math.ceil(props.sourceFrames / props.speed - 1e-9);
  if (props.outputFrames !== durationInFrames) {
    throw new Error(`plan.outputFrames ${props.outputFrames} != ceil(sourceFrames/speed) ${durationInFrames}`);
  }
  return {durationInFrames, fps: props.fps, width: props.width, height: props.height};
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="FermiPlan"
    component={FermiPlan}
    durationInFrames={30}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={emptyPlan}
    calculateMetadata={calculateMetadata}
  />
);
