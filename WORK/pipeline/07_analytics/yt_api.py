#!/usr/bin/env python3
"""YouTube Analytics API access for the creator's own channel. Stdlib only, no LLM calls.

Secrets live outside the project: ~/.config/jjfad/
  client_secret.json  OAuth client (type "Desktop app") downloaded from Google Cloud
  yt_token.json       refresh token written by `auth` (chmod 600)

Usage:
  yt_api.py auth                 print a sign-in URL and wait for the redirect on 127.0.0.1:8765
  yt_api.py auth --code '<url>'  finish sign-in by pasting the redirected URL (if the redirect page failed to load)
  yt_api.py test                 channel name, top videos (last 28 days), retention curve of the top one
"""
import sys as _s, pathlib as _pl; _s.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))  # noqa: E702
import fr_paths  # noqa: E402
import base64, hashlib, http.server, json, os, secrets, sys, time, urllib.parse, urllib.request
from datetime import date, timedelta

CFG = fr_paths.at().secrets
CLIENT = os.path.join(CFG, "client_secret.json")
TOKEN = os.path.join(CFG, "yt_token.json")
PENDING = os.path.join(CFG, "yt_auth_pending.json")
PORT = 8765
REDIRECT = f"http://127.0.0.1:{PORT}"
SCOPES = "https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/youtube.readonly"
UA = {"User-Agent": "shorts-analytics/0.1"}
OWN_CHANNEL = "UC_PFv5FiNt3g2a1PSofRrYg"  # @ItsFermiMan, from WORK/pipeline/02_ideas/feeds/channels.json


def _client():
    if not os.path.exists(CLIENT):
        sys.exit(f"Missing {CLIENT}: download the Desktop OAuth client JSON from Google Cloud and save it there.")
    c = json.load(open(CLIENT))
    return c.get("installed") or c.get("web")


def _post(url, data):
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode(), UA)
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} from {url}: {e.read().decode()[:500]}")


def _save(path, obj):
    os.makedirs(CFG, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f)
    os.chmod(path, 0o600)


def _exchange(code):
    c, p = _client(), json.load(open(PENDING))
    tok = _post(c["token_uri"], {"code": code, "client_id": c["client_id"], "client_secret": c["client_secret"],
                                 "redirect_uri": REDIRECT, "grant_type": "authorization_code",
                                 "code_verifier": p["verifier"]})
    if "refresh_token" not in tok:
        sys.exit("No refresh token returned; remove the app at myaccount.google.com/permissions and run auth again.")
    tok["expires_at"] = time.time() + tok.get("expires_in", 3600) - 60
    _save(TOKEN, tok)
    os.remove(PENDING)
    print(f"Signed in. Token saved to {TOKEN}")


def auth(argv):
    if "--code" in argv:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(argv[argv.index("--code") + 1]).query)
        return _exchange(q["code"][0])
    c = _client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    _save(PENDING, {"verifier": verifier, "state": state})
    url = c["auth_uri"] + "?" + urllib.parse.urlencode({
        "client_id": c["client_id"], "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPES,
        "access_type": "offline", "prompt": "consent", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    print("Open this URL in your browser and sign in with the channel's Google account:\n\n" + url + "\n", flush=True)
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in q or "error" in q:
                got.update({k: v[0] for k, v in q.items()})
            self.send_response(200); self.end_headers()
            self.wfile.write(b"Done. You can close this tab.")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", PORT), H)
    while not got:
        srv.handle_request()
    if "error" in got:
        sys.exit("Sign-in error: " + got["error"])
    if got.get("state") != state:
        sys.exit("State mismatch; run auth again.")
    _exchange(got["code"])


def access_token():
    if not os.path.exists(TOKEN):
        sys.exit("Not signed in: run `yt_api.py auth` first.")
    tok = json.load(open(TOKEN))
    if time.time() > tok.get("expires_at", 0):
        c = _client()
        new = _post(c["token_uri"], {"client_id": c["client_id"], "client_secret": c["client_secret"],
                                     "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"})
        tok.update(new, expires_at=time.time() + new.get("expires_in", 3600) - 60)
        _save(TOKEN, tok)
    return tok["access_token"]


class ApiError(Exception):
    pass


def get(url, **params):
    for attempt in range(4):
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                     headers={**UA, "Authorization": "Bearer " + access_token()})
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            body = e.read().decode()[:800]
            if e.code >= 500 and attempt < 3:
                time.sleep(5 * 2 ** attempt)
                continue
            raise ApiError(f"HTTP {e.code}: {body}")
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < 3:
                time.sleep(5 * 2 ** attempt)
                continue
            raise ApiError(str(e))


def report(**params):
    return get("https://youtubeanalytics.googleapis.com/v2/reports", ids="channel==MINE", **params)


def test(argv):
    ch = get("https://www.googleapis.com/youtube/v3/channels", part="snippet,statistics", mine="true")
    it = ch["items"][0]
    print("Channel:", it["snippet"]["title"], it["id"], "| subs", it["statistics"].get("subscriberCount"),
          "| videos", it["statistics"].get("videoCount"))
    if it["id"] != OWN_CHANNEL:
        sys.exit(f"Wrong channel: expected {OWN_CHANNEL} (@ItsFermiMan). Delete {TOKEN} and run auth again, "
                 "picking that channel on Google's account/brand-account screen.")
    end, start = date.today(), date.today() - timedelta(days=28)
    metrics = "views,engagedViews,averageViewDuration,averageViewPercentage,likes,shares,comments,subscribersGained"
    r = report(startDate=str(start), endDate=str(end), dimensions="video", metrics=metrics,
               sort="-views", maxResults=5)
    cols = [h["name"] for h in r["columnHeaders"]]
    print("\nTop 5 videos, last 28 days:\n" + " | ".join(cols))
    for row in r.get("rows", []):
        print(" | ".join(str(x) for x in row))
    if not r.get("rows"):
        return
    vid = r["rows"][0][0]
    ret = report(startDate="2020-01-01", endDate=str(end), dimensions="elapsedVideoTimeRatio",
                 metrics="audienceWatchRatio,relativeRetentionPerformance", filters="video==" + vid)
    rows = ret.get("rows", [])
    print(f"\nRetention for {vid}: {len(rows)} points (elapsed ratio, watch ratio, relative perf)")
    for row in rows[::10]:
        print(" ", row)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"auth": auth, "test": test}.get(cmd, lambda a: print(__doc__))(sys.argv[2:])
