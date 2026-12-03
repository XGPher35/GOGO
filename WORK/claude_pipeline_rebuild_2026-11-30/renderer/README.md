# FermiPlan renderer (plan-driven Remotion)

One generic composition, `FermiPlan`. Every visual decision comes from `plans/<slug>/plan.json`
(schema: `../plans/SCHEMA.md`, types: `src/types.ts`). Remotion 4.0.545, React 19.

## Layout
- `src/FermiPlan.tsx`: the source clock is `<Sequence playbackRate={plan.speed}>` (no Freeze anywhere). Audio sits outside it at 1x. Layers, strips, accents, credit, captions and thumbnail all render from the plan.
- `src/components/LayerView.tsx`: cover/hero geometry, entrance/exit, sustained zoom/pan, blur/dim.
- `src/components/Captions.tsx`, `StripView.tsx`: generalised from KQ (Captions.tsx, QuoteOverlay, gen_card look).
- `src/lib/anim.ts`: entrance/exit/motion/treatment/accent maths. Generalises KQ's MotionFrame and popScale.
- `recipes/dfdaily.json`: role → entrance/motion/exit/bg/accent, plus the variation and editorial rules (DRAFT, report-derived).
- `tools/compile_plan.py`: brief + recipe → deterministic plan.json, with input sha256s. It fails when a rule cannot be met.
- `tools/render.mjs`: reads the plan and runs `remotion render|still` with `--props`, `--public-dir=plan.publicDir` and `--bundle-cache=false`.
- `tools/contact_sheet.py`, `tools/beats_table.py`, `tools/luma_guard.py`: review packet helpers.
- `node_modules/`: a real directory of **per-entry symlinks** into `remotion_johnny_gyro/node_modules`. Do not replace it with one directory symlink: Remotion resolves its webpack cache under `<project>/node_modules/.cache`, which would then land in, and be cleared from, the shared install.

## Commands
```bash
W='/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30'; cd "$W/renderer"
PY=/home/arjit/.venvs/jjfad/bin/python
$PY tools/compile_plan.py "$W/plans/kq/brief.json"              # -> plans/kq/plan.json (prints sha256)
./node_modules/.bin/tsc --noEmit
export TMPDIR="$W/.tmp"                                          # /tmp has only ~300 MB free
node tools/render.mjs "$W/plans/kq/plan.json" "$W/renders/kq_full_v1.mp4" --concurrency=2
node tools/render.mjs "$W/plans/kq/plan.json" "$W/renders/x.mp4" --frames=0-359    # calibration
node tools/render.mjs "$W/plans/kq/plan.json" "$W/review/x.png" --still=783        # single frame
$PY tools/contact_sheet.py <mp4> <out_prefix> --start 0 --end 26 --step 0.25
$PY tools/beats_table.py <plan.json> <out.md> [--until-output-frame N]
$PY tools/luma_guard.py <plan.json> <mp4> <out.json>
```

## Editorial rules enforced by the compiler (see recipes/dfdaily.json `variation.rules`)
Moving clips use cover. Hero inserts are ≥0.85 of the canvas width. Every layer has ≥8% zoom, and hook images ≥38%.
There are no consecutive identical entrances and ≥4 distinct types. Frame 0 shows the subject (pop-in).
Hero inserts are held ≥0.9 s on the output clock (end extension, then cue-word-bounded start; shortfalls are reported).
Quote focus stays within its own beat and is capped at 1.9 s. No stacked blur/dim. Flashes are budgeted.
Accents land only on baked SFX peaks. Woosh cuts get moving transitions. Base motion varies (push-in / pull-out / pan).

## Known limits
- The recipes are report-derived, not measured (Phase C).
- Burnt-in text in source clips is not detected automatically. Fix it per asset with `brief.assetFraming` (KQ) or a layer `crop` (compile_simple).

## Fresh-script videos (compile_simple.py): production rules from KQ + Jotaro/Kakyoin (2026-11-30)
Worked example: `plans/jotaro_kakyoin/` (brief.json, trim_and_mix.py, HANDOFF_jotaro_kakyoin.md).

