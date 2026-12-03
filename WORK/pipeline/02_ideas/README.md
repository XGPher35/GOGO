# Idea engine (JoJo Shorts)

## For agents

Paths come from `WORK/paths.json` via `WORK/fr_paths.py` (`python3 WORK/fr_paths.py` prints them). `R='/mnt/d/$JJFAD'` (single quotes). Python with deps: `$(python3 WORK/fr_paths.py --get python)`. Module map: [MODULES.md](../../MODULES.md).

**Module 2 · Ideas.**
- **Purpose:** turn the Araki quote library plus demand signals into ranked Short ideas and briefs. No LLM calls (except the optional `topic_check.py` queue).
- **Inputs:** `library/text/sources.csv` + texts (module 1), `catalog/demand/*.csv` (feeds), `catalog/assets.csv` / `scenes/` / `clips.csv` (module 5/8), `WORK/ALL_FR_SCRIPTS.txt`, `analytics/topic_lifts.json` (module 7), `weights.json`, `lexicons.json`, `characters.json`.
- **Outputs:** `library/text/quotes.csv`, `ideas.csv`, `briefs/<idea_id>.md`, `cache/` (embeddings), `catalog/demand/*` (feeds).
- **Commands:** `extract_quotes.py R` → `score_ideas.py R --top 10 [--no-embed]` → `brief_v2.py R --top 10`; `search_quotes.py R "keyword"` (read-only); `feeds/run_all.sh` (about 20 min, network).
- **Files this module owns:** everything in `WORK/pipeline/02_ideas/`, `library/text/quotes.csv`, `catalog/demand/`.
- **Never touch:** `library/text/sources.csv` and raw texts (module 1 owns them); `catalog/assets.csv` (module 8); `cache/` by hand.
- **Status/gaps:** working. Reddit feed blocked (403). Footage score is part-level only until `clips.csv` has rows. Smoke test: re-run `extract_quotes.py R` and `cmp` against the previous `quotes.csv`.

Deterministic Python, stdlib only, no LLM calls. Python: `/home/arjit/.venvs/jjfad/bin/python`; run everything with `nice -n 19`. Root `R='/mnt/d/$JJFAD'` (single-quote it).

## Pipeline
Order: extract_quotes → feeds → score_ideas → brief_v2 → chat writes the script (`script_method.md` + `script_audit_rules.md`).
0. Short-form notes: run `nice -n 19 /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/01_sources/fetch_notes.py R --capture`, then the same command without `--capture`. It reuses raw pages, matches PDF pp.116–172 to the manifest IDs, and writes individual English V/M/J/S notes with `wave=notes`. Guest/in-character contributions and notes without English text are reported separately. `volume_chapter`, `note_locator`, `raw_path` and `date_basis` retain provenance; unknown individual dates stay blank. Blocked captures are logged for browser recovery, without repeated requests.
1. `extract_quotes.py` (supply): parses the interview library into `library/text/quotes.csv` (Araki answers, stakes, score). Bilingual pages with one "Translation Transcript" marker per section: the first section parses as before, every later section is parsed on its own and its quotes appended, so existing quote IDs never shift (Nov 23: +403 quotes, e.g. A099-q015–q132, A176, A029). Edit `lexicons.json` / `characters.json` to tune. Run when new interview text is added to `library/text/`.
2. `feeds/run_all.sh` (demand): YouTube (own + competitors), Reddit, news, topic scores into `catalog/demand/` (`yt_`, `reddit_`, `news_`, `demand_topics_` dated snapshots; ~20 min). Run weekly, or before a scoring session if the newest snapshot is older than about 7 days. DF_Daily is a One Piece channel: `weights.json` `exclude_channels` removes it from demand and novelty.
3. `score_ideas.py R [--top 10]` (this step, ~3 s): groups quotes into idea candidates, scores them, writes `ideas.csv` (all candidates, sorted by total) and `briefs/<idea_id>.md` for the top N. Run after each feed refresh, after publishing a Short (novelty), and after new footage/scenes land (footage). Old briefs are not deleted; remove stale ones by hand. Top-N picking is diversity-capped: `max_per_source` and `max_per_part` (skipped ideas stay in `ideas.csv`). Ideas with novelty below `novelty_penalty.below` have their total multiplied by `novelty_penalty.multiplier`. `title_guess` = `Araki on <subject> and <proper-noun or noun phrase from the quote>`.
4. `brief_v2.py R [--top 10] [--ids A,B]` (post-processing, ~2 s, run after `score_ideas.py`): upgrades the briefs from the latest run in place (those written within 30 s of `ideas.csv`, in rank order; `--ids` picks explicit briefs). Appends a claim-ledger skeleton (claim | speaker | source_type from the ID prefix + `sources.csv` | date | translation | `script_permission`), up to 3 cross-source links (other sources sharing a character/place/proper noun, labelled "check before combining (timeline tripwire)"), a suggested hook mode (A only for a real logged question, B for a broad interview prompt, C for notes/afterwords), a kill-test checklist and a 6-beat stub. Idempotent (re-run replaces the block after `<!-- brief_v2 -->`); targets ~650 words. Suggestions only: verify against the source.
5. Chat writes the script from one brief using [`rulebook/script_method.md`](../../rulebook/script_method.md) + [`script_audit_rules.md`](../../script_audit_rules.md). Every Short stays under 60 s.

