# Footage retrieval and indexing audit

2 December 2026. Report and implementation plan only. No bank command, model call, caption job, download, source change, index update or proposed fix was run. SQLite was opened using a `mode=ro` URI. Current metadata was processed locally; only aggregates and bounded examples were inspected.

**Main finding.** The bank has useful storage, stable IDs, reusable paths, source ranges and automatic descriptions. Its current search is a candidate finder, not a verified character/expression selector. Metadata fields of different trust and meaning are mixed into the same search text. Consequently, an author-style tag can retrieve anime character footage for an author query, and a two-word request can return clips matching only the adjective. The builder must not interpret a search result or ready file as proof that the requested subject and framing are present.

**Current snapshot**

| Item | Read-only finding |
|---|---:|
| Bank assets | 766 |
| Active shot rows with embeddings | 408 |
| Shot rows with generated titles | 379 |
| Rows with a stored clip path | 400 |
| Human-kept / human-dropped / unreviewed rows | 0 / 0 / 408 |
| Rows with human character labels | 0 |
| Machine text state `no_detected` / `uncertain` | 404 / 4 |
| Separate footage CSV | 245 rows: 141 sources and 104 shot references |
| Footage CSV confidence | 136 low; 109 medium |
| Footage CSV checking method | 104 title only; 32 description; 109 frames viewed |

The 400 stored paths are database population, not a fresh full-bank validity or duration check. Selected search results were checked for file existence. The 379 titles show caption population; a latest caption run with zero new/cached rows describes that operation and cannot establish whole-bank coverage. No caption accuracy rate is claimed.

**Read-only query probes**

The following reproduce the bank's lexical scoring and active/source/text/ready filters directly against read-only metadata. They emulate `--lexical --ready-only --no-text`, including the default minimum 0.8-second range; they do not run the CLI or exercise semantic vectors. Counts describe the eligible lexical candidate pool before the result limit.

| Query | Diagnostic result | Interpretation |
|---|---|---|
| `diavolo panic` | No ready lexical matches. | Does not prove the requested footage is absent from disk. The prepared bank's searchable metadata does not cover this request. |
| `bucciarati serious` | 17 partial-token matches; top sample results are automatically titled as Johnny/Gyro close-ups, matching `serious` alone. | Lexical search accepts any nonzero token overlap, rather than requiring the named subject. |
| `araki` | 51 matches, including SBR footage automatically labelled as Gyro or Johnny. | A source metadata tag `araki_hirohiko_(style)` is interpreted as a content match. Author style and the actual author appearing on camera need different fields. |
| `star platinum jotaro` | 42 matches; the creator-curated Egypt hook ranks first in this lexical probe. Other partial matches contain only `star`. | Explicit curation makes the important hook discoverable; partial-token fallback still needs clear presentation. |

Exact example: row `02943d44ebe6ce2a6878814c`, asset name `sbr_e01_s0387`, has generated title “Gyro Zeppeli in a tense standoff,” an identity-uncertain caption, a useful range of about 4.463 seconds, and source metadata containing `araki_hirohiko_(style)`. It ranks at the top of the lexical author-query probe because `find` searches all source metadata. Automatic titles are model output, not identity verification.

The protected Egypt hook is present as active row `ed2a4b53b07151059c156910`, source range 26.5067–30.0767 s, with `creator_curation` label “Egypt hook Star Platinum to Jotaro.” Its ready file exists. It has `clip_in=0`, `clip_out=3.570` because this row is a newly encoded source range. Its database human-review state remains 0: creator curation in tags and formal review state are separate current mechanisms.

The separate footage CSV has 15 `diavolo` matches, including 12 shot references; their expressions include shocked, angry, calm and talking, not panic. `bucciarati` has three matches and no populated expression field. Requests containing `panic` or `serious` can fail because the vocabulary or shot coverage is missing. Absence of a keyword should trigger a bounded fallback search or a missing-metadata result, not an immediate new download.

**Verified code behaviour and gaps**

