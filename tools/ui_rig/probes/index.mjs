// The registry of the probes of UI_SPEC 6.3: one module per check (probes/<check>.mjs), each exporting id, title, judge (pure) and run (collect then judge).
import * as overflow from './overflow.mjs';
import * as textsize from './textsize.mjs';
import * as taptargets from './taptargets.mjs';
import * as contrast from './contrast.mjs';
import * as consoleProbe from './console.mjs';
import * as motion from './motion.mjs';
import * as perf from './perf.mjs';
import * as theme from './theme.mjs';
import * as geometry from './geometry.mjs';
import * as f4 from './f4.mjs';
import * as scroll from './scroll.mjs';
import * as hosting from './hosting.mjs';
import * as a11y from './a11y.mjs';
import * as identity from './identity.mjs';
import { errorVerdict } from './common.mjs';

export const PROBES = [overflow, textsize, taptargets, contrast, consoleProbe, motion, perf, theme, geometry, f4, scroll, hosting, a11y, identity];
export const BY_ID = Object.fromEntries(PROBES.map((p) => [p.id, p]));

/** Run the named probes (default all) on the loaded page. A probe that throws is a FAIL with the error, never a skip. */
export async function runProbes(rig, ctx = {}, only = null) {
  const out = [];
  for (const p of PROBES) {
    if (only && !only.includes(p.id)) continue;
    // the probes that change the page (perf attributes) run last so the others see the page as loaded
    out.push({ p, order: ['perf-low'].includes(p.id) ? 1 : 0 });
  }
  out.sort((a, b) => a.order - b.order);
  const results = [];
  for (const { p } of out) {
    try { results.push(await p.run(rig, ctx)); } catch (e) { results.push(errorVerdict(p.id, p.title, e)); }
  }
  return results;
}
