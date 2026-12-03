# Moves library: design (rev 2, 2026-12-01, after the creator's corrections)

Files: `moves/library.json` (the roles + 15 seeded moves + audio/picking rules) and this design note.
Roles: H1 H2 H3 **CONTEXT** BELIEF ANSWER TURN PAYOFF LOOP. They go in the existing brief `role` field, as `templates/brief_dfstyle.json` already does. A role may span several beats and may recur.

## Role map check (all 34 beats in the two worked briefs fit)
| Role | Bucciarati | Diavolo |
|---|---|---|
| H1 | b00 | b00 |
| H2 | b01–b02 | b01 |
| H3 | b03–b04 | b02 |
| CONTEXT | b05 | b03–b05 |
| BELIEF | b06 | b06 |
| ANSWER | b07–b11 | b07–b10 |
| TURN | b12–b14 | b11–b13 |
| PAYOFF | b15–b16 | b14 |
| LOOP | b17 | b15 |

## Move = a bundle for one beat
- **Fields:** `id`, `roles`, `shot`, `status` (approved | measured | report), `kind` (base | overlay), `baseEntrance`, `hook`, `slots`, `layers`, `strips`, `accents`, `sfx`, `evidence`, `why`.
- **`kind`:** `base` = the full-screen shot; `overlay` = a card or a strip on top of it.
- **Slots:** `"$name"` in a move is replaced by `fill.name`.
  - A slot can have `default` and `prep` (a `tools/fx.sh` command).
  - Text slots marked `verbatim` are copied as written, never generated.
- **Anchors:**
  - `"at": "beat"` = beat start word.
  - `"at": "layer:N"` = that layer's word (`delayWord`), or the beat start + its delay.
  - `from`/`to` take `beat`, `nextBeat`, or a word number from `fill`.
- **Strip ids:** `q#` is numbered q1, q2… in beat order.

### Brief usage
```jsonc
{"id": "b06", "role": "BELIEF", "startWord": 40, "why": "…",
 "move": ["body.whip-pan", "body.recut", "card.gif"],                 // one base + overlays, layers concatenated in this order
 "fill": {"clip": "video/dia_shock.mp4", "dir": "left", "recutIn": 1.75, "recutAt": 1.3, "recutAnchorX": 0.22,
          "gif": "video/gif_toofar.mp4", "gifWord": 47},
 "tweak": {"layers": [{"anchorX": 0.72, "clipIn": 0.45}, null, {"heroWidthFrac": 0.88, "rotate": 3}]}}   // deep-merged by index
```

## One expander, one mixer (creator correction 1)
- **`renderer/tools/moves.py` `expand(brief, words)`** turns every move beat into the grammar the tools already read: `layers` (with `delayWord` resolved to `delay` = round(tw[w].s − tw[start].s, 3), the same formula trim_and_mix uses), `strips` (fromWord/toWord), `accents` (word + offsetFrames) and `sfxPlan` cues (`beat`/`word`/`plus`/`align`).
  - The order matches the hand-written briefs:
    - Authored accents and strips come first, then move-generated ones in beat order.
    - `sfxPlan` (when moves are present) is authored + move cues, stable-sorted by time, with `atZero` first.
- **`compile_simple.py`** calls `expand()` only if a beat has `move`. Old briefs take the exact old code path.
- **`tools/trim_and_mix.py`** (the only mixer) calls `expand()` on a copy and computes cues and autoWhoosh from it.
  - It still writes only the generated fields back into brief.json (`audio`, `sfx`, `words`, `tailSeconds`, and `delay` for explicit `delayWord` layers), as it does today.
  - Move beats stay as `move` refs.
  - It also writes `brief.expanded.json` for inspection.
- **plan.json beats get `move`** (the id list) for the retention join later (deliverable 6).

## Clock (creator correction 4)
- Move values are in the brief's native units, tuned at **speed 1.1**. Examples: `holdS 0.165` is DF's measured 0.15 s × 1.1, read by compile_simple as source seconds; entrance and accent frames are source frames.
- At another speed, the expander multiplies every time and frame value by `speed / 1.1`, **once**. At 1.1 it does nothing.
- Existing briefs never go through the expander, so nothing is converted twice.

## Asset prep (creator correction 2)
| Look | Command | Used by |
|---|---|---|
| Glitch | `tools/fx.sh glitch` | h2.glitch-reveal |
| Red flash (v6+: 0.2 s hard white/deep-red duotone) | `tools/fx.sh redflash` | h3.author-redflash |
| GIF loop | `tools/fx.sh gifloop` | card.gif |
| Cut | `tools/fx.sh cut` | any 4K source |

