# Radar lane: handoff (started 2026-12-02)
Read first: /mnt/d/$JJFAD/Docs/ROADMAP.md (step 1) + Docs/STRUCTURE.md. Creator approved: nightly job + Docs/inbox/ (2026-12-02).

## Goal
A nightly job that uses ZERO AI tokens (scripts + free local models only) and writes /mnt/d/$JJFAD/Docs/RADAR.md with three sections: own channel, competitors, trends/inbox.

## Smoke tests (2026-12-02)
- Own channel: `WORK/pipeline/07_analytics/yt_api.py test` works (the OAuth token is OK). `yt_stats.py ROOT` → catalog/uploads.csv + catalog/retention/.
- Competitors: yt-dlp works without cookies (`--flat-playlist` on @channel/shorts). The existing feed is `WORK/pipeline/02_ideas/feeds/yt_channels.py` (channels.json, yt_cache.json, catalog/demand/yt_<date>.csv). The Nov 21 deep analysis is `research_tools/competitor_depth/` → catalog/competitors/.
- Reddit RSS: FAILS (r/StardustCrusaders 404, r/ShitPostCrusaders 429) → v2, find another way.
- ReelScribe CLI: `/home/arjit/Documents/AutomationPipelines/MAIN_TRANSCRIBE/.venv/bin/python reelscribe.py <url|file|links.txt> --no-vision --model small --out DIR`. Don't use `--cookies-from-browser` without the creator's OK.

## Rules
- Never call info_digest.py's agent path, topic_check.py, `claude`, or any LLM API. Grep to confirm.
- Skip heavy steps (Whisper/qwen) while a render runs (`pgrep -f 'render.mjs|remotion'`). Use a lock file. Abort if free disk < 15 GB. Delete media after transcribing.
- Scheduler: systemd user timer with Persistent=true. The wrapper sits at a path without `$` and sets PATH to include ~/.local/bin. Test it with `systemctl --user start`.
- New code goes only in WORK/radar/. Old tools are called, not edited.

## Status (2026-12-02, v1 built by Sonnet agent)
- [x] v1 script: `WORK/radar/radar.py` (own | comp | report | all). Tested for real: `all` took ~37 min (own ~8 min, comp ~29 min, both are slow API/yt-dlp loops), produced Docs/RADAR.md (prev kept as RADAR_prev.md). Own: 14 uploads, monetisation via API (engaged 90d 2.60M, subs 658). Comp: 21 outliers >=3x, 14 >=5x -> data/outliers_<date>.csv.
- [x] Wrapper: /home/arjit/.local/share/jjfad-radar/run_nightly.sh (log: WORK/radar/logs/<date>.log). Tested under `env -i HOME=/home/arjit bash ...`: wrapper + PATH worked, but the main session was rendering so own/comp were correctly SKIPPED and only the report ran. Re-test the full path with `systemctl --user start jjfad-radar.service` when no render runs.
- [x] systemd files written in WORK/radar/systemd/ (jjfad-radar.service/.timer, 03:30 daily, Persistent=true). NOT installed. Install: copy to ~/.config/systemd/user/, `systemctl --user daemon-reload && systemctl --user enable --now jjfad-radar.timer`.
- Guards: lock file radar.lock (stale pid cleaned), skip own/comp if a real render runs (pgrep ignoring shells), abort if /mnt/d < 15 GB (free was only 23 GB on 12-02), per-step timeouts (own 15 min, comp 45 min), failures logged and next step continues. No cookies. No AI calls (grep-checked).
- Notes: yt_channels.py caps at 200 yt-dlp calls per run, so the first runs fill the cache gradually; later runs are faster. Own channel recent uploads show blanks until d3 data is available (3-day API lag). Inbox v1 only lists new files/links (state in data/inbox_seen.json).
- [ ] timer installed by main session after review
- [ ] v2: comments (yt-dlp --write-comments), inbox links -> ReelScribe, Reddit alternative (RSS fails), length/cuts/hook measures of outliers

## v2 viral finder (built 2026-12-02)
- Run: `/home/arjit/.venvs/jjfad/bin/python WORK/radar/viral.py run` (discover + scan + dates + captions + report). `scan` = continue scans/captions without new searches (allowed beside a render; stops if RAM < 1.5 GB). `report` = re-tag + rewrite from caches, no network. Also a `radar.py viral` step, included in `radar.py all` (nightly; whole step skipped while rendering).
- Nightly, not weekly: caches make it incremental (channels rescanned every 7 days, max 150 scans/run). Measured: discovery ~4 min (40 yt-dlp searches), 150 channel scans ~11 min, API ~600 units/run (6 search.list + videos.list), captions est ~5 min for 40.
- Config: viral_config.json (thresholds, queries, caps). Output: data/viral_latest.csv (+ dated copy), data/viral_section.md -> Docs/RADAR.md section 5 (radar.py report appends it).
- First run 12-02: 852 channels known (844 not on the old roster), 150 scanned (~700 still unscanned: next nights), 100 breakouts after filters.
- Tag accuracy, hand-checked 2026-12-02: blind sample 9/20 (45%); after adding rules, a fresh sample 10/20 (50%; 3 of the 20 were non-JoJo, since filtered). Main miss: "other" (~1/3 of breakouts): clips, memes, music edits. Captions NOT fetched yet (both runs stopped by render / low RAM), so tags are title-only.
- Known limits: search hits can be years old (all-time top list is old AMVs; use the 30/90-day sections). Big official channels (Netflix Anime) show as outliers because their Shorts median is low. Shorts-tab view counts are rounded. yt-dlp captions hit HTTP 429 on some tracks. Nightly timer still NOT installed.
- v3 ideas: separate "talking/narrated" types from edits/clips (caption word count), optional Ollama tagger (off by default), Reddit/X scoops via a non-RSS route, comments, per-type weekly trend chart in RADAR.md.

## TODO (creator asked 2026-12-02)
- [ ] Seed all roster competitors (channels.json + catalog/competitors) into data/viral_channels.json so they are scored every week, not only when search finds them.
- [ ] Nightly zero-token step: full auto-captions of each NEW roster competitor Short -> WORK/radar/data/competitor_transcripts/<channel>/<id>.txt (yt-dlp --write-auto-subs --skip-download; caps + sleeps; skip while rendering).

## 2026-12-03 fix (own step)
- 12-03 08:30 "own" never ended: NOT a hang. Machine booted 09:04, so the run died with the machine; radar.lock (pid 1749) was left behind (stale; the pid check already handled it, now also checks cmdline for reused PIDs). yt_stats.py itself works: OAuth token fine, ~7 min for 64 videos (2 API calls each, no hang; yt_api has 30/60 s timeouts).
- Fixes in radar.py (backup radar.py.v_before_fix_2026-12-03): own runs even while rendering (nice/ionice), own timeout 1500s, comp/viral wait 3x20 min for render, stale-lock hardening.
- Re-ran own: uploads.csv has 64 rows incl. Dec 1-3 uploads (Bucciarati money, Diavolo, Valentine, Kira>DIO, Johnny bug bites, Dragon Ball private/scheduled). Windows blank until complete: yt_stats LAG_DAYS=3 so data_through=11-29 (PT date 12-02); d1 for Dec 1 uploads fills ~12-05.
- API: averageViewPercentage + engagedViews work. No feed-impressions / swiped-away / "stayed to watch" metric exists in the Analytics API (probed 7 names -> 400). Studio-only; creator must read it by hand.
- yt_stats writes uploads.csv only at the end, so a kill mid-run loses the run (rerun it).
