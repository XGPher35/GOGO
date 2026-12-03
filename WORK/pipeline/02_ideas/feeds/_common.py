"""Shared helpers for the demand feeds. stdlib only, no LLM calls."""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import csv, datetime as dt, json, os, sys, time, urllib.request, urllib.error

UA = "linux:shorts-research:0.1"   # generic on purpose
FEEDS_DIR = os.path.dirname(os.path.abspath(__file__))

def root():
    return sys.argv[1] if len(sys.argv) > 1 else os.environ.get("R") or fr_paths.default_root()

def demand_dir(R):
    d = os.path.join(R, "catalog", "demand")
    os.makedirs(d, exist_ok=True)
    return d

def today():
    return dt.date.today().isoformat()

def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def http_get(url, timeout=20):
    """Returns (status, bytes). Never raises on HTTP errors."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:
        return 0, str(e).encode()

def latest(R, prefix):
    d = demand_dir(R)
    fs = sorted(f for f in os.listdir(d) if f.startswith(prefix + "_") and f.endswith(".csv"))
    return os.path.join(d, fs[-1]) if fs else None

def read_csv(path):
    if not path:
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
