// Plan schema (TypeScript mirror of plans/SCHEMA.md). The renderer takes every visual
// decision from a Plan object passed as input props (--props=plan.json).
// Frames are on the SOURCE (1.0x) clock unless a field says otherwise.

export type Role =
  | 'author'
  | 'question'
  | 'subject'
  | 'proof'
  | 'comparison'
  | 'contradiction'
  | 'reaction'
  | 'reveal'
  | 'payoff';

export type EntranceType =
  | 'cut'
  | 'fade'
  | 'pop-in'
  | 'whip-pan'
  | 'rise'
  | 'slide-up'
  | 'grow'
  | 'pop'
  | 'punch-in'
  | 'zoom-blur'
  | 'push'
  | 'tilt-in'
  | 'drop'
  | 'scale-reveal';

export type ExitType = 'cut' | 'fade' | 'push' | 'whip-pan' | 'zoom-blur' | 'shrink';
export type Direction = 'left' | 'right' | 'up' | 'down';

export type Asset = {
  id: string;
  src: string; // path relative to plan.publicDir (staticFile)
  kind: 'video' | 'image';
  mediaW: number;
  mediaH: number;
  clipIn: number; // seconds into the clip at the layer's first frame (video only)
  rate: number; // clip playback rate on the source clock (video only)
  durationS: number | null; // clip duration (video only)
  credit: string;
  illustrative: boolean;
};

export type Layout = {
  fit: 'cover' | 'hero' | 'card';
  heroWidthFrac: number; // hero/card width as a fraction of canvas width (at motion scale 1)
  anchorX: number; // cover: focus point in media (0..1). hero: centre on canvas (0..1)
  anchorY: number;
  crop: [number, number, number, number] | null; // media px [x0, y0, x1, y1]
  rotate: number; // resting rotation, degrees
  shadow: boolean;
};

export type Entrance = {
  type: EntranceType;
  frames: number;
  direction: Direction | null;
  sfxPeak: number | null; // baked SFX peak this entrance is synchronised to (source frame), if any
};

export type Exit = {
  type: ExitType;
  frames: number;
  start: number; // absolute source frame where the exit animation begins
  direction: Direction | null;
};

export type Motion = {
  scaleFrom: number;
  scaleTo: number;
  panX: number; // px over the hold
  panY: number;
  ease: 'linear' | 'easeInOut' | 'easeOut' | 'easeIn';
  easeSpan?: number; // easeOut only: fraction of the hold used by the ease
  holdFrames?: number; // motion waits this many frames before starting
};

export type Treatment = {
  from: number;
  to: number;
  blur: number; // px
  dim: number; // 0..1 (brightness = 1 - dim)
  ramp: number; // frames to ease in/out
  reason: string;
};

export type Layer = {
  id: string;
  z: number;
  track: 'base' | 'backdrop' | 'hero';
  from: number;
  to: number;
  asset: Asset;
  layout: Layout;
  entrance: Entrance;
  motion: Motion;
  exit: Exit;
  bg: Treatment[];
};

export type Beat = {
  id: string;
  role: Role;
  wordStart: number;
  wordEnd: number; // inclusive
  text: string;
  from: number;
  to: number;
  hook: boolean;
  layers: Layer[];
};

export type CaptionWord = {
  i: number;
  text: string;
  from: number;
  to: number;
  style: 'intro' | 'body';
  color: 'yellow' | 'red' | 'white' | string; // or a '#hex' (captions.colorWords)
  pop: boolean;
};

export type CaptionStyle = {
  wordScale?: Record<string, number>;
  baselineY: number;
  centerX: number;
  body: {font: string; weight: number; size: number; letterSpacing: number; stroke: number; fill: string; highlight: string};
  intro: {
    font: string;
    weight: number;
    italic: boolean;
    size: number;
    scaleX: number;
    letterSpacing: number;
    stroke: number;
    baselineY: number;
    colors: {yellow: string; red: string};
  };
};

export type FontSpec = {family: string; src: string; weight: string; style: 'normal' | 'italic'};

export type Captions = {
  source: string;
  style: CaptionStyle;
  pop: {scale: number; decay: number};
  fonts: FontSpec[];
  words: CaptionWord[];
};

export type Strip = {
  id: string;
  kind: 'source' | 'quote' | 'subtitle';
  rotate?: number; // degrees (subtitle bars tilt with their card)
  fontSize?: number;
  beatId: string;
  from: number;
  to: number;
  heading: string;
  text: string;
  credit: string;
  highlightWords: string[];
  x: number;
  y: number;
  width: number;
  enterFrames: number;
  exitFrames: number;
};

export type Accent = {
  id: string;
  frame: number; // source frame = baked SFX peak
  kind: 'flash' | 'pulse' | 'shake' | 'build';
  frames: number;
  intensity: number; // flash/pulse: peak overlay opacity; shake: px amplitude
  color: string;
  scaleBump: number; // pulse only: extra frame scale at the peak
  sfx: {index: number; name: string; peakFrame: number; peakSource: string; event: string};
};

export type CreditLine = {from: number; to: number; text: string};

export type Plan = {
  schemaVersion: string;
  slug: string;
  styleFamily: string;
  fps: number;
  width: number;
  height: number;
  sourceFrames: number;
  speed: number;
  outputFrames: number;
  publicDir: string;
  audio: {src: string; speedBaked: boolean; volume: number; notes: string};
  wordTimings: {src: string; count: number; clock: string};
  thumbnail: {src: string; fromFrame: number; toFrame: number; clock?: 'source' | 'output';
    text?: string[]; fontSize?: number; textCenterY?: number; objectPosition?: string};
  beats: Beat[];
  captions: Captions;
  strips: Strip[];
  accents: Accent[];
  creditLines: CreditLine[];
  provenance: {compiler: string; recipe: string; brief: string; inputs: {path: string; sha256: string}[]};
  checks: Record<string, unknown>;
};
