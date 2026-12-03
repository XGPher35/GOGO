# Fermi Requiem pipeline maintenance master plan

Prepared for Claude, the pipeline maintainer, on 2 December 2026.

This document consolidates this session's ten reports into one maintenance plan. It connects the observed editing failures to footage search, clipping, asset intake, timing, composition and QA, then defines a staged backlog with acceptance evidence. It is intended to be the first document a replacement maintainer reads.

**Status: planning and reports only.** The creator explicitly requested no fixes. The recommendations, interfaces, schemas and acceptance cases below are proposals. Producing this document does not authorise code changes, video revisions, downloads, model jobs, bulk indexing, re-encoding or production rendering. Existing scripts, narration, sources and exports remain the reference inputs.

Project root: `/mnt/d/$JJFAD`. Pipeline root: `/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30`. The dollar sign is literal. Relative production paths below are beneath the pipeline root unless prefixed with `WORK/`, `library/` or an absolute path.

## 1 Purpose and operating principles

The goal is a dependable path from the creator's supplied script and narration to a visually understandable Short, using the footage and assets already available. The improvement should reduce repeated searches, wrong selections, unnecessary transfers and per-clip model conversations while preserving editorial judgement where it matters.

The channel's desired presentation uses moving footage, purposeful large image inserts, strong subject-led hooks, readable captions, deliberate reactions and an effective spoken loop. Manga should add specific story context, dialogue, a useful expression or a comparison. It should not turn the whole video into an arbitrary slideshow. No asset quota or effect quota should override the supplied story.

The strongest existing components are worth keeping: the resumable clip bank, stable content identities, source preservation, reusable paths, local descriptions, selected YouTube downloader, configurable Remotion plan and existing mix helper. The evidence does not justify replacing all of them with a new application.

The maintenance priorities are:

1. Specify what a beat needs before searching for it.
2. Return an actual useful interval rather than just a promising filename.
3. Keep subject identity separate from artist/style metadata and uncertain machine predictions.
4. Review the transformed composition as well as the source image.
5. Tie timing and sound to named events and explicit clocks.
6. Preserve the source and reuse unchanged work.
7. Record technical, visual and listening results separately.

The creator supplies scripts and recordings. This plan does not authorise rewriting them to accommodate unsuitable footage. When an asset cannot support the line, report the gap or choose an explicitly allowed alternative.

## 2 Evidence scope and limitations

The editing audit freshly inspected frame samples from both named exports, dense opening and selected ending/transition samples, and four local reference hooks. The clipping audit inspected code, read-only metadata and six selected files. Retrieval diagnostics emulated the lexical path against read-only records. No new semantic model benchmark, whole-bank decode, caption job or detector benchmark was run.

| Evidence type | What it establishes | What it does not establish |
|---|---|---|
| Actual export frames and adjacent samples | Visible subjects, crops, placements, text and sampled motion. | Full-speed audiovisual comfort or measured retention. |
| Read-only database aggregates | Current stored inventory, labels, ranges and review flags at audit time. | That every saved path is online or every row is editorially suitable. |
| Six-file probes and temporal samples | Concrete handled-range and sequence examples; sampled frames decode. | Full-bank validity, exact detector accuracy or audio synchronisation. |
| Lexical query emulation | Behaviour of the inspected scoring/filter path on the recorded metadata. | Accuracy of the default semantic model or all future queries. |
| Export/mix waveform correspondence | Strong support that the inspected cue map belongs to the actual soundtrack. | Timbre, intelligibility, balance or appropriateness of individual sounds. |
| Code inspection | What the selected revision implements. | That an unrun job succeeded or that a documented policy is enforced elsewhere. |

Audio was not listened to during these audits. Sound findings concern configured cues and timing, supported by soundtrack correspondence. Perceived sound quality remains a listening task. The phone-interface masks are illustrative stress tests, not captured YouTube UI or universal platform specifications.

Competitor videos are editing references. Their success does not establish that a particular crop, effect, duration or face percentage caused views. Recommendations about engagement are hypotheses about comprehension and attention until tested against actual results.

## 3 Verified baseline

These are snapshots from 2 December 2026. A future maintainer should refresh only relevant read-only aggregates if the bank has changed, rather than treating this table as permanent live status.

| Item | Recorded state | Interpretation |
|---|---:|---|
| Bank asset records | 766 | Content-addressed asset records; not 766 fully reviewed source episodes. |
| File-path records | 884 | Several paths can reference the same content. |
| Active shot rows with embeddings | 408 | Search candidates rather than editorial approvals. |
| Rows with stored clip paths | 400 | 379 imported originals and 21 newly encoded cuts. |
| Generated titles | 379 | Caption population, not a caption accuracy result. |
| Recorded keep/drop reviews | 0 / 0 | Approval is not recorded in these rows; this does not prove nobody reviewed the material elsewhere. |
| Human character labels | 0 | Machine or source labels should not be presented as reviewed identity. |
| Sampled text state | 404 no-detected; 4 uncertain | Sparse detector outcomes, not proof every frame and region is clear. |
| Imported useful ranges below 0.8 seconds | 158 | Retained in storage but normally excluded by the default duration filter. |
| Imported useful ranges below 0.5 seconds | 100 | Potential accents, not automatically phrase-length clips. |
| Materialized useful ranges above 6 seconds | 33 | Imported records do not follow all new-cut limits. |
| Separate footage index | 245 rows | 141 source references plus 104 shot references. |
| Footage-index confidence | 136 low; 109 medium | No high-confidence population is established by this snapshot. |
| Requested manga intake | One Valentine image; Diavolo and Bucciarati folders absent | Manga workflow remains largely a proposal. |
| Sound credits manifest | 17 rows | Includes both earlier composite risers the creator rejected. |

The latest caption-run file says PASS with zero generated and zero cached requests. That describes that operation. Use database population to describe label coverage; do not repeat an older onboarding count as though the latest run processed it.

The bank, source index and project assets are different inventories. Their row counts should not be added together to estimate unique footage. A source may appear under several paths or exist as a locator before it becomes a prepared bank clip.

## 4 Observed editing failures to prevent

The actual reviewed exports are `renders/diavolo_v4.mp4` at 26.944 seconds and `renders/bucciarati_df_v7.mp4` at 25.344 seconds. Both are 1080 × 1920 at 30 fps. All times below refer to the final export clock.

| Export and range | Observed issue | Pipeline implication |
|---|---|---|
| Diavolo 0–0.667 s | Rising card enlarges until glove/body detail dominates without a clear subject or interaction. | The motion check needs subject preservation, not only a minimum scale change. |
| Diavolo 0.667–about 1.07 s | Heavy sliced glitch obscures the first face reveal. | Transition intensity and recognition timing must be reviewed together. |
| Bucciarati about 0.733–0.879 s | The face moves off the left edge near the end of the opening zoom. | A good source frame and two good sampled frames do not approve the whole crop trajectory. |
| Diavolo 3.333–3.970 s | Dark Chicago meme with roughly fourteen subtitle words has 0.636 seconds including entrance. | Information density and settled hold need explicit review. |
| Bucciarati 4.152–5.333 s | Detailed background, restaurant card, central caption and wholesome meme compete. Meme lasts 0.636 seconds. | The handoff needs a main subject and reading order, not only a layer list. |
| Bucciarati 12.303–13.485 s | Dark action crop shows motion and zipper/hand detail without a readable interaction. Wider source has a face towards the left. | Reframing existing footage may solve a problem before another search/download. |
| Bucciarati 15.303–16.697 s | Narancia and notebook are visible, but Fugo/teaching context is cropped away. | Distinguish broadly illustrative from specifically contextual footage. This shot is not meaningless. |
| Diavolo 20.394–22.424 s | Author card sits near 74% of frame height and extends low. | Protect essential-content bounds while avoiding another face; simply raising everything is insufficient. |
| Bucciarati 10.121–11.394 and 23.788–25.152 s | Money and Mean Girls cards settle low; small meme wording is especially vulnerable. | Test the actual important detail against phone UI, not just the card anchor. |
| Diavolo 26.485–26.758 s | Battery gag has only 0.273 seconds, after a punchline torso crop. | A valid entrance and sound peak cannot rescue an unreadable ending. |
| Bucciarati sound cues near 15.3 and 19.6 s | Pops coincide with ordinary cuts while later card entrances have no corresponding configured pops. | Review the cue's intended event and avoid stale manual timestamps. |

