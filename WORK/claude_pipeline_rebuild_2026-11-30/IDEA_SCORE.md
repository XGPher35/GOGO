# Idea score: judge EVERY idea with this before scripting (2026-12-03)

Built from FINDINGS_LOG F16–F32 (own 63-video study, comments + thumbnails study, competitor studies, GPT competition study, DF timeline). The weights are a starting guess from that evidence; re-tune on 2026-12-10 when the Dec 4–5 batch has 3+ days of data.

## Step 1: gates (must pass, or the idea is dropped)
| Gate | Why |
|---|---|
| Every on-screen quote is verbatim in quotes.csv or a verified source; "asked" only for a real question; hedges kept | trust: viewer corrections hurt (JoJolands-2004 video: "you should have cited the quotes", 83 likes) |
| No spoilers past what the SBR anime has aired | creator rule |
| Not the same quote as one of our uploads; same character ≥3 days apart | "feels generic" (F11); Kira stacking |
| The thumbnail can't be read as self-harm | F22 |

## Step 2: score (each factor 0 / 1 / 2 × weight; max 24)
| # | Factor | Weight | Importance | Evidence |
|---|---|---|---|---|
| 1 | **Araki's FEELING, nameable in the title + first sentence** (hated, cried, too strong, almost died, lonely, unpopular…) | ×3 | HIGHEST | 6 hits / 0 flops of 9; median 211K vs 36K (F31) |
| 2 | **Famous, high-stakes subject** (a main JoJo / big villain / the whole series / a famous outside franchise) | ×2 | HIGH | every hit pairs the feeling with a famous object: Egypt, KQ, Eva, Kira, Part 4 ending (F31) |
| 3 | **Concrete hook with a twist in sentence 1** (a specific object, number or contradiction, not a topic) | ×2 | HIGH | hits and flops split in the first 3–9 s (p≈.007); DF outliers 7/8 vs 3/6 (F31) |
| 4 | One clear story with a real payoff (no repeated intro, no thin answer) | ×1 | MEDIUM | Egypt "content slop" comment, 522 likes (F28); Part 4 = clean chain + payoff (F21) |
| 5 | Whole cast / whole series (everyone gets a moment) | ×1 | MEDIUM | competitor outliers 45% vs 17%; DF bento/smell 800K+; our hats 429K (F25, F31) |
| 6 | Emotion or a person, not mechanics lore | ×1 | MEDIUM | non-SBR 0 flops of 20; Spin = Hamon 1K, Tusk 9.6K (F31) |
| 7 | Proven interest history (big videos on the topic 6 months–5 years ago) | ×1 | LOW–MED (unvalidated) | DF smell 836K came 3 years after a 1.41M same-fact Short (F32) |
| 8 | Competition clear (🟢🟢/🟢 from COMPETE_CHECK.md; 🟡/🟠 = 1; 🔴 = 0) | ×1 | LOW–MED | effect unclear; Giorno/Tusk the only cases (F32) |

**Build at ≥16. Prefer ≥19.** Score each line honestly; for 7 and 8 use the compete_check output, not a guess.

Bonus lanes (not scored, just useful): a reader question to Araki ("a fan asked Araki", A019 videos 131K/123K, F26); remaking an old flop with Araki + a feeling (5 of 6 improved 2.3–5×, F31).

## Fixed for every video (production standard, not scored)
| Item | Standard | Importance | Evidence |
|---|---|---|---|
| Thumbnail | real Araki photo + 2–3 word feeling question in red | HIGH | Araki photo median 161K vs 42K; 7 of top 10 (F28) |
| Length | 26–28 s; long (45–60 s) ONLY for a list/whole-series story | MEDIUM | 26–28 s: 7 hits / 0 flops; >30 s: 2 / 4 (F31); DF 61 s surge (F32) |
| Pace | 1.05×, ~116 words (4.2–4.6 words/s) | LOW for views | no gain going faster (F31); the creator found it easier to follow (F20) |
| Edit | one thing on screen at a time, ≤2 GIFs, hold the key image | LOW for views / HIGH for watchability | cut rate rho 0.00 (F31); creator: DB "too many things" (F20) |
| Ending | a punchline or payoff sentence | LOW for views | the ending doesn't change views (F31); DF outliers 4/8 punchline, 0/8 question |

## Watched, not targeted
Like rate (hits 2.9% vs flops 2.2%, rho 0.17), comments per view (higher on flops), AI vs own voice (no evidence either way), posting time (unknown). Judge results at day 3, never day 1. The real gate metric is "viewed vs swiped away" in YouTube Studio: ask the creator for screenshots.
