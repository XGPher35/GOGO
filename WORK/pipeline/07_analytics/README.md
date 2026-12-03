# Analytics (own channel, YouTube Analytics API)

## For agents

Paths come from `WORK/paths.json` via `WORK/fr_paths.py` (`python3 WORK/fr_paths.py` prints them). `R='/mnt/d/$JJFAD'` (single quotes). Python with deps: `$(python3 WORK/fr_paths.py --get python)`. Module map: [MODULES.md](../../MODULES.md).

**Module 7 · Publish + analytics.**
- **Purpose:** own-channel YouTube Analytics (OAuth) → equal-age stats + retention, and tag lifts that feed idea scoring.
- **Inputs:** OAuth token in `~/.config/jjfad/` (paths.json `external.secrets`), `catalog/projects.csv`, `catalog/upload_tags.csv` (hand-tagged with `topic_types.md`).
- **Outputs:** `catalog/uploads.csv`, `catalog/retention/<video_id>.csv`, `topic_lifts.json` (read by `ideas/score_ideas.py`).
- **Commands:** `yt_api.py auth|test`; `yt_stats.py R [--video ID]` (after each upload and weekly); `learn_weights.py R`.
- **Files this module owns:** `WORK/pipeline/07_analytics/`, `catalog/uploads.csv`, `catalog/retention/`, `catalog/upload_tags.csv`.
- **Never touch:** the secrets folder (the creator signs in; agents never read or print tokens). `FR.md` is the scraper's (public counters).
- **Status/gaps:** built Nov 21. Open: per-video run folder, swipe-away metric check. Smoke test: `learn_weights.py R`, then `cmp` `topic_lifts.json`.

Stdlib Python, no LLM calls. Python: `/home/arjit/.venvs/jjfad/bin/python`, run with `nice -n 19`. Root `R='/mnt/d/$JJFAD'`.

## Setup (done Nov 21, 2026)
- Google Cloud project with **YouTube Analytics API** + **YouTube Data API v3** enabled; OAuth client type *Desktop app*.
- Secrets live outside the project in `~/.config/jjfad/`: `client_secret.json` (OAuth client), `yt_token.json` (refresh token, chmod 600).
- Signed in as the account that owns **Fermi Requiem / @ItsFermiMan** (`UC_PFv5FiNt3g2a1PSofRrYg`). It is a different Google account from the personal "Arjit Chand" channel. `yt_api.py test` stops on any other channel.
- If the consent screen is still in *Testing*, Google expires the refresh token after 7 days: publish the app (Audience → Publish) or re-run `auth`.
- Re-auth: `rm ~/.config/jjfad/yt_token.json`, then `yt_api.py auth`, open the printed URL, sign in with the email that owns the channel.

## engaged_rate vs Studio "Stayed to watch"
Checked Nov 21 against the Nov 10 Studio export (`archive/2026-11/studio_exports_2026-11-10/Table data.csv`, n=21 videos with 500+ views): `engaged_rate` equals Studio's Engaged views / Views (e.g. Hats 0.523 API vs 0.527 Studio; Almost DIED 0.497 vs 0.498), but it is NOT Studio's "Stayed to watch" (= 100 - swiped away): Stayed runs 70-91% while engaged_rate runs 0.44-0.57, and they correlate at -0.39 (Hats 82.2% stayed, Almost DIED 80.3%, End at Part 4 86.3%). The Analytics API does not expose stayed-to-watch; take it from Studio (Analytics → Advanced mode → Content → export, column "Stayed to watch (%)").

## Routine
Run from the project root. (A planned `fr stats` wrapper in `research/plan_orchestrator.md` will cover the first step; until it exists, use these.)

**After each upload**
1. `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/07_analytics/yt_stats.py '/mnt/d/$JJFAD'`: stats and retention. Re-run at about 24 h, 3 d and 7 d (windows fill in as they complete).
2. Register the quotes it used: `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/07_analytics/used_quotes.py '/mnt/d/$JJFAD' suggest --video <ID>`, read the matches, then `... used_quotes.py '/mnt/d/$JJFAD' set <ID> '<A055-q021;...>'` (`-` = no Araki quote).
3. Add a row to `catalog/upload_tags.csv` (topic type, `WORK/pipeline/07_analytics/topic_types.md`) and fill `hook_mode` / `opening_type` in `catalog/uploads.csv` (A real logged question, B "was asked" paraphrase, C note or afterword, N no source framing; opening: when_asked / question / did_you_know / claim / list).

**Monthly**
1. `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/07_analytics/learn_weights.py '/mnt/d/$JJFAD'`: refresh `topic_lifts.json`.
2. `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/02_ideas/score_ideas.py '/mnt/d/$JJFAD' --top 10`
3. `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/02_ideas/brief_v2.py '/mnt/d/$JJFAD' --top 10`
4. `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/02_ideas/topic_check.py '/mnt/d/$JJFAD' --top 30`. If the queue is not empty, review it (chat pass), append to `WORK/pipeline/02_ideas/topic_checks.csv`, then repeat steps 2–4 until it says 0.
5. Optional: export Studio's Content table (Advanced mode) for "Stayed to watch (%)", which the API does not provide.

## Used-quote registry and hook tags