Preserve the useful elements: frightened Diavolo close-ups, clear Bucciarati/Giorno faces, author handoffs, the ports establishing shot and readable evidence compositions. The objective is targeted prevention, not changing every beat because an audit exists.

## 5 Reference grammar to retain

DF Daily and ShonenAman provide different useful methods. They should remain named recipe options rather than being flattened into one mandatory sequence.

| Reference | Observed first five second behaviour | Transferable principle |
|---|---|---|
| DF Killer mask | Brief rising card, approaching character/mask, author treatment near one second, glitch and large identifiable mask. | Motion carries an identifying feature through the approach and reveal. Source animation contributes to the effect. |
| DF Chopper | Rising/moving Chopper, author treatment, subject reveal, then embarrassed reaction and developing composition. | Establish an image before adding another. A fast entrance can lead into a readable phrase-length hold. |
| Shonen Vegeta | One hero holds through the question; hair changes red at the relevant beat, followed by illustrative footage and a pointer. | Stable subject plus meaningful feature change makes the question inspectable. |
| Shonen Gyro | Hero holds through the question while an arrow identifies the face markings. | Direct the viewer to the disputed detail instead of replacing the image on every word. |

A shot need not contain a human face. DF's blade detail is understandable because the narrated object is the blade; Bucciarati's port view is understandable because the line concerns ports. Arbitrary cloth, torso or hand fragments are different when the viewer cannot identify the named action.

References also have defects: dark subjects, competing subtitles and some clipped low text. Preserve their useful structure without copying those defects. The first-five-second timelines and evidence are in the editing/reference reports linked in Section 22.

## 6 Existing architecture and component boundaries

| Stage | Existing component | Keep | Gap or planned extension |
|---|---|---|---|
| Source/shot locator | `footage/footage_index.csv`, `tools/footage_find.py` | Source links, shot references and stable F IDs. | Clearer shot constraints, confidence and cross-reference to prepared bank IDs. |
| Selected acquisition | `tools/dl_clip.sh` | Selected timestamps, one-second handles, creator-terminal route. | Request-specific quality, reuse, precise identity and validated/idempotent results. |
| Reusable footage bank | `WORK/clipbank/` and `library/clips/_bank/` | IDs, cached analysis, original preservation, existing cuts, offsets. | Better useful-moment contracts, selected temporal review, sequence/microshot meaning. |
| Bulk candidate descriptions | Local caption pipeline | Cached local descriptions and uncertainty provenance. | Show uncertainty and keep identity/style fields separate in search. |
| Face hints | `tools/face_scan.py` | Cheap candidate locations and visibility hints. | Identity continuity, selected-run anchors and final crop review are not established by it. |
| Plan compiler | `renderer/tools/compile_simple.py` for the reviewed projects | Moving-video hero support and current brief/plan route. | Shared range/hold/layout validation and structured per-beat requirements. |
| Older compiler | `renderer/tools/compile_plan.py` | Reusable validation concepts where compatible. | Not a drop-in replacement; capability differences must be respected. |
| Audio preparation | `tools/trim_and_mix.py` | Existing pause handling and beat/word cue support. | Use existing bindings; add layer/event targeting only where absent. |
| QA | Existing prompts and probes | Black/freeze, technical sound, ending and thumbnail checks. | Explicit visual/listening state, phone stress test, revision-bound evidence. |
| Manga lookup/download | Proposed in `MANGA_ASSET_ROADMAP.md` | Existing selected-image naming and manifest conventions. | Index/search/downloader interfaces are proposals, not installed helpers. |

Source-file line references in the specialist reports describe the inspected revision. Refresh relevant lines before a future code change. Do not infer an implemented guard from a README sentence or from another compiler's behaviour.

## 7 Conflicting rules and proposed resolution

| Conflict or misleading shorthand | Resolution to adopt in a future maintenance change |
|---|---|
| “Face first” interpreted as every beat must contain a face | Declare face required, optional or unnecessary according to the visual job. Require the named object/action when no face is appropriate. |
| Two of three face samples treated as continuous recognition | Keep sparse samples for triage; any failed critical end/peak-zoom frame opens review. Track the same intended subject over the important span. |
| Minimum 8% zoom treated as a quality guarantee | Record motion intent and permit a stable evidence/hero hold. Judge resulting subject visibility and readability. |
| Visual change every roughly one second treated as a universal rule | Use it as an optional rhythm reference. Phrase length and information needs can justify longer holds. |
| Repeated entrance prohibition implies every beat needs a different transition | Allow deliberate hard cuts and motivated repetition. Variety must not add confusion. |
| Legacy 0.9-second hero hold described as a current universal safeguard | Current simple route lacks that enforcement. Even a 0.9-second whole-card duration does not prove a dense meme is readable. |
| Bottom GIF anchor around y=0.73 treated as safe placement | Review essential bounds over time. A centre coordinate is insufficient, and a phone overlay guide is not an official universal safe area. |
| Older easeOut hook note versus newer accelerating hook recipe | Select one named recipe/revision for the project. Do not combine contradictory timing instructions by accident. |
| `--no-text` means clean media | Report sampled-no-text separately from selected-interval visual review. Do not promise every frame and region was checked. |
| `--char` or a generated title proves character identity | Treat broad metadata as a candidate signal; return label source and uncertainty. Strict identity mode must say when verification is missing. |
| Default 0.8–6-second windows describe all ready clips | Imports have different ranges. Label available useful duration and purpose explicitly. |
| Multiple internal transitions mean every clip must be split | Distinguish a single shot from an intentional sequence. Preserve creator curation and useful action continuity. |
| No source-audio stream means cutting failed | New bank encodes intentionally use video only; originals may retain audio. Return audio policy explicitly. |
| Technical audio PASS means the mix sounds appropriate | Keep listening pending until an actual listen. Loudness/correlation do not answer timbre or narrative fit. |
| A QA prompt authorises automatic fixes and re-renders | Scope comes from the current assignment. This assignment is report-only regardless of an older prompt's automatic actions. |

## 8 Shared asset and beat contract

Extend the existing plan and sidecar records. Do not build a parallel editing system simply to hold the following concepts. The maintainer should map proposed fields onto current `shot`, `move`, asset and review structures before choosing new names.

| Group | Minimum information | Why |
|---|---|---|
| Identity | Project slug, beat ID, asset/bank ID, canonical path, source fingerprint. | Stable references survive readable aliases and project reuse. |
| Purpose | Visual job; subject, object or action; expression when needed; face requirement. | Determines what makes a candidate useful. |
| Constraints | Required useful duration, minimum quality, text/watermark rule, permitted alternatives. | Separates mandatory conditions from preferences. |
| Source clock | Parent source ID/path/URL and source in/out. | Preserves provenance and permits repair/re-extraction. |
| File clock | Ready file, useful local in/out, encoded origin and handles where known. | Prevents playing preceding/following content by starting at zero. |
| Output clock | Beat start/end, media rate, global retiming and whether audio timing is already baked. | Prevents double speed conversion and cue drift. |
| Composition | Fit, subject/crop guidance, essential bounds, intended movement and allowed occlusion. | Source suitability differs from final layout suitability. |
| Reading | Entrance, settled hold, exit and information the viewer must understand. | Makes a short reaction different from a text-heavy panel. |
| Trust | Machine candidates, creator curation and reviewed facts stored distinctly. | Stops inference from becoming apparent certainty. |
| Review | Technical, source-content, final-composition and listening results with evidence/revision. | Identifies what actually passed and what remains pending. |

