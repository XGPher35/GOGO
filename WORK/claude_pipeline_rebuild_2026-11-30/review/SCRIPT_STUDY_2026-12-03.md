# Script study: hits vs flops, line by line (2026-12-03 night)

The rules that come out of this study are in `$W/SCRIPT_RULEBOOK.md`.

## What I looked at
- **Text:** 35 full script texts. 23 come from WORK/ALL_FR_SCRIPTS.txt (#11–#47); 12 are the December scripts in plans/*/script_text.txt and remotion_*/vo/script.txt.
- **Hooks and endings:** the first line and last line of all 63 uploads (review/study_2026-12-03/features.csv).
- **Views:** live counts on 12-03.
- **Era:** only uploads from #11 on were used for rules, because #1–10 were a different format (see REPORT_own.md §0).
- **Too young to judge (labelled "watch", not counted as flops):** Kira over DIO, Dragon Ball and Johnny bug bites are all under 2 days old. KQ had 10K on day 1 and 377K on day 3. Diavolo and Valentine-right are under 3 days old, so their numbers are soft.
- **Gaps:**
  - Eva (261K) has no body text: YouTube returned HTTP 429 on the captions, so only its hook and ending are used.
  - remotion_fugo/vo/script.txt does NOT match the published #37 hook, so it was left out.
  - Horse riding (#46) and Editors (#47) each appeared twice in the corpus; each is counted once.
- **Caution:** every label was assigned by me with the views already known, and n is small, so these are directions, not proof. The strongest evidence is the matched pairs in §1: the same facts told two ways. Even those pairs also differ in edit style, upload date and channel size, and some are remakes, so treat them as strong hints, not controlled tests.

## 1. Matched pairs (same facts or same hook, different script)
| Pair | Views | What changed |
|---|---|---|
| Iggy #25 vs Iggy remake | 33K → **75K** | #25: "Did you know Araki made Iggy a dog because he felt a cat would have betrayed the Joestars?" gives the answer in sentence 1. Remake: "his answer wasn't what cat lovers want to hear" holds the answer back. Mostly the same quotes (dogs = loyalty, a cat would betray them, D'Arby's cats, the Boston terrier); the remake added one new one (the stray cat vs his flower bed). |
| SBR #13 vs #18 | 72K → **163K** | Same material (a race anyone could win; the main characters could drop out). #13's promise is abstract ("completely changes how you look at SBR"). #18 is "Did Araki ACCIDENTALLY make Johnny and Gyro the main characters?": named people plus an accident. |
| Prison #32 vs Jolyne #54 | **211K** vs 123K | Same facts (Florida prison, hyperventilating, "cry within 3 hours"). #32 is told as Araki's own ordeal: "how far he was willing to go", steel doors locking behind him one after another. #54 is a character ranking that opens with a recap ("Now, Jolyne has to survive prison"). |
| Death Valley #17 vs Yokai #53 | **398K** vs 33K | Same hook shape ("what happened when he went to research X… shows how far / is unhinged"). DV's payload is physical and extreme (almost died, 45 °C, stopped sweating, 1,000 photos). Yokai's payload is small: he zoned out and a kid recognised him. Both are funny. **The hook shape doesn't carry a weak payload.** |
| Hamon #15 vs #49 | 5.1K and 1K | The same mechanics script, posted twice. Both flopped. The topic caps the result whatever the edit. |
| Valentine taller #19 vs Valentine right | **190K** vs 39K | Same character. Physical and funny ("He was just working out!" … "Just gym") vs abstract morality ("from the perspective of the whole nation"). |

## 2. The hook's SECOND half (what we promise about the answer)
All the "When Araki was asked/wrote…" hooks from #11 on, minus the young videos, sorted by what the second half promises:

| Promise type | Examples | n | Median | Hits ≥150K | Flops <20K |
|---|---|--:|--:|--:|--:|
| **A trait of ARAKI himself** (an adjective about his behaviour) | "might be the pettiest thing a manga guy has said" 544K · "shows how far he was willing to go" 398K / 211K · "three hilarious answers" 433K · "the calmest response to a drawing mistake in manga history" (line 2 of #19) 190K · "surprisingly sad" 221K · "surprisingly wholesome" 131K · "surprisingly shameless" 123K · "three hilarious reasons" 102K · "how much effort" 99K · "how far he goes" 69K · "surprisingly personal" 62K · "unhinged" 33K · "how much he admires Rohan" 32K | 14 | **~127K** | 6 | 0 |
| **Fan conflict** ("wasn't what Y fans want to hear") | Eva/Shinji 261K · J&K 129K · Jolyne 123K · Iggy/cat lovers 75K · Giorno/Part 5 39K | 5 | 123K | 1 | 0 |
| **Information** ("revealed / says a lot about / changes how you look at", or the answer given straight away) | J&G 568K · KQ 401K · title 87K · Diavolo 85K · different-from-JoJo 72K · Valentine-right 39K · Fugo 47K · Risotto 30K · horse riding 31K · Part 4 turning point 27K · Western 17K · Hamon 5.1K / 1K | 13 | **39K** | 2 | 3 |

The two information-promise hits are exceptions that still teach something:
- **KQ** promised "a problem Araki almost couldn't solve". That's a struggle, so it sits close to "a trait of Araki".
- **J&G** won on the absurd example in the body (brushing teeth with Stand nails, then "I'm jealous").

**NEW:** promise an adjective about Araki ("petty, shameless, calm, unhinged, how far he went"), not a piece of information. This is a DEFAULT, not a ban: J&G (568K) and KQ (401K), our #1 and #3, had information hooks.

#33 (Valentine president, 56K: "so unexpected another manga artist couldn't believe it") fits none of the three groups and is left out. The fan-conflict wrapper is a good middle option. It works when the fan group is real (Shinji fans, cat lovers, Jolyne haters). It's forced for "Hamon fans", "horror fans" and "Gyro fans expect".

## 3. The question itself (first half)
- **Everyday, personal questions anyone could be asked** (worst trip, what happened on your research trip, which power would you want, which manga do you like, cats or dogs): n=11, median 99K, 4 hits, 0 flops.
- **Mechanics/plot-logic questions** (Hamon vs spin, what the title means, what makes SBR different, was Part 4 the turning point, Giorno's DIO link, Valentine's morality, Fugo's removal, Risotto's Stand, why SBR feels Western): n=11, median ~35K, 0 hits.
- **Questions about something you can SEE** (hats, Valentine's height, Steel's hair, the teddy bear, Gyro's teeth drawn wrong): mostly 60K–433K. A visible oddity works as a plain question because it needs no lore.
- People and relationships (J&G 568K, J&K 129K, the Bucciarati gang 131K) behave like the everyday questions, not like lore.

## 4. Line-level patterns in the body
| Pattern | In hits | In mids/flops | Reading |
|---|---|---|---|
| **The joke IS the answer** (Araki's own absurd reason) | hats (horses' behinds), Valentine ("just working out"), Egypt ("that was exactly why"), J&G (brushing teeth, "jealous"), Stand ("Because I want money"), Death Valley ("so he'd never have to go back") | Yokai (33K; obscure topic) | **NEW, the strongest humour rule.** The laugh lands where the curiosity pays off. |
| **The joke is a narrator tag added at the end of a weak answer** | — | Tusk "Only Araki would call a fingernail gun cute and fluffy" 9.5K · Horse "He just doesn't want to be one" 31K · Editors "less so" 27K · Diavolo "Guess Diavolo used his up" 85K | **NEW:** a tag can't rescue an answer that isn't surprising. Humour multiplies a good answer; it doesn't replace one. |
| **Escalating physical facts, each bigger than the last** | DV (45 °C → stopped sweating → camera data → 1,000 photos, 6 of every spot) · prison (doors lock behind him → hyperventilating → cry within 3 hours) · KQ (Josuke might lose → chess → weekly, can't undo → refused the easy fix) | Western (Eastwood → Babel II → tears: drifting, abstract) | Confirms the progression test. The steps must be concrete and picturable. |
| **A "you'd think X" setup broken in the very next line** | Egypt ("So you'd think Araki loved the place, right?") · J&K ("fans see Kakyoin as Jotaro's best friend") · Bucciarati ("Passione runs drugs… so you'd think") | — | Good. Setting up an expectation earns the reveal. |
| **A "Now," recap of something every fan knows, with no break after it** | — | Diavolo ("Diavolo dies over and over"), Valentine-right ("sacrifices people left and right"), Giorno ("Giorno is DIO's son"), Kira over DIO ("DIO is the most iconic villain") | SOFT: only Giorno (39K) is old enough to count; Diavolo, Valentine-right and Kira over DIO are still young. Default: a known-fact line only as the "you'd think" setup in the row above. |
| **Araki's own spoken words, short, in quotes** | "He was just working out!", "Because I want money", "Ah, you mean his cap", "I'll even give you candy", "Are you sure we can publish that?" | Giorno "kind of a desperate stretch" (abstract) | A short, funny, verbatim line beats a paraphrase. |
| **Reluctance before the confession** | Egypt ("hesitated… wasn't sure he should answer") | — | n=1, but it's the biggest hit; use it when the source has it. |
| **Lists of 3** | hats (the 3rd is flagged "the funniest") 433K · Steel's hair 102K | Western (the 3rd is "emotional", abstract) 17K · horse riding (2 reasons) 31K · historically accurate 11K · hardest to animate 3.7K | A list only works when item 3 is a laugh and is announced as one. |
| **Dates/sources in the narration** | Valentine (2012), Kira afterlife (1999 collection), #18 (2005), #27 (many dates) | Tusk (JOJOVELLER 2013), Yokai (CLAMP 2006), Diavolo (Lucca 2019), Editors (2012 + 2005), Fugo (2007) | **NOT a separator** (4 of the 11 hits with body text have a date in the narration). Publication NAMES show up only in mids/flops. One short time clause is fine. |
| **"And the craziest part"** | DV, prison | Bucciarati, Diavolo, Iggy, J&K, Jolyne, Valentine-right, Kira over DIO, Johnny bug, + 3 of the 4 current drafts | It's neutral, but it's in 9 of the old scripts and ALL 4 current drafts, so it has become a tic. Tezuka's "craziest part" is a source fact ("He wrote this in a Steel Ball Run volume"), the weakest possible payload. |
| **Ending** | reason/punchline (Egypt, DV, J&G, hats, Valentine), a moral (KQ "what makes JoJo so special") | summary ("shaping the JoJo we know today" 17K, "one of anime's most recognizable designs" 26K), a question (14: 11K, DB) | REPORT_own.md found NO retention effect from the ending type. End on the reason; don't spend effort beyond that. |

## 5. What the young/watch videos look like through these rules (not used as evidence)
- **Kira over DIO:** answer in sentence 1, a known-fact recap ("DIO is the most iconic villain"), no joke, an explanation for an ending.
- **Dragon Ball:** a critic's lore question, abstract words ("bubble-like thing", "board game format"), "24 years later", a question for an ending.
- **Johnny bug bites:** the hook word "fetish" is vague; 2 sentences of scene recap before the fact.

All three break §2 or §4, so this is consistent with the rules. Re-check at day 7.

## 6. Conflicts with existing docs (for the creator to decide; not changed silently)
1. **Hook second half.** The mandatory template says "wasn't what Y fans want to hear". The data in §2 says an Araki-trait adjective is at least as good (n=14, median ~127K, 6 hits, 0 flops vs n=5, median 123K, 1 hit). **Proposal (PENDING creator; the mandatory template wins until then):** keep "When Araki was asked/wrote X," mandatory. For the second half, pick either a fan-conflict line (only when Y is a real fan group) or an Araki-trait adjective.
2. **Dates.** Template step 5 says "with its date flagged in narration"; HIT_PATTERN says "no source talk". The data says dates don't matter, but publication names only appear in mids/flops. **Proposal:** one short time clause is allowed ("years later", "the same year"); no publication names; drop "date flagged" from step 5.
3. **"So," at the end.** Memory (12-03) says to end on the punchline, not "So,". PIPELINE step 3 still says "ends 'So,'", and the creator's own Josuke edit ends "So,". The data shows no effect from the ending type. **Proposal:** the creator picks one rule; until then, keep "So," after a real punchline (the current drafts all have it).
