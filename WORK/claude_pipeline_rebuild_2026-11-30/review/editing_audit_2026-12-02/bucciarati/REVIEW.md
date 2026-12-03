# Bucciarati v7 editing audit

Actual export: `renders/bucciarati_df_v7.mp4`, 1080 × 1920, 30 fps, 25.344 s. Reviewed exact-frame hook samples at 6 fps, whole-video samples at 1 fps, and targeted larger frames. This establishes visible composition and sampled motion; audio timbre has not been auditioned. Timing below uses the final export clock, not the pre-speed word clock. Compiled plan times corroborate the inspected cuts but are not a substitute for the export.

**Main finding:** The face-led subject reveal and Giorno close-up are clear. The largest weaknesses are a hook zoom that loses the face, a crowded three-layer “wholesome” beat, bottom-positioned meme cards, and a dark action crop whose action is difficult to recognise. Several sound assignments appear to have drifted from their intended image entrances.

| Output time | Actual visible behaviour | Suggested fix |
|---|---|---|
| 0.00–0.15 | Small moving Bucciarati card starts near the bottom over its enlarged blurred duplicate; caption is central. The face is visible in the small card, although its initial low position is vulnerable to phone overlays. | Preserve the upward entrance if desired, but start with the subject recognisable immediately and test the first frame with a representative phone overlay. |
| 0.15–0.879 | Card accelerates into full-screen. At 0.500 s face is readable; at 0.733 and 0.833 s the moving face has slid/cropped off the left edge while torso dominates. | Follow the face during growth, cap scale before identification is lost, or cut to the reveal around 0.65–0.70 s. The goal is continuous recognition, not reaching an arbitrary 4× scale. |
| 0.879–2.030 | Bucciarati glitch B/W → colour face reveal. Eyes and expression are clear after the glitch; the face supports his name/money question. | Keep the clear face. Consider shortening the glitch if it delays recognition; make the transition serve the reveal. |
| 2.030–3.061 | Giorno face fills frame on “before they met Giorno.” | Keep: direct semantic match, large identifiable subject, clean composition. |
| 3.061–4.152 | Araki enters with flash/red treatment, returns to colour, and is accompanied by a small source strip. | Keep subject/source connection. Reduce the flash/zoom only if it interrupts the spoken question; exact subjective audio/flash comfort needs playback review. |
| 4.152–5.333 | Detailed multi-character background plus restaurant group card at top; wholesome meme enters at 4.697 s and sits around lower y≈73%. | Choose one main subject. Dim/blur the detailed background, use either the restaurant card or meme as the emphasis, and raise the meme. Its entire availability is only 0.636 s; after its entrance, roughly half a second remains. Remove it or extend its readable hold. |
| 5.333–7.121 | Diavolo face on “Passione runs drugs” is clear and recognisable. | Keep. It is a stronger subject choice than an indistinct action fragment. |
| 7.121–8.939 | Group promo art shows all six faces and links “gang” to the people. | Keep the readable group; avoid zooming until edge members disappear. |
| 8.939–11.394 | Restaurant Bucciarati image has a large face. Money card enters about 10.121 s, covers much of lower body and extends close to bottom. | Keep money connection, raise/shrink the card enough to protect its important detail from phone title/controls and preserve face/body relationships. Available card time ≈1.27 s, which is better than wholesome meme. |
| 11.394–12.303 | Port/boats establish the narrated ports, with enough visible environment to recognise a location. | Keep. No face is required when the thing being explained is a place. |
| 12.303–13.485 | Dark blue action insert: at 12.35–12.90 mostly an indistinct moving form; at 13.20–13.40 zipper/hand shapes. No clear face or full action relationship. | Replace with a well-framed Bucciarati intimidation/fight shot showing face plus action, or preserve a wider frame in a card. Do not equate fast motion with readable action. |
| 13.485–15.303 | Quote layout uses dim blurred duplicate background and a tilted Bucciarati card; quote is above card. | This has a clear main subject. Enlarge/reflow the quote for phone reading and avoid asking viewers to track a whole quote plus word captions at once. Highlight the relevant short phrase rather than adding more text. |
| 15.303–16.697 | Narancia face and notebook are visible, so the school idea is legible. Fugo/math-teaching context is cropped away. | A wider two-person lesson panel would make the specific scene clearer. This is a secondary improvement, not an unusable shot. |
| 16.697–18.333 | Torture-dance insert resets movement before next Q&A beat. | Keep a recognisable body/face frame when choosing the source inpoint. Its role should be an intentional rhythm reset. |
| 18.333–19.606 | Araki card appears high over a gang clip; author and characters remain recognisable. | Keep readable placement. Sound should attach to this actual entrance rather than a later timestamp. |
| 19.606–20.424 | Clean Bucciarati face for “His answer? No.” | Keep this uncomplicated emphasis. A generic pop is not necessary solely because a hard cut occurs. |
| 20.424–22.697 | Joseph meme card plus complete quote and word captions. At 20.8/21.4 the visible meme reads upright/posing before more obviously running imagery. | Choose a source inpoint that shows fleeing immediately, or a clearer short running shot. Prioritise the joke image and one readable text channel; the full quote can be shortened to the pertinent phrase without altering quoted wording. |
| 22.697–25.152 | Dance returns; Mean Girls card enters at 23.788 s around y≈73%, with its own small subtitle at the card bottom. | Raise the card and protect its subtitle. Consider one payoff image rather than making the viewer parse the dance, meme subtitles and central narration captions together. |
| 25.152–25.344 | Gang image on “So,” followed by two thumbnail frames with red headline. | Thumbnail text is visibly present. Test the actual end→start transition in motion; the thumbnail is only a brief selection aid, not a readable end card. |

