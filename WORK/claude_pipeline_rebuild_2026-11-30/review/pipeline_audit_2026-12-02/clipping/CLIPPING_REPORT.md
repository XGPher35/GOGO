# Clipping audit and implementation plan

2 December 2026. Report only. Inspected clipping source, the existing bank through a read-only SQLite connection, and a bounded six-file media sample. No production job, re-encode, model call, source/index change or fix was performed.

**Conclusion.** Keep the existing resumable bank. Its source preservation, content IDs, cached work, partial-file handling and explicit trim offsets are useful. The main gap is treating technical scene windows as though they already express a useful, readable editorial moment. Improve range meaning and handoff checks before changing detectors or rebuilding the library.

**Current metadata snapshot**

| Measurement | Current observation |
|---|---:|
| Candidate rows | 408 |
| Rows with a materialized path | 400 |
| Original/prepared imports among materialized rows | 379 |
| Newly encoded NVENC cuts among materialized rows | 21 |
| Materialized useful ranges shorter than 0.8 s | 158, all original/prepared imports |
| Materialized useful ranges shorter than 0.5 s | 100 |
| Materialized useful ranges longer than 6 s | 33 |
| Human reviewed flags among materialized rows | 0 |

These are database counts, not a guarantee that all files are online, clean or suitable for a particular beat. Only six files were individually probed. A `reviewed=0` flag means approval is not recorded in this bank; it does not prove nobody has ever looked at the footage elsewhere.

The current new-cut default is 0.8–6 s, but that does not describe imported footage. `core.py:228–236` imports saved useful ranges before scene/window planning; the prepared-original path intentionally preserves existing media. `cli.py:41` and `cli.py:215` filter out ranges below 0.8 s by default during search. Short imports are retained but normally hidden; they are not evidence that the new cutter violated its configured minimum.

**Findings and proposed changes**

| Finding | Evidence | Proposed implementation |
|---|---|---|
| Scene detection and useful actions are different units. | `core.py:76–85` uses FFmpeg scene-score changes. No face, action-completion or narrative-purpose check is part of this pass. | Retain technical shot boundaries, then add an independently reviewed useful interval or virtual sequence for each intended purpose. |
| Short valid moments can be dropped by the new planner. | `core.py:47–62`: trim 0.09 s at each edge and reject remaining length below 0.8 s. Thus a raw 0.9 s scene becomes 0.72 s and is discarded. | Preserve short-shot metadata as microshot candidates. Expose them intentionally for accents/hooks; do not make them default phrase-length footage or blanket-lower the entire bank minimum. |
| Low-rate detection cannot establish exact editorial boundaries. | CLI default is 12 fps, threshold 0.3 (`cli.py:206–208`); detection uses scaled 320px footage (`core.py:78`). Twelve samples per second imply an approximately 83 ms sampling grid. | Benchmark a bounded anime/OP sample against labelled cuts, flashes and dissolves. Refine only uncertain boundaries at higher temporal resolution. |
| A useful moment can cross technical cuts. | `window_ranges` explicitly never joins across detected cuts (`core.py:48`). Long intervals are split into balanced pieces rather than action-aware pieces. | Add a separate sequence recipe referencing original source ranges or ordered child clips, preserving originals. A connected Star Platinum → Jotaro action should be retrievable as a sequence even if technically several shots. |
| Imported files contain handles and highly variable useful durations. | `legacy_range` converts original source times into local file offsets (`core.py:66–72`). Prepared clips can retain whole files; useful range may be only a fraction. | Keep source range, encoded-file origin and usable local interval as explicitly named fields. Validate `0 ≤ clip_in < clip_out ≤ playable_video_end`. Builder uses the returned local interval, never assumes zero. |
| Ready cuts do not all have identical audio policy. | New cuts map only video and use `-an` (`core.py:293–294`). Original imports are hard links/references and retain their original streams (`core.py:256–273`). | Return `has_audio` and intended playback policy. Default source audio muted in narration projects; explicitly opt into a justified original sound. A silent bank encode is intentional, not proof of a missing-source-audio bug. |
| Duration checks are useful but not editorial QA. | New encode promotion probes actual video and allows a 0.2 s duration difference (`core.py:298–303`). | Add decoded beginning/end-frame validation and record playable video bounds/PTS. Use a frame-relative tolerance appropriate to clip length; 0.2 s is a large fraction of an 0.8 s clip. |
| Sparse samples can miss edge contamination or expression changes. | New visual analysis samples 30%/70% (`vision.py:95–101`); captions generally sample 15%/50%/85% (`caption.py:62–71`). | Keep cheap samples for bulk indexing, but generate a denser temporal strip for a selected candidate, especially first/last frames and moving faces. Do not run expensive dense review over the whole bank. |

**The important OP3 sequence**

The present OP3 indexed source (`asset_id=8ef4516dd1e324666e2f1b72`, 91.421 s, 3840×2160, 60 fps) includes a materialized candidate at source **26.5067–30.0767 s**, ID `ed2a4b53b07151059c156910`. Fresh samples show purple stairs/effects at the start, Star Platinum midway, and Jotaro/the group near the end. The user's approximately 28-second request is therefore covered by a bank interval containing the relevant visual sequence. This does not establish that the desired latter inpoint or full transition is protected by search/review metadata. Adjacent intervals include 19.9167–25.6600 and 30.7567–31.7433; the intervening gaps must not be presumed meaningless.

The retrieval audit confirms that this row already has a `creator_curation` tag naming the Egypt hook. Preserve that existing bookmark and promote its intended interval into a structured sequence record after checking the desired start/end; do not create another physical duplicate. Distinguish `clip_kind=single_shot` from `intentional_sequence`: finding multiple visual changes is a review flag, not an instruction to split or reject a creator-approved sequence. Do not rerun or download the entire OP merely because a search name is missing. Cross-reference the original/cut identities and footage-index IDs.

