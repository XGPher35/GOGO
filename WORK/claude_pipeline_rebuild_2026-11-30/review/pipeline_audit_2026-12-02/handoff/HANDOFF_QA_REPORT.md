# Asset handoff and export QA audit

2 December 2026. Report and implementation plan only. No production files changed, no renders, downloads, model calls or tests run. The creator supplies the script and recording; this proposal preserves them. Source paths below are relative to `WORK/claude_pipeline_rebuild_2026-11-30/` unless stated otherwise.

**Main finding.** The production route validates effect parameters more strongly than whether the resulting shot can be understood. Documentation mixes two compilers with different checks, and several editorial requirements remain manual prompts. A technically valid export can therefore retain a face-losing zoom, low card, unreadable gag or detached sound cue.

**Current enforcement and documentation**

| Finding | Evidence | Consequence |
|---|---|---|
| Fresh videos use `compile_simple.py`; the current Diavolo and Bucciarati plans identify that compiler. | `PIPELINE_new_video.md:20`; each plan's `provenance.compiler`. | Checks in the older compiler cannot be assumed to protect the current route. |
| Current Diavolo plan has 16 beats and Bucciarati 18; neither contains a structured `shot` or `move`, and both expose only `checks.entrances`. | Read-only JSON summary of `plans/diavolo_punishment/plan.json` and `plans/bucciarati_dfstyle/plan.json`. | The newer move/shot specification is not retroactively present in these examples. QA falls back to prose interpretation of `why`. |
| Simple compiler rejects repeated non-cut base entrances and scale deltas below 0.08 without pan; it does not check visible subject bounds. | `renderer/tools/compile_simple.py:69`, `:75`, `:83`. | More zoom can satisfy the check while pushing the face out. Consecutive hard cuts are actually allowed, despite broader prose against repeated entrances. |
| Simple compiler records video duration and inpoint but has no equivalent of the older compiler's explicit footage-coverage check. | `compile_simple.py:80` through its final write at `:155`; compare `compile_plan.py:559`. | Coverage remains a manual QA obligation in this route. |
| README's 0.9-second hero hold belongs to the older compiler. The old implementation also reports unresolved shortfalls rather than universally failing them. | `renderer/README.md:35`; `compile_plan.py:247`, `:288`. | The 0.636-second and 0.273-second inserts in the audited exports are consistent with the current route lacking that guard. Even 0.9 seconds would not guarantee a dense meme is readable. |
| Structured `shot` data is copied to the plan, not visually verified. Missing who/expression emits a warning for face-required moves. | `compile_simple.py:99`; `renderer/tools/moves.py:169` and `:181`. | A declared face requirement is useful review input, not proof that the rendered face is visible. |
| QA already asks for subject, text, duration, black/freeze, loudness, ending and thumbnail checks. | `QA_HAIKU_v1_check.md:15` through `:27`. | Preserve these checks. Add explicit failure evidence and review states instead of replacing them with another broad checklist. |

The stronger legacy compiler is not a drop-in replacement: it refuses video heroes at `compile_plan.py:443`, while the current hook uses a moving video card. Prefer a small shared validation layer around the existing route rather than switching compilers merely to inherit unrelated checks.

**Why the observed problems can pass**

| Observed export problem | Gap in the handoff or review |
|---|---|
| Bucciarati's hook face is readable at 0.5 s but leaves the edge near 0.73–0.83 s. | The 25/50/85% rule can pass with two good frames and a failed late frame. It does not require continuous identity through the approach. Source inspection also does not establish the final animated crop. |
| Diavolo's opening zoom ends on a glove. | The current check rewards a minimum scale change and has no subject-aware stopping point. The handoff needs a readable action/subject requirement and an approved crop trajectory. |
| Araki/meme cards settle near the bottom. | Playbook explicitly recommends GIF anchors around y=0.73 (`PIPELINE_new_video.md:32`). QA protects captions/faces, but has no explicit phone-title/right-controls stress test. A centre coordinate cannot guarantee that the important content fits. |
| Chicago text gag lasts 0.636 s; final battery gag 0.273 s. | No simple-compiler minimum dwell, and no distinction between entrance time and settled reading time. A fixed whole-card duration would still ignore information density. |
| Pops do not consistently identify the actual card entrances. | `trim_and_mix.py` supports beat/word targets (`:100`), but the audited briefs have no `sfxPlan`. The simple compiler carries baked audio through (`:126`) without checking correspondence to layers. Layer-entry binding is not currently a supported target in that helper. |
| A valid soundtrack measurement is treated as audio approval. | Loudness, clipping limits and RMS can establish technical facts; they do not establish sound choice, intelligibility or the absence of a clipped syllable. QA's last-second RMS is useful supporting evidence, not a listening substitute. |

