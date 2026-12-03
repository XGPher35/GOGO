#!/usr/bin/env bash
set -euo pipefail
clipbank_work="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
clipbank_root="$(dirname -- "$clipbank_work")"
clipbank_python="$(python3 - "$clipbank_work/paths.json" <<'PY'
import json,sys
print(json.load(open(sys.argv[1]))['external']['python'])
PY
)"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 HF_HUB_OFFLINE=1
exec nice -n 19 "$clipbank_python" "$clipbank_work/clipbank/cli.py" --root "$clipbank_root" "$@"
