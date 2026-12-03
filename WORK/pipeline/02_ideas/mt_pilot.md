# Japanese MT pilot (2026-11-21)

Scope: 85 Japanese-only sources skipped by `extract_quotes.py` (about 370k Japanese characters, avg 4.4k per source). Pilot on 5, Araki speaking: A249 (Shueisha Online, Dio as antagonist), A086 (Famitsu Q&A), A209 (Kotoba, Blade Runner), A257 (Araki on editors), A096 (paranormal anecdotes). Outputs: `library/text/mt/<id>.en.txt` (header "MACHINE TRANSLATION, verify against the original before quoting"). Not added to `quotes.csv`. Script: `mt_pilot.py`.

## Models tried (all local, CPU, no paid API)
- `Helsinki-NLP/opus-mt-ja-en`: about 12 s per 1k chars, but hallucinates and loops ("What are you talking about?" x3, invented sentences), garbles names and dates. Rejected, its output was overwritten.
- `facebook/nllb-200-distilled-600M` on PyTorch fp32: same quality as below but about 190 s per 1k chars on this box (memory pressure, 4 GB free). Not practical.
- **NLLB-200-distilled-600M via CTranslate2 int8 (chosen)**: converted once to `~/.cache/jjfad_mt/nllb600_ct2` (0.6 GB), 4 threads, beam 4, sentence-level. Speed matched opus-mt. GPU not needed. 1.3B not tried (about 2x slower, 4 GB card is tight).

## Timing (chosen model)
5 sources, 17.3k chars, 223 s: 37, 30, 60, 76, 21 s, about **13 s per 1k chars, avg 45 s per source**.
**All 85: about 370k chars = roughly 80 minutes** (range 70 to 90), unattended, `nice -n 19`.

## Quality (3 passages per source, checked against the Japanese)
- A249: 1 of 3 fine; one reverses villain/protagonist logic, one turns "personnel file" into "physical exam"; "Dio" comes out as "the duo".
- A086: 2 of 3 usable gist; "decide the start and end, improvise the middle" is garbled.
- A209: gist OK on 2 of 3; the year 1982 becomes "1928"; the byline "Araki Hirohiko" becomes nonsense ("Dr. Radhakumi").
- A257: 1 of 3 solid; "New Year's Eve" becomes "a busy day", a joke's meaning is flipped.
- A096: 3 of 3 good (simple narrative sentences).

About 9 of 15 passages give the right gist; only about 6 of 15 are accurate enough to rely on. Errors cluster on proper nouns/katakana names, numbers/dates, bylines, negation and long compound sentences.

## Verdict
Usable as triage only: it tells you what a source is about and which passages are worth a human or better-model read, which is enough to flag story ideas. It is NOT safe for quotes or facts: names, numbers and the polarity of statements can be wrong, so every quote must be checked against the Japanese (or an official translation) first. Recommend: run all 85 (about 80 min), keep them in `mt/` only, do not merge into `quotes.csv`, and, if added later, tag them `Original`/machine so `source_strength` stays 0 and keep the verify flag. Cheap improvement before the full run: a glossary pass (ディオ=Dio, ジョジョ=JoJo, 荒木=Araki, スタンド=Stand, series titles) applied by replacing known katakana names with Latin placeholders before translating.
