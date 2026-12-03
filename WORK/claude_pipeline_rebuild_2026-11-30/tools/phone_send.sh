#!/usr/bin/env bash
# phone_send.sh: push an upload pack to the creator's phone with KDE Connect (free/OSS, works on the local network).
# Usage:  tools/phone_send.sh <note.md> [attachment ...]
#
# The note follows templates/upload_note.md: "## TITLE", "## DESCRIPTION", "## PINNED COMMENT" headers,
# each followed by a ```text code block (so a markdown viewer shows a one-tap copy button per section).
#
# What it does:
#   1. Sends each copyable section (PINNED COMMENT, then DESCRIPTION, then TITLE) as its own text share,
#      so each one lands as a separate entry in the phone's clipboard history (keyboard → clipboard).
#      TITLE goes last, so it's the current clipboard.
#   2. Sends the note file and any attachments (thumbnail png, mp4, ...).
#   3. Pings the phone with the note's first line and a reminder of what's in the clipboard.
# Device: $PHONE_DEVICE, or the first reachable paired device. Every send is logged to upload/sent.log.
set -euo pipefail
note=${1:?usage: phone_send.sh <note.md> [attachment ...]}; shift
here=$(cd "$(dirname "$0")/.." && pwd)
dev=${PHONE_DEVICE:-$(kdeconnect-cli -a --id-only 2>/dev/null | head -1)}
if [ -z "$dev" ]; then
  echo "phone not reachable (same Wi-Fi? KDE Connect open on the phone?). Nothing sent." >&2; exit 2
fi

# section <HEADER>: print the contents of the first code block under "## <HEADER>"
section() {
  awk -v h="## $1" '
    $0 == h {on=1; next}
    on && /^## / {exit}
    on && /^```/ {if (inb) exit; inb=1; next}
    on && inb {print}
  ' "$note"
}

sent=()
for h in "PINNED COMMENT" "DESCRIPTION" "TITLE"; do
  body=$(section "$h")
  if [ -n "$body" ]; then
    kdeconnect-cli -d "$dev" --share-text "$body" >/dev/null
    sent+=("$h"); sleep 1.5
  fi
done
# Files: copy into the phone's GogoJoJo/<folder>/ over KDE Connect SFTP (creator, 2026-12-02: "organize it…
# gogojojo > vids + text"). Folder = $PHONE_FOLDER, or "<MM-DD>_<note name>". Falls back to the old --share
# (lands in the phone's Download folder) if the phone storage can't be mounted.
folder=${PHONE_FOLDER:-$(date +%m-%d)_$(basename "$note" .md)}
sftp=/modules/kdeconnect/devices/$dev/sftp
dest=""
if timeout 30 busctl --user call org.kde.kdeconnect "$sftp" org.kde.kdeconnect.device.sftp mountAndWait 2>/dev/null | grep -q true; then
  root=$(busctl --user call org.kde.kdeconnect "$sftp" org.kde.kdeconnect.device.sftp mountPoint | sed 's/^s "\(.*\)"$/\1/')/storage/emulated/0
  [ -d "$root" ] && dest="$root/GogoJoJo/$folder" && mkdir -p "$dest"
fi
if [ -n "$dest" ]; then
  cp "$note" "$dest/"; for f in "$@"; do cp "$f" "$dest/"; done
  where="GogoJoJo/$folder"
else
  kdeconnect-cli -d "$dev" --share "$(realpath "$note")" >/dev/null
  for f in "$@"; do kdeconnect-cli -d "$dev" --share "$(realpath "$f")" >/dev/null; done
  where="Download (mount failed)"
fi
kdeconnect-cli -d "$dev" --ping-msg "📤 $(head -1 "$note") | files: $where | clipboard: ${sent[*]:-nothing} (title = current)"
echo "files → phone:$where"

mkdir -p "$here/upload"
echo "$(date '+%F %T') $dev $note $* | sections: ${sent[*]:-}" >> "$here/upload/sent.log"
echo "sent to $dev: sections [${sent[*]:-}] + $note ${*:-}"
