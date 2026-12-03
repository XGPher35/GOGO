# DF hook breakdown: "Killer Never Takes Off Mask" (0.00–3.50 s)

Source: `/mnt/d/$JJFAD/library/references/dfdaily/Killer Never Takes Off Mask #onepiece #anime [su0HIM24ZnE].mp4` (1080x1920, 60 fps).
Frames: 20 fps (0.05 s steps), `f_NNN.png` (270 px wide) and `hi/h_NNN.png` (540 px wide), contact sheets `sheet_0..6.png` and `hi/sheetA.png`.
Measurements: card width = % of screen width; card centre y = % of screen height. Read from 540 px frames, roughly +/-2%.
Saturation and luma are per-frame means from ffmpeg signalstats (SATAVG about 0 = greyscale; sat about 30 = colour or red tint).
Caption words appear one per 0.05 s on the lower-middle of the frame (centre y about 48%).

| from s | to s | what's shown | layout | motion | colour treatment | transition into next |
|---|---|---|---|---|---|---|
| 0.00 | 0.10 | Blurred, desaturated background; anime city still in a card; caption "A" appears at 0.00–0.05 | Card: width 65% (0.00, 0.05), 64% (0.10); centre y 86% at 0.00 and 0.05 | Holds at bottom 0.00–0.05; 0.10 is motion-blurred, mid-move at y 57% | Card full colour; background sat about 9 | Continuous move (no cut) |
| 0.10 | 0.15 | Same card, still moving up and settling; caption "A" then "FAN" | Width 64% → 66%; centre y 57% → 51% | Moves up from 86% to about 51% between 0.05 and 0.15 | Full colour | Continuous |
| 0.15 | 0.40 | Same card; caption "FAN" (0.15–0.35), "ONCE" begins 0.40–0.45 | Width 66% (0.15), 68% (0.20), 71% (0.25), 74% (0.30), 77% (0.35), 84% (0.40); centre y 51% → 50% by 0.20, then held at 50% | Holds centre; steady zoom about +72 width-%/s | Full colour | Continuous |
| 0.40 | 0.45 | Same card, growing to edge-to-edge; "ONCE" caption | Width 84% → about 100% (edge-to-edge by 0.45); centre y 50% | Zoom continues to full width | Full colour; sat 11 → 14 | Continuous |
| 0.45 | 0.50 | Card at full width (figure flying in from the right) "ONCE" | Width about 100% (cropped at both edges); card height 45% (0.45) → 60% (0.50); centre y 50% | Grows vertically; figure enters | Full colour; sat 14 → 16 | Figure cut-in at 0.50 |
| 0.50 | 0.65 | Second image (yellow-haired figure with blue/black costume) fills card; captions "ONCE" (0.50–0.60), "ASKED" (0.65) | Full-width, full-bleed by about 0.65 | Image fills screen from the bottom up | Full colour; sat 16 → 25 | Hard cut (0.65 frame is a different close-up) |
| 0.65 | 0.75 | Blue/white close-up of mask with black dots; caption "ASKED" | Full screen | Holds | Full colour; sat 25 → 36 (0.70), then falls to 13 at 0.75 | Fade into building still |
| 0.75 | 0.80 | Building still (white tower, figure at right); caption "ASKED" | Full screen | Brightens (luma 145 → 169) | Colour, washing out (sat 13 → 8) | Ramp to white |
| 0.80 | 0.92 | White-out; caption "ASKED" still readable | Full screen | Luma 169 (0.80) → 183 (0.85) → 184 (0.90) | Near-white, sat 2.6 | Hard cut to threshold photo at 0.95 |
| 0.95 | 1.00 | Author (Oda) photo in hard black/white threshold; caption "ODA" (from 1.00) | Full screen with photo | Holds | Hard B/W threshold, sat 0.07 | Cut to red tint at 1.00 |
| 1.00 | 1.15 | Same photo tinted red with diagonal streak lines; caption "ODA" | Full screen | Holds | Red tint, sat 30–32 | Cut to B/W at 1.15 |
| 1.15 | 1.45 | Same photo, greyscale threshold; caption "ODA" (1.15–1.25), "IF" (1.30–1.40) | Full screen | Holds, slight glitch on edges from 1.35 | Greyscale, sat 0.05–0.06 | Glitch transition 1.40–1.50 |
| 1.45 | 1.65 | Glitch-sliced transition into mask; caption "KILLER" (1.45–1.65) | Full screen; mask centred | Horizontal glitch slices (1.40–1.60) | Greyscale glitch, sat 0.16–0.21 | Hard B/W mask |
| 1.65 | 1.95 | Mask (white with grey/black stripes, black dots); captions "KILLER" (to 1.75), "never" (1.80–1.95) | Full screen | Holds | Greyscale/B&W, sat 0.45–0.73 | Colour appears at 1.95 (mask stripes turn blue) |
| 1.95 | 3.00 | Blue/white mask in full colour; captions "never" (to 2.05), "takes" (2.10–2.25), "OFF" (2.35–2.40), "HIS" (2.45–2.55), "mask," (2.60–2.90), "even" (2.95) | Full screen | Holds | Full colour, sat 14.7 → 18.5 | Cut to Luffy at 3.00 |
| 3.00 | 3.50 | Luffy holding meat, red/yellow background; captions "even" (to 3.15), "TO" (3.20–3.30), "EAT," (3.35–3.45) | Full screen | Holds | Full colour, sat 33 | Continues past 3.5 s |

