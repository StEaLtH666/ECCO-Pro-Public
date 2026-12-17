// 6.3 data-ecco-motion="off" and data-ecco-perf="low": the same as reduced motion, plus no computed backdrop-filter on any dock, pin, chip or strip, and the
// docks paint --ecco-dock-solid. The rig sets both attributes on every card host (a card reads them from its own host, UI_SPEC 2.5).
import { verdict } from './common.mjs';
export const id = 'perf-low';
export const title = 'data-ecco-motion off and data-ecco-perf low';
export const GLASS = '.ecco-dock, .ecco-pin, .ecco-chip, .ecco-title-chip, .ecco-strip';

const eq = (a, b) => a && b && a.length >= 3 && b.length >= 3 && a.slice(0, 3).every((v, i) => Math.abs(v - b[i]) <= 1);
export function judge(data) {
  const off = [];
  for (const a of data.animations.rows) if (a.infinite && a.playState === 'running') off.push({ path: a.target || a.name, kinds: ['infinite-animation'], name: a.name });
  for (const g of data.glass.rows) {
    if (g.backdrop && g.backdrop !== 'none') off.push({ path: g.path, kinds: ['backdrop-filter'], backdrop: g.backdrop });
    if (/\becco-dock\b/.test(g.cls) && g.solidRgb && !eq(g.bgRgb, g.solidRgb)) off.push({ path: g.path, kinds: ['dock-not-solid'], bg: g.bg, solid: g.solid });
  }
  return verdict({ id, title, checked: data.animations.checked + data.glass.checked, offenders: off, naReason: 'no animation, dock, pin, chip or strip on this page' });
}
export async function run(rig) {
  const page = rig.page;
  await page.evaluate(`(function(){var set=function(e){e.setAttribute('data-ecco-motion','off');e.setAttribute('data-ecco-perf','low');};set(document.documentElement);document.querySelectorAll('.rig-slot > *').forEach(set);
    // UI3: a card hosted inside the scene shell is a nested host: the shell propagates its own perf and motion setting to it, so every ecco-* host at any depth gets the pair here
    var walk=function(root){root.querySelectorAll('*').forEach(function(e){if(/^ecco-/i.test(e.tagName))set(e);if(e.shadowRoot)walk(e.shadowRoot);});};walk(document);})()`);
  await page.evaluate('window.__rig.settle(400)');
  const [animations, glass] = [await page.call('animations'), await page.call('glass', GLASS)];
  return judge({ animations, glass });
}