## Proof (deliverable 4, creator correction 3)
1. Rebuild the current v6-hook `plans/diavolo_punishment/brief.json` as `plans/diavolo_moves/brief.json`, with every beat a move.
2. Compile it.
3. Diff the plan.json against Diavolo's.

**Expected differences:** only `role` (old labels → H1…LOOP), the new `move` field, `slug`, and `provenance` (brief path/sha). Everything else must be identical.

**Mix check:** the rebuilt cues must match Diavolo's 12 cues, words_trimmed.json must be identical, and mix.wav must have the same md5.

## Analysis pipeline (deliverable 5), unchanged
- **T0:** ffmpeg scene cuts + signalstats (grey/red/white) + transcribe.py word timings + card bounding boxes.
- **Haiku:** labels the role per shot.
- **Output:** `review/refs/<slug>/shots.json`, using the move fields + evidence.

## Rev 3 (deliverable 3 built, 2026-12-01; asset-audit findings folded in)
Built: `renderer/tools/moves.py`, plus hooks in `compile_simple.py` and `tools/trim_and_mix.py`. Library v2 has 17 moves.

**Shot spec**
- Each move has `spec` (face/framing defaults; body moves: face required, close-up|medium).
- The brief adds `"shot": {"who", "expression", "cards": [...]}`.
- The merged spec goes into plan.json `beats[].shot` for QA 1b.

**SFX categories**
- Cues may say `"category"`. The mixer rotates through `$W/sfx/<category>/`.
- Fallbacks: pop → pop_7e9Is8L, glitch → bamboo, whoosh → the 3 current files. impact/riser/rewind/paper/… are skipped with a note until files exist.
- Mapping: h2 → glitch, h3 → impact, TURN → riser (library `roleSfx`, first TURN beat), loop → rewind, card.gif → pop.

**Manga:** `manga.page-full` and `manga.panel-card` are `status: reserved`. The expander refuses them until the creator picks a manga source.

**Variants:** brief `variants` (`hookOrder: default|author-first`, `gifCount`) is copied into plan.json. The author-first recipe is in library `variants`.

**Rules:** DF uses zero memes, so the GIF count is an A/B variable; pace target 0.9–1.2 s per visual change.

**Regression (scratchpad/regress)**
- 5 old briefs (bucciarati_dfstyle, bucciarati_gang_money, diavolo_punishment, iggy_remake, jotaro_kakyoin) compile byte-identical with the new compiler.
- The new mixer on an old-style Diavolo brief gives the same mix.wav md5 (d70e188e…) as Diavolo's real mix, plus the same words_trimmed and the same brief write-back.
- Smoke test: Diavolo with b01/b02/b14 as moves gives identical beats/accents and the identical mix (12 cues, the same order and md5).
- Second smoke test: b07 (`strip.source`), b08 and b13 (`answer.quote-tilt`, bottom variant via tweak) generate all 3 strips; they are equal to the hand-written ones, and the beats are equal except `move`/`shot`/`role`.
- roleSfx: when the first TURN beat is hand-written, no riser lands on a later move beat.
- Category rotation: a throwaway `sfx/_test/` with 2 files gave a → b → a; absolute paths mix fine; the folder was deleted afterwards.
- Warnings: a face-required beat or card with no `who`/`expression` prints a WARNING. Compiling still goes ahead.

## Deliverable 4 result (2026-12-01)
- `plans/diavolo_moves/`: all 16 Diavolo beats are moves, and its plan.json differs from Diavolo's only in metadata (see its HANDOFF.md). mix.wav md5 is identical. Not rendered.
- `templates/brief_dfstyle.json` now has 10 move beats with shot placeholders. A filled-in copy compiles (scratchpad test).
- PIPELINE step 9 now says to write move beats by default.
- `templates/script_v1.md` has the untested "A fan once asked Araki whether…" opener for the author-first A/B.

## Deliverable 5 result (2026-12-01)
- **Pipeline:**
  1. `tools/transcribe.py`
  2. `tools/ref_analyze.py` (census id, or `new` + one Haiku label pass)
  3. ONE Haiku role pass on all transcripts (`review/refs/PROMPT_roles_haiku.md`)
  4. `tools/ref_roles.py`
  5. Claude turns patterns into moves
- **Output:** `review/refs/dfdaily/`, with `FINDINGS.md` the summary.
- **Library v3:** 21 moves (+4 measured). The diavolo_moves plan is unchanged.

## Open
- `answer.quote-tilt`, `card.*` and `body.*` are creator-approved from our renders but **not yet measured against DF**. Deliverable 5 does that.
- `tools/tag_roles.py` (script → role `startWord`s) is designed (regex cues in library.json `roles[].cue`) but not built. It is a small T0 script that comes after the proof.
