# Build a new Short: the playbook (any agent can follow this)

W='/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30' (always single-quote it; the `$` is literal). PY=/home/arjit/.venvs/jjfad/bin/python
Style: DF Daily "Killer mask" format, the channel standard since 2026-12-01. Worked examples: `plans/bucciarati_dfstyle/` (creator VO) and `plans/diavolo_punishment/` (AI VO). Read each one's HANDOFF.md history, because every line in it is a mistake you don't need to repeat.
Who does what: `RULEBOOK_who_does_what.md`. Use Haiku agents for menial checks and Claude only for new renderer features.
**Write only inside $W.** **Don't render.** Give the creator the render command and wait for him to say it's done.

| # | Step | Command / file | Check before moving on |
|---|---|---|---|
| 0 | Competition check (UNVALIDATED: backtest on Giorno Nov 26 pending) | `COMPETE_CHECK.md`: `python3 tools/compete_check.py --out plans/<slug>/compete_check.md --q … --q … --q …`, then a Haiku agent gives 🟢/🟠/🔴 (creator rule 2026-12-03) | 🔴 = change the angle; 🟠 = post within 48 h or wait |
| 0b | Idea score | `IDEA_SCORE.md`: gates + 8 weighted factors (max 24); build at ≥16 | write the score into plans/<slug>/script_v1.md |
| 1 | Pick an idea | creator picks; ideas in `WORK/research/*ideas*`, `scripts_*/SCRIPTS.md` | not in `catalog/uploads.csv` titles; quote exists in `library/text/quotes.csv` |
| 2 | Scaffold | `$W/tools/new_video.sh <slug>` | creates plans/<slug>/ (brief from `templates/brief_dfstyle.json`, script template, fonts) |
| 3 | Script | **READ `SCRIPT_RULEBOOK.md` FIRST (12-03 night: joke = the answer, no recaps/publication names, 10-box checklist, new scripts build at ≥8/10; the "Araki trait" hook option + no-date-flag are PENDING the creator, the template below still wins).** **MANDATORY template (memory feedback-script-format-iggy; worked example plans/iggy_remake/script_v1.md): 1 "When Araki was asked/wrote about X, his answer wasn't what Y fans want to hear" (correct verb) · 2 a concrete detail, never a recap · 3 Araki's verbatim spicy line · 4 escalation · 5 "And the craziest part?" + new evidence/quote with its date · 6 a punchline/payoff ending (no "So," since 12-03).** Fill `script_v1.md` + `script_text.txt` | 110–125 words (≤120 for TTS); ends "So,"; "asked" only for a real question; quote bars verbatim; claim ledger filled; Araki's hedges kept; never "his take" **PROGRESSION TEST (12-03): first 8–10 s = concrete surprise → new detail → consequence; every sentence adds a NEW, bigger fact (cut anything fans already know); ONE question carried hook → payoff; the title promise = what the script delivers.** |
| 4 | VO | the creator records it, OR (only if he asks) AI: `cd plans/<slug> && GEMINI_API_KEY="$(cat ~/.config/jjfad/gemini_key)" $PY /mnt/d/\$JJFAD/WORK/remotion_kira/tools/generate_voice.py --script script_text.txt --out $PWD/vo.wav` (voice Alnilam) | set `"vo"` in brief.json |
| 5 | Word timings | `$PY $W/tools/transcribe.py vo.wav words.json --script script_text.txt --prompt "Araki, <names>"` | fix misheard words in words.json; delete hallucinated trailing words (warning shows); merge splits like "Q &A" |
| 6 | Footage | **search the index first:** `$PY $W/tools/footage_find.py <who> <expression/framing>` (footage/footage_index.csv: on-disk + online, shot timestamps). Online row → creator runs `$W/tools/dl_clip.sh --id <ID>` (downloads only those seconds, ≤1080p) then `clipbank_update.sh "<file>"`. Fallback: clip packs in `library/sources/youtube/` (find via `ls \| grep -i <character>`); Part 5 clips in `WORK/remotion_part5_edits/public/video/`; Araki: `araki_close/araki_wide` there too | frame-strip every clip you use (scene cuts: `ffmpeg -i X -vf "select='gt(scene,0.3)',showinfo" -f null -`); no burnt-in subs/watermarks; clip covers its beat |
| 7 | Clip FX | `$W/tools/fx.sh cut / glitch / redflash / gifloop` → `public/video/` | fx.sh warns if a clip opens on black → set clipIn |
| 8 | GIFs | `$PY -c` wrapper around `WORK/remotion_template/tools/gif_search.py` with `MEMES` set to `$W/memes` (library/ is read-only), then `fx.sh gifloop` | 3–4 GIFs; crop off captions that contradict the script; avoid political GIFs |
| 9 | Brief | **Write `"move"` beats (the default; the template already has them).** Each beat = `role` (H1 H2 H3 CONTEXT BELIEF ANSWER TURN PAYOFF LOOP) + `startWord` + `move` (one base move from `moves/library.json`, optionally followed by overlays: `card.gif`, `card.plain`, `strip.source`, `body.recut`) + `fill` (asset paths, `gifWord`, VERBATIM quote/source text, `quoteFrom`/`quoteTo`) + `shot` (who / face / expression / framing: QA 1b checks it) + `tweak` ONLY for asset framing (anchorX/anchorY/crop/clipIn/motion) or a listed variant. Split roles into more beats for pace (~1.1 s per visual change). Hand-write `layers` only for something no move covers; if the creator likes it, add it to the library as a new move. How a move expands: after step 10, `$PY $W/renderer/tools/moves.py plans/<slug>/brief.json` prints it (compile also writes `brief.expanded.json`). Same video both ways: `plans/diavolo_moves/` (moves) vs `plans/diavolo_punishment/` (hand-written); `plans/bucciarati_dfstyle/` is the old style with every layer written out. | every placeholder replaced (one value per a\|b list); no `WARNING … shot` from trim_and_mix/compile (who/expression missing); faces in frame (anchorX/anchorY/crop); thumbnail text ≤ ~11 chars per line |
| 10 | Audio | `$PY $W/tools/trim_and_mix.py plans/<slug>/brief.json` | no WARNING about sounds in the first 0.25 s; the awkward sound plays alone at 0 |
| 11 | Compile | `$PY $W/renderer/tools/compile_simple.py plans/<slug>/brief.json` | it rejects zoom <8%, a repeated entrance, a missing asset |
| 12 | Render | give the creator: `cd $W/renderer && node tools/render.mjs $W/plans/<slug>/plan.json $W/renders/<slug>_v1.mp4 --concurrency=2` | wait until he says it's done |
| 13 | QA | Haiku agent with `QA_HAIKU_v1_check.md`, then YOU look at a 2 fps sheet + a 20 fps strip of the hook and every cut | fix in brief.json, recompile, new render command |
| 13b | Thumbnail | `$PY /mnt/d/\$JJFAD/WORK/remotion_template/tools/make_thumb.py <araki_photo_plate> upload/<slug>_thumbnail.png "LINE" "LINE" [--cy 1250]`: a REAL ARAKI PHOTO (crop to 9:16 on his face) + a 2–3 word FEELING question in red (F28: Araki-photo median 161K vs 42K). The creator uploads it as the custom thumbnail. No thumbnail frames in the video (brief thumbnail.frames 0, no LOOP beat; creator 2026-12-03). | no self-harm reading (F22) |
| 14 | Upload pack | `upload/<slug>.md` copied from `templates/upload_note.md` (each of TITLE / DESCRIPTION / PINNED COMMENT inside its own ```text code block = one-tap copy on the phone), thumbnail png (`ffmpeg -ss <thumb time> -i render -frames:v 1`), then `$W/tools/phone_send.sh upload/<slug>.md upload/<slug>_thumbnail.png` | phone pings; each section lands separately in the phone clipboard |
| 15 | Log | one line in plans/<slug>/HANDOFF.md per version: what changed and why | |

## DF moves that work (measured; details in review/hook_compare/)
Source of truth: `moves/library.json` (each move's values, sounds, shot spec and evidence). This list is a summary. GIF count is an A/B variable (DF uses zero memes; we use 3–4).
- **H1 hook:** ONE moving clip in motion (a character flying or punching at the camera). It's visible low on screen on frame 1 (y≈86%, 65% wide), slides to the centre in 0.15 s, then zooms faster and faster until it fills the frame (≈0.6 s), over a blurred copy of itself. No pop sound here (the awkward sound plays alone).
- **H2:** glitch reveal (grey banded 0.45 s → colour) + bamboo hit.
- **H3 Araki:** natural colour; the hard white/red duotone lasts only 0.2 s on the cut, with a zoom-blur entrance, a white `build` accent 5 frames before the cut, and a whoosh on the cut. (DF greys Oda only because his shot runs into the glitch; don't grey Araki.)
- **ANSWER:** dimmed background + tilted card + `subtitle` strip with Araki's verbatim words.
- **GIF cards:** bottom (y≈0.73) or top (y≈0.24), tilted ±3°, appear on their word, with a pop. Use `"align": "onset"` for cha-ching (its peak comes 0.7 s after it starts).
- **Captions:** lowercase Luckiest Guy, white, stroke 22, baseline 1000, punctuation kept. Long words get wordScale <1.

## Gotchas already paid for
- ffmpeg `split` forces one pixel format: never use format=gray on a branch (it greys the whole clip). Use hue=s=0.
- `punch-in` on a full-screen layer shows black edges (it starts at 80%). For full-screen use zoom-blur.
- Accent `flash` decays and mostly disappears at 1.1x. A build-in needs kind `build` (it ramps up).
- Clip packs hold several shots: always set clipIn from a frame strip. Moving subjects need 2 layers with different anchorX.
- 4K sources: cut them to 1080p first (fx.sh cut).
- /mnt/d can come up read-only ("volume is dirty"): tell the creator, and work in your scratch dir meanwhile.
- whisper can invent trailing words; re-transcribe the last 2 s to find the real final "So".

## Shot spec (added 2026-12-01 after the face audit: review/asset_audit/ANALYSIS_2026-12-01.md)
Every beat's `why` must state: WHO · face required/optional/none · EXPRESSION (smug/shocked/frightened/angry/neutral) · FRAMING (close-up/medium/wide/panel). In a move beat, put it in `"shot": {"who": …, "expression": …}`: the move supplies face/framing defaults (moves/library.json `spec`), and compile_simple copies the merged spec into plan.json `beats[].shot` for QA check 1b.
- Before you put a clip in a beat, look at frames at 25%, 50% and 85% of the beat's span. If the face is required, at least 2 of the 3 must show it, with the right expression.
- "Clips for edits" packs are full of Stands, backs and body poses. Prefer talking close-ups from episodes.
- Aim for a visual change every 0.9–1.2 s (DF: 1.1 s).
- Manga panels: the creator says viewers like them. Use them for ANSWER/TURN beats once the manga pipeline exists (ANALYSIS §3C).
- **Ending (creator, 2026-12-02):** don't squeeze the ending to hit 25 s; 26–27 s is fine. For the AI voice, set `"closeFinalPause": true`: NO pause before the final "So," (creator, 12-02 night: "no pauses i told u"). trim_and_mix now ends the final word at its last loud window (AI "So" dips mid-word and used to get clipped). Listen to the last 2 s of mix.wav before giving the render command.