**Rules that need reconciliation in a later documentation change**

- Face-required shots should protect identity through their important span. Keep the three-frame check as a cheap sample, but escalate a failed first/last/key-motion frame. Do not turn every beat into a face requirement: places, objects and clear actions may be the actual subject.
- Treat the 8% motion floor, mandatory transition variety and approximately 1.1-second visual-change target as style preferences subject to editorial exceptions. They do not establish comprehension or engagement. Evidence and a stable hero may need a longer hold.
- The playbook's newer accelerating H1 (`PIPELINE_new_video.md:28`) differs from the older easeOut hook note (`renderer/README.md:64`). Select one named recipe for a project and record deviations; do not merge both accidentally.
- The playbook tells the creator to render (`PIPELINE_new_video.md:6`, `:21`), while the QA prompt tells an agent to fix and re-render (`QA_HAIKU_v1_check.md:3`, `:30`). The current user instruction is plans/reports only and overrides that automatic action. Future audit prompts should declare review-only versus implementation scope explicitly.
- `tools/clip_shot_audit.py` calls itself read-only, but its default mode writes a report CSV (`:19`, `:50`). The README also records its high false-positive rate (`renderer/README.md:56`). Do not use it as a universal rejection gate or assume running it has no writes. This audit did not run it.

**Proposed minimal handoff contract**

One record per selected asset in a beat, extending the current plan rather than creating a parallel editing system:

| Field group | Required information |
|---|---|
| Purpose | Beat ID, visual job, named subject/object/action, expression if relevant, and whether a face is required/optional/unnecessary. |
| Source and clocks | Stable asset ID/path/hash, source range, bank `clip_in`/`clip_out`, selected local in/out, media playback rate and required output duration. Label clocks explicitly. |
| Composition | Intended fit, subject/crop guidance, essential face/object/text bounds and any intended pan. Distinguish a source-approved shot from its final layout approval. |
| Reading time | Entrance duration, settled hold and exit; classify simple reaction, action, dialogue/evidence or text-heavy meme. State the information the viewer must actually understand. |
| Sound | Existing beat/word cue binding where adequate; proposed layer/event target when a card enters later. Name the cue's purpose and onset/peak alignment choice. Silence is a valid choice. |
| Review | Technical result, editorial result, listening result, evidence paths, reviewer and reviewed revision/hash. Use pending/unreviewed explicitly. |

Keep the asset agent responsible for correct source/range and suitability. The builder owns the transformed crop, timing and relationship to captions. QA checks the actual export against both. A file being ready in the bank does not approve it for every beat.

**Staged plan and acceptance conditions**

| Priority | Proposed work | Acceptance condition |
|---|---|---|
| 1 | Reconcile the active compiler/recipe and review-only permissions; create the small handoff contract. | A replacement agent can identify the input, final export, applicable recipe and exactly which checks are implemented versus manual. |
| 2 | Add selected temporal evidence and composition review. | Hook first/middle/last motion frames and every high-risk insert show the intended subject. A face leaving the frame at the final zoom fails despite two earlier good samples. Essential content survives a labelled phone-UI stress overlay. |
| 3 | Unify technical duration/hold reporting around the current route. | Missing media, insufficient usable range and nonpositive/very short settled holds are reported. A wide action shot can pass without a face if the action is recognisable. Complex text is referred for editorial reading review. |
| 4 | Use existing beat/word sound bindings and add layer/event binding only where needed. | Moving a card or changing playback speed moves its assigned cue exactly once; intentionally silent cuts remain silent. Existing measured loudness is separate from pending audition. |
| 5 | Store revision-bound review results and re-review only affected sections. | Changed crop/zoom invalidates that beat's visual approval; changed mix/cue/speed invalidates relevant timing/audio approval. Unchanged sources and accepted assets are reused. A final export hash differs from an approved one until reviewed. |

For selected footage, request a low-resolution chronological strip over its usable interval, with denser samples around detected/known transitions. For rendered hooks and risky motion, include entry, settled, peak-zoom and exit frames. Review the final player at phone size. Exact phone safe areas remain device/app dependent; the overlay is a conservative preview aid, not a platform specification.

Cache keys should include the source hash/range, crop and layout, motion, beat duration, speed, caption/quote geometry and cue assignment that affected the review. The simple compiler already saves input hashes (`compile_simple.py:134`), which is a useful starting point. `renderer/tools/render.mjs` invokes the renderer and disables shared bundle cache; it does not implement a review-approval cache. Proposed cache invalidation is future work, not a claimed current capability.

Keep technical, editorial and listening results separate. An overall handoff can be `technical_pass / visual_pending / audio_not_listened` without disguising uncertainty. The cheapest improvement is a clearer contract and targeted evidence, followed by a few shared validations—not another full renderer rebuild.
