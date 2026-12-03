# Topic types (niche-neutral rubric)

Used to tag published uploads (`catalog/upload_tags.csv`) and, later, idea candidates, so learned lifts transfer between them. "Creator" = the person whose interviews the channel covers (Araki for JoJo).

| type | means | JoJo examples |
|---|---|---|
| `ordeal` | the creator (or staff) physically or emotionally went through something | almost died in Death Valley, hated Egypt, hospital camera |
| `story_decision` | the creator's own choice about plot, cast or series direction, and why | almost ended at Part 4, removed Fugo, Valentine as president |
| `inspiration` | "the creator based X on Y": a named real-world source | Johnny & Gyro based on WHO, Scary Monsters = Jurassic Park |
| `design_reason` | why a visual or design detail looks the way it does, answered by the creator | everyone wears hats, Steven Steel's hair, Johnny's horse emblem |
| `nitpick` | drawing/animation errors, inconsistencies, production trivia (anime staff, accuracy) | Gyro's teeth drawn wrong, horses animated wrong, historically accurate? |
| `series_explainer` | the creator talks about every part, the whole series, the bloodline or stands in general (whole-series explainer). Still told through a source: show a proof note or panel on screen. No own-upload data yet: scoring uses a prior lift (1.25) until n >= 3, competitor evidence only (low strength) | Araki on every Part's protagonist, the Joestar bloodline, stands across the series |
| `lore` | in-story question answered from the story or fans, not the creator | Gyro won but finished 21st, Hey Ya best stand |
| `meta` | news, fandom events, comedy lists | banned OVA, Netflix vs fans, beat villains without a stand |

Other tags: `subject` (creator / staff / story), `title_form` (computed: `creator_claim` = title starts with the creator's name; `question` = starts with Why/How/Is/Did/Who/Where/What; else `other`), `part` (main part, `multi` if none dominates).

Tagging is done once per upload by an LLM pass (or by hand) from the title + script opening and cached in `upload_tags.csv` (`tagged_by`, `basis`). Re-tag only new uploads.
