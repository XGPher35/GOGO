#!/usr/bin/env python3
"""Search Giphy and save a pick into library/sources/memes/ (+ CREDITS.txt line).
  gif_search.py search "kool aid man oh yeah" [-n 8]     list results (id, title, size)
  gif_search.py get <id> [name]                          download mp4 (small) to the memes dir, log the source
Key: ~/.config/jjfad/giphy_key (free, developers.giphy.com) or env GIPHY_API_KEY. Nothing is downloaded by `search`."""
import argparse, json, os, re, sys, urllib.parse, urllib.request
from pathlib import Path

MEMES = Path(__file__).resolve().parents[3] / 'library/sources/memes'
API = 'https://api.giphy.com/v1/gifs'

def key():
    k = os.environ.get('GIPHY_API_KEY') or ''
    f = Path.home() / '.config/jjfad/giphy_key'
    if not k and f.exists(): k = f.read_text().strip()
    if not k: sys.exit('No Giphy key. Get a free one at developers.giphy.com, save it to ~/.config/jjfad/giphy_key (chmod 600).')
    return k

def call(path, **q):
    url = f'{API}/{path}?' + urllib.parse.urlencode(dict(q, api_key=key()))
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'jjfad-meme-search'}), timeout=20) as r:
        return json.load(r)

def pick(g):  # small mp4 rendition
    im = g['images']; return im.get('fixed_height') or im['original']

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('search'); s.add_argument('query'); s.add_argument('-n', type=int, default=8)
    g = sub.add_parser('get'); g.add_argument('id'); g.add_argument('name', nargs='?')
    a = ap.parse_args()
    if a.cmd == 'search':
        for x in call('search', q=a.query, limit=a.n, rating='pg-13')['data']:
            o = x['images']['original']
            print(f"{x['id']:<22} {o['width']}x{o['height']}  {int(o.get('mp4_size') or 0)//1024:>5} KB  {x['title'][:50]}  {x['url']}")
    else:
        x = call(a.id)['data']; im = x['images']
        u = (im.get('original_mp4') or im.get('fixed_height') or {}).get('mp4') or im['original'].get('mp4')
        if not u: sys.exit('no mp4 rendition')
        name = re.sub(r'[^a-z0-9]+', '_', (a.name or x['title'] or a.id).lower()).strip('_')[:40] + '.mp4'
        MEMES.mkdir(parents=True, exist_ok=True)
        data = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'jjfad-meme-search'}), timeout=60).read()
        (MEMES / name).write_bytes(data)
        with open(MEMES / 'CREDITS.txt', 'a') as f: f.write(f"{name} - Giphy \"{x['title']}\" ({x['url']}); {len(data)//1024} KB\n")
        print(f'saved {MEMES / name} ({len(data)//1024} KB); credit logged')

if __name__ == '__main__': main()
