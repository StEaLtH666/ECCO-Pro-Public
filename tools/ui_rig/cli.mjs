#!/usr/bin/env node
// ECCO render rig: command line. Offline, headless Chrome only, no network, no live system. SYNTHETIC DATA.
//
//   node cli.mjs list
//   node cli.mjs matrix --worktree <dir> [--worktree <dir>...] --views-json <file> --view <path|strip> --scenarios a,b|all|4.5 --viewports phone390,tablet820,desktop1440
//                       --themes dark[,light] [--probes id,id] [--thirdparty <dir>] [--out <dir>] [--shots] [--scratch <dir>] [--f4-always]
//   node cli.mjs thirdparty --thirdparty <dir> [--out <dir>] [--scratch <dir>]
//   node cli.mjs lint --copy <copy.ts> [--copy ...] [--scope production|geek]
//   node cli.mjs export-scenarios [--out <json>]       (the table for the ecco_sim integration; a test fails when the committed file is stale)
//   node cli.mjs results --dir <proof folder>          (RESULTS.md from the per-case JSON of a proof run)
//   node cli.mjs extract --python <python.exe> --worktree <dir> --dashboard ecco_production.yaml --out <json>
//
// The interpreter for the one YAML step is named by --python (or ECCO_RIG_PYTHON): no path to it is written in the repository.
import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Rig, findBundles } from './lib/harness.mjs';
import { SCENARIOS, STATES_4_5, VIEWPORTS, OWNER_SIZES, STRIP_STATES } from './lib/scenarios.mjs';
import { stripView, loadViewsFile, pickView } from './lib/views.mjs';
import { runMatrix, summaryTable, totals } from './lib/matrix.mjs';
import { loadList, exercise, available, THIRD_PARTY } from './lib/thirdparty.mjs';
import { lintCopyFile, summarise } from './lib/textlint.mjs';
import { PROBES } from './probes/index.mjs';

const here = dirname(fileURLToPath(import.meta.url));
function parse(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) { o._.push(a); continue; }
    const k = a.slice(2);
    const v = argv[i + 1] !== undefined && !argv[i + 1].startsWith('--') ? argv[++i] : true;
    if (o[k] === undefined) o[k] = v; else o[k] = [].concat(o[k], v);
  }
  return o;
}
const list = (v) => (v === undefined ? [] : [].concat(v));
const csv = (v) => (v === undefined || v === true ? null : String(v).split(',').map((s) => s.trim()).filter(Boolean));