## How scoring works
- Candidates: one eligible quote = one idea; quotes merge only when adjacent in the same source (`merge_gap` 1) AND share a specific anchor (character, place, work title or rare key noun with idf >= `merge_min_idf`; anchors present in more than `merge_common_frac` of that source's quotes are ignored), or when the second quote's question is a follow-up about the first (max 3, max 150 words). Eligible = has stakes, or score >= `no_stakes_min_score`; and >= `min_words`.
- `supply`: quote score scaled between `supply_floor` and `supply_cap` (+ small bonus per merged quote).
- `demand`: best matching `demand_score` (topic lexicon from `feeds/topics_lexicon.json` matched on the quote text and parts), recomputed without excluded channels; floor = "Araki / author" x `demand_floor_factor`.
- `footage`: part-level only (series from the quote parts or character parts): log-scaled count of `subs=no` shots in `catalog/scenes/*.csv` (weight `footage_shot_share`) and of video/image assets with that series. `clips.csv` rows add a small bonus when it has any. 0 when no series.
- `novelty`: 1 - max similarity (idf-weighted keyword overlap on characters, parts and top quote keywords) against own titles, own scripts (`WORK/ALL_FR_SCRIPTS.txt`) and competitor titles. The closest match is in `closest_existing` with who and similarity.
- `novelty` (semantic): `embed_sim.py` (FastEmbed bge-small-en-v1.5, cache `cache/emb_cache.npz`) embeds `title_guess` + best quote and compares with own titles, own scripts (90-word chunks) and competitor titles; cosine is rescaled with `embed.floor/ceil` (bge cosines are compressed: median ~0.76) and final novelty = min(keyword, semantic) (`embed.combine`). Columns `novelty_kw`, `novelty_emb`, `emb_cos` in `ideas.csv`; `--no-embed` disables. First run embeds ~1.5k texts (~1 min), later runs use the cache. Japanese MT pilot: see `mt_pilot.md`.
- `source_strength`: English translation label and labelled speaker.
- Data quirks handled: trailing interviewer questions glued onto an answer are trimmed (flagged in the brief); in `extract_quotes.py` the `question` is the nearest preceding interviewer line (labelled, dash, or unlabelled line right before an Araki label) within 3 lines, else empty (never intro text); credit labels like 'Photography:' are not speakers; only characters actually named in the quote text count.
- Split notes bypass interview detection: each English note produces one complete `parse_mode=note` quote, speaker Araki, empty question and normal stakes tags. Short comments and identical comments with different source IDs are retained. The Japanese-only interview sources remain skipped.

## Own analytics (planned)
`catalog/uploads.csv` (own-channel Analytics, built Nov 21; refresh with `analytics/yt_stats.py`) will feed the weights: learn from uploads 16+ only, with log 7-day views and first-quarter retention as targets, shrunk median-lift multipliers per topic type. Not wired in yet; see `automation_plan.md` Part 2.

## Topic lift (own-channel data, Nov 21, 2026)
Each candidate gets a `topic_type` (rubric: `WORK/pipeline/07_analytics/topic_types.md`) and `total` is multiplied by `topic_lift` = `views_lift ** strength`, clamped, with lifts read from `WORK/pipeline/07_analytics/topic_lifts.json` (learned by `WORK/pipeline/07_analytics/learn_weights.py` from uploads 16+). Config: `weights.json` `topic_lift` (`enabled`, `strength` 0.5, `clamp` [0.75, 1.35], `min_n` 3, regex `cues`). Order: first-person ordeal cue → inspiration cue → nitpick cue → `series_explainer` cue → `decision` stakes = story_decision → design cue → other (x1.0). The quote lexicon's `ordeal` stakes is not used for the topic (it fires on story deaths). `series_explainer` (Araki on every part / the whole series / the bloodline / stands in general; regex `topic_lift.cues.series_explainer`) has no own-upload data, so it uses the prior `topic_lift.priors.series_explainer` = 1.25 (strength 0.5 = x1.12 on total) until `learn_weights.py` has n >= 3. Evidence is competitor only (itseverwhat outliers 6 of 8 broad lore; `catalog/competitors/merged_findings.md` item 5, strength LOW). Rule: still told through a source, so show a proof note or panel on screen; its briefs print a `format:` line saying so. 15 of 1332 ideas on the Nov 21 run. Current multipliers: ordeal x1.26, nitpick x1.09, story_decision / design x1.00, inspiration x0.86. Totals can exceed 100. Re-run `learn_weights.py` monthly, then `score_ideas.py`.

**Topic check (LLM pass on the top 30):** `topic_check.py R [--top 30]` writes `topic_check_queue.md` with the top ideas whose type hasn't been checked. A chat pass (or the creator) judges them against `WORK/pipeline/07_analytics/topic_types.md` and appends `idea_id, quote_ids, topic_type, reason, checked_by` to `topic_checks.csv`. `score_ideas.py` then uses the checked type (`topic_src` = `checked` vs `cue`) while `quote_ids` still match. Loop: score → check → review until the queue says 0. Extra rule: `ordeal` = real hardship (illness, danger, extreme heat, professional crisis); small fears and gripes are `other`. First pass (Nov 21): 38 checked, 0 left in the top 30.

**Used quotes:** `score_ideas.py` excludes ideas that quote a registered quote (`catalog/uploads.csv` `quote_ids`) and halves same-source neighbours within 4 quote numbers (`weights.json` `used_quotes`; columns `used`, `used_by`). Details: `WORK/pipeline/07_analytics/README.md`.

**Competitor-premise check (time-aware, Nov 22):** `weights.json` `competitor_premise`, helper `competitors.py`. Per competitor Short, the max cosine of the idea's top quote (80 words) vs that video's transcript chunks (60 words, step 30; `catalog/competitors/transcripts/` + `channels/*/transcripts/`). Match = cos >= 0.85. Any match < 30 days old → `premise=fresh`, total ×0.5 (still being pushed). Else a match >= 30 days old with views >= 3× its channel median (`videos.csv`) → `old_winner`, ×1.15 (capped). Else `old`, neutral. Columns `premise`, `premise_by` (channel, id, title, age, outlier ratio), `premise_cos`, `premise_mult`. Calibration: swimsuit quote V136-q001 vs xForts rOZm_tjzdjs 0.96; idea p99 0.84. Nov 22 run: 4 fresh, 3 old_winner, 1 old.

**Old-winners feed:** `old_winners.py ROOT` → `old_winners.csv`: competitor outliers (>= 30 days, >= 3× median) whose transcript matches one of our quotes (cos >= 0.85; up to 3 quotes each), with our idea id/rank if the quote is in an idea. Shown at the end of `fr ideas`. Only outliers with a transcript can match (Nov 22: 56 outliers, 34 with transcripts, 3 matched).

**info_dump digest (on request only):** `info_digest.py ROOT prepare` queues new files in `WORK/notes/info_dump/` (`_queue.json`; skips the ChatGPT-skills PDF; files over 4,000 words get a headings + lists excerpt in `_excerpts/`). One Sonnet subagent per queued file writes `_digest_parts/<file>.md`; merge them into `_digest.md`, then `info_digest.py ROOT done FILE ...` records them in `_digested.json`.

**Pinned quotes:** `weights.json` `pinned_quotes` (now J011-q001 Enya horror-film design, A174-q007 Josuke's Part 4 naming rule). Ideas quoting one always get a brief after the top N, ignoring `max_per_source`, `max_per_part` and the word cap; `ideas.csv` column `pinned`. `brief_v2.py` also upgrades pinned briefs.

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

## Tuning `weights.json`
Edit, rerun `score_ideas.py`, compare `ideas.csv`. Key knobs:
- `weights`: relative importance of the five components (normalised, so they need not sum to 1). `mode`: `sum` (weighted mean) or `product` (weighted geometric mean: any near-zero component, e.g. no footage, sinks the idea).
- Want more topical ideas: raise `demand`. Want only ideas that are cheap to edit: raise `footage` or use `product`. Want fewer repeats of existing videos: raise `novelty`.
- `no_stakes_min_score`, `min_words`, `max_idea_words`, `max_merge`, `merge_gap`: what counts as a candidate and how far merging goes.
- `ignore_demand_topics`, `exclude_channels`, `footage_*_cap`, `brief_max_words` (ideas whose brief cannot fit are skipped for the top N but stay in `ideas.csv`).