Unknown source mapping stays unknown. Some imported clips expose their useful local range but do not have enough provenance to reconstruct every original timestamp. Do not fill those gaps with a convenient filename guess.

### 8.1 Timing rules

There are five conceptual timebases. Some share the same physical file, but their names must not be collapsed:

| Timebase | Definition | Example or caution |
|---|---|---|
| Original media | Timestamp in the original episode, OP or YouTube source. | May be unknown for a previously edited import. |
| Bank asset file | Timestamp in the file inventoried as the asset. | An imported prepared clip's stored `start/end` can be 1.000–1.208 s here, not episode time. |
| Ready file | Timestamp in the playable file returned to the builder. | A new cut can start at zero; a linked original can keep the asset-file offsets. |
| Narration plan | Frames on the trimmed narration's 1× plan timeline. | A plan field named “source” may mean this timeline, not original-video seconds. |
| Final output | Seconds/frames after the project's final retiming. | Used by the export audit and final cue/caption checks. |

For the OP3 new cut, asset-source 26.5067–30.0767 s maps to ready-file about 0–3.570 s. For the imported original `sbr_e01_s1091`, asset-file 1.000–1.208 s remains ready-file 1.000–1.208 s. Converting those imported offsets as though they were episode timestamps would be an error. Store mapping origins and known provenance explicitly.

Use clearly labelled half-open intervals where practical: an inpoint is included; the outpoint identifies where playback ends. Frame rounding should be documented once at the consumer boundary. Check playable video bounds as well as container duration, especially for subsecond clips and nonzero stream start times.

For a simple extracted range with unchanged media rate, local time equals source time minus the encoded source origin. This mapping is valid only when that origin/rate is known; it must not be assumed for edited montages or unknown imports.

Available output duration equals the selected local span divided by the total playback-rate multiplier applied to the media. For a 1.1× speed increase, less output time is available than the local media span. Declare whether global speed also affects the visual timeline and whether an audio mix is already speed-baked; do not apply the multiplier twice.

The inspected compiled plans use source frame positions divided by `fps × speed` to derive the final-clock boundaries cited in the audit. That is a fact about those plans, not a licence to reuse the formula without checking another project's timing convention.

### 8.2 Review states

Use separate dimensions rather than one overloaded `ready` or PASS:

- Acquisition: local reuse, downloaded, unavailable, needs link refresh.
- Technical: pending, valid, failed, insufficient usable duration/quality.
- Content: candidate, reviewed suitable for the stated requirement, rejected with reason.
- Composition: pending, reviewed for the current crop/motion/caption layout, failed.
- Listening: not listened, auditioned with notes, accepted or rejected for the stated use.
- Curation: an explicit creator bookmark/preference, with its own purpose and provenance.

A file may be technically valid and content-reviewed while its new zoom remains unreviewed. A creator-curated sequence can remain valuable even if the bank's formal keep flag was never imported. Preserve both pieces of information rather than overwriting one with the other.

### 8.3 Ownership

The asset agent owns finding the right original and useful range, recording source facts and identifying unmet requirements. The builder owns the final fit/crop/motion, layer hierarchy, captions and timing. QA checks the actual result against both contracts. The pipeline maintainer owns compatible shared interfaces and validation after implementation is separately authorised. The creator retains final editorial decisions and the existing render/upload workflow.

## 9 Clipping maintenance plan

### 9.1 Keep technical boundaries and useful moments separate

The current scene pass uses scaled low-resolution footage at a default 12 fps and threshold 0.3 through the CLI. The window planner removes approximately 0.09 seconds from each side and applies a default 0.8-second minimum and 6-second maximum for new windows. A raw 0.9-second scene can therefore become 0.72 seconds and be dropped. This is a configured tradeoff, not proof the remaining clips form complete actions.

Imported/prepared footage can bypass those new-window rules. The bank currently includes very short useful ranges and long imported sequences. The maintenance change should preserve their provenance and intended purpose rather than force everything into the same duration range.

Retain technical shots as one layer of metadata. Add reviewed useful intervals and intentional sequences as another. A useful reaction may be shorter than the default query minimum; a hook transition may cross technical cuts; a long imported dialogue file may need a specific subrange. None of those require a physical duplicate by default.

### 9.2 Concrete clipping examples

| Example | Recorded useful range | What selected frames show | Proposed handling |
|---|---|---|---|
| `sbr_e01_s1091` | Local 1.000–1.208 s in a roughly 2.210-second file. | File start is a wider Johnny/horse view; useful range is eye detail. | Return the 0.208-second useful span and label it as an accent. Reject it for a two-second continuous-shot requirement. |
| `sbr_e01_s0550` | Local 1.000–1.208 s in a roughly 2.210-second file. | Post-range sample changes towards riding imagery. | Respect the outpoint as well as the inpoint; handles are surrounding content. |
| OP3 `ed2a4b53b07151059c156910` | Asset-source 26.5067–30.0767 s; ready about 0–3.570 s. | Stairs/effects → Star Platinum → Jotaro/group. | Preserve the existing Egypt-hook curation and review the requested latter inpoint. Treat it as an intentional sequence where appropriate. |
| Imported `sbr_e01_s0360` | Local 1.000–64.856 s. | Several scenes and contexts in selected samples. | Request a specific reviewed subrange; do not describe the whole useful span from one midpoint. |

The six sampled files decoded at the inspected positions. This does not validate all 400 stored paths. The OP3 cut's metadata duration and video duration differ by only a few milliseconds; use documented frame-aware tolerance rather than treating every decimal discrepancy as failure.

### 9.3 Improvements to plan

First make the existing range contract survive into the builder. Then add temporal evidence for selected candidates: first useful frame, interior context, near-useful-end and denser samples around known changes. Keep bulk indexing cheap; do not densely inspect the entire bank in chat.

Preserve microshot candidates without globally lowering the default duration filter. A query asking for a short reaction can request them; phrase-length footage should still require sufficient useful duration. Do not pad a short useful interval with unrelated handles or silently freeze it to satisfy a longer beat.

For detection changes, establish a small labelled benchmark containing hard cuts, dissolves, flashes, short reactions, moving faces and the OP3 sequence. Score missed boundaries, false splits, useful-action loss and runtime/storage tradeoffs. Refine uncertain edges at higher temporal resolution before raising the sampling rate everywhere.

The existing first-N helper at `/home/arjit/Documents/AutomationPipelines/clipping/clip_first.sh` is a convenience wrapper, not a full bank replacement. Its earlier 261-byte copy-mode failure is historical and was not freshly reproduced. Its weak success validation is a future test target; do not claim all stream-copy operations fail or change the helper merely on that old result.

## 10 Retrieval and indexing maintenance plan

### 10.1 What the current lexical probes show

These probes included default minimum duration and ready/text/active filters. They did not invoke the semantic model.

| Query | Eligible lexical candidate pool | Problem or useful result |
|---|---:|---|
| `araki` | 51 | Anime rows can match `araki_hirohiko_(style)`, although the request means Araki on camera. |
| `bucciarati serious` | 17 | Top examples match only “serious” and are automatically labelled as Johnny/Gyro. |
| `diavolo panic` | 0 | Missing metadata vocabulary/coverage is not proof the footage is absent. |
| `star platinum jotaro` | 42 | The existing curated Egypt-hook row ranks first in this lexical probe; other results can be partial matches. |

Search currently mixes filenames, source metadata, generated descriptions and labels into broad text. A broad `--char` substring can match a source-level or style mention. The caption JSON contains uncertainty and structured detail that the displayed result does not fully expose. A confident-sounding title can therefore appear without its caveat.

### 10.2 Proposed search modes

Keep ordinary candidate discovery available. Add a strict subject mode that distinguishes verified identity from candidate identity and reports missing verification. Do not make the entire current bank disappear behind a reviewed-only default while recorded human labels are zero.

Separate identity, style, expression, action, setting and provenance fields. Aliases should map canonical names without turning an artist-style tag into an on-camera person. Expression-only matches may appear as clearly labelled fallbacks, never as silent satisfaction of the named-character requirement.