async function main() {
  const [cmd] = process.argv.slice(2);
  const o = parse(process.argv.slice(3));
  const scratch = resolve(o.scratch || process.env.TEMP || '.');
  if (cmd === 'list') {
    console.log('scenarios:', Object.keys(SCENARIOS).join(' '));
    console.log('states 4.5:', STATES_4_5.join(' '));
    console.log('strip states:', JSON.stringify(STRIP_STATES));
    console.log('viewports:', Object.entries(VIEWPORTS).map(([k, v]) => `${k}(${v.w}x${v.h})`).join(' '));
    console.log('probes:', PROBES.map((p) => p.id).join(' '));
    console.log('third-party:', THIRD_PARTY.map((t) => t.name).join(' '));
    return 0;
  }
  if (cmd === 'extract') {
    const py = o.python || process.env.ECCO_RIG_PYTHON;
    if (!py) throw new Error('name the interpreter with --python or ECCO_RIG_PYTHON');
    const r = spawnSync(py, ['-I', '-B', '-X', 'utf8', join(here, 'views', 'extract_views.py'), resolve(o.worktree), o.dashboard, resolve(o.out)], { stdio: 'inherit' });
    return r.status || 0;
  }
  if (cmd === 'lint') {
    let bad = 0;
    for (const f of list(o.copy)) {
      const r = await lintCopyFile(resolve(f), { scope: o.scope || 'production' });
      console.log(`${f}: ${r.strings} strings, ${r.functions.length} functions skipped, ${r.findings.length} finding(s) ${JSON.stringify(summarise(r.findings))}`);
      for (const x of r.findings.slice(0, 40)) console.log(`  ${x.rule} ${x.where}: ${x.detail} :: ${x.text}`);
      bad += r.findings.length;
    }
    return bad ? 1 : 0;
  }
  if (cmd === 'results') {
    const { writeResults } = await import('./lib/results.mjs');
    console.log('steps: ' + writeResults(resolve(o.dir), o.header || '').join(', '));
    return 0;
  }
  if (cmd === 'export-scenarios') {
    const { exportScenarios, serialise } = await import('./lib/export_scenarios.mjs');
    const out = o.out ? resolve(o.out) : join(here, 'ecco_sim', 'custom_components', 'ecco_sim', 'data', 'scenarios.json');
    mkdirSync(dirname(out), { recursive: true });
    writeFileSync(out, serialise(exportScenarios()), { encoding: 'ascii' });
    console.log('wrote ' + out);
    return 0;
  }
  const rig = await Rig.start({ scratch });
  try {
    if (cmd === 'thirdparty') {
      const tpl = loadList(o.thirdparty);
      const rep = await rig.load({ viewport: o.viewport || 'desktop1440', theme: 'dark', world: (await import('./lib/scenarios.mjs')).buildWorld('gentle_running'), thirdparty: tpl, view: { sections: [] } });
      const rows = await exercise(rig.page, rep.thirdparty);
      const summary = { available: available(o.thirdparty).map((t) => ({ name: t.name, bytes: t.bytes, sha256: t.sha256 })), loaded: rep.thirdparty, rows, exceptions: rig.page.exceptions, blocked: rig.page.blocked };
      if (o.out) { mkdirSync(resolve(o.out), { recursive: true }); writeFileSync(join(resolve(o.out), 'thirdparty.json'), JSON.stringify(summary, null, 1)); }
      for (const r of rows) console.log(`${r.status.padEnd(13)} ${r.name}${r.sample !== undefined ? '#' + r.sample : ''}: ${r.detail}`);
      return 0;
    }
    if (cmd === 'matrix') {
      const worktrees = list(o.worktree).map((w) => resolve(w));
      if (!worktrees.length) throw new Error('name at least one --worktree');
      const bundles = findBundles(worktrees);
      const f4Always = !!o['f4-always'];
      let view, viewLabel, viewId;
      if (o.view === 'strip' || o.view === undefined) { view = stripView(f4Always ? { f4_always: true } : {}); viewLabel = 'strip'; viewId = 'strip'; }
      else { const doc = loadViewsFile(resolve(o['views-json'])); view = pickView(doc, o.view); viewLabel = view.path; viewId = view.path; }
      const scenarios = o.scenarios === 'all' ? Object.keys(SCENARIOS) : o.scenarios === '4.5' ? STATES_4_5 : (csv(o.scenarios) || ['idle']);
      const viewports = csv(o.viewports) || OWNER_SIZES;
      const themes = csv(o.themes) || ['dark'];
      const only = csv(o.probes);
      const tp = o.thirdparty ? loadList(o.thirdparty) : [];
      const cases = [];
      for (const th of themes) for (const vp of viewports) for (const sc of scenarios) {
        cases.push({ view, viewLabel, viewId, scenario: sc, viewport: vp, theme: th, bundles, thirdparty: tp, probes: only, f4Always, shot: o.shots ? { dir: join(resolve(o.out || scratch), 'png') } : null });
      }
      const all = await runMatrix(rig, cases, { outDir: o.out ? resolve(o.out) : null, log: (r) => process.stdout.write(`${r.case.name} ${r.error ? 'ERROR ' + r.error : r.probes.map((p) => p.id + ':' + p.status[0]).join(' ')}\n`) });
      console.log('\n' + summaryTable(all));
      console.log('\ntotals', JSON.stringify(totals(all), null, 0));
      if (o.out) writeFileSync(join(resolve(o.out), 'summary.txt'), summaryTable(all) + '\n\n' + JSON.stringify(totals(all), null, 1), 'utf8');
      return 0;
    }
    throw new Error('unknown command ' + cmd);
  } finally { await rig.stop(); }
}
main().then((c) => process.exit(c || 0), (e) => { console.error(e && e.stack || e); process.exit(2); });
export { existsSync, readFileSync };
