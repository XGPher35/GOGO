import { useEffect, useState } from 'react';
import { continueRender, delayRender, staticFile } from 'remotion';

export const CAPTION_FAMILY = 'RefCaption';

const loaded = new Map<string, Promise<void>>();

function load(file: string): Promise<void> {
  if (!loaded.has(file)) {
    const face = new FontFace(CAPTION_FAMILY, `url('${staticFile(file)}')`);
    loaded.set(
      file,
      face.load().then((f) => {
        document.fonts.add(f);
      }),
    );
  }
  return loaded.get(file)!;
}

// Blocks the render until the caption font is in, so no frame is drawn in a fallback face.
export function useCaptionFont(file: string): boolean {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender(`font ${file}`));
  useEffect(() => {
    load(file)
      .then(() => {
        setReady(true);
        continueRender(handle);
      })
      .catch((e) => {
        throw new Error(`Caption font failed to load (${file}): ${e}`);
      });
  }, [file, handle]);
  return ready;
}

// Width of a word in the caption face, for the max-width cap.
let ctx: CanvasRenderingContext2D | null = null;
export function measure(text: string, sizePx: number): number {
  if (!ctx) ctx = document.createElement('canvas').getContext('2d');
  if (!ctx) return text.length * sizePx * 0.62;
  ctx.font = `${sizePx}px ${CAPTION_FAMILY}`;
  return ctx.measureText(text).width;
}
