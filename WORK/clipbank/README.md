# Reusable clip bank

Local batch jobs prepare footage for future Shorts. No Gemini/OpenAI API, per-clip ChatGPT work, automatic model download, or paid model service. The agent sets up/audits automation; local Ollama writes clip names and descriptions.

## Run the batch

### New downloads: one command

Save new footage anywhere under `library/sources/` (normally `library/sources/youtube/`). Run from the workspace root in the regular GPU/Ollama terminal:

```bash
bash WORK/clipbank_update.sh "NEW_VIDEO.mp4"
```

The optional argument matches a filename or folder path. Omit it to process all eligible footage, including the existing backlog. The wrapper scans, indexes, cuts, names the ready clips with local Qwen, and refreshes the central CSV. It retains completed work on reruns. All outputs stay in `library/clips/_bank/`; source files stay where downloaded. It also names ready clips after a disk-budget pause, then returns the pause exit code. Default reserve8GiB/new-encode cap5GiB still apply. No separate scan/export command or per-video project folder is needed.

The update wrapper now shows **four live terminal lines**, refreshed in place: stage/elapsed time, source, measured progress and latest result. Scene detection reports video time/percentage and a scene-only ETA when FFmpeg supplies speed; frame analysis/cutting/naming show available counts. It does not guess a whole-job ETA. A heartbeat keeps elapsed time moving during model loading/inference. Complete child output goes to `library/clips/_bank/logs/update-<timestamp>-<pid>.log`. Redirected output uses at most four plain summary lines. Existing directly-run `clipbank.sh` commands retain their JSON output for scripts.

This display takes effect on the **next** `clipbank_update.sh` invocation; an already-running process is not replaced. Source-path filters apply to both cutting and naming, including full paths and source aliases.

From `/mnt/d/$JJFAD`:

```bash
bash WORK/clipbank.sh run --characters
```

This rescans available media, collects existing clips, detects new scene cuts, builds previews and semantic embeddings, optionally adds anime character/object candidates, and creates reusable files. Run it in the creator’s regular GPU-enabled terminal. The default encoder is HEVC NVENC; a real probe must pass. There is no silent CPU-encoder fallback. `--encoder libx264` is an explicit slower CPU choice.

Repeat the same command after interruption or new downloads. Completed shots, embeddings, and valid cuts are cached. No master file is moved or deleted. A lock prevents two batch writers. `Ctrl+C` stops safely; partially completed files never become ready clips.

The index and every newly cut file live in:

```text
/mnt/d/$JJFAD/library/clips/_bank/
  index.sqlite3       resumable inventory, vectors, timestamps and review state
  clips.csv           small, exportable search/catalog index
  cuts/<content-id>/  reusable files, independent of a Short project
  previews/           small frame previews
  review.html         optional browser review page
  logs/               per-source/encode diagnostics
```

Existing project/catalog cuts are collected as hard links on the same filesystem; cross-filesystem files remain explicit references. This avoids another full copy and retains already-held footage after a project directory is removed. Hard links share contents: treat bank files as source media and write edits to new output files, never overwrite a bank file in place. No originals are renamed or their permissions changed.

## Generate readable names and descriptions with Ollama

Once local Ollama has `qwen3-vl:2b-instruct` installed, run a five-clip trial in that same normal terminal:

```bash
bash WORK/clipbank.sh caption --limit 5
```

The **local vision model** receives three chronological frames per clip and writes `title`, `description`, `action`, `setting`, character candidates, tags and uncertainty as structured JSON. No handwritten/template fallback fills missing descriptions. Invalid/incomplete model output is flagged rather than accepted. These automatic captions do not change human review status.

Outputs:

- `library/clips/_bank/clips.csv`: readable `title` / `description` columns first.
- `library/clips/_bank/named/`: readable video filenames generated from the model’s title, with stable ID suffixes. These link to existing media without another full copy.
- `library/clips/_bank/captions/latest_batch.json`: small report to inspect after the trial.
- `library/clips/_bank/captions/`: raw model responses, model digest and frame hashes for provenance.

Then process remaining ready clips:

```bash
bash WORK/clipbank.sh caption --limit 0
```

Repeated commands skip valid cached captions. `--limit 5` means at most five **new** requests; another run advances to the next uncached clips. `--force` deliberately regenerates; `--only jolyne_cell` limits by source name/ID. `--include-candidates` permits captioning indexed but uncut source ranges. The endpoint defaults to loopback only; the worker neither pulls models nor sends data to a cloud service. Character tags are uncertain context, not automatic identity verification. File IDs and existing builder paths stay valid; `find` also searches the generated descriptions and returns them.

