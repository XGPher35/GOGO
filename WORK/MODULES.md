# Pipeline modules

Read this to know where each automation step lives and how to run it. Every path comes from [paths.json](paths.json) via `fr_paths.py`; run `python3 WORK/fr_paths.py` to print them resolved, or `--get <key>` for one. `R='/mnt/d/$JJFAD'` (always single-quote it). Python with deps: `/home/arjit/.venvs/jjfad/bin/python`; run long jobs with `nice -n 19`. Each module README opens with a **For agents** block: Purpose · Inputs · Outputs · Commands · Files it owns · Never touch · Status/gaps. Live status: [STATE.md](STATE.md). Build plan: [automation_plan.md](automation_plan.md).

Flow: **1 sources → 2 ideas → 3 script (rules: 9) → 4 voice → 5 clips → 6 edit → upload → 7 analytics → back to 2.** 8 storage sits under all of them.

| # | Module | Folder(s) | README | Main commands | Inputs | Outputs | Status |
|---|---|---|---|---|---|---|---|
| 1 | sources | `pipeline/01_sources/` | [README](pipeline/01_sources/README.md) | `fetch_wiki.py R`, `fetch_external.py R`, `fetch_notes.py R`, `parse_index.py R [--merge]` | source manifest, index PDF, web pages | `library/text/sources.csv` + texts | working |
| 2 | ideas | `pipeline/02_ideas/` | [README](pipeline/02_ideas/README.md) | `extract_quotes.py R` → `score_ideas.py R --top 10` → `brief_v2.py R`; `search_quotes.py R kw`; `feeds/run_all.sh` | `sources.csv`, `catalog/demand/`, `ALL_FR_SCRIPTS.txt`, `topic_lifts.json` | `quotes.csv`, `ideas.csv`, `briefs/` | working |
| 3 | script | `pipeline/03_script/` (signpost) → `rulebook/` + `script_audit_rules.md` | [README](pipeline/03_script/README.md) | write with `script_method.md`; check with `/script-audit` | a brief + quotes | script `.txt` | method only, no generator |
| 4 | voice | `voice/` | [README](voice/README.md) | `voice.py script.txt [--skip-tts in.wav]` | script `.txt`, `GEMINI_API_KEY` (creator's terminal) | `vo_trimmed.wav`, `words_trimmed.json`, `.srt` | working |
| 5 | clips | `storage/` (`proxy.py`, `scenes.py`, `subs.py`, `get_clip.py`) + `pipeline/05_clips/` (clipper) | [storage](storage/README.md), [clipper](pipeline/05_clips/README.md) | `proxy.py R id`, `scenes.py R id`, `get_clip.py R clip:<id> OUT`; clipper: see its README | `catalog/assets.csv`, masters | `catalog/scenes/`, `clips.csv`, cut `.mp4` | kit built; clipper pilot partial; `clips.csv` empty |
| 6 | edit | `remotion_johnny_gyro/`, `remotion_kira/`, `remotion_kumano/` ⚠, `remotion_rohan_happy_ending/` | one README per folder | `npm install`, `npx remotion studio`, `npm run render` | clips, VO, `src/data/*` | `out/*.mp4` | one project per Short, no generic template |
| 7 | analytics | `pipeline/07_analytics/` | [README](pipeline/07_analytics/README.md) | `yt_api.py auth\|test`, `yt_stats.py R`, `learn_weights.py R` | OAuth token (`~/.config/jjfad/`), `projects.csv`, `upload_tags.csv` | `catalog/uploads.csv`, `retention/`, `topic_lifts.json` | built Nov 21 |
| 8 | storage | `storage/` | [README](storage/README.md) | `build_catalog.py R`, `intake.py R [--apply]`, `fetch.py R URL`, `budget.py R`, `moves.py R --restore <phase>` | media, `_inbox/`, cold tier | `catalog/*.csv`, `library/` layout | built |
| 9 | rulebook | `rulebook/` (stays in WORK root: `/script-audit` and other chats use this path) | [README](rulebook/README.md) | none (docs) | research | `shorts_rulebook_draft.md`, `script_method.md` | draft, not reviewed |
| 10 | niche adapter | `pipeline/10_niche/` (README only) | [README](pipeline/10_niche/README.md) | none | none | none | not built |
| — | **orchestrator** | `fr/`, `fr.sh`, `prompts/` | [README](fr/README.md), [RUNBOOK](RUNBOOK.md) | `fr.sh status/new/approve/check/ideas/brief/script/voice/stats` | cached briefs, project artifacts, creator gates | `projects/<slug>/state.json` + `history.log` | P1 built; ready for audit; CUDA/NVENC blocked in agent session |

Shared helpers: [fr_paths.py](fr_paths.py) + [paths.json](paths.json) (all paths), [env/](env/README.md) (venv rebuild).

**Central reusable footage bank:** [clipbank/README.md](clipbank/README.md), entry point `bash WORK/clipbank.sh`. `run --characters` prepares new sources in bulk with cached local models; `find "description" --ready-only --top 5` retrieves playable cuts. Stores its own index/cuts under `library/clips/_bank/`, imports existing clipper analysis without rewriting `catalog/`, and resumes within disk/output budgets. Source ranges and clip inpoints are retained. Setup verification: `clipbank/verification.json`; full-library encoding is a separate host batch.

## Not part of the pipeline

| Folder | What it is |
|---|---|
| `research_tools/competitor_scrape/` | research tool: competitor channel scraper (reads and writes `*_stuff.md/.txt` and `MAIN_PROMPT.txt` in WORK root) |
| `research_tools/competitor_videos/` | data: six downloaded competitor videos (64 MB) |
| `research_tools/competitor_depth/` | research tool: deep competitor analysis (writes `catalog/competitors/`) |
| `video_research/` | research tool + models (1.3 GB); the clipper (`pipeline/05_clips/`) loads models from `video_research/models` |
| `research_tools/script_scraper_robust_v2/` | research tool: own-channel scraper that rewrites `FR.md` and `ALL_FR_SCRIPTS.txt` |
| `short_pilot/` | pilot: early per-Short build folders (478 MB); `catalog/projects.csv` points into it |
| `CHATGPTWEBRESPONSE/`, `fermi_requiem_source_archive_batch_01/` | source batches from GPT sessions (listed in `catalog/assets.csv`) |
| `env/` | Python venv requirements and rebuild steps |
| `docs/`, `research/`, `handoffs/`, `notes/`, `competitors/`, `archive/` | documents (see [INDEX.md](INDEX.md)) |

## Layout migration (phase `modularize-2026-11-21`)
Done: `pipeline/01_sources`, `02_ideas`, `03_script`, `07_analytics`, `10_niche`; `research_tools/` (`competitor_depth`, `competitor_videos`, `script_scraper_robust_v2`); empty `capcut_render_backup/` removed. Nov 22 (phase `modularize-2026-11-22`): `clipper/` → `pipeline/05_clips`, `competitor_scrape/` → `research_tools/competitor_scrape`; clipper and video_research paths now come from `fr_paths`.
Still to move (each blocked by a folder or file this chat may not edit): `storage/` → `pipeline/08_storage` (`remotion_fugo/tools/prepare_assets.py` calls `WORK/storage/get_clip.py`), `voice/` → `pipeline/04_voice` (`remotion_kumano/vo/gen.sh`), `remotion_*` → `pipeline/06_edit/<name>` (video-maker, gpt-fugo active), `video_research/` and `short_pilot/` → `research_tools/` (`catalog/assets.csv` has 360 rows and `catalog/projects.csv` 12 rows with their paths; catalog/ is off-limits).

## Misleading names
- `remotion_kumano/` is a new **Kumano** Short scaffolded from `remotion_kira` (same `src/`, a subset of `public/`, plus `vo/gen.sh`); script not written yet. It moves to `pipeline/06_edit/kumano/` when the video-maker is idle.
- ⚠ `video_research/` still sits next to the modules (deferred, see below).
- `analytics/` is module 7 "Publish + analytics", but nothing in it publishes yet.
- `rulebook/` serves two modules (3 and 9).
