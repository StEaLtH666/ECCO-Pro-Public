#!/usr/bin/env node
// The first proof of the render rig: the probes of UI_SPEC 6.3 run against the EXISTING cards of a worktree (the release candidate), with the real
// third-party cards loaded where they can run. Everything is written under --out (offline evidence, never committed: the renders may carry private plate pixels
// when a private plate is used; with the public cards they carry none). SYNTHETIC DATA, NOT A LIVE SYSTEM.
//
//   node proof.mjs --worktree <dir> --views <dir with production.json and geek.json> --thirdparty <dir> --out <dir> [--scratch <dir>] [--only strip,overview,geek,intelligence,health,thirdparty] [--shots]
//
// Steps: thirdparty (what runs), strip (every scenario x the three owner sizes), overview (the production Overview in a spread of states and sizes), geek (the Geek Mode view),
// intelligence and health (the two views that carry the real apexcharts-card and sunsynk-power-flow-card).
import { mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { Rig, findBundles } from './lib/harness.mjs';
import { SCENARIOS, OWNER_SIZES, STATES_4_5 } from './lib/scenarios.mjs';
import { stripView, loadViewsFile, pickView } from './lib/views.mjs';
import { runMatrix, summaryTable, totals } from './lib/matrix.mjs';
import { loadList, exercise, available } from './lib/thirdparty.mjs';
import { writeContactSheet } from './lib/contact.mjs';

const argv = process.argv.slice(2);
const o = {};
for (let i = 0; i < argv.length; i++) { if (!argv[i].startsWith('--')) continue; const k = argv[i].slice(2), nxt = argv[i + 1]; if (nxt === undefined || nxt.startsWith('--')) o[k] = true; else { o[k] = nxt; i++; } }
const need = (k) => { if (!o[k]) throw new Error('--' + k + ' is required'); return o[k]; };
const OUT = resolve(need('out'));
const WT = resolve(need('worktree'));
const VIEWS = resolve(need('views'));
const TP = o.thirdparty ? resolve(o.thirdparty) : null;
const only = o.only ? String(o.only).split(',') : ['thirdparty', 'strip', 'overview', 'geek', 'intelligence', 'health'];
const shots = !!o.shots;
mkdirSync(OUT, { recursive: true });

const bundles = findBundles([WT]);
const prod = loadViewsFile(join(VIEWS, 'production.json'));
const geek = loadViewsFile(join(VIEWS, 'geek.json'));
const log = (r) => process.stdout.write(`${r.case.name} ${r.error ? 'ERROR ' + r.error : r.probes.map((p) => p.id.slice(0, 8) + ':' + p.status[0]).join(' ')}\n`);
const ecco = (...tags) => Object.fromEntries(tags.filter((t) => bundles[t]).map((t) => [t, bundles[t]]));
const mk = (view, label, id, scenarios, sizes, themes, bundleSet, tpNames, extra = {}) => {
  const cases = [];
  for (const th of themes) for (const vp of sizes) for (const sc of scenarios) cases.push({ view, viewLabel: label, viewId: id, scenario: sc, viewport: vp, theme: th, bundles: bundleSet, thirdparty: TP ? loadList(TP, tpNames) : [], shot: shots ? { dir: join(OUT, 'png') } : null, ...extra });
  return cases;
};

const rig = await Rig.start({ scratch: resolve(o.scratch || process.env.TEMP || '.') });
const report = { worktree: 'dev/v1-ui2-f (release candidate d61ffb4 cards)', steps: {} };
try {
  if (only.includes('thirdparty')) {
    const rep = await rig.load({ viewport: 'desktop1440', world: (await import('./lib/scenarios.mjs')).buildWorld('gentle_running'), thirdparty: TP ? loadList(TP) : [], view: { sections: [] } });
    // the sunsynk card refuses a minimal configuration: it is exercised with the card configuration of the System Health view itself
    const sun = pickView(prod, 'ecco-system-health').sections.flatMap((s) => s.cards).find((c) => c.type === 'custom:sunsynk-power-flow-card');
    const rows = TP ? await exercise(rig.page, rep.thirdparty, { samples: sun ? { 'sunsynk-power-flow-card': JSON.parse(JSON.stringify(sun)) } : {} }) : [];
    report.steps.thirdparty = { available: available(TP).map((t) => ({ name: t.name, bytes: t.bytes, sha256: t.sha256 })), loaded: rep.thirdparty, rows, blocked: rig.page.blocked, exceptions: rig.page.exceptions };
    writeFileSync(join(OUT, 'thirdparty.json'), JSON.stringify(report.steps.thirdparty, null, 1));
    for (const r of rows) console.log(`${r.status.padEnd(13)} ${r.name}${r.sample !== undefined ? '#' + r.sample : ''}: ${r.detail}`);
  }
  const run = async (name, cases) => {
    const dir = join(OUT, name);
    const all = await runMatrix(rig, cases, { outDir: dir, log });
    const table = summaryTable(all), tot = totals(all);
    writeFileSync(join(dir, 'summary.txt'), table + '\n\n' + JSON.stringify(tot, null, 1) + '\n', 'utf8');
    report.steps[name] = { cases: all.length, totals: tot };
    console.log('\n' + name + ' totals ' + JSON.stringify(tot) + '\n');
    return all;
  };
  const strip = ecco('ecco-status-strip-card');
  if (only.includes('strip')) await run('strip', mk(stripView(), 'strip', 'strip', Object.keys(SCENARIOS), OWNER_SIZES, ['dark'], strip, [], { f4Always: false }));
  const overview = pickView(prod, 'ecco-overview');
  const cardSet = ecco('ecco-status-strip-card', 'ecco-energy-actions-card', 'ecco-power-flow-chart-card', 'ecco-weather-solar-card', 'ecco-flow-3d-card');
  if (only.includes('overview')) {
    const sc = [...STATES_4_5, 'install_day', 'needs_look'];      // every state of UI_SPEC 4.5, plus the never-pressed-button install day (UI-01) and the stop in progress
    const cases = mk(overview, 'ecco-overview', 'ecco-overview', sc, OWNER_SIZES, ['dark'], cardSet, ['card-mod', 'button-card']);
    cases.push(...mk(overview, 'ecco-overview', 'ecco-overview', ['idle'], OWNER_SIZES, ['light'], cardSet, ['card-mod', 'button-card']));
    cases.push(...mk(overview, 'ecco-overview', 'ecco-overview', ['gentle_running'], ['wall1920'], ['dark'], cardSet, ['card-mod', 'button-card']));
    await run('overview', cases);
  }
  if (only.includes('geek')) {
    const gv = pickView(geek, 'ecco-geek');
    const gset = ecco('ecco-recovery-panel-card', 'ecco-fallback-recovery-card');
    await run('geek', mk(gv, 'ecco-geek', 'ecco-geek', ['idle', 'gentle_running', 'recovery_latched'], OWNER_SIZES, ['dark'], gset, ['card-mod', 'button-card'], { f4Always: true, scope: 'geek' }));
  }
  if (only.includes('intelligence')) {
    const iv = pickView(prod, 'ecco-intelligence');
    await run('intelligence', mk(iv, 'ecco-intelligence', 'ecco-intelligence', ['gentle_planned', 'intelligence_stale'], OWNER_SIZES, ['dark'], ecco('ecco-status-strip-card', 'ecco-weather-solar-card', 'ecco-power-flow-chart-card'), ['card-mod', 'button-card', 'apexcharts-card']));
  }
  if (only.includes('health')) {
    const hv = pickView(prod, 'ecco-system-health');
    await run('health', mk(hv, 'ecco-system-health', 'ecco-system-health', ['gentle_running'], OWNER_SIZES, ['dark'], ecco('ecco-power-flow-chart-card'), ['card-mod', 'button-card', 'apexcharts-card', 'sunsynk-power-flow-card']));
  }
} finally { await rig.stop(); }
writeFileSync(join(OUT, 'proof-report.json'), JSON.stringify(report, null, 1));
console.log('contact sheet: ' + writeContactSheet(OUT, 'ECCO render rig, first proof against the release candidate cards') + ' pictures');
console.log('done');
