# Footage and asset pipeline audit roadmap

2 December 2026. Prepared for the project pipeline agent. The creator requested plans and reports only. No proposed fix is implemented or authorised by this report; production sources, media, indexes, scripts and renderer files remain unchanged.

**Main finding.** The existing pipeline already downloads selected ranges, stores reusable cuts, generates local descriptions and searches footage. The next improvement should connect those capabilities to a precise visual requirement and an explicit review result. A detected shot, a playable file, a generated title and a good clip for a particular beat are different things.

The preceding editing review identified face-losing hook zooms, an unclear dark action crop, low cards, short gags and detached sound cues. This audit examines how intake, clipping, search and handoffs allow those problems through. It does not repeat the entire reference-editing comparison or extend into script rewriting, analytics collection or publication.

**Report pack and reading order**

| Read | Report | Purpose |
|---|---|---|
| 1 | This roadmap | Decisions, current evidence and implementation priorities. |
| 2 | [Clipping report](clipping/CLIPPING_REPORT.md) | Boundary detection, useful ranges, handles, imported cuts, intentional sequences and a bounded six-file inspection. |
| 3 | [Retrieval report](retrieval/RETRIEVAL_REPORT.md) | Search identity errors, uncertain labels, source-index differences and how to return useful candidates. |
| 4 | [Asset intake report](ASSET_INTAKE_REPORT.md) | Quality requirements, precise range identity, manifests, local reuse, manga and sound readiness. |
| 5 | [Handoff and QA report](handoff/HANDOFF_QA_REPORT.md) | Active compiler checks, structured shot requirements, reading time, phone placement and revision-specific review. |

Related reports: [Editing comparison](../editing_audit_2026-12-02/EDITING_COMPARISON.md) and [Manga asset roadmap](../../MANGA_ASSET_ROADMAP.md). Specialist reports include source-line references and distinguish observations from proposed behaviour.

**Current snapshot**

The bank was queried through SQLite read-only connections. No indexing, export, naming, download or encoding command was started. Small selected frames and media probes were used for evidence.

| Measure | Observed | Meaning and limit |
|---|---:|---|
| Bank asset records | 766 | Content-addressed asset records, not 766 independently reviewed full source episodes. |
| Recorded file paths | 884 | Multiple paths may refer to the same content. |
| Candidate range rows | 408 | Technical ranges, not 408 editorial approvals. |
| Rows with a saved clip path | 400 | 379 imported originals and 21 new encoded cuts; a path field alone is not proof of correct content for a beat. |
| Rows with generated titles | 379 | Naming coverage, not identity/expression accuracy. |
| Recorded human reviews | 0 | No positive or negative review is stored on these rows. This does not claim nobody has ever looked at the footage elsewhere. |
| Imported useful intervals shorter than 0.8 s | 158 | Default minimum-duration search can hide them, even though a brief hook accent may need one. |

The latest `captions/last_run.json` reports PASS with zero generated and zero cached requests. That describes the latest operation; it is not a replacement for the database's actual label coverage. Older onboarding/verification counts should not be treated as the current inventory.

**What the clipping audit changes about the plan**

Scene detection is a preparation step, not the definition of a useful moment. New windows use a low-resolution 12 fps scene pass, guards and duration limits. Imported ready clips follow different rules and can contain handles, very short useful intervals or long sequences. A file lasting two seconds can contain only a fraction of a second of the intended shot. The builder must use its returned usable range, not start every file at zero.

The important OP3 interval at source 26.5067–30.0767 s is present in the bank. Selected frames show the progression through purple effects, Star Platinum and Jotaro/group imagery. Preserve the creator's bookmark and its intended use. A transition detector may flag several visual states inside a clip; that is a review cue, not an instruction to reject every sequence or split away the important latter part.

Keep two separate concepts: `single_shot` and `intentional_sequence`. A sequence can be useful when the transition itself is the hook. A single-shot face request should not receive an unexplained multi-shot clip just because the preview looks right.

The report proposes a small hand-labelled benchmark before changing scene thresholds or rebuilding the whole bank. It should include hard cuts, flashes, dissolves, moving faces, subsecond accents and the creator's important OP3 sequence. The six inspected files provide examples, not a statistically representative error rate.

**What the retrieval audit changes about the plan**

Read-only lexical tests found that artist-style metadata can contaminate person searches: an `araki` query matches anime rows carrying an Araki-style tag. A `bucciarati serious` lexical query can match rows with only the expression token. These results describe the inspected lexical path, not a fresh benchmark of the default semantic model.

Separate subject identity, artist/style, expression, action, setting and provenance. Machine labels remain candidates. Search should expose why a candidate matched and which requested properties remain unverified. Use a compact shortlist and a chronological strip of the actual usable interval, then review only the selected candidates. Do not manually relabel the entire collection in chat.

