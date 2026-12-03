// edit.json schema. All times are seconds on the output clock; all positions are fractions of the
// 1080x1920 canvas (0..1) unless a field says px. Each element maps to one reference move; see ELEMENTS.md.

export type Media = {
  src: string; // path inside the public dir
  kind: 'image' | 'video';
  clipIn?: number; // video: source seconds to start from
  rate?: number; // video: playback rate (default 1)
};

// E4: mood grades, applied to a shot between from..to (default: the whole shot).
export type Grade =
  | { type: 'gray'; from?: number; to?: number; amount?: number }
  | { type: 'tint'; color: string; from?: number; to?: number; amount?: number }
  | { type: 'dim'; from?: number; to?: number; amount: number };

// E2: one full-frame picture. 'cover' fills the frame; 'band' puts the picture in a centre band over
// a blurred, darkened copy of itself.
export type Shot = {
  start: number;
  end: number;
  media: Media;
  layout?: 'cover' | 'band';
  zoom?: [number, number]; // push from -> to across the shot (multiplier of the fitted size)
  anchor?: [number, number]; // focus point in the source picture (0..1); crop and zoom centre on it
  bandHeight?: number; // band layout: band height as a fraction of the canvas height (default 0.6)
  grades?: Grade[];
  punches?: number[]; // E9: zoom punch at these times
  glitch?: number[]; // E9: RGB-split glitch starting at these times
  shake?: number[]; // E9: short camera shake starting at these times
  blur?: number; // px, whole shot
};

// E3: an image card that pops in at the centre (or rises from the bottom) and keeps growing.
export type CardOverlay = {
  type: 'card';
  start: number;
  end: number;
  media: Media;
  enter?: 'pop' | 'rise';
  width?: [number, number]; // settled width -> width at the end (fraction of canvas width)
  y?: number; // settled centre y
  dimBehind?: number; // 0..1 darkening of everything below the card
  border?: number; // px white border (default 0)
  aspect?: number; // crop the picture to this width/height (default: the picture's own shape)
  anchor?: [number, number]; // focus point for that crop
};

// E5: a tilted card that slides in from a side and settles with an overshoot.
export type TiltOverlay = {
  type: 'tilt';
  start: number;
  end: number;
  media: Media;
  x: number;
  y: number;
  width: number;
  angle: number; // settled rotation, degrees
  from?: 'left' | 'right' | 'top' | 'bottom';
  border?: number;
  aspect?: number;
  anchor?: [number, number];
};

// E6: darken everything except an ellipse around the subject.
export type SpotlightOverlay = {
  type: 'spotlight';
  start: number;
  end: number;
  cx: number;
  cy: number;
  rx: number; // ellipse radii, fractions of canvas width
  ry: number;
  darkness?: number; // 0..1 outside the ellipse (default 0.75)
};

// E6: a thick curved red arrow whose tip sits on the target and bobs toward it.
export type ArrowOverlay = {
  type: 'arrow';
  start: number;
  end: number;
  tx: number; // tip
  ty: number;
  angle: number; // direction the arrow comes FROM, degrees (0 = from the right, 90 = from below)
  length?: number; // px (default 260)
  color?: string;
  curl?: number; // -1..1 bend of the shaft (default 0.6)
};

// E7: a white source strip at the top with a highlighter sweep over one phrase.
export type QuoteOverlay = {
  type: 'quote';
  start: number;
  end: number;
  text: string;
  highlight?: string; // exact substring of text
  highlightAt?: number; // time the sweep starts (default start + 0.35)
  y?: number; // top edge (default 0.07)
  label?: string; // small grey source line under the text
};

// E8: bouncing glyph or image stickers (e.g. "? ? ?").
export type StickerOverlay = {
  type: 'sticker';
  start: number;
  end: number;
  glyph?: string;
  media?: Media;
  items: { x: number; y: number; size?: number; rot?: number; delay?: number }[];
  color?: string;
};

// E9: full-frame flash under the captions.
export type FlashOverlay = {
  type: 'flash';
  at: number;
  frames?: number; // default 4
  color?: string; // default white
};

export type Overlay =
  | CardOverlay
  | TiltOverlay
  | SpotlightOverlay
  | ArrowOverlay
  | QuoteOverlay
  | StickerOverlay
  | FlashOverlay;

// E1: one word on screen at a time.
export type Word = { text: string; start: number; end: number; emph?: boolean };

export type Captions = {
  words: Word[];
  y?: number; // settled glyph centre (default 0.49)
  size?: number; // px font size (default 122)
  color?: string; // default #F2FF0E
  maxWidth?: number; // px settled width cap (default 900)
};

// E10: voice at 0 s, optional music bed, SFX on visual events.
export type Sfx = { src: string; at: number; gain?: number };
export type AudioSpec = {
  voice?: { src: string; gain?: number };
  music?: { src: string; gain?: number; offset?: number; fadeOut?: number };
  sfx?: Sfx[];
};

export type Edit = {
  fps: number;
  width: number;
  height: number;
  duration: number;
  shots: Shot[];
  overlays?: Overlay[];
  captions?: Captions;
  audio?: AudioSpec;
  font?: string; // caption font file in the public dir
};
