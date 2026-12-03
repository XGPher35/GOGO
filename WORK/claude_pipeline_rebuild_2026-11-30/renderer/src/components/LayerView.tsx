import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Layer} from '../types';
import {combineFx, entranceFx, exitFx, motionAt, treatmentAt} from '../lib/anim';

// One plan layer (image or video), rendered inside a <Sequence from={layer.from}>.
// Geometry: 'cover' fills the canvas around a media focus point; 'hero'/'card' is a
// large centred insert of width heroWidthFrac * canvas width. Motion, entrance, exit and
// background treatment all come from the plan; nothing here is per-video.
export const LayerView: React.FC<{layer: Layer}> = ({layer}) => {
  const local = useCurrentFrame();
  const {width: W, height: H, fps} = useVideoConfig();
  const f = local + layer.from;
  const a = layer.asset;
  const L = layer.layout;
  const [cx0, cy0, cx1, cy1] = L.crop ?? [0, 0, a.mediaW, a.mediaH];
  const cw = cx1 - cx0;
  const ch = cy1 - cy0;
  // Hold the sustained motion at its end value during an exit that runs past `to`.
  const m = motionAt(layer.motion, layer, Math.min(f, layer.to - 1));

  let s: number;
  let left: number;
  let top: number;
  let originX: number;
  let originY: number;
  if (L.fit === 'cover') {
    s = Math.max(W / cw, H / ch) * m.scale;
    const dw = cw * s;
    const dh = ch * s;
    left = Math.min(0, Math.max(W - dw, W / 2 - L.anchorX * dw + m.panX));
    top = Math.min(0, Math.max(H - dh, H / 2 - L.anchorY * dh + m.panY));
    originX = W / 2;
    originY = H / 2;
  } else {
    const width = L.heroWidthFrac * W * m.scale;
    s = width / cw;
    const cx = L.anchorX * W + m.panX;
    const cy = L.anchorY * H + m.panY;
    left = cx - (cw * s) / 2;
    top = cy - (ch * s) / 2;
    originX = cx;
    originY = cy;
  }

  const fx = combineFx(entranceFx(layer.entrance, local, W, H), exitFx(layer.exit, f, W, H));
  const tr = treatmentAt(layer.bg, f);
  const mediaFilter = [tr.blur > 0.05 ? `blur(${tr.blur}px)` : '', tr.dim > 0.005 ? `brightness(${1 - tr.dim})` : '']
    .filter(Boolean)
    .join(' ');
  const mediaStyle: React.CSSProperties = {
    position: 'absolute',
    left: -cx0 * s,
    top: -cy0 * s,
    width: a.mediaW * s,
    height: a.mediaH * s,
    maxWidth: 'none',
  };
  const media =
    a.kind === 'video' ? (
      <OffthreadVideo
        src={staticFile(a.src)}
        muted
        trimBefore={Math.round(a.clipIn * fps)}
        playbackRate={a.rate}
        style={{...mediaStyle, objectFit: 'fill'}}
      />
    ) : (
      <Img src={staticFile(a.src)} style={mediaStyle} />
    );

  const wrapperFilter = [
    fx.blur > 0.05 ? `blur(${fx.blur}px)` : '',
    Math.abs(fx.brightness - 1) > 0.005 ? `brightness(${fx.brightness})` : '',
    L.shadow ? 'drop-shadow(6px 12px 14px rgba(0,0,0,0.6))' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <AbsoluteFill
      style={{
        zIndex: layer.z,
        opacity: fx.opacity,
        transformOrigin: `${originX}px ${originY}px`,
        transform: `translate(${fx.x}px, ${fx.y}px) scale(${fx.scale}) rotate(${fx.rotate + L.rotate}deg)`,
        filter: wrapperFilter || undefined,
      }}
    >
      <div
        style={{
          position: 'absolute',
          left,
          top,
          width: cw * s,
          height: ch * s,
          overflow: 'hidden',
          filter: mediaFilter || undefined,
        }}
      >
        {media}
      </div>
    </AbsoluteFill>
  );
};
