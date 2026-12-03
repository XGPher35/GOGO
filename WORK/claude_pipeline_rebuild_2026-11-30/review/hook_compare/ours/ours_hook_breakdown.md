# Our hook: first 5 s breakdown (bucciarati_df_v4.mp4)

Method: 20 fps frames 0–5 s (f_001–f_100.png, pts = (n-1)*0.05), contact sheets sheet_00–sheet_09.png, plus 30 fps frames 0–1.07 s (full30/, full30_sheetA–C.png). Visual reading only. No pixel measurement was possible (numpy/PIL/cv2 not installed), so card geometry values are visual estimates (about +/-5% of screen width or height). Red-tint and greyscale ranges come from the 20 fps sampling (about 50 ms resolution).

| from s | to s | what's shown | layout | motion | colour treatment | transition into next |
|---|---|---|---|---|---|---|
| 0.00 | 0.03 | Blurred cathedral-style scene with figures; caption "WHEN" | full-screen | static | full colour (background blurred) | Sharp Bucciarati card appears at about 0.03 |
| 0.03 | 0.15 | Bucciarati close-up card over blurred bg; caption "WHEN" then "ARAKI" at ~0.10 | card, width about 85% growing to about 100% by 0.10; centre y about 50% at 0.03 | starts near centre, expands outward (not from bottom); zoom-in on face | full colour | Continues as same card |
| 0.15 | 0.85 | Bucciarati face, slow push-in; captions ARAKI, WAS (~0.35), ASKED (~0.60), HOW (~0.65) | full-screen (card width about 100%, centre y about 50%) | slow zoom in, then the frame drifts down to the coat/chest by 0.7 s | full colour | hard cut to greyscale glitch at ~0.90 |
| 0.90 | 1.25 | Bucciarati glitch shot, horizontal slice displacement; caption "BUCCIARATI'S" | full-screen | glitch slices shift each frame; eyes come into view by 1.15 | greyscale (threshold-like high contrast) | hard cut back to colour at ~1.30 |
| 1.30 | 1.45 | Bucciarati close-up, colour; caption "BUCCIARATI'S" then "GANG" (1.45) | full-screen | static hold | full colour | Continues |
| 1.45 | 2.00 | Same close-up; captions GANG, MADE (1.55), MONEY (1.75) | full-screen | static hold, slight zoom | full colour | Cut to Giorno at ~2.03 |
| 2.03 | 2.50 | Giorno Giovanna close-up; captions BEFORE (2.05), THEY (2.40) | full-screen | static hold | full colour | Continues |
| 2.50 | 3.00 | Giorno close-up; captions MET (2.50), GIORNO (2.65) | full-screen | static hold, slight push-in | full colour | Red flash at ~3.05 |
| 3.03 | 3.10 | Giorno frame tinted red; captions AND | full-screen | static | red tint | Cut to greyscale Araki clip at ~3.12 |
| 3.12 | 4.10 | Araki interview clip (Feelin' JOJO lower third), captions AND, ARAKI'S, ANSWER | full-screen | slow push-in on face | greyscale | Cut to colour anime at ~4.13 |
| 4.13 | 4.70 | Anime scene with sparkle flare; caption SURPRISINGLY | full-screen | sparkle animation | full colour | Continues |
| 4.75 | 5.00 | Same scene + pink "WHOLESOME" meme card; caption WHOLESOME | card over scene: width about 45%, centre y about 75% | card holds; enters at 4.75 | full colour | (end of window) |

## Q1. First card (Bucciarati clip) from 0.00 s, centre y and width per frame (visual estimate)

- 0.00 to 0.02 s: no separate card. Blurred full-frame background only. Starts as full-screen background.
- 0.03 s: card about 85% width, centre y about 50%.
- 0.07 s: about 95% width, centre y about 48%.
- 0.10 s: 100% width (full-bleed), centre y about 50%.
- 0.13 to 0.90 s: full-width card, centre y drifts from about 50% to about 55% (lower face / coat by 0.7 s) while the zoom continues.

Per-frame values for every 1/30 s were not reliably measurable by eye, so I have not given a value for each frame. Treat the figures above as estimates. Answer: the card starts at the centre and expands outward. It does not start at the bottom and rise. The zoom appears to start at about 0.10 s and looks slow; the magnification factor was not measured.

## Q2. Greyscale / B&W ranges
- about 0.90 to 1.25 s: Bucciarati glitch shot (threshold-like high contrast, slice glitch).
- about 3.12 to 4.10 s: Araki interview clip (greyscale). Matches expectation of about 3.0 to 4.2 s, starting about 0.1 s later.

## Q3. Red tint frames
- about 3.03 to 3.10 s (20 fps frames at 3.05 and 3.10 are clearly red; 3.00 is normal). Frame range at 30 fps was not sampled.

## Q4. Anything broken
- No black frames in 0–5 s.
- No card cut off at the edges except the 0.03–0.10 expansion, which is intentionally full-bleed.
- Captions are not hidden. In the Araki clip the "Feelin' JOJO, Feb 1998 - real reader Q&A" lower third sits above the caption and overlaps the speaker's mouth area at 3.05–4.10 s.
- Source watermark at the bottom edge ("Araki - Feelin' 2000...") is small and partly overlapped by cards at 1.00–1.45 s and 3.00–3.10 s.
- Glitch shot at 0.90–1.25 has no card boundary; it fills the frame.
