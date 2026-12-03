# Reference elements (2026-12-03)

References, both ShonenAman Shorts, sampled frame by frame at 4–10 fps in the browser (sound not analysed):
- **R1** `OKKqkUPWaog` "Jojo Fans Are Angry Because It's TOO GOOD" (26.3 s)
- **R2** `XYLb2kOevWg` "What Are THESE Things On Gyro's Face?" (17.4 s)

Caption font, colour and pop curve come from the local ShonenAman Toriyama reconstruction report
(`one-piece-shorts-system/capcut/references/toriyama-reference-2026-11-03`), which matches what both
references show.

Each element is one file under `src/elements/` and one block of `edit.json` fields. They were built
and checked in this order. "Sample" gives the time in `renders/sanji_quadruplets_refstyle_v2.mp4`.

| # | Element | Seen in | File / edit.json | Sample |
|---|---|---|---|---|
| E1 | **Word-pop captions.** One word at a time, centre (y ≈ 0.49), Luckiest Guy, fill #F2FF0E, heavy black stroke and soft shadow. Elastic pop: 38% → 134% → 87% → 100% over 0.53 s, compressed for short words. Emphasis words peak ~150%. Always above every effect. `..` and `?` kept, commas dropped. | R1, R2 throughout | `Captions.tsx`, `lib/anim.ts` · `captions.words[]` (`emph`) | whole video |
| E2 | **Cover and centre-band shots.** `cover`: the picture fills 9:16 with a steady push-in around a focus point. `band`: a 16:9 clip zoomed into a ~60%-height centre band over a blurred, darkened copy of itself. Every cut lands on a word. | R1 1.5–3.5, 14.25–16, 24.6–26.3 · R2 11–12 (band); R1 5–5.5, R2 2.5–3.5 (cover) | `Shot.tsx`, `Picture.tsx` · `shots[].layout/zoom/anchor` | band 1.2, 4.4, 5.4 · cover elsewhere |
| E3 | **Card pop-and-grow.** An image card over a dimmed backdrop: `pop` (~30% → overshoot → settle, then keeps growing) or `rise` (from the bottom, decelerating into place in 0.23 s, then accelerating growth). Hard cut out. | R1 0.25–0.75, 3.75–4.75, 16.25–17.25 · R2 2.0–2.5 | `Card.tsx` · `overlays[type=card]` | 1.23 siblings (pop), 2.88 Oda (rise), 19.48 Aoyama (pop) |
| E4 | **Mood grades that snap.** `gray` for the doubt/twist beat (also gray → colour snap), `tint` = one-hue duotone, `dim`. They never fade, and captions stay saturated above them. | R1 1.0 red "ANGRY", 3.0–3.5 & 13.75 gray, 23.4 gray→colour · R2 13.6–15.8 gray | `Grade.tsx` · `shots[].grades[]` | 4.12 "one?" gray · 12.37 gray→colour on "face" · 14.53/14.79/15.16 red/blue/green |
| E5 | **Tilted collage cards.** Slide in from a side with a spring overshoot and rotation, overlap earlier cards, then drift slowly. One card per cue word. | R2 10.2–10.8 · R1 24.6+ (tilted tweet card) | `TiltCard.tsx` · `overlays[type=tilt]` | 5.80–7.36 four name cards · 15.62/17.63 Oda then Aoyama |
| E6 | **Spotlight and pointer arrow.** Everything darkened except an ellipse on the subject. A thick curved red arrow points at it and bobs toward it (2.4 Hz). | R2 0.25–1.75 (hook) | `Pointer.tsx` · `overlays[type=spotlight/arrow]` | 0.0 hook on Sanji · 13.20 "curly eyebrows" |
| E7 | **Source strip with highlighter.** A white text strip at the top, quoting the source verbatim, with a yellow sweep over the phrase as the voice reaches it. A grey source line underneath. | R2 6.5–9.3 | `QuoteStrip.tsx` · `overlays[type=quote]` | 16.57 Aoyama's line, highlight on "not" 19.95 |
| E8 | **Reaction stickers.** Glyphs or small images that pop in one by one, then bob and wobble. | R1 19.75–20.8 ("? ? ?"), 9.25–10.5 & 18.5–19.5 (logo sticker) | `Sticker.tsx` · `overlays[type=sticker]` | 20.21 "? ? ?" on "believe" |
| E9 | **Hit effects on words.** Zoom punch, 0.25 s shake, RGB-split glitch with shoved slices (~6 frames), 3–4-frame white flash under the captions. | R2 16.0–16.3 (split/slice), R1 8.25–9.0 (streak glitch) | `Fx.tsx` · `shots[].punches/shake/glitch`, `overlays[type=flash]` | punches on each count word · flash 9.95 · glitches 4.40, 14.53–15.16, 21.07 |
| E10 | **Sound.** Voice untouched from 0 s, a quiet music bed with a fade-out, one SFX per visual hit (pop = card, whoosh = slide/rise, glitch = glitch, impact/boom = flash). The source strip has no slide sound: the creator removed "Paper Slide" on 2026-12-04. Each SFX is shifted by its measured peak so the loud part lands on the frame. Final two-pass loudnorm. | house rule (SFX peak on the visual frame); refs not listened to | `SoundTrack.tsx`, `build.py:sound()`, `tools/finish.sh` · `audio` | whole video |

## Not implemented yet
- **Green-screen VFX overlays** (R1 20.8–21.4 fire/explosion over the panel, R1 22.0 debris particles):
  needs a VFX clip library. None is on this machine.
- **Rapid montage outro** (R2 16.0–17.4: 0.1–0.2 s hype cuts under one held caption): this can already
  be built from E2 + E9 with short shots, but this sample ends on the payoff instead.
- **Logo/screenshot stickers** (R1 studio logo, tweet/comment cards): E8 and E5 accept images, but this
  sample has no such assets.

## Needs a person, not frames
- Listening: SFX choice and density, music level (bed gain 0.10 before loudnorm), voice clarity. Only
  loudness was measured (−14 LUFS, −1.5 dBFS peak, momentary max −11.4 LUFS).
- Font licence: Luckiest Guy is SIL OFL. The music bed is "Sneaky Snitch", Kevin MacLeod, CC BY 4.0,
  and needs a credit if published.
