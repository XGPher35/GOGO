# How everything is organised (draft 2026-12-02)

Local only. Nothing here goes on the web.

## 1. Four lanes: one chat each, one handoff file each
Each lane is a separate chat with its own handoff file. When a chat gets full, retire it and start a new one with: "read <its handoff file>".

| Lane | Job | Handoff file | AI use |
|---|---|---|---|
| **Builder** | Makes the videos: script → voice → brief → render command → upload pack | `WORK/claude_pipeline_rebuild_2026-11-30/NEXT_SESSION.md` | Opus for builds, Haiku for QA |
| **Radar & Analytics** | Three kinds of analytics (below), plus ideas, scoops, comments, Reddit, info dumps and length tests | `WORK/radar/NEXT_SESSION.md` | Scripts do the work; AI reads one summary page a week |
| **Library** | Storage, clips, images, manga panels, GIFs, sounds | `WORK/storage/NEXT_SESSION.md` | Scripts plus free local models; Haiku for checks |
| **Channel 2** | Second niche (Jump authors?), reusing the same pipeline | `WORK/pipeline/10_niche/NEXT_SESSION.md` | Sonnet for research, then like Builder |

Shared by every lane, and the only places the creator needs to look:
- `Docs/BOARD.html`: videos and ideas
- `Docs/MODULES.html`: every module and its state
- `Docs/RADAR.md`: the weekly summary (to create)
- `WORK/claude_pipeline_rebuild_2026-11-30/FINDINGS_LOG.md`: every finding

### The three kinds of analytics (all in the Radar & Analytics lane)
| Analytics | Tools that already exist | Data | Fresh? |
|---|---|---|---|
| **Own channel** | `WORK/pipeline/07_analytics/` (`yt_api.py`, `yt_stats.py`: equal-age day-1/3/7 stats + retention; `learn_weights.py`), `claude_pipeline_rebuild/tools/what_works.py` | `catalog/uploads.csv` (60 uploads), `catalog/retention/` (60 curves), `analytics/what_works.md` | Dec 1, only when someone asks |
| **Competitors** | `catalog/competitors/` pipeline (485 Shorts, 9 channels, outliers vs duds, hooks, transcripts), `pipeline/02_ideas/competitors.py`, `research_tools/competitor_*`, DF/Vitor/xForts notes, `review/refs/dfdaily/` (DF edit breakdown) | `catalog/competitors/report.md`, `outliers.csv`, `hooks.csv` | **Nov 21: stale** |
| **General YouTube / niche** | `pipeline/02_ideas/feeds/` (news, Reddit [blocked], demand topics), `pipeline/10_niche/` (niche research) | `catalog/demand/*.csv` | **Nov 21: stale.** No Shorts-wide trend feed yet |

Gap: nothing refreshes on its own, and there's no single page that shows all three. The radar summary (`Docs/RADAR.md`) gets one section per kind, refreshed by the scheduled job.

## 2. One inbox for everything the creator finds
`Docs/inbox/`: drop anything there:
- reel or Short links → add a line to `links.txt`;
- screenshots;
- notes or pasted text.

The radar script processes the inbox:
- **Links** → ReelScribe (local Whisper plus the qwen vision model, free) → transcripts.
- **Notes** → listed in RADAR.md.
- **Screenshots** → listed for the next chat to read.

Nothing gets lost, and nobody has to remember anything.

## 3. Token tiers: use the lowest tier that can do the job
| Tier | Who | Cost | Use for |
|---|---|---|---|
| 0 | Python / ffmpeg / yt-dlp scripts | free | collecting, counting, measuring, outlier maths, file moves |
| 1 | Local models (Whisper, Ollama qwen) | free (slow) | transcripts, frame descriptions, rough tags |
| 2 | Haiku agents | cheap | checks, labelling, simple reading |
| 3 | Sonnet agents | medium | research judgement, quote mining |
| 4 | Opus (main chat) | expensive | building videos, final decisions, scripts |

**Rule:** anything that repeats (weekly, nightly) must run at tier 0–1. AI only reads the summary.

## 4. Two module sets → one map
- **Supply side (Nov, `WORK/MODULES.md`):** sources, ideas, clips, storage, analytics, niche.
- **Build side (Dec, `claude_pipeline_rebuild/`):** script, voice, words, brief/moves, mix, render, QA, upload.
- `Docs/MODULES.html` will list both, with a "live / old / replaced" column, so it's clear which tool to use.

## 5. Not moving code
Folders stay where they are, because moving them breaks paths. The map says where things live.
Exception: ~50 loose images and videos in the `$JJFAD` root go to `library/_inbox` through the existing `storage/intake.py`. The creator approves this first.