Each result should show its match reason, uncertainty, useful duration, text-check method, review/curation state, local range and preview/strip. Return a small shortlist. Do not send dozens of full metadata rows to the model by default.

The motion addition under `--hooks` is a ranking hint, not evidence of hook suitability. Preserve creator curation as an explicit signal with its purpose. A clip can have high movement but lose every recognisable subject in a vertical crop.

### 10.3 Relationship between indexes

Use the footage CSV as a source/shot locator and the bank as the reusable prepared-media catalogue. Bridge selected references by source/content identity and known time mapping; preserve F IDs and bank IDs rather than manually copying every row into a new catalogue.

The CSV currently has Diavolo references despite the bank's zero lexical panic result. A bounded fallback should distinguish missing vocabulary, unprepared source, unsuitable expression and genuinely missing footage. Only the last cases need new acquisition, and only after a precise request exists.

The face helper remains advisory. It can miss non-human stands/profiles and chooses the largest detected face per sample. Its current median anchor spans detections beyond the selected longest run. Do not interpret that median as identity tracking or proof of the final crop. Improve selected-run guidance only where useful, and retain explicit visual review.

## 11 Asset acquisition and provenance plan

The selected downloader is a suitable starting point. The changes should make its promises match the request, not introduce another application.

| Current issue | Proposed behaviour |
|---|---|
| Format selector means at most 1080p. | Store request-specific minimum/maximum preferences and measure the actual saved file. A 720p fallback remains a labelled fallback. |
| Subtitle flags prevent separate subtitle files, not burnt text. | Visually review the selected usable interval for embedded text/watermarks. |
| Missing range downloads the full video unless the long-video prompt intervenes. | Require an explicit full-source intent or a valid selected interval in request data. |
| On-disk index row with URL can still trigger a transfer. | Resolve valid local paths before downloading. |
| Fractional handled timestamps are truncated in the filename suffix. | Preserve precise request/range identity so nearby subsecond requests cannot collide. |
| Path logging can occur without media validation. | Require a real decodable video/image and measured result before success. Keep failure separate. |
| Shell CSV append can duplicate or mishandle special characters. | Use a CSV library, stable request ID and idempotent success updates. |
| Download reserve and bank reserve differ. | Select one coordinated policy with explicit units and a separate per-job encode budget. |

Keep existing attribution headers and historical records. Add a sidecar request/result contract rather than forcing all old CSVs through a large migration. A reused asset should return its canonical path and attribution reference, not become another physical project copy.

A local network failure should produce a bounded result and the same request/command for the creator's proven terminal setup. Do not restart repeated browser, hosted-service and downloader workarounds for every missing asset. Refresh a stale link once through the relevant supported source route; otherwise mark the single item unresolved.

Source, owner, translation and permitted use are separate metadata questions. Record actual information and uncertainty. An accessible Wiki image does not establish commercial permission. Existing manifest statements were not reverified online during this report-only task.

## 12 Manga workflow and example targets

The manga workflow is proposed, not implemented. Use a small metadata index and a request-driven downloader. Grow references through approved production needs instead of indexing or copying whole chapters in advance.

### 12.1 Per video workflow

The builder identifies the actual visual beats, searches existing local assets/index records, and researches only gaps. Select at most 8–10 unique manga originals, with fewer when existing footage covers the story. Multiple crops from one original count as one original. The number is a ceiling, not a target to fill.

Store source-page URL plus downloadable original URL when checked. Keep chapter-only leads as reference-only records until the actual image is verified. Unknown chapter/page fields remain blank. Prefer official digital colour; record translation provenance separately. English is required when the panel dialogue must be read, while a dialogue-free face can work without English bubbles.

Prefer originals at least 1000 pixels on the long side, while reviewing the useful crop rather than only the full-page resolution. Do not upscale to disguise a shortfall. Preserve the original format and identify derived crops.

Manga illustrates story facts; it cannot substantiate an Araki interview claim. The claim still needs the verified quote record and source. Do not create a fake quotation panel or alter manga speech to fit the narration.

### 12.2 Proposed components

| Proposed component | Job |
|---|---|
| `manga/manga_index.csv` | Scene/character/part/chapter references, provenance, verification and canonical local path. |
| `tools/manga_find.py` | Bounded keyword/alias search with language/colour/local/verification filters. |
| Project `asset_requests.json` | Selected IDs or checked links, beat purpose, desired crop/expression and constraints. |
| `tools/dl_images.py` | Selected transfer, decoding/dimensions/checksum, reuse and manifest updates. |
| Contact sheet and results | One compact visual batch review and precise usable paths. |

Links belong in request data rather than edits to script code. Use at most four concurrent transfers, bounded timeouts and no more than two retries after the first attempt. A successful rerun should reuse valid originals and create no duplicate manifest rows. Stale URLs become needs-refresh records, not endless download loops.

The attribution header stays `file,source_url,license,author,duration_or_size,what_it_shows,notes`. New selection/review fields can live in the request/result/index. Avoid rewriting the existing footage CSV header or inventing another attribution format for each project.

### 12.3 Example image names

These are search targets, not claims that matching images have been found or downloaded. Scene labels avoid invented chapter/page numbers. Extension follows the real original; `.png` here illustrates naming only.

| Topic | Example names | Intended visual job |
|---|---|---|
| Diavolo | `diavolo_punishment_diavolo_panicked_face_01.png`; `diavolo_punishment_ger_confronts_diavolo_01.png`; `diavolo_punishment_gold_experience_requiem_closeup_01.png` | Fear, relationship and stand identification. |
| Diavolo | `diavolo_punishment_death_loop_stabbing_01.png`; `diavolo_punishment_hospital_autopsy_01.png`; `diavolo_punishment_little_girl_encounter_01.png`; `diavolo_punishment_traffic_death_01.png` | Recognisable specific encounters when the supplied line calls for them. |
| Diavolo | `diavolo_punishment_king_crimson_reveal_01.png` | Earlier-power comparison only when needed. |
| Bucciarati | `bucciarati_gang_money_libeccio_gang_table_01.png`; `bucciarati_gang_money_bucciarati_meets_giorno_01.png` | Group/restaurant context and the relevant meeting. |
| Bucciarati | `bucciarati_gang_money_bucciarati_serious_face_01.png`; `bucciarati_gang_money_bucciarati_calm_face_01.png` | Narration-matched reactions. |
| Bucciarati | `bucciarati_gang_money_fugo_teaches_narancia_math_01.png`; `bucciarati_gang_money_narancia_math_reaction_01.png` | Preserve the lesson relationship; reuse one original for the reaction crop if possible. |
| Valentine | `valentine_right_valentine_us_flag_01.png`; `valentine_right_first_napkin_speech_01.png` | Patriotism context and readable relevant story dialogue. |
| Valentine | `valentine_right_valentine_serious_face_01.png`; `valentine_right_valentine_angry_face_01.png`; `valentine_right_d4c_closeup_01.png` | Argument/reaction and stand identification. |
| Valentine | `valentine_right_pucci_serious_face_01.png` | Only for an explicit Pucci comparison in the supplied script. |

The existing `library/sources/manga/valentine_right/valentine_right_d4c_reveal_1.png` remains a reuse candidate under its current name. Its manifest records 384 × 1059 pixels, coloured, with no dialogue bubbles. Its narrow width limits a large crop despite meeting the long-side preference. Do not download a duplicate merely to change `_1` to `_01`.

## 13 Composition and hook maintenance plan

Begin with the requirement: what must the viewer recognise at the important word? Then select source content and fit/motion that preserve it. A moving face can require a changing anchor or a shorter source interval. An action may require a wider card rather than an aggressive cover crop.

The reviewed Bucciarati action source includes a face towards the left, while the export favours the right. This is a useful regression example for crop guidance. A different download is not automatically the first solution to a difficult frame.

For hooks, check entry, settled, peak-zoom and final frames, with intermediate samples when a subject moves. Preserve the same intended subject or an understandable handoff. Do not let arbitrary scale endpoints determine when the face vanishes. A short low entrance can remain; essential content should settle where it can be understood.

