# refstyle_editor: reference-style Shorts editor

A fresh editor built from two ShonenAman reference Shorts. It is separate from the plan-driven renderer
in `../claude_pipeline_rebuild_2026-11-30/renderer/`, which it does not use or change. There is one
Remotion composition, `RefStyle`, and every edit decision lives in an `edit.json`. The ten elements,
their reference timestamps and what is still missing are listed in [ELEMENTS.md](ELEMENTS.md).

## Sample
`samples/sanji_quadruplets/` re-edits the first 21.4 s of a local One Piece production (voice, clips,
stills), because no JoJo media is on this machine. `build.py` pins every cut, card, grade, effect and
SFX to a word in the voice alignment, so a re-timed voice only needs a rerun.

```bash
cd WORK/refstyle_editor
./tools/prep_sample.sh                                  # copy stand-in media, font, SFX, music into public/
python3 samples/sanji_quadruplets/build.py              # -> samples/sanji_quadruplets/edit.json
./node_modules/.bin/tsc --noEmit
./tools/render.sh samples/sanji_quadruplets/edit.json renders/sample_raw.mp4          # ~45 s
./tools/finish.sh renders/sample_raw.mp4 renders/sanji_quadruplets_refstyle_v1.mp4    # loudnorm -14 LUFS
./tools/sheet.sh renders/sanji_quadruplets_refstyle_v1.mp4 renders/sheet.png 3 11     # review sheet
```
Partial checks: `render.sh ... --frames=36-134` (a range) or `render.sh ... out.png --still=40`.
Run renders one at a time: each one starts its own headless Chrome.

## Layout
- `src/types.ts`: the `edit.json` schema. Times are seconds on the output clock; positions are
  fractions of 1080×1920.
- `src/RefStyle.tsx`: layer order, from bottom to top: shots, overlays (in array order), flashes,
  captions, then sound.
- `src/elements/`: one file per element (E1 `Captions`, E2 `Shot`/`Picture`, E3 `Card`, E4 `Grade`,
  E5 `TiltCard`, E6 `Pointer`, E7 `QuoteStrip`, E8 `Sticker`, E9 `Fx`, E10 `SoundTrack`).
- `src/lib/anim.ts`: easing and the measured caption pop envelope. `src/lib/fonts.ts`: font loading.

## Machine-specific dependencies
- `node_modules/` holds per-entry symlinks into `/mnt/windows/coding/codex/remotion-pilot-20261117/node_modules`
  (Remotion 4.0.540 with its headless Chrome). Recreate them with:
  `for e in $(ls -A $P); do ln -sfn "$P/$e" node_modules/"$e"; done`.
- `tools/prep_sample.sh` reads from `one-piece-shorts-system/work/dfdaily-sanji-quadruplets-20261202`,
  `asset-library` and `capcut/references/fonts`. Override them with `OP_WORK`, `ASSETS` and `FONTS`.
- `public/`, `renders/` and `node_modules/` are gitignored by the repository root.