**Audio / timing (the errors we hit)**
1. **Never cut audio at whisper word times.** Whisper's start/end times are estimates. "friends" ended at 34.50 s per whisper but was audible until 34.70 s, so a zero-pause cut clipped it. "So…" was marked ~0.3 s too long, which left silence before the thumbnail. Always snap cuts to real voice boundaries (10 ms RMS below −38 dB; −45 dB counts breaths as speech and leaves pauses uncut). See `voice_end`/`voice_start` in trim_and_mix.py.
2. Pause cap 0.2 s (house max_pause). The final pause before "So" is 0. Cut only inside silences, and remap word timings after trimming (`words_trimmed.json`).
3. The video ends at the real end of "So" + 30 ms, followed by **2 thumbnail frames on the OUTPUT clock** (so they don't collapse at 1.1x).
4. The creator's VO is never re-voiced or re-worded. Speed is baked into the mix (atempo, pitch-preserving); the visual clock follows `plan.speed` via `<Sequence playbackRate>`, never `<Freeze>`.
5. House mix: feel-the-funk bed starting at **1.95 s** (the creator confirmed; don't change it). Bed gain is set per brief (`musicGain`). `AUDIOS/awkward-moment.mp3` at 0 s on every video (creator wants it clearly audible, ~0.75). SFX: bamboo hit on the hook flash, pop / cha-ching on image cards and reveals, rotate the wooshes (`woosh_*`, `whoosh-wind`) on whip-pan/zoom-blur/push. Align the decoded SFX peak to the visual frame. No SFX in calm/emotional stretches. loudnorm I=−11.5, TP=−1.
6. Captions use whisper words with name fixes (`captionFixes`: Iraqi→Araki, Jodoro→Jotaro…).

**Visuals**
7. The creator prefers **full-screen moving clips**, even loosely related ones, over still images on blurred backgrounds. Keep stills for the key-word beats (topic, proof, reveal, payoff). Never ship an image-only cut.
8. **Bank clips can contain several shots, and their preview shows only one.** The bank timestamps are correct (verified: cut vs source ~48 dB PSNR), but scene detection (fps 12, scene>0.32) misses dissolves and flashes. Before using a clip, ALWAYS look at a frame strip (`ffmpeg -i clip.mp4 -vf "fps=5,scale=160:90,tile=Nx1" -frames:v 1 strip.png`) and set `clipIn` to the wanted shot (OP3 "Kakyoin" clip: Kakyoin at 1.8–2.8 s; "Jotaro chain": from ~1.2 s). Also check that the clip still has footage for the whole beat. `tools/clip_shot_audit.py` exists but is too noisy to trust (it flagged 387/400 clips; camera motion and the extra footage at clip ends trigger it). Use frame strips instead.
9. Frame all characters the line names. Check the cover crop of 16:9 images: 02.png framed Polnareff on a Jotaro/Kakyoin line. Use `anchorX`/`crop`.
10. Hook (ShonenAman Toriyama ref, `library/references/shonenaman/*_first5s.mp4`): dark/blurred author full-screen + topic card rising from the bottom and growing → 2–3-frame white flash on the key word → full-screen dramatic image with fast zoom → clip with a second card rising into the top half (keep cards clear of the source strip at y≈1030).
11. Thumbnail: proportional cover (never stretched) + red Montserrat ExtraBold title with dark outline (KQ/Jolyne style), e.g. "BEST / FRIENDS?".
12. Accuracy: on-screen quotes verbatim from quotes.csv. Written commentary is "Araki wrote", not "was asked".

**Review loop (cheap):** compile → render → one frame sheet at 2.5 fps (`fps=2.5,scale=180:320,tile=15x6`) + blackdetect/freezedetect + ebur128 + an RMS check of the last 1 s (no clipped final word, no trailing silence). The creator does the listening.

**Added 2026-11-30 (Iggy):** when speeding up a video, apply `atempo` to the **voice only**. Mix the music bed and SFX at natural speed on the output clock (SFX targets = source time ÷ speed). Stretching the whole mix makes the music sound warped. Only one sound at t=0 (awkward-moment): no pop on top of it. Hook card motion: `ease: 'easeOut', easeSpan: ~0.35` (fast grow, then settle), not a slow easeInOut.

**Thumbnail text (2026-11-30):** center the title at y≈1120 (of 1920), not 1460. YouTube home/shelf crops the 9:16 frame and overlays the title at the bottom, which hid text placed at 1460.