API references: [Ollama vision](https://docs.ollama.com/capabilities/vision), [structured outputs](https://docs.ollama.com/capabilities/structured-outputs). If this agent session cannot reach the host’s localhost service, run the worker from the same normal terminal where `ollama list` works.

## Search commands

```bash
bash WORK/clipbank.sh find "Gyro laughing" --ready-only --no-text --top 5
bash WORK/clipbank.sh find "Jolyne in prison" --ready-only --top 5
bash WORK/clipbank.sh find "Araki interview" --ready-only --min-seconds 2 --top 5
bash WORK/clipbank.sh find "Johnny close up" --char johnny --hooks --top 5
```

Results include a playable path, preview, source range, clip in/out points, text warning and review state. Scores are CLIP cosine plus small lexical/motion boosts, not probabilities. `--lexical` searches filenames/tags without loading CLIP. `--ready-only` excludes candidates whose clip has not been materialized. `--no-text` means no text was detected in the sampled frames, or a human marked it clear; it is not a guarantee that every frame is subtitle-free. Character predictions are candidates, not verified identities.

**Use `clip_in` and `clip_out`.** Existing SBR clips retain one-second handles. Their useful shot may start at `clip_in=1`, even though the ready MP4 starts at zero. New encodes have `clip_in=0`. Respect these in Remotion’s `startFrom`/trim settings and keep speech/playback speed decisions separate.

Quick status and fresh CSV:

```bash
bash WORK/clipbank.sh status
bash WORK/clipbank.sh export
```

## Review visually

```bash
bash WORK/clipbank.sh review "Gyro close up" --ready-only --no-text --top 60
```

Open `library/clips/_bank/review.html`, play candidates, select Keep/Drop, download the decision file, then import it:

```bash
bash WORK/clipbank.sh import-review /path/to/clipbank_decisions.json
```

No preview generation or model prediction creates a human approval. The JSON also accepts `characters` as a string and `text` as `clear`, `present` or `uncertain`. Dropped candidates are excluded from search; media is retained.

## Low-cost processing choices

- Reuses the already-cached **Qdrant/OpenAI CLIP ViT-B/32 ONNX** vision/text models. Two small samples per shot by default, one model session per batch. No ASR or transcript generation is needed for visual reuse.
- `--characters` adds the cached **SmilingWolf WD SwinV2 Tagger v3**, one inference per shot. Useful for anime; slower and fallible. Existing tagged SBR analysis is imported rather than regenerated.
- **FFmpeg**, low-resolution 12-fps scene detection, then one sequential frame-sampling pass per source. Guards around detected boundaries reduce neighbouring-shot contamination. Long shots are balanced into <=6s windows; tiny shots are excluded.
- **OpenCV** supplies cheap sharpness, motion and sampled outlined-text heuristics. No paid vision descriptions.
- Preserves source resolution by default. New clips are HEVC CQ19 video-only, visually compressed rather than lossless. Originals retain their audio/resolution. Optional `--max-height 1080` trades resolution for less storage; short prepared cuts remain unchanged.
- Exact-content SHA256 deduplication handles multiple paths. Different encodes/crops of the same scene are not claimed to be exact duplicates.
- Defaults exclude finished own/competitor reference videos from new processing. They remain in inventory; `--include-references` includes them explicitly. Sources include catalog masters/cold paths, uncataloged `library/sources/` media, and existing project video folders. Missing/offline paths are counted, never represented as processed.

## Disk limits and analysis-only mode

This machine had about **15 GiB free** at setup. Default reserve: **8 GiB**. Default new-encode budget: **5 GiB**. Searchable indexing finishes before new encodes start, so an encode-budget pause does not hide the remaining sources. The job emits `PAUSED_DISK` and returns exit2 before consuming the reserve. It does not delete footage to make room. Increasing free disk space does not itself increase the separate chosen output cap; use a larger budget when appropriate:

```bash
bash WORK/clipbank.sh run --characters --budget-gib 12
```

To index everything without starting GPU encodes:

```bash
bash WORK/clipbank.sh run --index-only
```

Existing prepared clips can still become centrally ready via hard links. New source candidates remain searchable with their original ranges until encoded. To collect existing371 catalog clips and reuse their saved analysis without loading models:

```bash
bash WORK/clipbank.sh collect
```

Optional bounded pilot:

```bash
bash WORK/clipbank.sh run --index-only --only remotion_jolyne/public/video --limit-assets 8
```

## Existing pipeline compatibility

The original `catalog/assets.csv`, `catalog/clips.csv`, shot tables and stored model weights are read-only inputs. This bank does not rewrite their ownership or existing review decisions. `legacy_import.py` brings prior SBR vectors/tags into its own SQLite index, retaining the logical shot range inside encoded handles. Active source/config/model versions determine reuse; added tagger inference does not require recomputing valid CLIP vectors.

For a new Short, search this bank first, inspect the few returned previews, then use its `clip_path` in the project’s `assets.json`. Keep clip inpoints in the beat’s `start`. Do not recut an already usable bank clip into a project-only folder.

## Verification

```bash
/home/arjit/.venvs/jjfad/bin/python -m unittest discover -s WORK/clipbank -p 'test_*.py'
```

Tests use real synthetic FFmpeg footage and temporary folders: cut boundaries, frame sampling order, source preservation, exact duplicates, handle offsets, operational-cache reuse, disk pause, encoding replay, text filtering, atomic review import and job locking. The live pilot additionally checks cached local-model inference, semantic search and legacy-analysis import. Full-library encoding is a separate resumable host batch, not claimed to have completed during setup.
