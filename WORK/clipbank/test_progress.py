"""Progress display checks: original stages/exit codes and four-line terminal behavior."""
import io
import json
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from progress import Update, fit


class Terminal(io.StringIO):
    def isatty(self): return True


class ProgressTests(unittest.TestCase):
    def run_update(self, code=0, tty=False, caption_code=0):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); work = root / 'WORK'; work.mkdir()
        # Fake only the bank worker; run the actual orchestration, reader and display.
        script = '''#!/usr/bin/env bash
printf '%s\\n' "$*" >> calls.txt
case "$1" in
 run) echo '{"stage":"scan","added":1,"reused":2,"missing":0}'
      echo '{"status":"PASS","encoded":3,"linked":0,"cached":2}'
      exit RUN_CODE ;;
 caption) echo '{"status":"PASS","generated":3,"cached":0}'
          exit CAPTION_CODE ;;
 export) echo '{"csv":"clips.csv"}' ;;
 status) echo '{"ready_clips":3}' ;;
esac
'''.replace('RUN_CODE', str(code)).replace('CAPTION_CODE', str(caption_code))
        (work / 'clipbank.sh').write_text(script)
        stream = Terminal() if tty else io.StringIO()
        update = Update(work, '/some path/開幕 ｜ OP [id].mp4', stream)
        result = update.run()
        return result, stream.getvalue(), (root / 'calls.txt').read_text().splitlines(), update.log_path

    def test_four_visible_lines_and_full_log(self):
        code, output, calls, log = self.run_update(tty=True)
        self.assertEqual(code, 0)
        for screen in output.split('\x1b[4F'):
            self.assertEqual(len(screen.splitlines()), 4)
        self.assertIn('newly named: 3', output)
        self.assertEqual([c.split()[0] for c in calls], ['run', 'caption', 'export', 'status'])
        self.assertIn('開幕 ｜ OP [id].mp4', calls[0])
        self.assertIn('"encoded":3', log.read_text())

    def test_redirected_output_has_no_ansi_and_at_most_four_lines(self):
        code, output, calls, log = self.run_update()
        self.assertEqual(code, 0)
        self.assertNotIn('\x1b', output)
        self.assertLessEqual(len(output.splitlines()), 4)
        self.assertIn('ready_clips', log.read_text())

    def test_disk_pause_still_names_and_exports_then_returns_two(self):
        code, output, calls, log = self.run_update(code=2)
        self.assertEqual(code, 2)
        self.assertEqual(len(calls), 4)
        self.assertIn('Paused: disk budget', output)

    def test_failed_analysis_does_not_start_naming(self):
        code, output, calls, log = self.run_update(code=1)
        self.assertEqual(code, 1)
        self.assertEqual(len(calls), 1)

    def test_naming_failure_stops_export(self):
        code, output, calls, log = self.run_update(caption_code=1)
        self.assertEqual(code, 1)
        self.assertEqual(len(calls), 2)

    def test_long_wide_text_cannot_wrap_or_inject_terminal_controls(self):
        line = fit('動画' * 100 + '\x1b\n', 40)
        import unicodedata
        self.assertLessEqual(sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in line), 40)
        self.assertNotIn('\x1b', line); self.assertNotIn('\n', line)

    def test_scene_heartbeat_reads_ffmpeg_progress_without_writing_database(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        root = Path(temp.name); work = root / 'WORK'; work.mkdir()
        bank = root / 'library/clips/_bank'; (bank / 'logs').mkdir(parents=True)
        database = bank / 'index.sqlite3'
        with sqlite3.connect(database) as db:
            db.executescript('CREATE TABLE assets(id,name,meta); CREATE TABLE files(asset_id,path,role); CREATE TABLE shots(id,asset_id,embedding,clip_path,title);')
            db.execute('INSERT INTO assets VALUES(?,?,?)', ('abc', 'OP', '{"duration":90}'))
            db.execute('INSERT INTO files VALUES(?,?,?)', ('abc', '/OP.mp4', 'source'))
            db.execute('INSERT INTO shots VALUES(?,?,?,?,?)', ('old', 'abc', b'cached', 'old.mp4', 'old'))
        original = database.read_bytes()
        display = Update(work, '/OP.mp4', Terminal())
        (bank / 'logs/abc-scenes.log').write_text('frame=12 time=00:00:45.00 speed=0.5x\r')
        display.snapshot(); display.draw()
        self.assertEqual(display.stage, 'Scene detection')
        self.assertIn('50%', display.progress)
        self.assertIn('scene ETA 01:30', display.progress)
        self.assertEqual(database.read_bytes(), original)


if __name__ == '__main__': unittest.main()