For multi-layer beats, declare one main subject and a reading order. Blur/dim or simplify subordinate backgrounds. Do not blindly raise a low Araki card into Giorno's eyes; recompose the roles or make one subject primary. Captions, quote bars, meme subtitles and evidence images need designated space.

Separate entrance, settled hold and exit. Trial guidance of roughly 0.7–1.1 seconds of settled time for a simple reaction is not a universal pass threshold. A multi-line quotation or dark fourteen-word meme needs a different decision. When the fixed VO slot is too short, simplify the insert or omit it; do not slow the supplied narration solely to rescue filler.

Use a configurable phone-interface stress overlay in preview only. The previous illustration shaded approximately the bottom 22% and a right controls region. Those numbers are not official device-independent safe bounds. Final acceptance requires the creator's actual phone player or a supplied capture. Protect the transformed face/object/wording, not just the rectangle's centre.

The two final thumbnail-selection frames are visibly present with text in the reviewed exports. They are not a readable end card. Check the spoken loop and end-to-start visual transition separately from thumbnail extraction.

## 14 Sound and narration timing plan

The sound helper already supports beat/word targets, onset/peak choice and speed-aware placement. The reviewed briefs lack `sfxPlan` and instead carry baked/manual cues. Use the existing supported bindings before adding new abstractions. Delayed layer entrances need a future explicit event target if a beat/word target cannot describe them clearly.

Each cue needs a purpose: actual movement, reveal, semantic joke, emphasis or intentional atmosphere. Silence is a valid choice on a hard cut. A generic pop on every image and a whoosh on every transition can be numerically aligned without helping the story.

| Audited evidence | Maintenance lesson |
|---|---|
| Wholesome entrance about 4.697 s and pop peak 4.700 s | Timing can match while the visual remains crowded or too short. |
| Money entrance about 10.121 s and cue about 10.133 s | Preserve coherent event association; balance still needs listening. |
| Pops about 15.3/19.6 s versus later card entrances | Store intended targets so visual revisions expose stale cue assignment. |
| Diavolo author card at 12.879 s and pop peak at 14.233 s | If the cue is emphasis rather than entrance, name that purpose; do not infer wrong timing solely from a different event. |
| Final Diavolo pop on a 0.273-second gag | Fix visual readability before adjusting cue alignment. |

The waveform correspondence between exports and current mixes was about 0.99996 for both decoded mono comparisons. That supports the cue map's relevance, not subjective approval. The awkward opening cue, bamboo accents, repeated whooshes and music/voice balance need an actual audition at normal phone volume before sound selection is called reviewed.

The sound library needs preference/readiness metadata. Both creator-downloaded risers exist, but are absent from the 17-row credit manifest, while the rejected composites remain listed. Record source, active duration/onset, category, appropriate uses, creator preference and listening state. Retain rejected assets for provenance if desired, but exclude them from default suggestions. A source filename containing “popular” is not selection evidence.

Keep narration trims and speed mapping explicit. A last-second RMS check can detect technical conditions but does not prove the final syllable is intact. A change to pauses, speed or mix must reopen the relevant timing/listening review; this plan itself does not authorise regenerating the recording.

## 15 QA and review reuse plan

Use the active simple-compiler route and share compatible validation, rather than migrating projects merely to inherit legacy rules. The older compiler rejects video heroes, so its stronger checks cannot be adopted by switching filenames. Current Diavolo/Bucciarati plans have 16/18 beats and no structured shot records; declare that legacy compatibility situation rather than assuming the newer schema is already filled in.

Technical checks should cover media existence and decoding, useful-range sufficiency after rate mapping, playable end bounds, dimensions, invalid layer spans, technical audio limits and expected thumbnail/ending structure. Editorial checks should cover identity, expression/action, source and output crop, reading order, text visibility and intended reveal timing. Listening should cover intelligibility, sound choice, relative balance and the loop.

Use selected evidence, not a repeated full-library review. Generate a chronological strip from the useful interval for candidate selection, then a transformed-preview/export strip for the hook and risky inserts. Sparse samples can triage stable material. Fast face movement, a known internal change or a short complicated insert needs denser inspection.

Store the reviewed revision and evidence. Source-content approval can survive an unrelated caption edit, while final-composition approval cannot survive a changed crop. Reuse unchanged parts of the review only when their dependencies match.

| Change | Review to reopen |
|---|---|
| Source bytes, source selection or useful interval | Technical/source content and downstream composition; audio if source sound is used. |
| Crop, pan, zoom, rotation, layer size or anchor | Final composition and affected text/phone placement. |
| Caption or quote geometry | Reading order, overlap and phone placement for affected spans. |
| Narration trim, playback rate or global speed | Range coverage, synchronization, visual holds, cue timing and listening. |
| Sound file, gain, target, onset/peak choice or music | Cue timing and listening; technical mix checks where relevant. |
| Unrelated asset outside the reviewed span | No automatic need to repeat that span's source-content review. |

Input hashes already saved by the simple compiler are a useful starting point. They are not an implemented editorial approval cache. The proposed cache needs explicit status, dependency and export-hash records before claiming that a final revision passed.

## 16 Storage and operational efficiency

Reuse canonical originals and bank files. Hard-linked files may share bytes with prepared media, so modifying a bank original in place can affect another path. Derived crops/edits must use new outputs. This plan never calls for deleting original media to make a job fit.

Keep content deduplication distinct from visually similar scenes. Identical hashes can reuse one original; a different encode/crop may still contain useful resolution, framing or timing. Do not automatically delete it as a duplicate based on a similar title.

Preserve the existing disk reserve, per-job budget and atomic partial-output behaviour. Reconcile the downloader's 5 GB check with the bank's 8 GiB reserve before future integration. State decimal versus binary units. A free-space snapshot is not a durable capacity promise, and freeing disk does not automatically authorise a larger output budget.

Agents should read compact results, selected evidence and failures. Scripts should perform transfers, metadata checks, hashing, logging and batch preparation. Local models can generate candidate descriptions where already configured; do not pull another model or make paid calls simply to initialise the workflow.

Keep the current concise progress display. Show stage, item and measured progress; avoid invented whole-job ETAs. Preserve full logs for diagnosis while returning a compact final summary. Stop repeated discovery after the agreed bounded attempts and report the specific gap.

Whole-bank relabelling, scene recutting, semantic embeddings for manga, automatic panel detection and a new web application are deferred until a small reviewed benchmark demonstrates a need. They are not prerequisites for clearer requests, honest ranges or source-aware crop review.

## 17 Phased maintenance roadmap

All phases below are future implementation work. Current delivery is this plan. Effort labels are relative scope: small means one contained interface/helper change; medium means a few interacting components; large means coordinated integration or a new capability. They are not time estimates.

| Phase | Scope | Exit evidence | What stays deferred |
|---|---|---|---|
| A | Resolve active route, permissions, shared contract and clock names. | One agreed example covers handled import, new cut and retimed output without guessing. Existing/manual/proposed checks are distinguished. | New processing jobs and project migrations. |
| B | Search trust, useful-range handoff and selected evidence. | Known false subject matches are labelled/rejected appropriately; the same desired moment plays through the builder handoff. | Whole-bank relabelling and broad detector changes. |
| C | Current-route validation, crop/hold/phone review and sound targets. | Known face-losing zoom, tiny gag and detached cue examples produce explicit review results. | Fixing the historic videos without a separate assignment. |
| D | Intake hardening and on-demand manga workflow. | Small mixed request reuses known assets, validates new ones and resumes without duplicates. | Chapter collection, a universal source crawler or a new database. |
| E | Revision-bound reuse and one bounded integration pilot. | Unchanged work is reused; affected changes reopen only relevant review; reports identify exact final revision. | Full-library rollout until the pilot's limits are understood. |

