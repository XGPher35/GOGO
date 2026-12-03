#!/usr/bin/env bash
# Gathers the stand-in assets for samples/sanji_quadruplets into public/ (gitignored).
# No JoJo media exists on this machine, so the sample re-edits the first 21 s of a local One Piece
# production (voice, clips, stills) plus a caption font and SFX from the local asset library.
# Override the source roots with OP_WORK / ASSETS / FONTS if they move.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OP_WORK="${OP_WORK:-/mnt/windows/coding/codex/one-piece-shorts-system/work/dfdaily-sanji-quadruplets-20261202}"
ASSETS="${ASSETS:-/mnt/windows/coding/codex/asset-library}"
FONTS="${FONTS:-/mnt/windows/coding/codex/one-piece-shorts-system/capcut/references/fonts}"
PUB="$HERE/public"
mkdir -p "$PUB/fonts" "$PUB/media" "$PUB/audio/sfx"

# Caption face: Luckiest Guy (SIL OFL). Matched to ShonenAman captions in the local Toriyama report.
cp -f "$FONTS/LuckiestGuy-Regular.ttf" "$PUB/fonts/"

# Pictures: production clips/stills named by the word index they were picked for.
for f in v0.mp4 v6.mp4 f13.png v13.mp4 v18.mp4 f24.png f25.png f26.png f28.png f29.png f33.png \
         f37.png f40.png f43.png f46.png v48.mp4 v68.mp4 f94.png; do
  cp -f "$OP_WORK/clips-final/$f" "$PUB/media/$f"
done
cp -f "$ASSETS/originals/author-photo/a5/a55ac1fa34eaa15ab0389ff05d356c2231c32491df5c0baa1e36473d13cf8586.jpg" "$PUB/media/aoyama.jpg"
cp -f "$ASSETS/derivatives/author-photo/05/058b0de550039f427466640f499f34a84d8a7e4744d14e08b80ec5e95afa868e.png" "$PUB/media/oda.png"

# Voice: first sentence group, up to and including "...those names were real." (ends 21.36 s).
ffmpeg -v error -y -i "$OP_WORK/voice/narration.wav" -t 21.62 -af "afade=t=out:st=21.50:d=0.12" \
  -ar 48000 -ac 1 "$PUB/audio/voice.wav"

# SFX (ShonenAman-matched pack + creator pack). Element 10 picks from these.
SA="$ASSETS/packs/shonenaman-sfx-20261030/wav"
CR="$ASSETS/packs/creator-sfx-20261026/wav"
for f in "$SA/quick-air-whoosh-743010.wav" "$SA/stick-whoosh-352719.wav" "$SA/soft-impact-841274.wav" \
         "$SA/hard-impact-hit-482267.wav" "$SA/harsh-glitch-237607.wav" "$SA/idea-ding-407258.wav" \
         "$SA/flip-page-188485.wav" "$SA/paper-slide-560352.wav" "$SA/drama-boom-802074.wav" \
         "$SA/crowd-gasp-763875.wav" "$SA/tv-switch-83698.wav" \
         "$CR/cork-pop-202230.wav" "$CR/pop-up-notification-242502.wav" "$CR/cartoon-spring-boing-731262.wav" \
         "$CR/short-digital-glitch-458065.wav" "$CR/camera-shutter-170229-limit6db.wav" \
         "$CR/deep-bass-thump-630030.wav" "$CR/swipe-whoosh-60007.wav" "$CR/short-swoosh-585257.wav"; do
  cp -f "$f" "$PUB/audio/sfx/"
done
# Music bed: "Sneaky Snitch" by Kevin MacLeod (CC BY 4.0, credit required), tagged shonenaman-bgm
# (comedic) in the local library. First 30 s only.
ffmpeg -v error -y -i "$ASSETS/originals/music/56/56c36b90bc3081b8e5807f5db97aa7256300d4cfefe3773c2bef1768d2ecf7f9.m4a" \
  -t 30 -ar 48000 -ac 2 "$PUB/audio/music.wav"
echo "public/ ready: $(du -sh "$PUB" | cut -f1)"