The current motion boost under `--hooks` does not establish hook quality. Preserve creator-marked moments explicitly rather than hoping generic movement scores rank them. A source-level character mention also does not prove that character appears in the returned shot.

**Proposed priorities**

| Priority | Proposed work | Why it comes first | Acceptance evidence |
|---|---|---|---|
| 1 | Define the minimal beat/asset handoff using the current plan format. | Search cannot choose a useful shot without subject, purpose, duration and crop requirements. | One request states who/object/action, required expression, face required/optional/unnecessary, final duration and text restrictions; one result returns explicit source/file/output clocks and unresolved requirements. |
| 2 | Separate subject identity from broad search metadata and show review status. | Style tags and partial-token matches can produce persuasive but wrong results. | A small benchmark includes Araki on camera, Bucciarati serious, Diavolo panic and the curated OP3 hook; unrelated style tags never count as identity proof. Semantic and lexical results are evaluated separately. |
| 3 | Return the usable moment with chronological evidence. | Handles, mixed scenes and fixed previews can make the right file look like the wrong shot. | Imported file-relative offsets and new-cut offsets are respected. Entry/middle/end samples support the proposed range. A short usable range is labelled as such; an intentional sequence stays intact. |
| 4 | Benchmark boundary detection and add sequence-aware review. | Changing thresholds without ground truth can lose short moments or fragment useful transitions. | Manually labelled examples compare missed/false boundaries and actual usable duration. Preserve the OP3 bookmark. Do not re-encode the full library as the first experiment. |
| 5 | Make intake request-driven and technically truthful. | The downloader's 1080p ceiling, manual log and existing-file handling do not guarantee the requested quality. | Reuse a local source, flag a lower-resolution fallback, reject invalid media, preserve fractional range identity and resume without duplicate records. |
| 6 | Align checks with the active compiler and actual transformed crop. | Current builds can satisfy motion rules while losing a face or showing an unreadable card. | A late face-losing zoom fails review even if earlier samples passed. Essential content survives a labelled phone-interface stress overlay; settled hold is reported separately from entrance. |
| 7 | Use existing beat/word SFX bindings; add layer/event targets only where needed. | Current briefs use baked/manual cue times despite partial binding support already existing. | Moving a card or changing speed updates its cue exactly once. Technical sound checks and actual listening remain separate results. |
| 8 | Save revision-specific review and reuse unchanged work. | Repeating whole-library analysis and whole-video review wastes time and hides which version passed. | Crop changes reopen the affected visual review; cue/mix changes reopen relevant audio review. Unchanged source/range approvals remain reusable, while final export approval tracks its exact revision. |

This order is a dependency roadmap, not permission to change active production projects. After the coordinator chooses implementation scope, take one small ticket at a time and keep proof with its report. The immediate report-only assignment ends with these documents.

**Contract to reuse across the stages**

Each selected asset needs stable identity/path/hash, beat ID and visual job, named subject or object, required/optional face, expression/action, source interval, file-relative usable interval, required output duration, playback rate, crop guidance and unresolved flags. Label all clocks explicitly: source seconds, ready-file seconds and output seconds are not interchangeable.

The source may pass selection while its animated composition fails. Asset review should establish that the desired content exists in a useful interval. The builder's review should establish that zoom, placement, captions and other layers keep it understandable. QA should record technical checks, visual review and listening separately rather than compressing them into an ambiguous PASS.

Use the structured shot/move fields and existing sound binding where they fit. Extend current tooling instead of introducing another bank, renderer or downloader application. The handoff report shows which documented checks belong to the older compiler; switching compilers is not a safe shortcut because the legacy route has different video-card capabilities.

**Bounded pilot proposed for later implementation**

Use a small fixed set: an imported clip with handles, a subsecond useful range, a hard cut, a dissolve/flash, the curated OP3 sequence and a moving face that leaves a vertical crop. Add one subject search contaminated by an artist-style tag and one lower-resolution intake fallback. The pilot should test discovery, range handoff and final layout without a whole-bank reprocess.

Keep performance evidence scoped: search latency/query counts, selected-candidate acceptance, boundary errors against the labelled sample, repeated transfers avoided and reviewed ranges successfully reused. Do not invent retention uplift or claim motion/face percentages caused competitor views. The recent editing comparison supplies concrete comprehension failures to prevent, not a measured engagement formula.

**Related work to retain**

The existing manga plan already proposes a metadata-only scene index, selected originals, an 8–10 image ceiling, batch transfer, manifests and one contact-sheet review. Keep that plan and connect its results to this same asset contract. For sounds, the creator's replacement risers need preference/readiness records; measured duration/peaks never replace audition. Storage budgets and immutable source handling should remain explicit across stages, with no automatic source deletion or duplicate project copies.

All changes proposed here remain future work. The completed deliverable is a set of evidence-based reports and an ordered roadmap for the pipeline agent.