After Phase A, search/range handoff and compiler/composition work can progress independently when ownership is explicit. Sound and review reuse depend on the same clocks and event identities. Detector benchmarking can run as a separate bounded branch once labelled cases exist; it should not block basic handoff fixes or trigger a wholesale recut.

The first practical implementation slice would be T01, T02, T03, T06 and T07. It addresses the biggest existing selection errors without waiting for a new detector, manga search engine or model. A second slice can connect current-route validation and sound targets. This is a recommended order for later work, not an instruction to execute it now.

## 18 Prioritized backlog

Every ticket is **proposed**. Paths list likely affected components, not a commitment to modify all of them. Inspect the selected current revision and active ownership before implementation. Keep changes isolated and retain old IDs/paths through compatibility adapters where possible.

### T01 Define the shared contract and clock adapters

Priority: P0. Owner: pipeline maintainer with asset agent and builder. Effort: medium. Dependencies: none.

Map Section 8 onto the current brief/plan/asset structures. Explicitly name original-media, bank-asset, ready-file, narration-plan and final-output clocks. Include source mapping uncertainty instead of inventing origins. Scope: current plan records, compiler adapters, search result handoff and documentation.

Acceptance: imported local 1.000–1.208 s remains that interval; OP3 asset-source 26.5067–30.0767 maps to ready about 0–3.570 s; final retiming is applied once. No consumer treats an episode timestamp as a ready-file inpoint.

### T02 Reconcile active checks and review states

Priority: P0. Owner: pipeline maintainer. Effort: small to medium. Dependencies: T01.

Create an accurate capability table for `compile_simple.py`, `compile_plan.py`, `QA_HAIKU_v1_check.md`, `PIPELINE_new_video.md` and relevant README rules. Introduce separate technical/content/composition/listening results using existing sidecars where practical. Preserve a compatibility path for plans without structured shot specs.

Acceptance: a maintainer can identify the active route and exactly which checks ran. A technical pass cannot silently imply a visual or listening pass. Review-only work cannot trigger an automatic fix/render step from an older prompt.

### T03 Show search match reasons and uncertainty

Priority: P0. Owner: asset-tool maintainer. Effort: small. Dependencies: T01 and T02.

Extend `WORK/clipbank/cli.py` result presentation to expose matched fields, label sources and stored uncertainty. Reuse current caption JSON rather than asking the local model to regenerate all descriptions. Distinguish a descriptive fallback from a full subject match.

Acceptance: an Araki-style tag is visible as style metadata, not evidence of Araki on camera. A “serious” match without Bucciarati is labelled as a descriptive-only candidate. No whole-bank model run is needed to surface the existing data.

### T04 Add optional strict subject selection and aliases

Priority: P1. Owner: asset-tool maintainer. Effort: medium. Dependencies: T03.

Separate subject identity from broad substring matching in `WORK/clipbank/cli.py` and related metadata. Add canonical aliases and explicit verified/candidate modes. Retain useful unreviewed discovery while strict requests return an honest verification gap.

Acceptance: `bucciarati serious` cannot silently satisfy an identity requirement with Johnny/Gyro; `araki_hirohiko_(style)` cannot satisfy on-camera Araki. The current zero-human-label bank remains usable as labelled candidates rather than disappearing under a new default.

### T05 Bridge source references to prepared bank identity

Priority: P1. Owner: asset manager/tool maintainer. Effort: medium. Dependencies: T01 and T03.

Define a selected-record cross-reference between `footage/footage_index.csv` F IDs and bank asset/clip IDs, using known URL/content identity and time mapping. Keep source locator and prepared-media roles distinct. Do not migrate every historical row at once.

Acceptance: a selected CSV shot reference can resolve to an existing prepared range or an explicit preparation gap. Similar names alone are insufficient identity evidence. A missing “panic” keyword triggers bounded fallback/metadata diagnosis rather than an immediate new download.

### T06 Preserve usable ranges through builder playback

Priority: P0. Owner: asset-tool maintainer and builder. Effort: medium. Dependencies: T01.

Trace search result `clip_in`/`clip_out` into the current asset/beat consumer. Validate available useful output duration after media/global rate mapping. Scope includes `WORK/clipbank/cli.py`, the selected builder ingestion path and current compiler validation; preserve source media.

Acceptance: the 0.208-second eye detail never plays the preceding one-second handle by accident and cannot masquerade as a two-second useful clip. New encodes remain zero-based. Unknown source provenance is retained explicitly.

### T07 Produce selected-candidate temporal evidence

Priority: P0. Owner: asset manager/QA tooling. Effort: small to medium. Dependencies: T01 and T06.

Create or reuse a compact chronological strip over the actual useful interval, with first/last and selected change samples. Include a final-composition strip for moving hooks. Avoid a dense full-bank visual audit or another per-clip chat.

Acceptance: the reviewer can distinguish the handled eye close-up from its wider start, detect the face leaving the Bucciarati zoom and understand that the 63.856-second imported range contains several events. Labels state exact clock and sampling method.

### T08 Represent microshots and intentional sequences

Priority: P1. Owner: asset-tool maintainer. Effort: medium. Dependencies: T01, T06 and T07.

Add explicit purpose/kind metadata for short accents and useful cross-shot sequences. Reuse the existing OP3 `creator_curation` bookmark; do not create another physical cut merely to add a name. Preserve ordinary duration filters for phrase-length requests.

Acceptance: an explicit short-accent request can retrieve a useful 0.208/0.5-second interval; a two-second request cannot. The OP3 sequence remains searchable and its valuable latter section is retained. Multiple visual changes alone are not an automatic rejection.

### T09 Benchmark scene-boundary refinements

Priority: P2. Owner: clipping maintainer. Effort: medium. Dependencies: T07 and a small labelled set; sequence policy from T08.

Evaluate `WORK/clipbank/core.py` detection/window planning on known hard cuts, flashes, dissolves, short reactions and action sequences. Compare missed/false boundaries, retained useful action, timing tolerance and processing cost before changing defaults.

Acceptance: settings are chosen from the same labelled cases, with error tradeoffs recorded. A 0.2-second universal duration tolerance is not blindly used to approve a tiny clip. No whole-bank re-encode is needed to run the benchmark.

### T10 Validate intake quality and local reuse

Priority: P1. Owner: acquisition-tool maintainer. Effort: medium. Dependencies: T01 and T02.

Extend `tools/dl_clip.sh` or a compatible wrapper to resolve local assets, enforce explicit full-source/range intent, measure actual output and report request-specific quality. Preserve creator-terminal usage and the existing selected-download path.

Acceptance: valid local footage is reused; an invalid MP4 cannot be logged as saved; a 720p stream cannot satisfy a 1080p minimum. Burnt-in text still requires selected visual review despite subtitle flags.

### T11 Make acquisition identity and manifests resumable

Priority: P1. Owner: acquisition-tool maintainer. Effort: small to medium. Dependencies: T10.

Retain sufficient fractional precision or a stable range/request ID, use proper CSV writing and avoid duplicate success rows. Keep attribution schema compatibility. Store failed/unresolved attempts separately from validated success.

Acceptance: nearby fractional intervals cannot claim the same file accidentally; a comma in metadata remains valid CSV; rerunning the unchanged request adds no duplicate original or success record. A changed result cannot silently overwrite different existing bytes.

### T12 Build the minimal manga batch downloader

Priority: P1. Owner: asset-tool maintainer. Effort: medium. Dependencies: T01, T10 and T11 concepts; do not wait for a chapter index.

Implement the proposed request/result interface and `tools/dl_images.py` for explicitly selected image originals. Decode, measure, hash, reuse and log results with bounded transfers. Preserve existing manifest columns and canonical paths.

Acceptance: a mixed batch rejects HTML/corrupt responses, flags undersized originals without upscaling, reuses existing files and resumes only unresolved items. The initial project ceiling is ten unique selected originals; replacement requests remain traceable rather than silently launching an open-ended hunt.

### T13 Add the small manga scene index and search helper

Priority: P1. Owner: asset agent/tool maintainer. Effort: small to medium. Dependencies: T12 result semantics.