**Six-file boundary sample**

`boundary_samples.jpg` shows file start, useful start, useful midpoint, near-useful-end and an after-range/near-end sample. `boundary_probes.json` records paths, metadata and exact requested sample times. Near-end samples deliberately remain several frames inside the playable end; these are temporal probes rather than a proof of frame-exact output boundaries.

| Sample | Probe result | Practical consequence |
|---|---|---|
| Imported `sbr_e01_s1091` | File about 2.210 s; useful local interval 1.000–1.208 s. First frame shows a wider Johnny/horse shot; useful interval is an eye close-up. | Playing from zero would select a different framing from the useful record. The 0.208 s eye detail is an accent candidate, not a normal two-second face clip. |
| Imported `sbr_e01_s0550` | File about 2.210 s; useful interval 1.000–1.208 s. A post-range sample changes towards riding imagery. | The one-second handles are real surrounding content, not harmless padding. Respect both in and out. |
| OP3 source 26.5067–30.0767 | Ready video about 3.567 s; stairs/effect → Star Platinum → Jotaro/group. | Preserve this as an intentional transition sequence when requested. A single midpoint preview cannot explain the whole action or the valuable latter section. |
| OP3 source 47.5900–48.4100 | Ready video about 0.817 s; changing stand/Jotaro composition. | A valid near-minimum clip still needs enough usable settled context for the intended beat. File duration alone does not establish readability. |
| Imported `sbr_e01_s0360` | File about 65.857 s; useful interval 1.000–64.856 s spans a room, dialogue close-ups and barred-window action in the selected samples. | An imported row can contain many visual events. Do not hand its generic first frame to the builder as though it identified the whole 63.856-second useful range. Review/bookmark a specific subrange. |
| OP3 source 4.7244–9.3589 | Ready video about 4.633 s; separate character/stand poses appear across the interval. | Balanced windows can contain multiple semantic moments when scene detection misses or intentionally groups changes. Treat the chosen interval as a candidate, not automatic single-shot truth. |

All six selected files had decodable video at the sampled positions. The three selected original imports retain audio; the three newly encoded OP3 cuts are video-only, consistent with the code. New-cut video PTS starts around 0.016 s and sampled legacy files around 0.041 s. Those offsets are small, but illustrate why format duration and an assumed zero first PTS are not complete timing evidence. The sample does not establish full-bank validity, audio synchronisation or clean text/watermark status.

**First-N clipping helper**

`/home/arjit/Documents/AutomationPipelines/clipping/clip_first.sh` is an extraction convenience, not a replacement for the bank. It takes only an initial duration, outputs next to the input, and supports exact/copy/fast modes. It has no arbitrary start/end interface, semantic selection, manifest, resume policy or bank trim-offset handoff.

The current copy command still contains output-side `-ss 0` (`clip_first.sh:20`). The earlier session reported an empty 261-byte MP4 for one test; that historical failure was not re-run here. Its success footer checks only format duration (`:31–32`), which is weaker than requiring a decodable video stream. Plan a future isolated test against the known failing source before making a universal claim about copy mode. If retained, validate video-stream existence and decoded frames, add explicit start/end and output controls, and reserve stream copy for appropriately tested rough cuts. Exact mode re-encodes; its label alone does not prove a semantically correct window.

**Cheapest first roadmap**

| Stage | Work to implement later | Acceptance criterion |
|---|---|---|
| 1 | Define a clipping handoff contract: source path/in/out, ready file path, local clip_in/out, useful duration, handles, video bounds, audio policy and review status. | A handled original and a new encode both play the intended useful interval in the builder without another cut. |
| 2 | Build a bounded ground-truth set: hard cut, dissolve, flash, subsecond reaction, long dialogue, moving face and the OP3 hook sequence. | Each has labelled technical boundaries and a separately labelled complete useful action. No whole-library job is required. |
| 3 | Improve selected-candidate review strips and beginning/end validation. | The reviewer can catch a wrong preceding/following shot, a face leaving the crop and an insufficient usable duration before it enters a project. |
| 4 | Add microshot and virtual-sequence records. | Valuable subsecond moments remain intentionally retrievable; a multi-shot action can be selected as one editorial unit without duplicating video. |
| 5 | Benchmark detection refinements against the same labels. | Measure missed cuts, false splits, lost useful actions, decode/encode time and storage. Choose settings from the tradeoff, rather than raising scene rate everywhere. |
| 6 | Add a creator correction route: source + approximate time + requested content. | “The Star Platinum → Jotaro sequence around 28 s” becomes one verified reusable range/sequence and a searchable note, without processing the whole source again. |

**Future checks to run when implementation is authorized**

- Legacy handles: a file with one-second handles must produce the intended useful first frame at `clip_in`, and not accidentally play the previous shot.
- Microshots: a useful 0.5 s reaction must be retained as a microshot, hidden from a two-second dialogue query, and retrievable for an explicitly short accent.
- Multishot action: a labelled cross-cut action must survive as a sequence, even while its technical shot children stay separate.
- Boundaries: flash/dissolve fixtures should distinguish transition contamination from a new stable scene; compare exact source frames with ready-cut first/last decoded frames.
- Technical validity: empty-video MP4, truncated media, nonzero starting PTS and duration mismatch must not be promoted as a successful usable cut.
- Resume/storage: unchanged successful results reuse their IDs/media; interrupted work cannot become ready; source bytes and originals remain unchanged.

These are proposed acceptance checks, not tests executed in this audit. The strongest immediate gain is a truthful clipping handoff and selected-range review; a new detector or wholesale recut is not yet justified.
