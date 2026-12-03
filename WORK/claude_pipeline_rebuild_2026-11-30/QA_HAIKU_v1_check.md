# v1 QA pass: run by a Haiku agent after Claude renders v1

Claude renders `renders/<slug>_v1.mp4` itself, then spawns ONE Haiku agent with the prompt below (filling in <slug>). Haiku checks it, makes only brief-level fixes, recompiles, and re-renders v2. Claude reviews only Haiku's report plus one frame sheet. Escalate to Claude/Opus only for renderer code changes.

## Prompt (copy, fill <slug>)
```
You are the QA editor for a 9:16 JoJo Short. W='/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30' (single-quote it).
Files: $W/renders/<slug>_v1.mp4, $W/plans/<slug>/brief.json, plan.json, words_trimmed.json, trim_and_mix.py.
Rules: read $W/renderer/README.md section "Fresh-script videos: production rules". Edit ONLY brief.json (and rerun trim_and_mix.py
only if audio settings change). Never edit renderer code, never change the VO wording/audio content, never touch quotes (they're verbatim).
Python: /home/arjit/.venvs/jjfad/bin/python. Compile: cd $W/renderer && $PY tools/compile_simple.py $W/plans/<slug>/brief.json
Render: node tools/render.mjs $W/plans/<slug>/plan.json $W/renders/<slug>_vN.mp4 --concurrency=2   (don't run Ollama at the same time)

CHECKS (do all, write results to $W/review/<slug>_qa.md):
1. Frame sheet: ffmpeg -i v1.mp4 -vf "fps=3,scale=150:267,drawtext=text='%{pts\:flt}':fontsize=16:fontcolor=yellow:x=3:y=3,tile=16x5" -frames:v 1 sheet.png ; look at it.
   For each beat in plan.json (beat.why says what must be visible): is the named subject actually in frame? (e.g. Iggy, not just legs)
   No burnt-in subtitles/watermarks/logos? Captions readable (not hidden by a card or quote strip)? Cards not covering faces needed for the line?
1b. FACE COVERAGE: for every beat with plan.json `beats[].shot.face == "required"` (older plans without `shot`: every beat whose `why` needs a character; also each `shot.cards[]` entry with face required), extract frames at 25/50/85% of the beat and label each FACE / PARTIAL / BODY / NONE.
   A beat fails if fewer than 2 of the 3 are FACE, or if the expression contradicts the line. Fix with clipIn/anchor, or report "needs a different clip".
2. Clips: for every video layer, the clip must not end/freeze before its beat ends (plan durationS - clipIn ≥ beat length).
3. ffprobe: 1080x1920, frames == plan.outputFrames, audio present.
4. blackdetect (d=0.1,pix_th=0.08) + freezedetect (n=0.003,d=0.5): list hits; a freeze inside a still image beat is OK.
5. ebur128 integrated ≈ -11.5 ±1 LUFS.
6. Audio start: only ONE sound in the first 0.5 s (awkward-moment) — check brief.sfx.
7. Ending: RMS of the last 1 s — final word not clipped, no silent gap before the 2 thumbnail frames.
8. Thumbnail: render --still at plan.thumbnail.fromFrame; title text centred ~y1120, not stretched, readable.
9. Credit line names every source actually quoted on screen.
FIX (brief.json only): anchorX/anchorY/crop to frame the subject; clipIn to skip a wrong shot; motion (keep ≥8% zoom);
entrance type (can't repeat the previous beat); card heroWidthFrac/anchorY to clear captions; thumbnail.textCenterY; creditLine.
Then recompile, render v2, re-run checks 1–8 on v2.
REPLY ≤200 words: v2 path + sha256, each issue found → fix made, anything you could NOT fix (needs Claude).
```