Implement `manga/manga_index.csv` and a bounded keyword/alias helper. Seed existing material and only approved project needs. Keep durable source references, checked original links, colour/translation provenance and unknown fields explicit.

Acceptance: the same scene can be found later without rediscovery; no invented chapter/page is required; the current D4C original is returned under its existing canonical name. A reference-only record is not treated as download-ready or content-reviewed.

### T14 Validate visible subject and useful coverage on the active route

Priority: P0. Owner: renderer maintainer and builder. Effort: medium. Dependencies: T01, T02, T06 and T07.

Use structured shot intent prospectively and compatible shared checks around `compile_simple.py`. Report missing media, insufficient usable span and risky crop trajectory. Retain video-card support rather than migrating to the incompatible older compiler.

Acceptance: the final Bucciarati hook face loss opens a composition failure even if earlier frames passed. Object/place-led shots can pass without a face. The original reviewed exports serve as regression evidence, not authorisation to revise them now.

### T15 Report settled hold and text density

Priority: P1. Owner: renderer/QA maintainer. Effort: small to medium. Dependencies: T14.

Record entrance, settled and exit spans for relevant layers; classify simple reaction, action, quote or text-heavy meme. Flag negligible/negative settled spans and provide the actual wording to editorial review. Permit intentional stable holds and silent hard cuts.

Acceptance: the 0.273-second battery insert and 0.636-second fourteen-word Chicago card cannot be accepted merely because their total durations are positive. A longer evidence hold is not rejected only for violating an approximate one-second change preference.

### T16 Add a configurable phone-layout stress preview

Priority: P1. Owner: builder/QA maintainer. Effort: small. Dependencies: T14 and T15.

Add a preview-only labelled title/right-controls overlay with configurable geometry and essential-content bounds. Compare the transformed content throughout the relevant span. Keep it out of production exports.

Acceptance: low meme wording or author content is flagged as vulnerable. Moving a card upward into another essential face does not count as a fix. Report whether actual-device verification occurred; do not declare universal official safe-zone numbers.

### T17 Use existing SFX bindings and extend delayed-event targets

Priority: P1. Owner: audio/pipeline maintainer. Effort: medium. Dependencies: T01, T02 and stable beat/layer/event identity.

Populate supported `sfxPlan` beat/word bindings before adding a new target type. Add delayed layer/event targeting only where a card entrance is not adequately described. Preserve onset-versus-peak choice and already baked timing.

Acceptance: moving a card or changing retiming moves its assigned cue exactly once. A spoken emphasis cue can remain distinct from an entrance cue when explicitly labelled. Intentionally silent cuts remain silent. This does not constitute a listening pass.

### T18 Record sound preferences and audition state

Priority: P1. Owner: asset manager with creator listening input. Effort: small. Dependencies: T02; event semantics from T17 where used.

Add selection metadata alongside the current credits for category, active timing, narrative uses, creator preference and listening state. Record the replacement risers and exclude rejected composites from default suggestions without erasing provenance.

Acceptance: a selector can distinguish creator-rejected, preferred-but-unauditioned and actually reviewed effects. Measured peaks/duration do not populate an audition field automatically. Unknown source/licence information remains visible.

### T19 Store revision-bound review reuse

Priority: P2. Owner: pipeline/QA maintainer. Effort: medium. Dependencies: T02, T07, T14, T15 and T17.

Use current hashes as inputs to a review record, with separate source-content, final-composition, technical and listening dependencies. Reopen only affected approvals while keeping final export identity exact.

Acceptance: changing a crop reopens composition, changing a cue reopens audio, and an unchanged source can retain its source-content review. A different final export hash is never labelled as the earlier approved export without reconciliation.

### T20 Run one bounded integration pilot and reconcile operating docs

Priority: P2. Owner: pipeline maintainer/coordinator. Effort: large relative to individual tickets. Dependencies: the selected implemented subset from prior phases, plus separate authorisation to run it.

Exercise one supplied script/audio request through the revised interfaces using a bounded asset set. Record what was reused, missing, technically checked, visually reviewed and listened to. Update conflicting operating instructions only after the actual behaviour is proved.

Acceptance: a replacement agent can follow one documented route without assuming a legacy compiler check, zero local inpoint, verified machine identity or listening approval. An unchanged rerun reuses prior work. Wider rollout remains a separate decision supported by pilot evidence.

## 19 Acceptance scenarios for future implementation

These are proposed checks. They have not been executed as new implementation tests during this document task. Known inputs are evidence cases from the audits; synthetic/corrupt fixtures should be created in isolated test storage if later authorised.

| Case | Scenario | Required outcome | Tickets |
|---|---|---|---|
| C01 | Handled 0.208-second eye detail | Play local 1.000–1.208, never the preceding handle; reject as insufficient for a two-second continuous requirement. | T01, T06 |
| C02 | Newly encoded OP3 interval | Preserve asset-source 26.5067–30.0767 to ready about 0–3.570; map into final output once. | T01, T06 |
| C03 | Unknown original episode origin | Preserve known local range and unknown provenance; never invent episode timestamps. | T01, T05 |
| C04 | Explicit short accent request | Return a useful subsecond candidate with its real duration; normal long-beat search retains sufficiency constraints. | T08 |
| C05 | Curated OP3 sequence | Reuse existing curation and canonical media; keep Star Platinum → Jotaro discoverable without a duplicate download. | T05, T08 |
| C06 | Long imported multi-scene range | Request/review a specific subrange; a midpoint label does not approve the entire 63.856 seconds. | T07, T08 |
| C07 | Araki on-camera request | An artist-style tag cannot silently satisfy subject identity. Show uncertain fallback or a real matched person. | T03, T04 |
| C08 | Bucciarati serious request | Expression-only Johnny/Gyro matches remain labelled fallbacks, not satisfied identity. | T03, T04 |
| C09 | No lexical panic result | Diagnose vocabulary/source coverage or unmet expression before initiating another download. | T03, T05 |
| C10 | Late face loss during zoom | Failed peak/end composition opens review even when earlier sparse face samples pass. | T07, T14 |
| C11 | Clear port or blade shot without a face | Pass when the named object/action is readable and fits the beat. | T14 |
| C12 | Text-heavy short meme | Report actual settled hold and wording; do not pass on positive total duration alone. | T15 |
| C13 | Low subtitle/card under phone guide | Flag essential content, retain decorative overflow and keep the guide out of the export. Actual-device check remains separate. | T16 |
| C14 | Source audio policy | New silent cuts and original imports with audio both work; `has_audio` and playback choice stay separate. | T01, T06 |
| C15 | Empty/corrupt video or HTML image response | No saved success, ready promotion or manifest success until required media validation passes. | T10, T12 |
| C16 | 720p source for 1080p minimum | Report insufficient quality or explicit fallback; do not label it compliant. | T10 |
| C17 | Nearby fractional ranges and rerun | Distinct requests cannot collide; unchanged results add no duplicate original/success row. | T11 |
| C18 | Manga reference with unknown chapter | Keep the chapter unknown; distinguish a source lead from checked downloadable original. | T13 |
| C19 | One page used for two crops | Reuse the original and identify derived crops; do not count it as two source downloads. | T12, T13 |
| C20 | Delayed card moves or project speed changes | Assigned cue follows the intended event once; audio-not-listened status remains honest. | T17 |
| C21 | Rejected and replacement risers | Rejected effects do not reappear as defaults; preferred replacement has its source/readiness gaps recorded. | T18 |
| C22 | One changed crop or mix on otherwise unchanged project | Reopen affected review only; final export revision remains identifiable. | T19, T20 |

## 20 Measurement and rollout

Collect operational evidence that answers a concrete decision. For search, measure useful top-five candidates, false subject matches and time to selection on the fixed small query set. For clipping, compare missed/false boundaries and retained useful actions against labelled intervals. For intake, count reused transfers, invalid outputs rejected and duplicate successes avoided. For QA, record how many known failures are surfaced and how much unchanged work remains reusable.

