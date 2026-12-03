# Roadmap: order agreed with the creator (2026-12-02)

Local only. Every chat reads this before starting work. Update the status column as steps finish.

## Order
| Step | What | Status |
|---|---|---|
| 0 | Keep the daily videos going (Builder lane): Thu Johnny & Gyro, Vanilla Ice (blocked: footage), Stands; Fri ×3 | ongoing |
| 1 | **Radar v1**: nightly script, zero AI tokens: own stats + competitor stats/outliers + comments + Reddit RSS + trends + inbox → `Docs/RADAR.md`. Skips if a render is running. Needs: the `Docs/inbox/` folder + the nightly job (creator approval) | **DONE v1** (12-02): first real run OK (61 uploads, 21 competitor outliers); nightly timer ON at 03:30 (`systemctl --user list-timers`). To check: the first scheduled run (Dec 3). v2 next: comments, inbox transcripts, Reddit alternative |
| 2 | **Structure + gather what's lost**: 4 lanes with handoff files, one merged module map, and every scattered note/finding in one indexed place (see the list below). Loose root files → library intake (creator approval) | map done (`Docs/MAP.md`); old files marked history, 19 one-line edits logged in `Docs/CHANGELOG.md`; lane handoffs done (Builder, Radar, Library `WORK/storage/NEXT_SESSION.md`, Channel 2 `WORK/pipeline/10_niche/NEXT_SESSION.md`); MODULES.html now has all 25 modules (build + radar + Nov supply side, old ones grey). **Step 2 DONE** except the root-file intake → step 4 |
| 3 | **Length test**: compare 27 s vs ~45 s videos, using competitor lengths from the radar. Tagging starts now: length + word count of every upload in `analytics/tags_extra.csv` | after 2 (tagging now) |
| 4 | **Storage cleanup + analysis**: disk at 86% (22 GB free); clips, images, manga, GIFs, sounds | after 3 |
| 5 | **Channel 2**: niche research first (Nov 22 pick: "Jump authors"; re-check), then the niche adapter that reuses the pipeline, then the first 10 videos | after 4 |
| ½ | Sat Dec 6: competitor length analysis (uses the radar) + moves deliverable 6 (separate chat: `PROMPT_deliverable6_moves_retention.md`) | fixed date |

## TODO (creator, 2026-12-03 evening)
| # | What | Why | Status |
|---|---|---|---|
| T1 | **Humour study: what JoJo fans find funny.** Collect top-liked comments on our videos and competitors' videos; the most-quoted JoJo dialogues ("Yare yare daze", "Oh? You're approaching me?", "Nigerundayo", "Za Warudo", "Is that a JoJo reference?", "Arrivederci"); the classic memes (To Be Continued, Roundabout, poses, Menacing ゴゴゴ, Jotaro's "Yare yare", "Kono Dio da", "MUDA", Pillar Men theme); and Araki's own funny lines (author's notes). Output: a "funny toolkit" of phrases, sounds, punchline shapes and when to use them. | Creator: the Tezuka script is funny, and "BEING funny" is what we're missing | todo |
| T2 | **JoJo meme search** (Giphy + Tenor + Reddit r/ShitPostCrusaders + Know Your Meme): a library of reaction clips/GIFs tagged by emotion (shock, smug, cringe, "is that a JoJo reference"), saved to memes/ with credits. | Funny reactions on the right beat | todo |
| T3 | **Funny script pass**: add a deadpan punchline beat to the template (Tezuka: an absurd chain of logic told straight). Re-check scripts for one laugh per 8–10 s. | Hits like Tezuka and Hol Horse's "Iggy instead (laughs)" | rulebook v1 done 12-03 (SCRIPT_RULEBOOK.md §2 humour rules + checklist box H); meme toolkit still T1–T2 |
| T4 | **Idea check on YouTube/Reddit/X with time buckets** for every queued idea (PROMPT_gpt_idea_check_2026-12-03.md) | Proven + empty | sent to GPT |
| T5 | **Idea hunt in the proven categories** (PROMPT_gpt_idea_hunt_2026-12-03.md) | Keep the catalogue growing | sent to GPT |
| T6 | **Competitor back-catalogue pipeline** (tools/comp_catalog.py → ideas/comp_idea_catalog.md), refreshed weekly | Proven ideas from old and new competitor videos | building |
| T7 | **Audit the whole idea catalogue** (GPT ideas + proven_empty + comp catalogue + queue) → one ranked list | Creator: "we'll audit them at last" | after T4–T6 |

## All modules (so none get lost)
Build side, Dec (`WORK/claude_pipeline_rebuild_2026-11-30/`): script · voice · word timings · footage finder · manga index · brief/moves · audio mix · compile + stills · render · QA · upload pack · findings log · maintenance plan. Details: `Docs/MODULES.html`.
Supply side, Nov (`WORK/MODULES.md`): 1 sources · 2 ideas (quotes, scoring, feeds, competitors.py) · 3 script rules · 4 voice (old) · 5 clips/clipper · 6 edit (old per-video remotion_* projects) · 7 analytics (yt_api, yt_stats, retention) · 8 storage (intake, budget, proxies) · 9 rulebook · 10 niche adapter (not built) · orchestrator fr.sh.
New: radar · inbox · length experiment · niche research.
→ Step 2 merges all of these into one map with a "live / old / replaced" column.

## Scattered material to gather in step 2
- `WORK/notes/info_dump/` (+ `_digest.md`)
- `FINDINGS/` (fermi_handoff, MANGA_ASSET_ROADMAP)
- `WORK/*_stuff.md` (DF Daily, Vitor, xForts)
- `WORK/CHATGPTWEBRESPONSE/`, `WORK/chats/`, `WORK/handoffs/`, `WORK/research/`
- `WORK/STATE.md`, `TODO.md`, `video_queue.md`, `log.md`, `stats_log.md`
- `REPORT/`, `outputs/`
- loose screenshots in the `$JJFAD` root
- `MAIN_TRANSCRIBE/out/` (ReelScribe results)
