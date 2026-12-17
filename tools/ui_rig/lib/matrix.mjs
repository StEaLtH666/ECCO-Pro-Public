// One case = one view in one scenario at one viewport in one theme: build the world, load the page, run the probes of UI_SPEC 6.3, optionally photograph it.
// A matrix is a list of cases run on ONE Chrome (a page per case). Results are plain JSON; nothing here decides "pass by default".
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildWorld, VIEWPORTS, SCENARIOS } from './scenarios.mjs';
import { legacyFill } from './legacy.mjs';
import { cardsOf } from './views.mjs';
import { runProbes } from '../probes/index.mjs';
import { STATUS } from '../probes/common.mjs';
import { lintDump, summarise } from './textlint.mjs';

export function caseName(c) { return `${c.viewLabel}__${c.scenario}__${c.viewport}__${c.theme}`; }

export async function runCase(rig, c) {
  const world = buildWorld(c.scenario, c.moment);
  const fill = legacyFill(world.states, cardsOf(c.view), world.moment);
  const vp = VIEWPORTS[c.viewport];
  const reports = await rig.load({ viewport: c.viewport, theme: c.theme, world, bundles: c.bundles, thirdparty: c.thirdparty, view: c.view, perf: c.perf, motion: c.motion, reducedMotion: c.reducedMotion, reducedTransparency: c.reducedTransparency });
  const out = { case: { name: caseName(c), view: c.viewLabel, scenario: c.scenario, viewport: c.viewport, theme: c.theme, width: vp.w }, scenarioLabel: SCENARIOS[c.scenario].label, filled: { modelled: fill.modelled.length, generic: fill.generic } };
  out.load = { bundles: reports.bundles.map((b) => ({ name: b.name, ok: b.ok, error: b.error })), thirdparty: reports.thirdparty.map((b) => ({ name: b.name, mode: b.mode, ok: b.ok, error: b.error })), mount: reports.mount ? { cols: reports.mount.cols, cards: reports.mount.cards.length, bad: reports.mount.cards.filter((x) => !x.ok) } : null };
  if (c.shot) { mkdirSync(c.shot.dir, { recursive: true }); out.shot = join(c.shot.dir, `${caseName(c)}.png`); await rig.screenshot(out.shot); }
  // the rendered text of the page, linted (UI_SPEC 6.4): production scope unless the view is a Geek view
  const dump = await rig.evaluate('window.__rig.textDump()');
  const tl = lintDump(dump, { scope: c.scope || 'production', view: c.viewLabel });
  out.textLint = { scope: c.scope || 'production', nodes: dump.length, counts: tl.counts, summary: summarise(tl.findings), findings: tl.findings.slice(0, 80) };
  const expectF4 = c.f4Always ? true : world.expect.f4Visible;
  const ctx = { viewId: c.viewId, expectF4, expectEnabled: world.expect.f4Enabled === true ? true : undefined, theme: c.theme, wall: vp.w >= 1600, allow: c.allow || [], overflow: c.overflow, expectShell: c.expectShell || false, hosting: c.hosting };
  out.probes = c.probes === false ? [] : await runProbes(rig, ctx, c.probes || null);
  // UI3: where the height goes: every card of the view (and every dock inside a scene shell) with its rendered height, so a view over its budget can say which card is the reason
  out.cardHeights = await rig.evaluate(`(function(){var r=[];document.querySelectorAll('.rig-slot').forEach(function(s){var c=s.firstElementChild;if(!c)return;var b=c.getBoundingClientRect();
    r.push({tag:c.tagName.toLowerCase(),h:Math.round(b.height)});
    if(c.shadowRoot){c.shadowRoot.querySelectorAll('.ecco-shell__dockslot > *').forEach(function(d){r.push({tag:d.tagName.toLowerCase(),h:Math.round(d.getBoundingClientRect().height),in:'shell'});});}});return r;})()`);
  return out;
}

export async function runMatrix(rig, cases, { outDir, log = () => {} } = {}) {
  const all = [];
  if (outDir) mkdirSync(outDir, { recursive: true });
  for (const c of cases) {
    let r;
    try { r = await runCase(rig, c); } catch (e) { r = { case: { name: caseName(c), view: c.viewLabel, scenario: c.scenario, viewport: c.viewport, theme: c.theme }, error: String((e && e.message) || e), probes: [] }; }
    all.push(r);
    if (outDir) writeFileSync(join(outDir, `${r.case.name}.json`), JSON.stringify(r, null, 1), 'utf8');
    log(r);
  }
  return all;
}

/** A plain-text table of a matrix: one row per case, one column per probe (P pass, F fail, - n/a, E error of the case). */
export function summaryTable(all) {
  const ids = [...new Set(all.flatMap((r) => r.probes.map((p) => p.id)))];
  const mark = (p) => (!p ? ' ' : p.status === STATUS.PASS ? 'P' : p.status === STATUS.FAIL ? 'F' : '-');
  const head = ['case'.padEnd(78), ...ids.map((i) => i.slice(0, 6).padEnd(6))].join(' ');
  const rows = all.map((r) => [r.case.name.padEnd(78), ...(r.error ? ['E ' + r.error.slice(0, 60)] : ids.map((i) => mark(r.probes.find((p) => p.id === i)).padEnd(6)))].join(' '));
  return [head, ...rows].join('\n');
}
/** Totals per probe over a matrix. */
export function totals(all) {
  const t = {};
  for (const r of all) for (const p of r.probes) { const x = (t[p.id] = t[p.id] || { pass: 0, fail: 0, na: 0, offenders: 0 }); if (p.status === 'pass') x.pass++; else if (p.status === 'fail') { x.fail++; x.offenders += p.offenderCount; } else x.na++; }
  return t;
}
