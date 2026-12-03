# Manga asset workflow roadmap

Prepared for the Fermi Requiem pipeline agent on 2 December 2026.

Build a small, searchable manga reference index and one reusable downloader. For each approved Short, reuse existing assets, research only missing visuals, select at most 8–10 unique manga images, and download the selected originals in one batch. Grow the index through production rather than collecting whole chapters in advance.

This is an implementation proposal. The helpers and commands below are proposed interfaces, not installed tools. Image downloading remains paused; this assignment produces the roadmap only.

**How this fits the videos.** The creator supplies the script and narration. Moving footage remains the default background. Manga appears when it provides a clear face, a specific scene, a stand reveal, readable story dialogue, a comparison, or a payoff. Keep foreground subjects large, preserve caption space, and give important panels enough time to read. The builder decides timing, crops, motion and sound; the asset agent returns suitable originals and source records.

**Evidence has a separate purpose.** Manga can illustrate what happened in JoJo. An Araki interview claim still needs its verified quote record from `library/text/quotes.csv` and the relevant interview/source material. A manga speech bubble cannot replace that evidence.

**The working sequence**

| Step | Owner | Action and output |
|---|---|---|
| 1 | Builder | Map the supplied script to visual beats. Describe the subject, expression, action or dialogue needed and intended crop. |
| 2 | Asset agent | Search existing local assets and the manga index. Return a few relevant records, including verification status and local paths. |
| 3 | Asset agent | Research only uncovered beats. Record chapter/page when verified, a durable source page and the original image link. |
| 4 | Builder | Select the smallest useful set, normally no more than 8–10 unique manga originals. Put selections and their purposes in the project request. |
| 5 | Script | Download once, reuse existing originals, validate image files and update the manifest. Produce concise results and a labelled contact sheet. |
| 6 | Asset agent and builder | Review the actual images for story accuracy, expression, language, colour provenance and usable crop. Replace only failed selections. |
| 7 | Builder | Reference the accepted local paths in the project's existing asset/visual plan. Reuse one original for several crops where useful. |

Eight to ten is a ceiling, not a quota. A Short with four useful manga images and strong existing clips does not need six extra images. Several crops from one page still count as one downloaded original. Araki portraits, interview evidence and face clips use their existing asset routes rather than being forced into the manga index.

**Examples of images to find**

These are proposed filenames and search targets, not downloaded files or verified source matches. They show the level of specificity expected from an asset request. Use scene names until chapter/page numbers have been checked; never invent those numbers. The following sets are illustrative asset requests, not a decision to produce these topics again.

| Topic | Example image name | What the image needs to do |
|---|---|---|
| Diavolo punishment | `diavolo_punishment_diavolo_panicked_face_01.png` | Large frightened face for the opening or a reaction beat; facial detail must survive a vertical crop. |
| Diavolo punishment | `diavolo_punishment_ger_confronts_diavolo_01.png` | Establish the characters involved in the punishment without relying on an unrelated fight panel. |
| Diavolo punishment | `diavolo_punishment_gold_experience_requiem_closeup_01.png` | Clear stand identification or power reveal. |
| Diavolo punishment | `diavolo_punishment_death_loop_stabbing_01.png` | The specific stabbing encounter, selected for recognition without needing graphic detail. |
| Diavolo punishment | `diavolo_punishment_hospital_autopsy_01.png` | Recognisable hospital/autopsy context for that narration beat. |
| Diavolo punishment | `diavolo_punishment_little_girl_encounter_01.png` | The encounter and Diavolo's reaction; select the relevant moment rather than a generic child image. |
| Diavolo punishment | `diavolo_punishment_traffic_death_01.png` | Traffic/car encounter if explicitly referenced in the script. |
| Diavolo punishment | `diavolo_punishment_king_crimson_reveal_01.png` | An earlier-power comparison only when the narration calls for it. |
| Bucciarati gang money | `bucciarati_gang_money_libeccio_gang_table_01.png` | Establish the restaurant and the group in one readable composition. |
| Bucciarati gang money | `bucciarati_gang_money_bucciarati_meets_giorno_01.png` | Show their meeting when the script refers to it; identify the correct encounter. |
| Bucciarati gang money | `bucciarati_gang_money_bucciarati_serious_face_01.png` | Serious reaction or emphasis, with room for captions. |
| Bucciarati gang money | `bucciarati_gang_money_bucciarati_calm_face_01.png` | Calm expression for a contrasting beat, if a suitable panel is found. |
| Bucciarati gang money | `bucciarati_gang_money_fugo_teaches_narancia_math_01.png` | Recognisable Fugo/Narancia lesson for the everyday-life or joke beat. |
| Bucciarati gang money | `bucciarati_gang_money_narancia_math_reaction_01.png` | Close reaction from that scene; crop the same source page if it already covers this need. |
| Valentine right | `valentine_right_valentine_us_flag_01.png` | Valentine and the flag in a composition that actually connects them. |
| Valentine right | `valentine_right_first_napkin_speech_01.png` | Relevant napkin dialogue; English bubbles must be readable when used as story evidence. |
| Valentine right | `valentine_right_valentine_serious_face_01.png` | Proud/serious face that suits the argument or opening. |
| Valentine right | `valentine_right_valentine_angry_face_01.png` | Clearly angry expression if the script needs it; do not relabel a neutral face. |
| Valentine right | `valentine_right_d4c_closeup_01.png` | Clean, recognisable stand detail for a power or comparison beat. |
| Valentine right | `valentine_right_pucci_serious_face_01.png` | Pucci comparison only if the supplied narration makes that comparison. |