## Answers

**Q1. First card (0.00–0.50 s)**
- Centre y and width at each 0.05 s frame:
  - 0.00: y 86%, width 65%
  - 0.05: y 86%, width 65%
  - 0.10: y 57%, width 64% (motion-blurred)
  - 0.15: y 51%, width 66%
  - 0.20: y 50%, width 68%
  - 0.25: y 50%, width 71%
  - 0.30: y 50%, width 74%
  - 0.35: y 50%, width 77%
  - 0.40: y 50%, width 84%
  - 0.45: y 50%, width about 100% (edge-to-edge)
  - 0.50: y 50%, width about 100%
- It stops moving up by about 0.15 s (y 51%) and is at 50% by 0.20 s.
- Width is constant (64–65%) while it moves up. The zoom starts at about 0.15 s, once the card has essentially reached centre; it does not wait for a full stop.
- Zoom rate: 66% at 0.15 s to 84% at 0.40 s, about 72 width-% per second.

**Q2. Character card (0.45–0.65 s)**
- At 0.45 the card is edge-to-edge (width about 100%), centre y 50%, height 45% of screen.
- At 0.50 it is still width 100%, height about 60%, centre y 50%.
- By 0.65 the frame is covered top to bottom (full blue frame, sat 25).
- Yes, it fills the screen: full width from 0.45–0.50 and full frame by about 0.65.

**Q3. Greyscale**
- 0.95–1.00: hard black/white threshold on the author photo (sat 0.07). Before: 0.85–0.90 near-white. After: red tint at 1.00.
- 1.15–1.45: greyscale threshold on the author photo (sat 0.05–0.06). Before: red tint at 1.10. After: glitch transition at 1.40–1.50.
- 1.45–1.65: greyscale glitch slices into the mask (sat 0.16–0.21).
- 1.65–1.95: greyscale/B&W mask (sat 0.45–0.73). Colour returns at 1.95 (sat 14.7).
- The grey is tied to the author photo (0.95–1.45) and then the glitch transition into the mask (1.40–1.65), not just to the photo. Colour is absent 0.95–1.90.
- The author photo is never shown in natural colour in 0–3.5 s. It appears only as B/W threshold (0.95–1.45) and red tint (1.00–1.10).

**Q4. Red tint**
- Frames 1.00, 1.05, 1.10 (sat about 30). Red sits over the author photo, with diagonal red streak lines. It covers the whole photo and top of frame, cut in at 1.00 and cut out to B/W at 1.15.

**Q5. White flash**
- Near-white frames at 0.85 (luma 183) and 0.90 (luma 184), with 0.80 partly white (luma 169). It ramps from the building still at 0.75 (luma 145) to white by 0.85, then hard cuts to the B/W threshold at 0.95. This is a ramp to white, not a single frame; exact 20 fps frame boundaries are 0.80–0.90.