- Subscriber-conversion test (Nov 22): hand column `test_arm` in `catalog/uploads.csv`, kept across refreshes. `signoff_related` = spoken sign-off as the last VO line + related-video reminder (#35 `uTzynkLEqGc`) on the copy page (see `WORK/video_queue.md` "Running test"); blank = baseline. Filled by the creator or video-maker. After 8–10 test Shorts, compare d7 subs per 1k + 3-s retention vs the trailing 20-Short median.
- Remake log (Nov 22): hand columns `remake_of` (competitor video id the Short retells, else blank) and `remake_gap_days` (days between that video and ours) in `catalog/uploads.csv`, kept across refreshes like the other hand columns. Fill only when known. (Nov 21, 2026)
- `catalog/uploads.csv` hand columns `quote_ids`, `hook_mode`, `opening_type` survive every `yt_stats.py` refresh (`HAND_COLS`). Filled for past uploads: 19 with quotes, 12 `-` (meta/lore/staff), 14 blank (source not confirmed: #7, 12, 15, 19, 25, 27, 30, 32, 35, 36, 41, 42, 43, 44).
- `used_quotes.py`: `suggest` ranks quotes against an upload's script (bge-small embeddings, cache in `WORK/pipeline/02_ideas/cache/`); `set` writes `quote_ids`. Scripts come from `ALL_FR_SCRIPTS.txt` by video ID (#29 and #44 have none).
- `score_ideas.py` reads the registry (`weights.json` `used_quotes`): ideas that quote a registered quote are excluded (x0); ideas within 4 quote numbers of one in the same source are `same_story` (x0.5), e.g. A055-q019/q022 next to #17's Death Valley quote A055-q021. Columns `used`, `used_by`. Limitation: a long interview with many used quotes (A055) penalises nearby unrelated answers too; tune `window`.

## Commands
- `yt_api.py auth | test`: sign-in; quick check (channel, top 5 videos for 28 days, one retention curve).
- `yt_stats.py R [--video ID ...]`: writes `catalog/uploads.csv` (one row per upload) and `catalog/retention/<video_id>.csv` (100-point curve). Run after each upload and weekly; it rewrites rows, nothing is appended.

## uploads.csv
- Equal-age windows `d1 / d3 / d7 / d28 / life`: daily Analytics rows (Pacific-time days) summed from the upload day (day 1, partial) to day N. A window stays blank until it is complete given a 3-day data lag (`LAG_DAYS`), so old videos are filled retroactively and every video is compared at the same age.
- Per window: `views` (every start/replay since the Mar 2025 Shorts view change), `engaged` (engaged views), `engaged_rate` = engaged/views (not a swipe-away measure; see below), `avg_view_s` and `avg_view_pct` (per engaged view, matches the API's averageViewDuration), `likes`, `like_rate`, `shares`, `comments`, `subs_net`, `subs_per_1k`.
- Retention summary (lifetime, as of `fetched`): `ret_start/q1/mid/end` = audienceWatchRatio at 1/25/50/100% (above 1 = rewatches); `rel_first_q`, `rel_last_q` = mean relativeRetentionPerformance over the first/last quarter (0–1 vs YouTube videos of similar length, 0.5 = median).
- `upload_no` joins to `catalog/projects.csv`.

## Quota
Check usage at console.cloud.google.com → APIs & Services → Enabled APIs & services → click the API → *Metrics* / *Quotas & System Limits*. Data API: 10,000 units/day (a full run uses roughly 1 unit per 50 videos for lists + 1 per 50 for metadata). The Analytics API has its own per-day/per-minute query limits; a full run is ~2 queries per video.

## Topic lifts (Nov 21, 2026; topic_type lift wired into score_ideas.py)
- `topic_types.md`: niche-neutral rubric (ordeal / story_decision / inspiration / design_reason / nitpick / lore / meta). `catalog/upload_tags.csv`: one row per upload, tagged once from title + script opening (`basis`, `tagged_by`); tag new uploads only.
- `learn_weights.py R [--min-upload 16] [--k 5] [--window d7|d3]` writes `topic_lifts.json`: per tag value, `views_lift` = 10^(w × (group median log views − overall)), `hook_delta` = w × (group mean `rel_first_q` − overall), w = n/(n+k). Uploads 1–15 are excluded (channel-growth confound). First run: n=20 (d7) / 24 (d3).
- Pace join (Nov 21): `learn_weights.py` reads `catalog/own_depth/own_craft.csv` read-only (`wpm_speech_span`, `first_answer_reviewed_s` else `first_answer_s`, `payoff_time_s`; `labels_manual.csv` overrides when present) and adds features pace (slow <225 / mid / fast >=245 wpm), answer (<=5 / 5-10 / >10 s), payoff (<=10 / 10-20 / >20 s) plus `pace_rho` in topic_lifts.json. Not used by scoring. First run (uploads 16-35, d7, n=20): wpm vs views rho +0.06, vs first-quarter hook +0.20; answer <=5 s n=3 only. Automated cues are unreliable until the manual labels land.
- Types with no own uploads yet (`series_explainer`) use a prior lift from `02_ideas/weights.json` `topic_lift.priors` at the usual strength, replaced by the learned lift once the type has n >= 3.