**Sound and timing**

Actual export sample-level measurement: mean −14.6 dBFS, maximum −1.0 dBFS. These values do not establish voice intelligibility, music balance or pleasant sound design.

The current plan names awkward-moment at 0, bamboo at 1.975 (peak 2.033), three pops at 4.629/15.229/19.529 plus money sound at 10.133, and seven whooshes. No listening-based judgement of these specific sounds is claimed here.

There is a concrete binding issue to review: wholesome card begins 155/(30×1.1)=4.697 s and its pop peak is 4.700, so those match. Money begins 334/33=10.121 s and money sound is 10.133, also close. But pops at 15.3 and 19.6 now land on full-screen Narancia/Bucciarati cuts, whereas Araki card enters 18.333 and Mean Girls card 23.788 without corresponding configured pops. The parent audit also measured a zero-lag normalised correlation of 0.999957 between the export and the current mix (mono, 8 kHz), supporting this cue map as the actual export soundtrack. Timbre and perceived suitability remain unauditioned. Bind sounds to layer entrance/transition IDs and convert to output clock once, rather than preserving manually typed timestamps across revisions.

Use an impact for a meaningful reveal, a short whoosh for perceptible travel, a restrained pop for a card settling, and a money sound for the money gag. Avoid adding a sound merely because an image exists. Audition awkward opening, bamboo hit, bass balance and repeated whooshes at phone volume before approving appropriateness.

**Priority order**

1. Replace the unclear 12.303–13.485 action crop and preserve the hook face during the final zoom.
2. Move vulnerable bottom cards up and test their important content with a representative title/right-controls overlay. This report has not captured the viewer's exact device UI, so occlusion is a risk, not a measured official safe zone.
3. Simplify 4.152–5.333; remove or extend the 0.636-second wholesome meme.
4. Bind SFX to events and audition the actual mix.
5. Improve quote/meme reading hierarchy and the instantly recognisable running payoff.

**Evidence**

- `hook_sheet.jpg`: exact input frames every 1/6 second through the first five seconds.
- `full_sheet.jpg`: exact input frames at integer seconds across the export.
- `key_sheet.jpg`: larger targeted hook, body, quote, meme and ending frames.
- `key/0.500.jpg`, `key/0.833.jpg`: face readable then lost during hook zoom.
- `key/4.800.jpg`, `key/10.300.jpg`, `key/24.300.jpg`: competing/low card placement.
- `key/12.600.jpg`, `key/13.200.jpg`: unclear dark action crop.
- `key/15.600.jpg`: Narancia notebook visible; teacher context absent.
- `key/25.267.jpg`: ending thumbnail headline present.
