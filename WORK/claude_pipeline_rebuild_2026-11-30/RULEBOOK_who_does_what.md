# Rulebook: who does what (2026-11-30)

Goal: Claude is not the default worker. Every step goes to the cheapest tier that can pass that step's check. Move up a tier only when the check fails twice, or when the step needs new code.

## Tiers
| Tier | What | Cost | Use for |
|---|---|---|---|
| **T0 Script** | ffmpeg, Python tools in this repo, Remotion render | free | anything with a fixed rule: cutting, timing, mixing, checks, compiling |
| **T1 Local AI** | faster-whisper base (word timings), Ollama `qwen3-vl:2b` (rough clip captions), CLIP search | free | bulk labelling where mistakes are cheap. NOT character identity (it can't tell JoJo characters apart) |
| **T2 Cheap AI** | GPT Plus (flat fee); Claude Haiku/Sonnet subagents | low | web research, downloads, idea sweeps, filling templates, picking from contact sheets, titles, stats summaries |
| **T3 Expensive AI** | Claude Opus | high | new or broken pipeline code, new effects or styles, final accuracy call on a disputed claim, any step that failed its check twice |
| **Creator** | you | your time | pick the idea, record the VO, final watch/listen, upload |

## Per video (the default path)
| # | Step | Who | Input → output | Check that must pass (automate where marked ⚙) |
|---|---|---|---|---|
| 1 | Idea research | **T2 GPT** (prompt template) | queue + quotes.csv → ranked ideas | quote_id exists; question copied verbatim, or marked "written"; competitor coverage searched |
| 2 | Pick idea | **Creator** | ranked list → 1 idea | — |
| 3 | Script | **T2 GPT** with the script template | idea + source → script.txt | ⚙ lint: 110–125 words; ends "So,"; "asked" only if the quotes.csv question column is non-empty; every quoted string found verbatim in quotes.csv |
| 4 | Script audit | ⚙ lint first; **T3 Claude** only for a disputed claim or a merge of two sources | script → OK / fixes | claim ledger: every Araki claim → quote_id |
| 5 | Record VO | **Creator** | script → wav | — |
| 6 | Word timings | **T1 whisper** ⚙ | wav → words.json | word count ≈ script words; names fixed via `captionFixes` |
| 7 | Pause trim + mix | **T0** `trim_and_mix.py` ⚙ | wav + words → mix + words_trimmed | cuts snap to real voice boundaries (−38 dB), never whisper times; last word not clipped; no silence before the thumbnail |
| 8 | Beat sheet | **T2 GPT** with the beat template | script + words → beats (role, who MUST and MUST NOT be visible, clip or still) | every beat has a role and a subject |
| 9 | Clip search | **T0** `clipbank.sh find` ⚙ + contact sheet ⚙ | beats → candidates per beat | — |
| 10 | Pick clips | **T2 GPT/Haiku** looks at the contact sheet + a frame strip per clip | candidates → clip + clipIn | named characters visible; no burnt-in text; clip covers the whole beat; clipIn set from the frame strip (clips can hold several shots) |
| 11 | Missing images | **T2 GPT** web search, using the per-beat spec | spec → downloads in `library/sources/images/<slug>/` | ⚙ gate: short side ≥1080 (or flagged); no subtitles/watermark (visual check); characters match the spec |
| 12 | Brief | **T2 GPT** fills brief.json from the template | beats + assets → brief.json | ⚙ `compile_simple.py` rejects: zoom <8%, repeated entrance, missing asset |
| 13 | Render | **T0** `render.mjs` (creator runs) | plan → mp4 | — |
| 14 | QA | **T0** ⚙ sheet + blackdetect/freeze + ebur128 + last-1 s RMS + thumbnail frames; **T2** looks at the sheet; **Creator** watches/listens | mp4 → pass / fix list | no black/frozen frames; −11.5±1 LUFS; final word intact; thumbnail 2 frames right after "So" |
| 15 | Upload + copy | **Creator**; titles by **T2** | — | — |
| 16 | Stats +24h/+72h | **T0** `yt_stats.py` ⚙ + **T2** summary | → stats_log.md line | equal-age windows |

## Maintenance (not per video)
| Job | Who | Notes |
|---|---|---|
| New source → bank | **T0** `clipbank_update.sh "<file>"` + **T1** Ollama captions | process only the new file, never a whole-bank batch |
| Character tags on clips | **T2** labels contact sheets (24–90 clips per sheet) | the 2B model can't identify characters; tags go in a sidecar CSV |
| Scene-detection fix (misses dissolves/flashes) | **T3 once** (asset-manager), then T0 | build a ground truth first: hand-labelled cuts of OP3, then score settings against it |
| New effect / style recipe / renderer bug | **T3 Claude** | update `renderer/README.md` production rules afterwards |

## Escalate to Claude (T3) only when
1. A ⚙ check fails twice after a T2 fix.
2. Pipeline code is broken or a new capability is needed.
3. An accuracy dispute: the source wording is ambiguous, or two interviews would be merged.
4. A new style/reference needs to become a recipe.

## Automation gaps to build (cheapest first, one Claude session each, or GPT if it has terminal access)
1. `script_lint.py`: word count, "So," ending, "asked" vs written (quotes.csv question column), verbatim quote check. **Removes most audit work.**
2. `qa_export.py`: one command for the step 14 checks, printing PASS/FAIL.
3. `contact_sheet.py <clips or images>`: labelled sheet + per-clip frame strips for steps 9–10.
4. `asset_gate.py`: resolution / aspect / duplicate check for downloaded images.
5. Templates: `TEMPLATE_script.md`, `TEMPLATE_beats.md`, `TEMPLATE_brief.json` (copy plans/jotaro_kakyoin/brief.json shape).

## Strategy inputs from DF Daily (creator-shared, 2026-11-30; ONE One Piece channel, ~245 Shorts, so test before treating as law)
- Ideas come from the primary-source corpus (we have quotes.csv); competitor breakouts on exchanges nobody else covered go straight to grade A. Creator Q&A doesn't go stale; NEW Araki material should be covered within a week.
- Remakes that add new quotes can hold up; straight repeats and sequels decay (don't make a part 2 unless part 1 broke out).
- Judge every Short by views ÷ its period's median, never raw views. Noise floor: an identical script varies 1.3–1.6× (once 20×), so one result proves little.
- Their theme ranks (50 = avg): body/daily life 72, romance/family 66, whole-cast list or what-if 66, the author himself 56, power mechanics 43, lore facts 40, theory 33. Lore/theory almost never reach 3× median. Our own data so far agrees: Araki ordeals and Araki as a weird-normal person are our top lanes.
- Hook: "A fan once asked [concrete question], and [why it matters]", one long first sentence (23+ words ranked higher). **Line 2 is where viewers leave (3–10 s)**: line 2 must add a concrete detail, never a recap, credit or pen name.
- What did NOT predict reach for them: like/comment rate, APV, posting hour, title wording, a face on frame 1.
- Their 50 s+ Shorts beat <40 s (60% vs 5% passed 100k). Our channel is ~30 s; **test a 45–55 s version** before changing the format.
- Reject: one-line answers, pure gags, profile facts, sexual content, answers needing context the viewer lacks, grab-bags of unrelated facts.
- Low views with good retention: first check the Short is actually public in the Shorts tab.
- **Action for us:** tag every upload with a theme (author-himself / daily-life / relationships / what-if / mechanics / lore) in stats_log, and rank each Short against its period's median. After ~15 Shorts we'll know our own theme order.

## Analytics pipeline: "what works" (built 2026-11-30)
| Step | Who | Command / file |
|---|---|---|
| 1. Pull stats (+24h, +72h, weekly) | **T0** (creator's OAuth) | `cd '/mnt/d/$JJFAD' && /home/arjit/.venvs/jjfad/bin/python WORK/pipeline/07_analytics/yt_stats.py '/mnt/d/$JJFAD'` → `catalog/uploads.csv` |
| 2. Tag each new upload (once) | **T2 GPT** | `catalog/upload_tags.csv` (topic_type, subject, part) + `W/analytics/tags_extra.csv`: **theme** (author_himself / daily_life / relationship / what_if / mechanics / lore / ordeal), **opener** (asked_real / asked_about / explained / wrote / fan_question / question / did_you_know), **controversy** (y/n), **editor** (capcut / remotion_old / plan_renderer), **length_band** (<30 / 30-40 / 40-55 / 55+) |
| 3. Report | **T0** | `python W/tools/what_works.py` → `W/analytics/what_works.md` (views ÷ median of the 10 nearest uploads, per tag) |
| 4. Read + decide | **T2 GPT** weekly summary → creator | only act on n≥5 and ≥1.5× gaps; one result is noise (1.3–1.6× floor) |
Escalate to Claude only to change the scoring method or add a data source (e.g. Studio "stayed to watch" export, which the API lacks).

## Remake rule (learned 2026-11-30 from #49 Spin/Hamon)
A remake must be a NEW video: new script, at least one new quote, new VO, new edit, and a theme that was not the reason the original failed. A light re-edit/reupload gets reach cut (YouTube reused-content policy, Oct 2026) and repeats the original topic failure. GPT remake research must check this.

## Script wording rule (from Jotaro/Kakyoin comments, 2026-11-30)
Don't call Araki's statements "his take": viewers mock it ("it's literally his manga", top comment with 22 likes). Use "his answer" / "what he said". If Araki hedges ("might", "I have a feeling"), keep the hedge in the script, since it's the defence in the comments.

## v1 QA by Haiku (creator request, 2026-11-30)
Claude renders v1 itself, then a Haiku agent runs `QA_HAIKU_v1_check.md` (9 checks, brief-only fixes, renders v2). Claude reviews only the report plus one sheet. The creator gets v2.

## Upload pack → creator's phone (2026-12-01)
The creator uploads from his phone. For every video:
1. Write `upload/<slug>.md` from `templates/upload_note.md`. TITLE, DESCRIPTION and PINNED COMMENT each go inside their own ```text code block, so the creator's markdown viewer gives a one-tap copy button per section.
2. Export the thumbnail frame as `upload/<slug>_thumbnail.png` (`ffmpeg -ss <thumbnail time> -i video -frames:v 1`).
3. Send: `tools/phone_send.sh upload/<slug>.md upload/<slug>_thumbnail.png [video.mp4]`.
   This uses KDE Connect (free/OSS, LAN): it pings the phone, sends the note and files, and puts the title on the phone clipboard.
   Exit code 2 means the phone isn't reachable; tell the creator. Sends are logged to `upload/sent.log`.
Any agent can do this (T0 + T2). It needs the phone on the same network with KDE Connect open.

## How to build a video end-to-end
Follow `PIPELINE_new_video.md` (playbook + tools). The phone upload step is its step 14.

## Asset quality rules (from the 2026-12-01 audit: review/asset_audit/ANALYSIS_2026-12-01.md)
- **Faces first.** Every beat states who · face required/optional/none · expression · framing. A face-required beat passes only if ≥2 of 3 frames (25/50/85% of the beat) show the face with the right expression. Diavolo v4 had a clear face in only 7/16 beats.
- **Don't clip from whatever is on disk.** "Clips for edits" packs are cut for motion: Stands, backs, hair flips. Search for the shot the line NEEDS (a talking close-up with that expression). If it isn't on disk, ask GPT to fetch it (prompt template: PROMPT_gpt_downloads_2026-12-01.md).
- **Crop to the face, not by guess.** Moving subjects get a second layer with a new anchor, or a tighter clipIn.
- **Pace:** a visual change every 0.9–1.2 s (DF: 1.1 s).
- **SFX variety:** each move type gets its own sound category (glitch, impact, riser, paper, rumble, shutter, rewind, pop ×3, rotated). Never one pop file for every card.
- **Manga panels:** viewers like them. DF uses only ~5% manga; we test 15–25% in ANSWER/TURN beats.
- **DF facts to copy or test:** the author photo appears at 1.0–1.5 s in all 5 references; DF uses zero memes (ours stay at 3–4, as an A/B variable).

## Pattern: when the creator says "something feels off", audit before fixing
1. Don't patch the video straight away.
2. Run cheap Haiku agents in parallel:
   - (a) an audit of OUR render, shot by shot (frames at 25/50/85%, labelled);
   - (b) a census of the REFERENCE videos for the same property (counts and % of screen time, with timestamps as evidence).
3. Claude compares the two and writes `review/<topic>/ANALYSIS_<date>.md`: the numbers, root causes in the PROCESS (not just the shots), the fixes cheapest first, and the decisions for the creator.
4. Turn each root cause into a rule here, plus a check in QA_HAIKU_v1_check.md and a step or gotcha in PIPELINE_new_video.md.
Example: the 2026-12-01 face/SFX/manga audit (Haiku, ~400k agent tokens total).
