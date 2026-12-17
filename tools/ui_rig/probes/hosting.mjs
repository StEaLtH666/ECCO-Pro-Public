// 6.3 Hosting (F1): a child card hosted inside the scene shell updates its figure while the shell's plate node stays the same node and the shell itself does not
// re-render (no mutation in the shell's own DOM outside the child), no ancestor of a dock creates a backdrop root (filter, opacity < 1, mask, clip-path,
// mix-blend-mode, will-change of those: the blur would go black), and the dock overlaps the stage foot by the lip.
// UNPROVEN until it runs against the real shell inside the real Home Assistant frontend: here it is proved only against seeded fixtures (probes/fixtures).
import { verdict, lipFor } from './common.mjs';
export const id = 'hosting-f1';
export const title = 'Hosting by tag (F1)';

export function judge(d) {
  const off = [];
  if (!d.begin || !d.begin.ok) return verdict({ id, title, checked: 0, offenders: [{ path: 'setup', kinds: ['hosting-setup'], message: d.begin ? d.begin.why : 'not started' }], naReason: null });
  let checked = 1;
  if (!d.end || !d.end.ok) return verdict({ id, title, checked, offenders: [{ path: 'setup', kinds: ['hosting-setup'], message: d.end ? d.end.why : 'not finished' }] });
  if (d.begin.figure === null || d.end.figure === null) off.push({ path: 'child', kinds: ['figure-missing'], message: 'the figure selector matched nothing' });
  else if (d.begin.figure === d.end.figure) off.push({ path: 'child', kinds: ['child-did-not-update'], message: 'the figure text did not change after the state push', figure: d.end.figure });
  if (!d.end.plateSame) off.push({ path: 'plate', kinds: ['plate-replaced'], message: 'the plate node of the shell was replaced or removed' });
  if (d.end.shellMutations !== 0) off.push({ path: 'shell', kinds: ['shell-rerendered'], message: `${d.end.shellMutations} mutation(s) in the shell's own DOM while only the child changed` });
  if (d.end.renderCount0 !== null && d.end.renderCount1 !== null) { checked++; if (d.end.renderCount0 !== d.end.renderCount1) off.push({ path: 'shell', kinds: ['render-count'], message: `the shell's renderCount went from ${d.end.renderCount0} to ${d.end.renderCount1}` }); }
  if (d.end.setConfigCalls > 0) off.push({ path: 'child', kinds: ['setconfig-repeated'], message: `setConfig was called ${d.end.setConfigCalls} time(s) after the first push` });
  if (d.end.childHassNewest === false) off.push({ path: 'child', kinds: ['hass-not-newest'], message: 'the child does not hold the newest hass' });
  if (d.structure && d.expectDocks) {
    checked++;
    if (!d.structure.ok) off.push({ path: 'shell', kinds: ['hosting-structure'], message: d.structure.why });
    else {
      const tags = d.structure.docks.map((x) => x.tag);
      if (JSON.stringify(tags) !== JSON.stringify(d.expectDocks)) off.push({ path: 'shell', kinds: ['dock-tags'], found: tags, expected: d.expectDocks });
      if (d.structure.placeholders) off.push({ path: 'shell', kinds: ['placeholder'], count: d.structure.placeholders });
      if (d.structure.errors) off.push({ path: 'shell', kinds: ['error-card'], count: d.structure.errors });
    }
  }
  for (const r of d.roots.rows) { checked++; if (r.roots.length) off.push({ path: r.dock, kinds: ['backdrop-root'], ancestors: r.roots }); if (r.backdrop === 'none') off.push({ path: r.dock, kinds: ['no-backdrop-filter'], message: 'the dock has no backdrop-filter at all' }); }
  if (d.geometry && d.geometry.stage && d.geometry.docks.length) {
    checked++;
    const lip = lipFor(d.geometry.shellWidth);
    if (lip > 0) {
      const dock = d.geometry.docks.slice().sort((a, b) => a.r.y - b.r.y)[0];
      const over = d.geometry.stage.y + d.geometry.stage.h - dock.r.y;
      if (Math.abs(over - lip) > 1.5) off.push({ path: dock.path, kinds: ['lip'], found: Math.round(over * 10) / 10, expected: lip });
    }
  }
  return verdict({ id, title, checked, offenders: off });
}
/** ctx.hosting: {shell, plate, child, figure (selectors), patch: {entity_id: {state, attributes}} the push that changes the child's figure} */
export async function run(rig, ctx = {}) {
  const cfg = ctx.hosting;
  if (!cfg) return verdict({ id, title, checked: 0, offenders: [], naReason: 'no hosting configuration given (no shell to host a child)' });
  const page = rig.page;
  const begin = await page.call('hostingBegin', cfg);
  await page.evaluate(`window.__rig.setStates(${JSON.stringify(cfg.patch)})`);
  await page.evaluate('window.__rig.settle(300)');
  const end = await page.call('hostingEnd');
  const roots = await page.call('backdropRoots', cfg.dock || '.ecco-dock');
  const structure = cfg.docks ? await page.call('hostingStructure', cfg) : null;
  const geometry = await page.call('geometry');
  return judge({ begin, end, roots, geometry, structure, expectDocks: cfg.docks || null });
}
