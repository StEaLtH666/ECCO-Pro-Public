// 6.3 Accessibility basics: role="status" on a calm or working strip and role="alert" on a loud one; every control has an accessible name; a ring or a gauge has
// a text equivalent in aria-label; no positive tabindex; no information held only in a title attribute; a visible focus ring (3 px, from real Tab key presses).
import { verdict } from './common.mjs';
export const id = 'a11y';
export const title = 'Accessibility basics';

export function judge(data, ctx = {}) {
  const off = [];
  let checked = 0;
  for (const s of data.strips) { checked++; const want = s.loud || s.level === 'critical' ? 'alert' : 'status'; if (s.role !== want) off.push({ path: s.path, kinds: ['strip-role'], found: s.role, expected: want, level: s.level }); }
  for (const c of data.controls) { checked++; if (!c.name) off.push({ path: c.path, kinds: ['control-name'], tag: c.tag }); }
  for (const g of data.gauges) { if (/ecco-(ring|gauge)/.test(g.path) || g.role === 'meter') { checked++; if (!g.label) off.push({ path: g.path, kinds: ['gauge-label'] }); } }
  for (const t of data.tabindex) { checked++; off.push({ path: t.path, kinds: ['positive-tabindex'], tabindex: t.tabindex }); }
  for (const t of data.titleOnly) { checked++; off.push({ path: t.path, kinds: ['title-only'], title: t.title }); }
  const seq = data.focus || [];
  for (const f of seq) {
    checked++;
    const ring = (f.outlineStyle !== 'none' && f.outlineWidth >= (ctx.minFocusPx || 2)) || (f.boxShadow && f.boxShadow !== 'none');
    if (!f.focusVisible) off.push({ path: f.path, kinds: ['focus-not-visible-state'], name: f.name });
    else if (!ring) off.push({ path: f.path, kinds: ['focus-ring'], name: f.name, outlineWidth: f.outlineWidth, outlineStyle: f.outlineStyle });
  }
  return verdict({ id, title, checked, offenders: off, measured: { focused: seq.length, tabbed: seq.map((f) => f.name).slice(0, 30) }, naReason: 'no strip, control, ring or gauge on this page' });
}

export async function run(rig, ctx = {}) {
  const page = rig.page;
  const data = await page.call('a11y');
  const focus = [];
  try {
    await page.send('Emulation.setFocusEmulationEnabled', { enabled: true });
    await page.evaluate('document.body.focus && document.body.focus()');
    let last = null;
    for (let i = 0; i < (ctx.maxTabs || 40); i++) {
      await page.press('Tab', 'Tab', 9);
      const f = await page.call('focused');
      if (!f) break;
      if (last && f.path === last.path && f.x === last.x && f.y === last.y) break;
      focus.push(f); last = f;
    }
  } finally { await page.send('Emulation.setFocusEmulationEnabled', { enabled: false }); }
  return judge({ ...data, focus }, ctx);
}