| Area | Code evidence | Why it matters |
|---|---|---|
| Read commands can initialise storage | `WORK/clipbank/cli.py:226–231`; `core.py:90–118` | CLI startup creates folders/lock file and initialises/migrates the DB even for find/status. A strict read-only audit should use read-only SQL rather than invoke those commands. This does not mean ordinary production search is unsafe. |
| Active candidates | `cli.py:23–29` | Search requires an embedding, non-dropped review state and membership in the active shot list. Indexed sources and CSV references do not automatically become searchable ready bank clips. |
| Ready is file existence | `cli.py:49–51` | Search's ready check is path existence; it is not fresh decoding, valid-range, subject, expression or crop approval. |
| Character filter is broad substring | `cli.py:47–55` | `--char` can match source names, paths, metadata, style tags, model descriptions or human labels. It does not require reviewed character identity in the selected shot. |
| Partial lexical matching | `cli.py:56–60` | A clip matching only “serious” can be a result for a named-character request. Semantic similarity is also a ranking measure, not a character-verification probability. |
| Hook score rewards motion | `cli.py:59–60` | `--hooks` adds up to 0.08 for motion; it has no explicit face/action readability or creator-curated priority component. Fast motion can still be incomprehensible after a vertical crop. |
| Description uncertainty is hidden | `caption.py:159–165`; `cli.py:61–68` | Caption JSON retains uncertainty, action, setting and character predictions, but `find` does not return those fields. Only title/description from the generated result enter its text. A confident-sounding title can be shown without its uncertainty note. |
| Sparse text detection | `vision.py:95–117` | Default vision analysis samples 30% and 70% of a range, using the lower 30% of each sampled image for outlined-text scoring. This cannot establish that every frame and every region is subtitle/watermark-free. |
| Explicit review is separate | `cli.py:105–117`; `caption.py:162` | Generated captions deliberately remain automatic. A keep decision can store human character/text labels; the current bank has not recorded those decisions. |
| Source and clip clock | `cli.py:62–65` | Original prepared files return useful ranges such as 1.0–1.5 s inside a longer handled MP4; newly encoded clips use 0-based local ranges. Ignoring `clip_in` can show the wrong half-second or neighbouring footage. |
| CSV search differs from bank search | `tools/footage_find.py:14–25` | CSV lookup requires all supplied argument strings somewhere in the row, ranks official sources and faces, and returns up to 40. It has no strict shot-only, clean-text, expression, confidence or reviewed filter. A source-level hit is not an exact clip boundary. |
| Face helper is advisory | `tools/face_scan.py:18–49` | It chooses the largest detected face per sample and reports a longest run, but computes median anchors across all detections, not only that run. It has no identity/expression check or temporal subject tracking. A median across different faces can misframe the chosen person. |

The anime cascade's documented misses include profiles, tiny/masked faces and non-human Stands (`face_scan.py:9–11`). A “no face” result is not equivalent to an unusable shot. Conversely, detecting any face does not establish the named person, correct expression or readable full action. The helper also does not verify the final 9:16 crop under the renderer's zoom/pan.

**Proposed retrieval contract**

Separate required constraints from descriptive preference. A request should specify subject/identity status required, face optional/required/none, expression, action or object, framing, useful duration, text/watermark requirements and intended use (hook, evidence, reaction, context). Explicitly permit an alternative only where the builder has said it is acceptable.

Return a few candidates with these distinct fields:

- Stable clip ID, canonical source/ready paths, source range, clip-local in/out range, and timebase.
- Candidate character labels and their source; reviewed character labels separately. Author/style tags remain style metadata, never identity.
- Action, setting, framing and expression candidates; caption uncertainty visible alongside the title.
- Face/action visibility interval and crop guidance when reviewed. An optional face detector remains a hint.
- Text/watermark state with method and sample coverage. `sampled_no_text` should remain distinguishable from reviewed clear content.
- Technical readiness, editorial review, creator-curation and per-project suitability as separate states.
- Matched fields and reason for ranking: full subject match, descriptive-only fallback, semantic resemblance or explicit curated match.

Do not make every current clip disappear behind a new verified-only default when all review states are zero. Offer a strict mode and a clearly labelled unreviewed candidate mode. A strict no-result answer should say which requirement is unverified and show a small fallback set only when requested.

Use the footage CSV as a source/shot locator and the bank as the reusable media catalogue. Add a cross-reference by source URL/content ID and source time; do not duplicate every record manually or assume that similar filenames establish identity. Refresh only selected missing records. Keep exact-content deduplication; treat different encodes/crops as possible relatives rather than deleting them as duplicates.

**Cheapest first implementation roadmap**

| Stage | Proposed change | Acceptance evidence to collect later |
|---|---|---|
| 1 | Make trust and matching visible in existing search results. Surface uncertainty and matched field names; distinguish author/style labels. | `araki` does not present `araki_hirohiko_(style)` as proof of an on-camera author. A partial adjective match is labelled as a fallback. |
| 2 | Add optional strict subject and reviewed-only filters, with alias support for canonical names. | Exact character requests cannot silently pass on an adjective alone. Strict requests with missing verification return an explicit gap. Existing candidate search remains available. |
| 3 | Define one source-clock/clip-clock handoff consumed by the builder. | A handled clip with local in=1 starts on its useful range; a new cut starts at 0. Reusing the same ID does not change the intended timebase. |
| 4 | Add selected-candidate temporal and crop review. Review first/middle/last and relevant action changes, then the actual intended 9:16 framing. | A source face that leaves the frame under growth is flagged before production; an object-led shot can pass without a human face when its action is clear. |
| 5 | Add a small reviewed benchmark and creator-curated preference. Start with real recurring needs, including the Egypt hook, an Araki interview and uncertain character cases. | Compare top-five useful results, false subject matches and time to selection before/after. Report query-specific outcomes; do not extrapolate an accuracy percentage to the whole bank. |
| 6 | Bridge newly selected CSV shot references into bank coverage through the existing ingestion path, when authorised. | A chosen Diavolo/Bucciarati reference yields one reusable ready range and a consistent cross-reference; reruns reuse it. No whole-bank caption/encode rerun is required. |

The acceptance scenarios are proposed checks, not tests executed or fixes applied in this task. Semantic search, face detection and local caption generation were not rerun. The observed export-level crop problems are documented in the separate editing audit; this report explains why retrieval metadata alone would not have prevented them.
