# Competition check: run before EVERY idea decision (creator, 2026-12-03)

Why: "Araki Just Forgot Giorno Can Do This" (639K) went up 1 day before our Giorno DIO video (40K). Our Tusk video (9.6K) came 18–25 days after the Tusk wave (3M / 2.2M / 757K). FINDINGS_LOG F17.

## Step 1: data (script, zero tokens, ~1–2 min)
```
cd '/mnt/d/$JJFAD/WORK/claude_pipeline_rebuild_2026-11-30'
python3 tools/compete_check.py --out plans/<slug>/compete_check.md \
  --q "araki <topic>" --q "<character or franchise> jojo" --q "<the angle in 3-5 words>"
```
3 queries: the author + topic, the topic alone, and the specific claim (e.g. "jojo tournament arc", "killer queen too strong").

## Step 2: verdict (Haiku agent; reads compete_check.md + these rules; ~1 short reply)
Definitions:
- SAME ANGLE = the same subject AND the same claim/quote/fact (e.g. "Araki rejected tournaments"). Same character + a different claim is NOT the same angle.
- SAME TOPIC = the same character/franchise, any angle.
- BIG = views/day ≥ 20,000, or total ≥ 300K.

Interest HISTORY counts more than interest right now: old hits on the topic = proven demand.

Verdict:
- 🔴 RED (change the angle or drop it): a SAME ANGLE video uploaded in the last 14 days, any size; or a BIG same-angle video in the last 60 days.
- 🟠 AMBER (post within 48 h with a clearly different angle, or wait ~2 weeks): a SAME TOPIC wave, meaning ≥ 3 BIG videos on the topic in the last 14 days. Our crowded-topic flops: Tusk, Spin, Giorno.
- 🟡 FLAG (not a veto, GPT backtest 12-03): ONE big same-topic video in the last 3 days (Giorno: a 648K video 34 h before ours) → only go ahead with a clearly different claim, say why in the verdict.
- Report topic activity in TWO buckets, 0–14 d and 15–30 d (Tusk: 2 vs 11 big videos; a 14-day-only rule missed the wave we arrived late to). Many big videos 15–30 d before = "late to a wave" → prefer 🟠.
- 🟢🟢 PROVEN + EMPTY (best, creator 2026-12-03): the idea/topic did well BEFORE (big videos 6 months – 5 years old, see the script's "Older" list), but NOBODY has posted it in the last 60 days. "We'll be the only channel uploading an idea that already works."
- 🟢 GREEN: no same-angle video in 60 days, and no wave. (Evangelion had 0 competition → 262K.)
- Also check OUR OWN uploads for the same quote (F11: repeats feel "generic"): grep the quote IDs in catalog/uploads.csv (quote_ids) AND the key nouns in /mnt/d/$JJFAD/WORK/ALL_FR_SCRIPTS.txt. Titles alone miss repeats (12-03: "title fight" = our Oct 10 SBR-Part-7 video).

Reply format (5 lines max):
```
VERDICT: 🟢/🟠/🔴
Closest same-angle: <date · views · channel · title> or none
Topic wave (last 14 d): <n> BIG videos, <list> or none
Own-channel overlap: <title> or none
Reason: <one line>
```
Haiku only judges what the table shows; it does not search on its own.
