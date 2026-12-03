# storage: the storage-management module

## For agents

Paths come from `WORK/paths.json` via `WORK/fr_paths.py` (`python3 WORK/fr_paths.py` prints them). `R='/mnt/d/$JJFAD'` (single quotes). Python with deps: `$(python3 WORK/fr_paths.py --get python)`. Module map: [MODULES.md](../MODULES.md).

**Module 8 · Storage** (and the cutting half of **module 5 · Clips**: `proxy.py`, `scenes.py`, `subs.py`, `get_clip.py`).
- **Purpose:** every media file kept once, catalogued, findable, and cut on demand; reversible moves.
- **Inputs:** media in `library/` and `library/_inbox/`, cold tier `/home/arjit/jjfad_cold` (paths.json `external.cold`), URLs for `fetch.py`.
- **Outputs:** `catalog/assets.csv`, `projects.csv`, `inventory_*.csv`, `moves.csv`, `scenes/`, `previews/`, `library/proxies/`, clips on request.
- **Commands:** see the table below. Read-only smoke tests: `budget.py R`, `intake.py R` (dry run), `moves.py R --list`.
- **Files this module owns:** `WORK/storage/`, `library/` layout, `catalog/` except `competitors/`, `demand/`, `uploads.csv`, `retention/`.
- **Never touch:** `_trash/` contents (the creator empties it), `catalog/competitors/` (other sessions), `WORK/pipeline/05_clips/` (Codex). Never delete: move with `moves.py` (logged, `--restore <phase>`).
- **Status/gaps:** built. Open: Phase 2b (45 HOLD files), Drive backup of VO / CapCut / `catalog/`.

Keeps media in one place, each file once, findable and cut on demand. Plan and rationale: [../storage_plan.md](../storage_plan.md).
Every script takes the project root as its first argument: `R='/mnt/d/$JJFAD'` (single quotes, because the folder name contains `$`).

| Script | What it does | Safe? |
|---|---|---|
| `inventory.py R [out.csv]` | Read-only snapshot of every file (size, partial hash, ffprobe info) | read-only |
| `build_catalog.py R` | Fresh scan → `catalog/assets.csv` (one row per media file, with IDs like `sbr_e01`, `yt_<id>`, `fr35_<id>`, `vo_joj35`) + content-duplicate candidates | read-only on media |
| `build_projects.py R` | `catalog/projects.csv`: Short ↔ video ID ↔ CapCut draft ↔ VO ↔ export ↔ working folder | read-only |
| `fetch.py R URL [--section 14:35-14:40] [--max 1080]` | yt-dlp download with safe names into `library/sources/youtube/`; skips anything already held (`catalog/yt_archive.txt`); `--section` downloads only those seconds | adds files |
| `intake.py R [--apply] [--series sbr --episode 7]` | Sorts everything in `library/_inbox/`: full episodes (>= 20 min, no YouTube id) to the cold tier `/home/arjit/jjfad_cold/anime/<series>/` (60 GB cap), YouTube files to `sources/youtube/`, images/audio to `_unsorted/`, unclear files stay as REVIEW. Default is a dry run; `--apply` moves (phase `intake-<date>`), then proxy + shots + subs + `assets.csv` row. `--restore [phase]` undoes it | `--apply` adds/moves files |
| `subs.py R <asset_id>` | Burned-in subtitle detector on the proxy (2 frames per shot, OpenCV, no OCR) → `subs` column (`yes`/`no`/`unsure`) in `catalog/scenes/<id>.csv`. Needs `proxy.py` and `scenes.py` first. Sign/SFX caption text also counts as `yes` | adds a column |
| `proxy.py R <asset_id>… [--all-episodes] [--cpu]` | 480p HEVC proxy on the **GPU** (NVENC; `--cpu` = x265 at low priority) → `library/proxies/` | adds files |
| `scenes.py R <asset_id> [--threshold 0.3]` | Shot list from the proxy → `catalog/scenes/<id>.csv` + one 160 px thumbnail per shot in `catalog/previews/<id>/` | adds files |
| `get_clip.py R <asset_id> START END OUT [--audio] [--no-delogo]` | Frame-accurate cut from the **master**, auto-removing the animepahe logo; also `clip:<clip_id>` | adds one file |
| `budget.py R` | Free space per disk, library sizes, "stop downloading" warning below 15 GB | read-only |
| `trash_plan.py`, `organize_root.py`, `moves.py` | Cleanup phases 1–2. Moves only; logged in `catalog/moves.csv` | reversible |

**Undo any phase:** `python3 moves.py R --restore phase3` (or `organize_root.py R --restore` for phase 2). **Trash:** `_trash/<date>/MANIFEST.csv`; the creator empties it by hand.

## Clipping-session workflow

1. **Get the episode once:** put the best copy (1080p, no hard subs) in `library/sources/anime/<series>/<SERIES>_E##_<res>.mp4`, or `fetch.py` it. Then `build_catalog.py R`.
2. **Proxy + shot list:** `proxy.py R sbr_e01` (about 100 s per 1080p episode on the GPU), then `scenes.py R sbr_e01` (about 40 s; a 25-minute episode gives about 400 shots).
3. **Tag, don't cut:** go through `catalog/scenes/<id>.csv` with its thumbnails. For each shot worth keeping, add a row to `catalog/clips.csv`:
   `clip_id` (e.g. `sbr_e01_s0412`), `asset_id`, `start`, `end`, `characters`, `part`, `emotion`, `shot_type` (close-up / wide / insert…), `motion` (static / pan / action), `text_on_screen`, `watermark`, `tags`.
   No video is written; a clip is about 200 bytes.
4. **When a Short needs it:** `get_clip.py R clip:sbr_e01_s0412 projects/…/clip.mp4`.
5. **After the session:** move full masters to the cold disk (TOSHIBA, once mounted), set `tier` to `cold` in `assets.csv`, and keep the proxies local.

Measured on Nov 20:
- SBR E01 (1080p, 48 min): 614 MB → 130 MB proxy in 104 s (GPU)
- SBR E09 (720p, 25 min): 160 MB → 62 MB in 31 s; 423 shots in 39 s
- `get_clip`: 1.6 s cut in 2.1 MB with the logo removed
- 2 s YouTube section: 1080p with video and audio
