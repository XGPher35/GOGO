#!/usr/bin/env node
// Render a plan with the generic FermiPlan composition.
//   node tools/render.mjs <plan.json> <out.mp4|out.png> [--frames=A-B] [--still=N] [--concurrency=2]
// The public dir comes from plan.publicDir (read-only media, never copied by us; Remotion's
// bundler copies it into its temp bundle, so point TMPDIR at a disk with room).
import {spawnSync} from 'node:child_process';
import {readFileSync, mkdirSync, mkdtempSync, rmSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [planArg, outArg, ...rest] = process.argv.slice(2);
if (!planArg || !outArg) {
  console.error('usage: node tools/render.mjs <plan.json> <out> [--frames=A-B] [--still=N] [--concurrency=2]');
  process.exit(2);
}
const planPath = path.resolve(planArg);
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const opt = Object.fromEntries(rest.map((a) => a.replace(/^--/, '').split('=')));
const expected = Math.ceil(plan.sourceFrames / plan.speed - 1e-9);
if (plan.outputFrames !== expected) throw new Error(`outputFrames ${plan.outputFrames} != ${expected}`);
const bin = path.join(root, 'node_modules', '.bin', 'remotion');
const args = opt.still !== undefined
  ? ['still', 'src/index.ts', 'FermiPlan', path.resolve(outArg), `--frame=${opt.still}`]
  : ['render', 'src/index.ts', 'FermiPlan', path.resolve(outArg), `--concurrency=${opt.concurrency ?? 2}`];
if (opt.frames && opt.still === undefined) args.push(`--frames=${opt.frames}`);
// --bundle-cache=false: node_modules is a symlink to a SHARED install; Remotion would otherwise
// write its webpack cache into <shared>/node_modules/.cache/webpack.
args.push(`--props=${planPath}`, `--public-dir=${plan.publicDir}`, '--bundle-cache=false', '--log=info');
console.log(`[render] ${plan.slug}: ${plan.sourceFrames} src frames @ ${plan.speed}x -> ${plan.outputFrames} output frames`);
console.log(`[render] ${bin} ${args.map((a) => JSON.stringify(a)).join(' ')}`);
// /tmp is a 2.7 GB partition and Remotion copies the whole public dir into its temp bundle on EVERY render
// (creator, 2026-12-02: /tmp at 98%). Unless TMPDIR is set already, use a per-run folder on /mnt/d and delete it
// afterwards. Set RENDER_KEEP_TMP=1 to keep it for debugging.
const tmpBase = process.env.TMPDIR || path.join(root, '..', '.render_tmp');
mkdirSync(tmpBase, {recursive: true});
const tmp = process.env.TMPDIR ? tmpBase : mkdtempSync(path.join(tmpBase, 'run-'));
console.log(`[render] temp files in ${tmp}`);
const t0 = Date.now();
const r = spawnSync(bin, args, {cwd: root, stdio: 'inherit', env: {...process.env, TMPDIR: tmp, TMP: tmp, TEMP: tmp}});
console.log(`[render] exit=${r.status} wall=${((Date.now() - t0) / 1000).toFixed(1)}s`);
if (!process.env.TMPDIR && !process.env.RENDER_KEEP_TMP) rmSync(tmp, {recursive: true, force: true});
process.exit(r.status ?? 1);
