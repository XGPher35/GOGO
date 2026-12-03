"""Four-line terminal display for the existing update stages; full output stays in a log."""
from __future__ import annotations
import json
import os
from pathlib import Path
import queue
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import unicodedata


def duration(seconds):
    seconds = max(0, int(seconds))
    return f'{seconds // 60:02d}:{seconds % 60:02d}'


def fit(text, width):
    text = ''.join(c if c.isprintable() else ' ' for c in str(text))
    result = ''; used = 0
    for c in text:
        size = 2 if unicodedata.east_asian_width(c) in 'WF' else 1
        if used + size > width - 1:
            return result + '…'
        result += c; used += size
    return result


class Update:
    def __init__(self, work, match='', stream=None):
        self.work = Path(work); self.root = self.work.parent
        self.bank = self.root / 'library/clips/_bank'
        self.match = match; self.stream = stream if stream is not None else sys.stdout
        self.tty = self.stream.isatty(); self.drawn = False
        self.started = time.monotonic(); self.phase_started = time.time()
        self.stage = 'Scanning'; self.latest = 'Checking source inventory'
        self.progress = 'Waiting for scan results'; self.phase = 'run'
        self.assets = []; self.completed = 0; self.log_path = None
        self.saved_new = 0; self.named_new = 0; self.cached = 0

    def event(self, line):
        try: data = json.loads(line)
        except (ValueError, TypeError):
            if line.strip(): self.latest = line.strip()
            return
        if not isinstance(data, dict): return
        if 'encoded' in data:
            self.saved_new = data['encoded'] + data.get('linked', 0)
            self.cached = data.get('cached', 0)
        if 'generated' in data: self.named_new = data['generated']
        if data.get('stage') == 'scan':
            self.stage = 'Loading models / analyzing'
            self.latest = f"Scan: {data.get('added', 0)} added, {data.get('reused', 0)} cached, {data.get('missing', 0)} missing"
        if 'asset' in data:
            if data.get('stage') != 'materialize': self.completed += 1
            self.latest = f"{data.get('status', '')}: {data.get('name', data['asset'])}"
            if self.assets and self.completed >= len(self.assets): self.stage = 'Saving clips'
        if 'title' in data: self.latest = 'Named: ' + data['title']
        if data.get('status') in {'BLOCKED', 'PAUSED_DISK', 'failed'}:
            self.latest = data.get('error') or data.get('reason') or str(data)
        elif data.get('status') == 'PARTIAL': self.latest = 'Partial result; inspect full log for failures'

    def snapshot(self):
        database = self.bank / 'index.sqlite3'
        if not database.is_file(): return
        try:
            with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=.15) as db:
                db.row_factory = sqlite3.Row
                grouped = {}
                for row in db.execute('SELECT a.id,a.name,a.meta,f.path,f.role FROM assets a JOIN files f ON f.asset_id=a.id'):
                    item = grouped.setdefault(row['id'], {'id': row['id'], 'name': row['name'], 'meta': row['meta'], 'files': []})
                    item['files'].append({'path': row['path'], 'role': row['role']})
                assets = []
                for row in grouped.values():
                    files = row.pop('files')
                    if not files or all(f['role'] == 'reference' for f in files): continue
                    if self.match and not any(self.match.lower() in (f['path'] + ' ' + row['id']).lower() for f in files): continue
                    assets.append(dict(row))
                self.assets = assets
                if not assets: return
                marks = ','.join('?' for _ in assets)
                rows = list(db.execute(f'SELECT id,asset_id,embedding IS NOT NULL AS indexed,clip_path,title FROM shots WHERE asset_id IN ({marks})', [a['id'] for a in assets]))
                active = {}
                for asset in assets:
                    index = self.bank / 'logs' / (asset['id'] + '-active.json')
                    if index.exists(): active[asset['id']] = set(json.loads(index.read_text()))
                rows = [r for r in rows if r['asset_id'] not in active or r['id'] in active[r['asset_id']]]
                indexed = sum(r['indexed'] for r in rows)
                saved = sum(bool(r['clip_path']) for r in rows)
                named = sum(bool(r['title']) for r in rows)
                if self.phase == 'caption':
                    self.progress = f'Ollama: {named}/{saved} saved clips named (includes cached)'
                elif self.phase == 'run':
                    self.progress = f'Analysis: {indexed}/{len(rows)} candidates | saved: {saved}' if rows else 'Preparing scene boundaries'
                    # Scene subprocess writes continuously even when CLI stdout is quiet.
                    for asset in assets:
                        path = self.bank / 'logs' / (asset['id'] + '-scenes.log')
                        active = self.bank / 'logs' / (asset['id'] + '-active.json')
                        # Filesystem timestamp precision can trail the Python clock slightly.
                        if not path.exists() or path.stat().st_mtime < self.phase_started - 1: continue
                        if active.exists() and active.stat().st_mtime >= path.stat().st_mtime: continue
                        with path.open('rb') as f:
                            f.seek(max(0, path.stat().st_size - 16384)); tail = f.read().decode(errors='replace')
                        times = re.findall(r'time=(\d+):(\d+):(\d+(?:\.\d+)?)', tail)
                        total = json.loads(asset['meta'] or '{}').get('duration', 0)
                        if not total:
                            with path.open(errors='replace') as f: header = f.read(3000)
                            match = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', header)
                            if match: total = sum(float(x) * w for x, w in zip(match.groups(), (3600, 60, 1)))
                        if times and total:
                            at = sum(float(x) * w for x, w in zip(times[-1], (3600, 60, 1)))
                            speed = re.findall(r'speed=\s*([\d.]+)x', tail)
                            eta = f' | scene ETA {duration((total-at)/float(speed[-1]))}' if speed and float(speed[-1]) > 0 else ''
                            self.stage = 'Scene detection'
                            self.progress = f'Scenes: {duration(at)}/{duration(total)} ({min(100, int(at/total*100))}%){eta}'
                        break
                    else:
                        if self.stage == 'Scene detection': self.stage = 'Frame / CLIP analysis'
        except (OSError, sqlite3.Error, ValueError):
            pass  # Status must never block or alter the bank job.

    def draw(self):
        if not self.tty: return
        columns = max(20, shutil.get_terminal_size((80, 24)).columns - 1)
        source = Path(self.match).name if self.match else f'All eligible footage ({len(self.assets)} sources found)'
        lines = [f'Clip bank | {self.stage} | elapsed {duration(time.monotonic()-self.started)}',
                 'Source: ' + source, self.progress, self.latest]
        if self.drawn: self.stream.write('\x1b[4F')
        self.stream.write(''.join('\x1b[2K' + fit(s, columns) + '\n' for s in lines))
        self.stream.flush(); self.drawn = True

    def run_stage(self, command, phase, log):
        self.phase = phase; self.phase_started = time.time()
        if not self.tty:
            self.stream.write(f'Clip bank: {phase} (full output: {self.log_path})\n'); self.stream.flush()
        events = queue.Queue()
        child = subprocess.Popen(command, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, bufsize=1, start_new_session=True)
        def read():
            for line in child.stdout:
                log.write(line); log.flush(); events.put(line)
            child.stdout.close()
        reader = threading.Thread(target=read, daemon=True); reader.start()
        try:
            while child.poll() is None or reader.is_alive() or not events.empty():
                try: self.event(events.get(timeout=.2))
                except queue.Empty: pass
                now = time.monotonic()
                if now - getattr(self, '_last_draw', 0) >= 1:
                    self.snapshot(); self.draw(); self._last_draw = now
            reader.join(); self.snapshot(); self.draw()
            return child.wait()
        except KeyboardInterrupt:
            try: os.killpg(child.pid, signal.SIGINT)
            except ProcessLookupError: pass
            try: child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGTERM)
                try: child.wait(timeout=3)
                except subprocess.TimeoutExpired: os.killpg(child.pid, signal.SIGKILL); child.wait()
            reader.join(timeout=1)
            raise

    def run(self):
        folder = self.bank / 'logs'; folder.mkdir(parents=True, exist_ok=True)
        self.log_path = folder / f'update-{time.strftime("%Y%m%d-%H%M%S")}-{os.getpid()}.log'
        base = ['bash', str(self.work / 'clipbank.sh')]
        only = ['--only', self.match] if self.match else []
        code = 0
        try:
            with self.log_path.open('w') as log:
                self.draw()
                code = self.run_stage(base + ['run', *only], 'run', log)
                if code in (0, 2):
                    self.stage = 'Ollama naming'; self.progress = 'Checking cached descriptions'
                    result = self.run_stage(base + ['caption', '--limit', '0', *only], 'caption', log)
                    if result: code = result
                    else:
                        self.stage = 'Refreshing bank files'; self.progress = 'Exporting CSV and final status'
                        # One visible phase for both final bookkeeping commands.
                        for command in ('export', 'status'):
                            result = self.run_stage(base + [command], 'final' if command == 'export' else 'status', log) if self.tty else self.quiet_stage(base + [command], log)
                            if result: code = result; break
        except KeyboardInterrupt:
            code = 130; self.latest = 'Interrupted; completed work remains cached'
        self.stage = 'Done' if code == 0 else 'Paused: disk budget' if code == 2 else 'Interrupted' if code == 130 else f'Stopped (exit {code})'
        self.progress = f'New clips: {self.saved_new} | newly named: {self.named_new} | cached: {self.cached}' if code == 0 else self.latest
        self.latest = 'Log: ' + str(self.log_path.relative_to(self.root))
        if self.tty: self.draw()
        else: self.stream.write(f'{self.stage}. Full log: {self.log_path}\n'); self.stream.flush()
        return code

    def quiet_stage(self, command, log):
        # Redirected runs keep <=4 summary lines as well; no heartbeat/ANSI noise.
        return subprocess.run(command, cwd=self.root, stdout=log, stderr=subprocess.STDOUT).returncode


if __name__ == '__main__':
    if len(sys.argv) > 2:
        raise SystemExit('Usage: progress.py [filename-or-folder]')
    sys.exit(Update(Path(__file__).resolve().parents[1], sys.argv[1] if len(sys.argv) > 1 else '').run())
