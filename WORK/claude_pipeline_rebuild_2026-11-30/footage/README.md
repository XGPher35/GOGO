# Footage index
footage_index.csv = every video we have (status on_disk) + useful YouTube videos we DON'T have (status online), with shot rows (timestamps, face, expression, framing). Built by GPT (PROMPT_gpt_footage_index_2026-12-01.md, prompt A).
- Search: `tools/footage_find.py valentine close-up [--on-disk|--online|--official]`
- Get an online shot: creator runs `tools/dl_clip.sh --id F0123` (only those seconds + 1 s handles, ≤1080p, into library/sources/youtube/, logged in downloads.csv), then `bash WORK/clipbank_update.sh "<file>"`.
- Download plan = the rows a video's shot list needs, nothing "just in case" (disk had 23 GB free on 2026-12-01).
Next: manga panel index the same way (later).