The existing `library/sources/manga/valentine_right/valentine_right_d4c_reveal_1.png` is a reuse candidate. Its manifest records 384 × 1059 px, coloured, with no dialogue bubbles. Keep its current name. Its narrow width needs a crop check before using it as a large foreground image; the long side alone does not establish suitability.

For an eight-image Diavolo request, the first eight rows show possible needs. The builder should omit any row that does not serve the supplied narration. For the gang or Valentine topics, six suitable originals may already cover the whole Short. Add a targeted dialogue panel only when the script calls for it, rather than filling a numerical quota.

**Selection standards**

| Attribute | Rule |
|---|---|
| Artwork | Prefer the official digital colour edition. Record how colouring provenance was established. Exclude fan art, AI images and unofficial recolours. |
| Source | Prefer a relevant accessible official source; use JoJo Wiki file pages/galleries for identified manga images. A publisher link is useful only if it actually provides the selected image. |
| Language | Prefer English dialogue. Require readable English when a dialogue panel is meant to be read. A dialogue-free face may work regardless of the surrounding page's language. |
| Translation | Record official translation, fan translation or unknown separately from colouring provenance. Official colouring does not establish an official English translation. |
| Resolution | Prefer an original with a long side of at least 1000 px. Also inspect the useful face/panel crop; a large page can contain a tiny face. Never upscale to claim compliance. |
| Composition | Prefer a clear subject, useful expression and room for vertical framing/captions. Keep dialogue and essential art intact. |
| Authenticity | Preserve the original. Label derived crops; do not alter manga dialogue or create a fake quotation panel. |
| Rights | Record the actual owner/licence information and any uncertainty. Public hosting or Wiki fair-use hosting does not establish a commercial-use licence. |

If a source page contains several needed panels, download that original once and let the builder crop it. Keep the original format where practical. The `.png` names above are examples: a JPEG original stays `.jpg` unless an explicitly recorded conversion is needed.

**Proposed files and data**

Use the existing `WORK/claude_pipeline_rebuild_2026-11-30/` tooling pattern. `footage/footage_index.csv`, `tools/footage_find.py` and `tools/dl_clip.sh` already provide a useful model for ID-based lookup and selected downloading. Keep manga metadata separate so the footage CSV header and tools remain compatible.

| Proposed item | Purpose |
|---|---|
| `manga/manga_index.csv` | Small metadata index of relevant scenes/pages and available originals. |
| `tools/manga_find.py` | CSV keyword search with filters for local availability, colour, language and verification; default to at most eight concise matches. |
| `tools/dl_images.py` | Request-driven transfer, integrity checks, reuse, manifests and results. |
| Project `asset_requests.json` | Selected index IDs or explicit links, each connected to a script beat. |
| Project review outputs | A compact download report and labelled contact sheet with image IDs and dimensions. |

Suggested index fields:

```text
id,part,chapter,page,characters,scene,tags,source_url,image_url,colour_provenance,language,translation,verification,local_path,width,height,sha256,last_checked,notes
```

Use IDs such as `M0001`, distinct from footage IDs. Unknown chapter/page fields remain blank. Include aliases such as GER/Gold Experience Requiem and D4C/Dirty Deeds Done Dirt Cheap in tags. Use simple CSV filtering first; a database, embedding service and chapter crawler are unnecessary for the initial version.

`source_url` points to the human-readable file/source page; `image_url` points to the original downloadable image. Both belong in metadata so a stale direct link can be refreshed without rediscovering the scene. A chapter-only record is a research lead and stays `reference_only`. Other verification values can be `link_checked` and `content_checked`. Download status and project acceptance belong in the result report; downloading must not silently promote a reference to content-checked.

Each request contains a project slug and an asset list. Each asset has either an index ID or explicit source/image links, plus a filename, script beat and visual purpose. Include a preferred crop/expression and language requirement when relevant. Keep links in request data rather than editing downloader code for each video. If an indexed local file is reused, return its existing canonical path instead of renaming or duplicating it to match the requested example name.