Keep sample sizes and versions attached to every result. The six-file clipping sample is an example set, not a bank-wide accuracy estimate. A successful empty caption run is not coverage evidence. A hash match is not source truth. A model score is not a probability of editorial suitability.

Engagement evaluation is separate. When real publication data exists, examine validated stayed-to-watch and early retention at comparable ages alongside the editing hypothesis. Do not substitute engaged views divided by views for stayed-to-watch. Do not claim a predicted percentage uplift from a clearer crop or a competitor's successful hook. The first objective is preventing observed comprehension failures.

Roll out only after a bounded integration result. Preserve old records and paths, document adapters and keep new metadata optional during transition. If strict identity filters return no verified matches, keep labelled candidate discovery available. If a later change fails its acceptance case, stop that change and retain the known working route rather than launching a full rebuild.

## 21 Ready to paste handoff prompt for Claude

The following is a complete proposed handoff. It preserves the creator's current document-only scope.

```text
You are the pipeline maintainer for Fermi Requiem.

Work in '/mnt/d/$JJFAD'. Read applicable project instructions, then:
WORK/claude_pipeline_rebuild_2026-11-30/PIPELINE_MASTER_MAINTENANCE_PLAN_2026-12-02.md

CURRENT SCOPE: review, planning and reports only. Do not fix the videos,
implement code, download assets, launch models/bulk processing, re-encode
footage, or render production videos.

Use this master document as the first read. Open linked specialist evidence
or selected code only to resolve a concrete question; do not reread every
report or process the whole bank merely to initialise.

Reconcile the proposed backlog with what is already implemented. Preserve
the supplied scripts/audio, stable source/clip IDs, canonical media and
creator-curated OP3 Star Platinum -> Jotaro sequence.

Pay particular attention to:
- Original media, bank-asset, ready-file, narration-plan and output clocks.
- Imported handles and useful ranges, including 0.208s inside a 2.210s file.
- Identity versus artist/style tags and uncertain machine predictions.
- Active compile_simple.py guarantees versus legacy compile_plan.py claims.
- Existing beat/word sfxPlan support versus proposed layer-event targeting.
- Final crop recognition, reading time and phone-interface placement.
- Technical, content, composition and listening results as separate states.
- On-demand manga originals, the ten-image ceiling and canonical reuse.

Return a reviewed maintenance proposal: highest-priority tickets, exact
affected files, existing capabilities, dependencies, acceptance evidence,
risks/unknowns and conflicts to reconcile. Make the smallest compatible
changes the future recommendation; do not recommend a parallel bank or
renderer migration without evidence.

If you save a review, create a new report in the pipeline-rebuild folder.
Do not rewrite this master document or operating files during review.
Do not treat proposed tests as executed or unauditioned audio as approved.
Implementation and production runs require a separately assigned task.
```

## 22 Source reports and evidence index

The ten original reports remain supporting sources. The editing HTML is a visual copy of the editing Markdown, not an eleventh independent report. Read selected specialist details when needed rather than loading every source again.

All report links below are relative to this master document's directory. The absolute pipeline root is `/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30/`.

| ID | Report path | Main use |
|---|---|---|
| R01 | [MANGA_ASSET_ROADMAP.md](MANGA_ASSET_ROADMAP.md) | On-demand manga design, standards, twenty example image names and proposed interfaces. |
| R02 | [review/editing_audit_2026-12-02/EDITING_COMPARISON.md](review/editing_audit_2026-12-02/EDITING_COMPARISON.md) | Cross-video comparison, output-time findings and editing implications. |
| R02 visual | [review/editing_audit_2026-12-02/EDITING_COMPARISON.html](review/editing_audit_2026-12-02/EDITING_COMPARISON.html) | Same comparison with embedded image evidence. |
| R03 | [review/editing_audit_2026-12-02/diavolo/DIAVOLO_REVIEW.md](review/editing_audit_2026-12-02/diavolo/DIAVOLO_REVIEW.md) | Detailed actual-export Diavolo observations. |
| R04 | [review/editing_audit_2026-12-02/bucciarati/REVIEW.md](review/editing_audit_2026-12-02/bucciarati/REVIEW.md) | Detailed actual-export Bucciarati observations and cue map. |
| R05 | [review/editing_audit_2026-12-02/references/REFERENCE_AUDIT.md](review/editing_audit_2026-12-02/references/REFERENCE_AUDIT.md) | Fresh DF/Shonen hook and selected body evidence. |
| R06 | [review/pipeline_audit_2026-12-02/PIPELINE_AUDIT_ROADMAP.md](review/pipeline_audit_2026-12-02/PIPELINE_AUDIT_ROADMAP.md) | Prior compact cross-stage roadmap. |
| R07 | [review/pipeline_audit_2026-12-02/clipping/CLIPPING_REPORT.md](review/pipeline_audit_2026-12-02/clipping/CLIPPING_REPORT.md) | Code references, six-file probes, source-audio and boundary limitations. |
| R08 | [review/pipeline_audit_2026-12-02/retrieval/RETRIEVAL_REPORT.md](review/pipeline_audit_2026-12-02/retrieval/RETRIEVAL_REPORT.md) | Faithful lexical probe counts, matching/trust gaps and field-level code references. |
| R09 | [review/pipeline_audit_2026-12-02/ASSET_INTAKE_REPORT.md](review/pipeline_audit_2026-12-02/ASSET_INTAKE_REPORT.md) | Download quality, range identity, manifests and sound intake state. |
| R10 | [review/pipeline_audit_2026-12-02/handoff/HANDOFF_QA_REPORT.md](review/pipeline_audit_2026-12-02/handoff/HANDOFF_QA_REPORT.md) | Compiler differences, rule conflicts, handoff schema and review dependencies. |

Principal media/evidence locations:

- Reviewed exports: `renders/diavolo_v4.mp4` and `renders/bucciarati_df_v7.mp4`.
- Export evidence: `review/editing_audit_2026-12-02/diavolo/`, `bucciarati/` and `overview/`.
- Reference evidence: `review/editing_audit_2026-12-02/references/`.
- Clipping sample: `review/pipeline_audit_2026-12-02/clipping/boundary_samples.jpg` and `boundary_probes.json`.
- Waveform correspondence: `review/editing_audit_2026-12-02/overview/audio_correspondence.json`.
- DF sources: `/mnt/d/$JJFAD/library/references/dfdaily/`, specifically Killer mask `su0HIM24ZnE` and Chopper crush `cPlcBULKi_4`.
- Shonen sources: Vegeta `AXHMDJ7Kye4` under `library/references/shonenaman/`, and Gyro `XYLb2kOevWg` under `WORK/editing_lab/inputs/` from the project root.

Code evidence to open selectively: `WORK/clipbank/core.py`, `cli.py`, `caption.py`, `vision.py`; pipeline `tools/footage_find.py`, `dl_clip.sh`, `face_scan.py`, `clip_shot_audit.py`, `trim_and_mix.py`; `renderer/tools/compile_simple.py`, `compile_plan.py`, `moves.py`; and the selected operating docs named in Sections 6–7. Module paths following `WORK/clipbank/` in that list share that directory.

## 23 Open questions and maintenance boundary

The current evidence does not establish an actual-device universal safe area, a listened-to soundtrack, full-bank boundary validity, semantic retrieval accuracy, creator preference for every sound or a measured engagement uplift. Keep those questions attached to the relevant acceptance work rather than filling them with confident guesses.

The creator's important OP3 sequence already exists and carries curation. The uncertain part is the exact desired latter inpoint and how that purpose should survive retrieval and final crop. The downloaded risers already exist; source/preference/audition records need reconciliation rather than another sound hunt by default. The manga helpers are still proposals; no command in this document should be presented as runnable until implemented.

This master document supersedes ambiguous shorthand for planning, especially the term “source time” and the distinction between current and legacy compiler checks. It does not rewrite project operating files, invalidate existing approved media or authorise a production change. Its deliverable is a coherent backlog and evidence trail that Claude can review without repeating the entire session.
