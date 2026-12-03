# Plan schema `fermi-plan/1`

A plan is the renderer's only input besides media. TypeScript mirror: `renderer/src/types.ts`.
Produced by `renderer/tools/compile_plan.py` from `plans/<slug>/brief.json` + `renderer/recipes/<family>.json`.

**Clocks.** Every frame number is on the **source clock** (the 1.0x edit), unless noted otherwise.
The renderer plays all visuals inside `<Sequence playbackRate={speed}>`. The output duration is
`outputFrames = ceil(sourceFrames / speed)`, and output second = source frame / speed / fps.
Audio plays at 1x outside that clock. Never use `<Freeze>` on the sped clock.

## Top level
| field | meaning |
|---|---|
| schemaVersion | `fermi-plan/1` (the renderer refuses any other value) |
| slug, styleFamily | e.g. `kq`, `dfdaily` |
| fps, width, height | 30, 1080, 1920 |
| sourceFrames, speed, outputFrames | 824, 1.05, 785 (calculateMetadata recomputes and asserts this) |
| publicDir | media root; passed as `--public-dir` (read-only, never copied by us) |
| audio | `{src, speedBaked, volume, notes}`; src is relative to publicDir and played unchanged at 1x |
| wordTimings | `{src, count, clock}` |
| thumbnail | `{src, fromFrame, toFrame}`: a full-frame image on top of everything |
| beats[] | see below |
| captions | `{source, style, pop:{scale,decay}, fonts[], words[]}` |
| strips[] | source/quote strips |
| accents[] | flash / pulse / shake, each on a baked SFX peak |
| creditLines[] | `{from, to, text}`: small credit text at the bottom |
| provenance | `{compiler, recipe, brief, inputs:[{path, sha256}]}` |
| checks | compiler-side rule results (entrance sequence, zooms, holds, SFX carriers, ...) |

## Beat
`{id, role, wordStart, wordEnd (inclusive), text, from, to, hook, layers[]}`.
`role` is one of author | question | subject | proof | comparison | contradiction | reaction | reveal | payoff.
`hook` = the beat's first word uses the intro caption style.

## Layer
| field | meaning |
|---|---|
| id, z, track | track: `base` (full-screen clip/image), `backdrop` (blurred copy behind a hero), `hero` (large insert) |
| from, to | hold on the source clock; the exit may run past `to` |
| asset | `{id, src, kind video\|image, mediaW, mediaH, clipIn (s), rate, durationS, credit, illustrative}` |
| layout | `{fit cover\|hero\|card, heroWidthFrac, anchorX, anchorY, crop [x0,y0,x1,y1]\|null, rotate, shadow}`. cover: anchor = focus point in the media. hero: anchor = centre on the canvas |
| entrance | `{type, frames, direction, sfxPeak}`. Types: cut, fade, pop-in, whip-pan, rise, grow, pop, punch-in, zoom-blur, push, tilt-in, drop, scale-reveal |
| motion | sustained over the hold: `{scaleFrom, scaleTo, panX, panY, ease}` |
| exit | `{type cut\|fade\|push\|whip-pan\|zoom-blur\|shrink, frames, start (absolute), direction}` |
| bg | `[{from, to, blur, dim, ramp, reason}]`: blur/dim windows; never overlapping on one layer |

## Captions
`words[] = {i, text, from, to, style intro|body, color yellow|red|white, pop}`. One word at a time.
`style` is KQ's captionStyle plus `body.highlight` (yellow). `pop` = loaded word (red intro or yellow highlight).

## Strip
`{id, kind source|quote, beatId, from, to, heading, text, credit, highlightWords[], x, y, width, enterFrames, exitFrames}`.
Highlight words are drawn on a yellow marker.

## Accent
`{id, frame, kind flash|pulse|shake, frames, intensity, color, scaleBump, sfx:{index, name, peakFrame, peakSource, event}}`.
`frame` always equals a baked SFX peak (`edit.json audio.sfx[].peakFrame`, or `frame` + the stem's peak offset when no peakFrame is recorded).
