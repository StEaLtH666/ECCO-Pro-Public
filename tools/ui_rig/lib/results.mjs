// Turn the per-case JSON files of a proof folder into RESULTS.md: one table per step (probe x status counts), the worst offenders per probe, the text lint
// counts per rule, the load errors and the third-party report. Plain text from data: it decides nothing and says what ran. Offline evidence, never committed.
import { readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';

const readJson = (p) => JSON.parse(readFileSync(p, 'utf8'));

export function collect(dir) {
  const steps = {};
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    if (!e.isDirectory() || e.name === 'png') continue;
    const cases = readdirSync(join(dir, e.name)).filter((f) => f.endsWith('.json')).map((f) => readJson(join(dir, e.name, f)));
    if (cases.length) steps[e.name] = cases;
  }
  return steps;
}

export function tableFor(cases) {
  const ids = [...new Set(cases.flatMap((c) => c.probes.map((p) => p.id)))];
  const rows = ['| probe | pass | fail | n/a | offenders (sum of failing cases) |', '|---|---|---|---|---|'];
  for (const id of ids) {
    let pass = 0, fail = 0, na = 0, off = 0;
    for (const c of cases) { const p = c.probes.find((x) => x.id === id); if (!p) continue; if (p.status === 'pass') pass++; else if (p.status === 'fail') { fail++; off += p.offenderCount; } else na++; }
    rows.push(`| ${id} | ${pass} | ${fail} | ${na} | ${off} |`);
  }
  return rows.join('\n');
}

export function worst(cases, id, n = 4) {
  const seen = new Map();
  for (const c of cases) {
    const p = c.probes.find((x) => x.id === id);
    if (!p || p.status !== 'fail') continue;
    for (const o of p.offenders.slice(0, 60)) {
      const key = `${(o.kinds || []).join(',')} ${o.path}`.slice(0, 160);
      const e = seen.get(key) || { count: 0, first: c.case.name, o };
      e.count++;
      seen.set(key, e);
    }
  }
  return [...seen.entries()].sort((a, b) => b[1].count - a[1].count).slice(0, n).map(([k, v]) => `  - ${k} (${v.count} case(s), first: ${v.first})`);
}

export function writeResults(dir, header = '') {
  const steps = collect(dir);
  const out = ['# RESULTS: first proof of the render rig against the release candidate cards (SYNTHETIC DATA, NOT A LIVE SYSTEM)', '', header, ''];
  for (const [name, cases] of Object.entries(steps)) {
    out.push(`## ${name}: ${cases.length} cases`, '', tableFor(cases), '');
    const errs = cases.filter((c) => c.error);
    if (errs.length) out.push(`Cases that could not run: ${errs.length}`, ...errs.slice(0, 5).map((c) => `  - ${c.case.name}: ${c.error}`), '');
    const loadBad = cases.flatMap((c) => [...(c.load ? c.load.bundles.filter((b) => !b.ok).map((b) => `${c.case.name}: bundle ${b.name}: ${b.error}`) : []), ...(c.load ? c.load.thirdparty.filter((b) => !b.ok).map((b) => `${c.case.name}: third-party ${b.name}: ${b.error}`) : []), ...(c.load && c.load.mount ? c.load.mount.bad.map((b) => `${c.case.name}: card ${b.type}: ${b.error}`) : [])]);
    if (loadBad.length) out.push(`Load problems (${loadBad.length}):`, ...[...new Set(loadBad.map((x) => x.replace(/^[^:]*: /, '')))].slice(0, 8).map((x) => `  - ${x}`), '');
    const ids = [...new Set(cases.flatMap((c) => c.probes.filter((p) => p.status === 'fail').map((p) => p.id)))];
    for (const id of ids) { out.push(`Worst offenders, ${id}:`, ...worst(cases, id), ''); }
    const lint = {};
    for (const c of cases) if (c.textLint) for (const [r, n] of Object.entries(c.textLint.summary)) lint[r] = (lint[r] || 0) + n;
    if (Object.keys(lint).length) out.push('Text lint of the rendered text (findings summed over the cases): ' + Object.entries(lint).map(([r, n]) => `${r} ${n}`).join(', '), '');
    const filled = cases.reduce((a, c) => a + ((c.filled && c.filled.generic) ? c.filled.generic.length : 0), 0);
    if (filled) out.push(`Ids named by the cards but not modelled, filled generically (summed over the cases): ${filled}`, '');
  }
  const tp = join(dir, 'thirdparty.json');
  if (existsSync(tp)) {
    const t = readJson(tp);
    out.push('## third-party cards', '', '| card | status | detail |', '|---|---|---|', ...t.rows.map((r) => `| ${r.name}${r.sample !== undefined ? '#' + r.sample : ''} | ${r.status} | ${String(r.detail).replace(/\|/g, '/').slice(0, 200)} |`), '');
  }
  writeFileSync(join(dir, 'RESULTS.md'), out.join('\n') + '\n', 'utf8');
  return Object.keys(steps);
}
