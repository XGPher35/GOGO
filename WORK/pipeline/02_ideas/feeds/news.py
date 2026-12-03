#!/usr/bin/env python3
"""Anime news RSS/Atom filtered to JoJo keywords. Usage: news.py R"""
import re, os, time, html, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from _common import *

R = root()
D = demand_dir(R)
FEEDS = {
    "ANN-all": "https://www.animenewsnetwork.com/all/rss.xml",
    "ANN-news": "https://www.animenewsnetwork.com/news/rss.xml",
    "Crunchyroll": "https://cr-news-api-service.prd.crunchyrollsvc.com/v1/en-US/rss",
    "MAL": "https://myanimelist.net/rss/news.xml",
    "CBR-anime": "https://www.cbr.com/feed/category/anime/",
    "OtakuUSA": "https://otakuusamagazine.com/feed/",
}
KW = re.compile(r"\b(jojo'?s?|jojolands?|jojolion|araki|hirohiko|steel ball run|stardust crusaders|"
                r"diamond is unbreakable|golden wind|vento aureo|stone ocean|phantom blood|battle tendency|"
                r"joestar|kujo|jotaro|giorno|josuke|dio brando)\b", re.I)

def strip(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def ln(tag):
    return tag.rsplit("}", 1)[-1]

def entries(root_el):
    for el in root_el.iter():
        if ln(el.tag) in ("item", "entry"):
            d = {ln(c.tag): c for c in el}
            title = strip(d["title"].text) if "title" in d else ""
            link = ""
            if "link" in d:
                link = d["link"].get("href") or (d["link"].text or "")
            summ = ""
            for k in ("description", "summary", "encoded", "content"):
                if k in d and d[k].text:
                    summ = strip(d[k].text); break
            pub = ""
            for k in ("pubDate", "published", "updated", "date"):
                if k in d and d[k].text:
                    pub = d[k].text.strip(); break
            try:
                pub = parsedate_to_datetime(pub).isoformat(timespec="minutes")
            except Exception:
                pass
            yield title, link.strip(), pub, summ

rows, seen, status = [], set(), []
for name, url in FEEDS.items():
    code, body = None, b""
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:   # follows redirects
            code, body = r.status, r.read()
    except Exception as e:
        status.append(f"{name}:ERR"); continue
    try:
        root_el = ET.fromstring(body)
    except ET.ParseError:
        status.append(f"{name}:parse-fail"); continue
    total = hit = 0
    for title, link, pub, summ in entries(root_el):
        total += 1
        m = sorted({x.lower() for x in KW.findall(title + " " + summ)})
        if not m or link in seen:
            continue
        seen.add(link); hit += 1
        rows.append({"snapshot": today(), "source": name, "title": title, "link": link,
                     "published": pub, "keywords": "|".join(m), "summary": summ[:200]})
    status.append(f"{name}:{hit}/{total}")
    time.sleep(1)
out = os.path.join(D, f"news_{today()}.csv")
write_csv(out, ["snapshot", "source", "title", "link", "published", "keywords", "summary"], rows)
print(f"news: {len(rows)} JoJo items ({', '.join(status)}) -> {os.path.basename(out)}")
