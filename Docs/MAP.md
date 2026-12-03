# One map of everything (draft 2026-12-02, from Docs/_map/*.md)

Full detail: `Docs/_map/map_WORK.md` (83 items in WORK) and `Docs/_map/map_ROOT_LIBRARY_CATALOG.md` (root, library, catalog, disk). Nothing has been moved yet. The **Proposed** column is for the creator to approve.

## Where things live (live = use this)
| What | Live (use this) | Old / overlapping | Proposed |
|---|---|---|---|
| Start-here / what to do | `Docs/ROADMAP.md` + lane handoffs (`claude_pipeline_rebuild/NEXT_SESSION.md`, `radar/NEXT_SESSION.md`) | `WORK/START_HERE.md`, `GPT_START_HERE.md`, `orchestration/START_HERE.md`, `chats/BOARD.md`, `STATE.md`, `TODO.md`, `notes/fermi_chat_logs.md` | mark the old ones "history", point them here |
| Build a video | `claude_pipeline_rebuild/` (new_video.sh, moves, renderer, PIPELINE_new_video.md) | `fr.sh` (Nov 21), `flow.sh`→`production/flow.py` (Nov 27), 7+ `remotion_*` per-video projects | one entry point: new_video.sh; others old |
| Script rules | `docs/Fermi_Script_Rulebook.md` (the creator's, overrides) + accuracy rules in NEXT_SESSION | `rulebook/`, `script_audit_rules.md`, `RULEBOOK_who_does_what.md` | one rulebook file, others linked from it |
| Ideas + quotes | `library/text/quotes.csv`, `pipeline/02_ideas/`, `claude_pipeline_rebuild/ideas/` | `video_queue.md`, `notes/info_dump/` digest, `FINDINGS/fermi_handoff.md` | the board's idea bank = the single queue |
| Own analytics | `pipeline/07_analytics/` → `catalog/uploads.csv`, `retention/`; `what_works.py`; radar | `FR.md`, `stats_log.md` (hand-kept) | radar replaces the hand logs |
| Competitors | `catalog/competitors/` (Nov 21) + radar (nightly) | `*_stuff.md/.txt` in root, `competitors/`, 3 scrapers in `research_tools/` | radar is the one source; old notes → archive |
| Findings / log | `claude_pipeline_rebuild/FINDINGS_LOG.md` + inbox | `log.md` (master decision log to Nov 30), `notes/`, `chats/*.md`, `CHATGPTWEBRESPONSE/` | one log; old ones indexed, not merged by hand |
| Footage / clips | `library/` + `clipbank/` + `claude_pipeline_rebuild/footage/` index | `storage/`, `pipeline/05_clips/`, `short_pilot/`, `video_research/`, `editing_lab/` | decide in step 4 (storage) |
| Manga | `claude_pipeline_rebuild/manga/` | `FINDINGS/MANGA_ASSET_ROADMAP.md` | keep |
| Upload | `claude_pipeline_rebuild/upload/` + `tools/phone_send.sh` | `upload_hub/` (own git), `production/upload_hub_step.py` | upload_hub old |
| Prompts | `claude_pipeline_rebuild/PROMPT_*.md` | `prompts/`, `docs/prompts/`, `orchestration/prompts/`, `templates/` | index only |

## Disk (22 GB free of 147, 86%) → step 4
- **~3.7 GB exact duplicates**, mostly `library/clips` (each SBR ep1 clip stored 2–3 times).
- **~2 GB `node_modules`** in old `remotion_*` projects (johnny_gyro alone is 765 MB). Re-installable.
- Proxies 244 MB (regenerable), catalog caches ~150 MB, backup tar 114 MB.
- 56 loose root files (47 images, 5 wavs, 4 videos ~500 MB). Two videos may be copies of library files: check first.
- ⚠ A `.aws` folder in the `$JJFAD` root (maybe cloud keys; not opened).

## Decisions (creator said "go, best route, keep track", 2026-12-02)
- 1–3 DONE: old files marked, `fr.sh`/`flow.sh` retired (they print a note), master rulebook = `WORK/docs/Fermi_Script_Rulebook.md`. Every edit is in `Docs/CHANGELOG.md`.
- 4 waits for step 4.

### Original questions
1. OK to mark the "Old" column as history? This only adds a header line to each file; nothing is moved.
2. One entry point = `new_video.sh`, with `fr.sh`/`flow.sh` retired?
3. One rulebook = your `docs/Fermi_Script_Rulebook.md`?
4. Storage moves and deletes wait for step 4, each one approved.
