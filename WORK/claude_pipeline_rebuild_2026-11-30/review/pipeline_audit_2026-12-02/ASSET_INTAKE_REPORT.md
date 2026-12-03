# Asset intake report and proposed improvements

2 December 2026. Scope: how selected online/local sources become attributable, reusable assets for a supplied Fermi Requiem script. This is a report and implementation plan only. Downloading, asset processing and production changes remain paused.

**Current evidence**

| Component | Observed state | What it establishes |
|---|---|---|
| `tools/dl_clip.sh` | Downloads selected sections with one-second handles; can use footage IDs; caps format selection at 1080p. | Existing acquisition helper is a useful base; a new downloading application is unnecessary. |
| Footage download records | `footage/downloads.csv` has 3 rows; YouTube `_downloads_2026-12-01.csv` has 8 rows with a different schema. | These are separate records with no enforced shared identity. Counts do not establish completeness of the whole YouTube folder. |
| Requested manga folders | Diavolo and Bucciarati folders absent; Valentine folder has one image and one manifest row. | Manga intake is still sparse. The existing `MANGA_ASSET_ROADMAP.md` remains the implementation proposal. |
| Sound credits | `sfx/CREDITS.csv` has 17 rows, including both earlier composite risers. | The creator's rejection of those risers is not represented as an explicit selectable/rejected status in this manifest. |
| Replacement risers | Both `popular-riser.mp3` and `popular-riser-metallic-sound-effect.mp3` exist in `sfx/riser/`; neither appears among the 17 credit rows. | Their intake record needs source, readiness and usage information before an automated selector can distinguish them from the rejected composites. No new listening or licence check was performed here. |
| Storage limits | Download helper uses a 5 GB free-space check; clip-bank documentation uses an 8 GiB reserve and separate encode budget. | Stages currently use different reserve policies and units. A shared policy should be chosen by the coordinator. |

The existing manifest rows parse under their current headers. This audit did not fetch external media or reverify the licences named in those rows.

**Where the current downloader can mislead the next stage**

1. **A 1080p ceiling is not a 1080p minimum.** `dl_clip.sh:13` accepts formats at or below 1080p. It can successfully save a 720p stream even when an asset request requires at least 1080p. Preserve the helper, but add a request-specific minimum and measure the saved output before marking it compliant. An explicit fallback stays labelled as such.
2. **Subtitle flags do not clear embedded text.** At line 23, `--no-write-subs` and `--no-embed-subs` prevent separate subtitle handling; they cannot remove subtitles or a watermark already in the video pixels. Cleanliness remains a visual check on the selected usable interval.
3. **Blank range means full source.** Lines 25–32 download the complete video unless a range is given; only videos over ten minutes prompt. A short upload can still contain far more footage than the beat needs. The request should distinguish an intentional full source from a missing timestamp.
4. **An indexed on-disk source can still be downloaded.** The `--id` path at lines 45–57 reads URL/range/label, but does not reuse a valid row path or its status. A nonempty URL is enough to call the downloader. Check local availability before transfer.
5. **Fractional ranges can share a filename.** Line 29 drops fractional seconds from the handled-range suffix. Different subsecond requests with the same integer bounds and label can collide. Use a stable request/range identity with sufficient timestamp precision. This is a code-path risk, not a measured collision incident.
6. **Logging is not output validation.** Lines 36–39 take the returned path and append a CSV line without decoding the result or checking its video streams/duration. Logging also uses shell string concatenation, which is fragile for commas. Use proper CSV writing, idempotent success records and a separate failure result.

**Proposed intake contract**

Keep the existing manga and YouTube attribution headers. Add a small request/result record alongside them rather than replacing all historical manifests. One request states the project/beat, required subject or object, expression/action, visual role, minimum resolution, text restrictions, preferred colour/language, usable duration and allowed fallback.

Each result returns the canonical local path, source URL, source interval, file-relative usable in/out, measured dimensions/duration, provenance record and separate status fields:

| Status dimension | Examples |
|---|---|
| Acquisition | local reuse, downloaded, missing, needs link refresh |
| Technical checks | readable media, dimensions measured, duration sufficient, failed |
| Editorial checks | candidate, accepted for this beat, rejected with reason |
| Rights/source information | recorded, unknown, needs specific follow-up |

Do not turn a technical PASS into editorial acceptance. Keep `unknown` values visible so a successful transfer cannot invent the scene, character, translation or rights provenance.

**Sound selection needs a usable library record**

Retain the current credits and add selection metadata keyed to the canonical sound path: category, short description, active duration/onset, suitable narrative uses, creator preference and listening status. Rejected effects should remain traceable but should not be default suggestions. Replacement files need records rather than being silently treated as preferred because their filenames contain “popular.”

Technical trimming/peak checks and an actual listening review answer different questions. A valid 1.4-second composite can still be an unsuitable riser. The previous editing audit established cue-timing concerns, not a completed audition of the mix. Proposed work should connect selected effects to visual/spoken event IDs using the already available `sfxPlan` support before introducing another mixer.

**Implementation order and acceptance**

| Order | Proposed work | Acceptance condition |
|---|---|---|
| 1 | Define one small request/result contract and reuse local assets first. | A local valid source is returned without a new transfer; the result preserves its real usable interval and attribution. |
| 2 | Validate actual downloaded media and request-specific quality. | A technically valid 720p file does not satisfy a 1080p minimum; corrupt/empty media cannot appear as saved success. |
| 3 | Preserve precise request identity and make logging resumable. | Two fractional ranges cannot accidentally claim the same file; rerunning a successful request adds no duplicate success row or unnecessary copy. |
| 4 | Implement the existing manga roadmap with the same result semantics. | A project selects at most ten unique originals, reuses known files and reviews one compact sheet. Unknown chapter/page remains unknown. |
| 5 | Record creator sound preferences and audition status. | Rejected risers are excluded from default selection; replacements have source/readiness records; unheard audio remains explicitly unauditioned. |
| 6 | Align disk reserve/budget policy between stages. | Intake and clipping report the same chosen reserve clearly, stop before crossing it, and never delete unrelated sources to continue. |

Proof should be a small mixed batch containing one reused asset, one insufficient-resolution source, one failed transfer, two nearby fractional intervals and one unchanged rerun. These are proposed acceptance cases, not jobs run during this report-only task.

**Next handoff**

The asset agent returns usable intervals and composition guidance; the builder checks the actual crop over time. The manga roadmap, retrieval report, clipping report and handoff QA report should share this contract. Extend existing tools after review instead of creating separate applications for downloading, clipping and preparing each video.

Source references: `tools/dl_clip.sh:9–13,23–39,45–57`; `WORK/clipbank/README.md` download/update, search and budget sections; the four manifests counted above; `tools/trim_and_mix.py:13–20,100–105`; prior `review/editing_audit_2026-12-02/EDITING_COMPARISON.md`. Source paths are relative to `WORK/claude_pipeline_rebuild_2026-11-30/` except explicitly prefixed `WORK/` and `library/` paths.