Continue saving new originals under `library/sources/manga/<slug>/`. Preserve each folder's existing manifest header exactly:

```text
file,source_url,license,author,duration_or_size,what_it_shows,notes
```

Record dimensions/bytes in `duration_or_size`; put chapter/page, B/W or colour, full page or panel, English bubbles yes/no, translation status and processing in `notes`. A project that reuses an image from another slug records its canonical path and attribution reference in its own asset report rather than making a second original. Update shared CSVs through a single writer or file lock to avoid parallel-run corruption.

**Downloader behaviour**

1. Validate the request and destination paths. Dry-run lists downloads, local reuse and unresolved references before transferring bytes. More than ten unique source-image requests should fail with a concise request-validation message.
2. Fetch only selected originals, with at most four concurrent transfers, request timeouts and no more than two retries after the first attempt. Do not fetch full chapters or archives. Start with direct image links; add a source-specific resolver only when repeated production needs justify one.
3. Download to a temporary file. Decode the image, measure its real dimensions, calculate a checksum and reject HTML/error pages or corrupt files. Publish the finished file atomically after validation. Report undersized images for an editorial decision; never silently accept them as meeting the target.
4. Reuse valid indexed originals. Reruns skip successes, recheck missing or changed files, and resume unresolved items. Identical bytes should resolve to one canonical original; do not overwrite existing files with different bytes silently.
5. Preserve unrelated files and manifest entries. Write manifests using a CSV library and avoid duplicate rows on rerun. A failed transfer cannot be listed as saved.
6. Print one concise line per item and a final count. Example: `[3/8] reused M0012`, `[4/8] saved 1440x2160`, `[5/8] needs_refresh`. Keep full technical logs out of chat unless a failure needs diagnosis.
7. A stale URL becomes `needs_refresh`. Research that one record or use an already-supported resolver. Avoid repeated browser fallbacks. If the agent cannot reach the network, give the creator the same request and one command to run locally.
8. Produce one contact sheet and machine-readable results. The asset agent checks scene/expression/language/provenance; the builder checks the intended crop and readability. Technical validation and editorial acceptance remain separate results.

The proposed command shape, from the project root, is:

```bash
cd '/mnt/d/$JJFAD'
python3 WORK/claude_pipeline_rebuild_2026-11-30/tools/dl_images.py \
  --request '<project>/asset_requests.json' --dry-run
python3 WORK/claude_pipeline_rebuild_2026-11-30/tools/dl_images.py \
  --request '<project>/asset_requests.json'
```

`<project>` is a placeholder. Implement the helper and create a real request before giving these commands to the creator as runnable instructions.

**Implementation roadmap**

| Stage | Work | Completion check |
|---|---|---|
| 1 | Define the request/result format and implement the direct-image downloader. | A small mixed fixture batch saves valid images, rejects HTML/corrupt responses, reports failures and preserves an existing manifest. Validate traversal/path restrictions and the ten-image limit. |
| 2 | Implement reuse, checksums and resume. | A second run transfers none of the successful originals. Missing/changed files are detected. Duplicate content resolves to one canonical path. |
| 3 | Add the CSV index and search helper. Seed existing manga assets and only the next approved video's missing needs. | A scene query returns a bounded list with source pointers, availability and verification. Unknown chapter/page data stays unknown. |
| 4 | Add the contact sheet and project acceptance report. | One batch can be reviewed together. Rejections identify exact assets and reasons; only replacements need another pass. |
| 5 | Wire the request/results into the builder's current asset and visual plan. | The builder uses returned real paths, preserves the supplied script/audio and can reuse one original for several beats. No renderer/template rewrite is needed. |
| 6 | Run a small real project pilot when asset downloading resumes. | Stay within ten unique manga originals, log every saved file, review the intended crops and confirm an unchanged rerun reuses the accepted assets. |

Build and test stages 1–4 before changing the shared builder workflow. Coordinate the integration with the pipeline agent and active builder; preserve existing project files and manifests.

**Operating cost and storage**

Scripts handle HTTP transfers, dimensions, checksums, manifests, retries and contact sheets without model calls. Agents spend context on the approved script, a small set of search results, missing-scene research and one batch review. Download automation reduces repeated transfer/bookkeeping work; it does not choose the right story panel or prove official colouring by itself.

Keep originals in one canonical location and reference them across projects. Do not automatically duplicate media into each Remotion project or delete source assets. Grow the index when a useful scene is researched, even if its image is not downloaded. Defer chapter-wide indexing, OCR, semantic embeddings and automatic panel detection until actual query failures show a need.

**Pipeline handoff**

First implement the request format and direct-image downloader, then prove resume/reuse, then add search and contact-sheet review. The asset agent maintains scene references and selected source links; the builder asks for precise visuals and owns their use in the edit. The resulting workflow should turn a new Short into one small asset request, one batch download and one focused review.
