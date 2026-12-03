# Backlog (2026-11-30). Owners per RULEBOOK_who_does_what.md

> **2026-12-02:** pipeline improvement tickets now live in `MAINTENANCE_PLAN_2026-12-02.md` (T1–T14, ordered). Keep this file for creator decisions and video queue only.

## Now
| # | Item | Owner | Status / next |
|---|---|---|---|
| 1 | **Iggy remake** (#25 PxTbp8LUkx8) | Creator VO → GPT beat sheet + images → Claude edit | Script: `plans/iggy_remake/script_v1.md`. Line 1 changed to "When Araki was asked **about Iggy**…" (hook mode B; JoJonium is interview-format; B = 1.88× on our data). Waiting on VO |
| 2 | Stats refresh for Jolyne / Eva / KQ / Jotaro-Kakyoin | Creator runs `yt_stats.py` (Dec 2–3) → GPT tags + `what_works.py` | If the token expires again: `yt_api.py auth`; publish the OAuth app to stop the 7-day expiry |
| 3 | Merge Studio "Stayed to watch" into what_works.py | GPT (~10 lines) | First export: `Content 2026-11-02_2026-11-30 Fermi Requiem/Table data.csv`. Move exports to `catalog/studio_exports/` |
| 4 | `script_lint.py` (word count, "So," ending, asked/asked-about/wrote vs the quotes.csv question column, verbatim quotes) | GPT in parallel | Test it on the Iggy script |

## Findings to remember (Studio, through Nov 30)
- There was no channel-wide drop. The low API d1 numbers were partial days. Giorno 32k, Yokai 32k, Jolyne 43k, **Eva 145k in ~1 day (new ShonenAman-style edit)**, KQ 10k in <1 day.
- Tusk is the real flop: 9.4k, stayed 69% (lowest of the month), meaning a hook problem.
- Spin/Hamon (#49) was a near-reupload of the failed #15 (same video/VO + a few transitions): 3.6k impressions, 953 views. YouTube cuts reach for re-uploaded/minor-edit Shorts (since Oct 2026), and the topic (mechanics) was weak. Its 90% stayed on ~950 views is meaningless. **Rule: a remake = new script + ≥1 new quote + new VO + new edit, and its theme must not be the reason the original failed. Never reupload with light edits.**
- Stayed-to-watch (normally 77–86%) catches broken hooks but doesn't predict hits.
- Themes (what_works, cached through Nov 27): author_himself 1.26× (n=10, the most reliable), ordeal 3.9× (n=3), relationship 7.5× (n=2), design 1.03×, lore 0.56×. Opener "asked about" 1.88× (n=11).

## Automation (build while making Iggy)
| # | Item | Owner |
|---|---|---|
| 5 | `qa_export.py`: PASS/FAIL for black/freeze, loudness, final word intact, thumbnail frames | GPT or a short Claude session |
| 6 | `contact_sheet.py` + `asset_gate.py` (sheets + per-clip frame strips; image resolution/watermark gate) | GPT |
| 7 | Templates: script, beat sheet, brief.json (the Iggy versions become the templates) | GPT |
| 8 | `line_retention.py`: retention curve × word timings → % of viewers lost per script line | short Claude session |

## Clip bank
| # | Item | Owner |
|---|---|---|
| 9 | Character tags for ~408 clips from contact sheets (~10 sheets) | GPT |
| 10 | Scene detection misses dissolves/flashes: build OP3 ground truth, tune, score | asset-manager (once) |
| 11 | Clip the originals we'll use (Part 3, Part 4, SBR first) | scripts + Ollama |

## Later
| # | Item | Owner |
|---|---|---|
| 12 | Reference analysis (4 DF Daily, 5 ShonenAman, Vitor, own 2) → style recipes replacing the draft | Sonnet + Claude spot checks |
| 13 | Handoff notes for main / video-builder / asset-manager | GPT |
| 14 | One 45–55 s length test (DF Daily: 50 s+ outperformed) | creator + GPT script |
| 15 | **Analyse local automation pipelines** at `/home/arjit/Documents/AutomationPipelines/`: what can replace or automate steps in our rulebook (T0/T1 candidates) | Sonnet/Haiku survey → Claude decides what to adopt |
| 16 | **Analyse DF Daily's video pipeline** at `/home/arjit/YT/codex/`: idea corpus/ranking, no-repeat check (TF-IDF ≥0.45), Whisper source-linking, period-median scoring, edit/render flow. Port what fits JoJo/Araki | Sonnet survey → Claude decides what to adopt |

## Small leftovers
- 3rd OP3 download (250 MB, now on /mnt/e, in assets.csv): delete after a quick look + catalog fix.
- Empty `webpack/` folder in the shared `remotion_johnny_gyro/node_modules`: harmless, delete or leave.
- Jotaro/Kakyoin line 1 says "was asked" (source is written commentary). Re-record if re-uploading.
- **Paused channel-lead work:** the Giorno script's line 1 invented question (already uploaded). GPT idea sweep half done (quotes.csv rows 1042–2083 never scanned).

## OPEN CREATOR DECISIONS (raised 2026-12-01; remind the creator at the start of the next session)
1. Downloads: GPT is fetching SFX, manga pages and face close-up clips (PROMPT_gpt_downloads_2026-12-01.md). Check what arrived and run the analysis's step 2 (test the deepghs face detector).
2. Manga source: own digital volumes / JoJo Wiki panel images / official coloured digital edition? (GPT's default: JoJo Wiki, pending this choice.)
3. Manga share for the next 3 videos: 15–25% of runtime?
4. Author-first hook (Araki photo at ~1.0 s like DF) needs the script opener "A fan once asked Araki whether…". Test it?
5. GIF count: keep 3–4, or A/B against 0–1 (DF uses none)?
6. Then FIX bucciarati_df_v7 / diavolo_v4 (faces, SFX) with the new assets, and build Valentine (#3, VO + words done in plans/valentine_right/).

## Niche department (Channel 2): to fix later, when the build starts (research phase now)
- [ ] `WORK/pipeline/10_niche/NEXT_SESSION.md` says the creator "picked" the Jump-authors option (c). Wrong: `jump_channel_plan.md` §6 says **PAUSED 2026-11-23**. Fix it to "paused; niche re-hunt Dec 2 (GPT, niche_hunt_2026-12/)". Found 2026-12-02 by GPT's step-0 check.
- Radar: keep a daily competitor-topic snapshot (views by keyword per day) so we can test 'competition decides views' (F17, 2026-12-03).
