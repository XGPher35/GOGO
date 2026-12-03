# Bucciarati, DF Daily style (2026-12-01)
Creator asked: recreate the Bucciarati video the SAME way as library/references/dfdaily/Killer Never Takes Off Mask [su0HIM24ZnE].mp4. The main hook card must be a flashy moving clip (Killer flies into the screen in the reference).

Style recipe copied from the reference:
- Hook card montage over a blurred background: card 1 rises from the bottom, then the MAIN card = video/bucc_fly.mp4 (Bucciarati flying at the camera, Prosciutto fight 46.83 s) grows past full width.
- Subject reveal: bucc_glitch.mp4 (grey banded glitch for 0.45 s, then colour), full screen, zoom.
- Author: araki_fx.mp4 (threshold B&W + red duotone hit), as DF does Oda.
- Body: hard cuts plus occasional zoom-blur. Full-screen clips alternate with borderless, slightly tilted cards at the top/bottom (anchorY ~0.24 / ~0.73).
- Quotes: DF layout. Dim blurred background + tilted centre card + `subtitle` strip (plain sans on a dark translucent bar, tilted).
- Captions: Luckiest Guy (fonts/luckiest-guy.woff, Apache-2.0), lowercase input (renders unicase), punctuation kept, white, stroke 22, baseline 1000, per-word scale. No yellow and no intro style.
- Audio: same VO/trim/music as bucciarati_gang_money (creator rules kept: awkward at 0, pops on cards, cha-ching on money, bamboo on the cut to Giorno, wooshes on zoom-blur/whip).

Renderer additions (backward compatible):
- strip kind `subtitle` (+ rotate, fontSize, x, width)
- captions.case / keepPunctuation / styleOverride / fonts / pop in the brief
- layer `rotate` passthrough

Render: cd "$W/renderer" && node tools/render.mjs "$W/plans/bucciarati_dfstyle/plan.json" "$W/renders/bucciarati_df_vN.mp4" --concurrency=2
- 2026-12-01: v2 by Haiku QA (bigger hook card, King Crimson card). v3: b02 giorno_glare clipIn 0.1 (the source opens with 2 black frames). v3 is the version for the creator.
- 2026-12-01 v4 (creator notes; built in scratch because /mnt/d is mounted read-only):
  - hook = ONE card. bucc_fly pops in at 0 and zooms 0.45→4.0 easeOut until it fills the screen. Card 1 removed.
  - Araki = araki_flash.mp4: high-contrast B&W with a 3-frame red flash on the cut (the threshold/posterise look is gone).
  - b07 restaurant zoom is faster: 1.0→1.4 easeOut.
  - cha-ching is aligned by ONSET to the money GIF (was aligned by peak, so it played about 0.67 s early).
  - b15 running away = Joseph "Nigerundayo" GIF (Giphy s0FhrIjkEI9o4VTS1O, first 2.4 s looped).
  - the hook pop SFX is removed (the card now pops at 0, and only the awkward sound plays at the start).
  - Copy this folder back to plans/bucciarati_dfstyle once /mnt/d is writable.
- 2026-12-01 v5 (creator: v4 hook zoomed from frame 1, and Araki wrongly greyed). Haiku frame breakdowns are in review/hook_compare/{df,ours}/.
  - Hook: bg = blurred bucc_fly. Card = bucc_fly, new entrance `slide-up` (visible at y≈86%, 65% wide on frame 1, at centre by 0.15 s), then motion holdS 0.165 + new ease `easeIn`, 0.65→4.0, so it fills the frame before the cut. Matches the DF measurements.
  - Araki: natural colour. Red tint for the first 3 frames only. DF greys Oda only because his shot runs into the glitch reveal of the mask; ours doesn't.
  - Renderer additions: entrance 'slide-up', ease 'easeIn', motion holdFrames (brief: holdS).
  - ffmpeg gotcha: `split` forces the same pixel format on both branches. Use hue=s=0, never format=gray, on one branch.
- v6 (creator: the red flash was too instant): Araki red is now a hard white/deep-red duotone held 0.2 s (6 frames), with a punch-in entrance, a 3-frame white build-in flash just before the cut (DF white ramp), and a whoosh peaking on the cut.
- v6 also: b05 boss card removed (too dark to read); b06 → 01_whole-gang_a promo (gang_front only showed Bucciarati's back).
