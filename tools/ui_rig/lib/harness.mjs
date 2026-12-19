// The static render harness: headless Chrome over the DevTools protocol, a faithful hass stand-in serving one synthetic day, the real card
// bundles of any worktree named on the command line and the real third-party card bundles wherever they can run. SYNTHETIC DATA, NOT A LIVE SYSTEM.
// What it cannot be: the real Home Assistant frontend. The shell, the app bar, the sections view and the native cards are STAND-INS (marked
// data-rig-standin, skipped by the probes); nothing here proves hosting by tag, native cards or the Companion app (UNPROVEN until the isolated
// Home Assistant of UI_SPEC chapter 7 exists).
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync, statSync, rmSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { launchChrome, Page, CHROME } from './cdp.mjs';
import { VIEWPORTS } from './scenarios.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const BROWSER = join(here, '..', 'browser');
const read = (p) => readFileSync(p, 'utf8');
export const BANNER = 'SYNTHETIC DATA - OFFLINE RENDER - NOT A LIVE SYSTEM';

const STAGE_CSS = `
html{color-scheme:dark}
html[data-theme="dark"]{color-scheme:dark;--primary-text-color:#e1e1e1;--secondary-text-color:#9b9b9b;--disabled-text-color:#6f6f6f;--card-background-color:#1c1c1c;--ha-card-background:#1c1c1c;
  --primary-background-color:#111111;--secondary-background-color:#1e1e1e;--lovelace-background:#111111;--divider-color:rgba(225,225,225,.12);--primary-color:#03a9f4;--accent-color:#ff9800;
  --state-icon-color:#e1e1e1;--error-color:#db4437;--warning-color:#ffa600;--success-color:#43a047;--info-color:#039be5;--rgb-primary-text-color:225,225,225;--rig-hatch-line:rgba(255,255,255,.28)}
html[data-theme="light"]{color-scheme:light;--primary-text-color:#212121;--secondary-text-color:#727272;--disabled-text-color:#bdbdbd;--card-background-color:#ffffff;--ha-card-background:#ffffff;
  --primary-background-color:#fafafa;--secondary-background-color:#e5e5e5;--lovelace-background:#fafafa;--divider-color:rgba(0,0,0,.12);--primary-color:#03a9f4;--accent-color:#ff9800;
  --state-icon-color:#44739e;--error-color:#db4437;--warning-color:#ffa600;--success-color:#43a047;--info-color:#039be5;--rgb-primary-text-color:33,33,33;--rig-hatch-line:rgba(0,0,0,.35)}
:root{--ha-card-border-radius:12px;--mdc-icon-size:24px;--paper-font-body1_-_font-family:Roboto,'Segoe UI',system-ui,sans-serif;--ha-font-family-body:Roboto,'Segoe UI',system-ui,sans-serif;
  --ha-card-box-shadow:none;--ha-card-border-width:1px;--ha-card-border-color:var(--divider-color)}
html,body{margin:0;background:var(--lovelace-background);color:var(--primary-text-color);font-family:Roboto,'Segoe UI',system-ui,sans-serif;font-size:14px}
#rig-root{position:relative;min-height:100vh}
.rig-appbar{box-sizing:border-box;height:56px;display:flex;align-items:center;padding:0 16px;background:var(--primary-color);color:#fff;font-size:12px;letter-spacing:.05em}
#rig-root[data-docked="1"] .rig-appbar{margin-left:256px}
.rig-sidebar{position:absolute;left:0;top:0;bottom:0;width:256px;box-sizing:border-box;background:var(--card-background-color);border-right:1px solid var(--divider-color);padding:16px;font-size:12px;color:var(--secondary-text-color)}
.rig-view{display:grid;grid-template-columns:repeat(var(--cols,1),minmax(0,1fr));gap:12px;align-items:start;grid-auto-flow:row dense;padding:12px;box-sizing:border-box}
.rig-sec{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:8px;min-width:0;grid-column:span var(--span,1);grid-row:span var(--rspan,1);align-content:start}
.rig-slot{min-width:0}
`;

export function stageHtml() {
  return `<!doctype html><html lang="en-GB" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ECCO render rig</title><style>${STAGE_CSS}</style></head><body><div id="rig-root"></div></body></html>`;
}

/** Every card bundle of the worktrees, by tag (the folder name): dist/<tag>.js, else the folder-root <tag>.js of a plain-JS card. Later worktrees win. Private builds are never read. */
export function findBundles(worktrees) {
  const out = {};
  for (const wt of worktrees) {
    const fe = join(wt, 'frontend');
    if (!existsSync(fe)) continue;
    for (const dir of readdirSync(fe)) {
      if (!/^ecco-[a-z0-9-]+$/.test(dir)) continue;
      for (const f of [join(fe, dir, 'dist', dir + '.js'), join(fe, dir, dir + '.js')]) {
        if (existsSync(f) && statSync(f).isFile()) { out[dir] = { file: f, worktree: wt }; break; }
      }
    }
  }
  return out;
}

const bootSource = () => ['synthday.cjs', 'bootstrap.js', 'probes.js'].map((f) => read(join(BROWSER, f))).join('\n;\n');

export class Rig {
  static async start({ scratch, chrome = CHROME, keepProfile = false }) {
    mkdirSync(scratch, { recursive: true });
    const stageFile = join(scratch, 'rig-stage.html');
    writeFileSync(stageFile, stageHtml(), { encoding: 'utf8' });
    const profile = join(scratch, `chrome-profile-${process.pid}-${Date.now()}`);
    const browser = await launchChrome({ userDataDir: profile, chrome });
    const page = await Page.open(browser.cdp);
    const rig = new Rig(browser, page, pathToFileURL(stageFile).href, profile, keepProfile);
    return rig;
  }
  constructor(browser, page, stageUrl, profile, keepProfile) { this.browser = browser; this.page = page; this.stageUrl = stageUrl; this.profile = profile; this.keepProfile = keepProfile; this.initId = null; this.boot = bootSource(); }
  async stop() {
    await this.page.close();
    await this.browser.close();
    if (!this.keepProfile) { try { rmSync(this.profile, { recursive: true, force: true, maxRetries: 3 }); } catch { /* the folder is in scratch */ } }
  }

  /**
   * Load one page: viewport, emulation, the clock and world, the bundles, then mount the view.
   * opts: {viewport: name | {w,h,dpr,sidebar}, theme, reducedMotion, reducedTransparency, world, bundles: {tag: {file}}, thirdparty: [{name, file, mode}],
   *        view: {sections:[...]}, chrome, perf, motion, fixture: html, settleMs}
   */
  async load(opts) {
    const vp = typeof opts.viewport === 'string' ? { ...VIEWPORTS[opts.viewport], name: opts.viewport } : { dpr: 2, ...opts.viewport };
    if (!vp.w) throw new Error('unknown viewport ' + opts.viewport);
    const theme = opts.theme || 'dark';
    const page = this.page;
    page.console.length = 0; page.exceptions.length = 0; page.blocked.length = 0; page.logs.length = 0; page.failed.length = 0;
    await page.viewportSet({ w: vp.w, h: vp.h, dpr: vp.dpr || 2 });
    await page.emulate({ colorScheme: theme, reducedMotion: !!opts.reducedMotion, reducedTransparency: !!opts.reducedTransparency });
    if (this.initId) await page.send('Page.removeScriptToEvaluateOnNewDocument', { identifier: this.initId });
    const world = opts.world || null;
    const bootJson = JSON.stringify({ nowMs: world ? world.nowMs : undefined, theme, timeZone: 'Europe/London', perf: opts.perf || 'auto' });
    const r = await page.addInitScript(`window.__RIG_BOOT=${bootJson};\n${this.boot}`);
    this.initId = r.identifier;
    await page.navigate(this.stageUrl);
    if (page.exceptions.length) throw new Error('the rig failed to boot in the page: ' + page.exceptions[0].text);
    await page.evaluate(`(function(){document.documentElement.dataset.theme=${JSON.stringify(theme)};})()`);
    if (world) {
      const w = { nowMs: world.nowMs, states: world.states, series: world.series, energy: world.energy, forecast: world.forecast, connected: world.connected, isAdmin: world.isAdmin };
      await page.evaluate(`window.__rig.setWorld(${JSON.stringify(w)})`);
    }
    const reports = { bundles: [], thirdparty: [], mount: null };
    for (const tp of opts.thirdparty || []) {
      const src = read(tp.file);
      // Home Assistant loads a dashboard resource as a MODULE (own top-level scope); a classic script would let the bundles clobber each other's globals
      const attempts = [];
      let rep = await page.evaluate(`window.__rig.loadScript(${JSON.stringify(src)}, ${JSON.stringify(tp.name)}, 'module')`, { timeoutMs: 90000 });
      attempts.push({ mode: 'module', ok: rep.ok, error: rep.error });
      if (!rep.ok && tp.mode === 'classic-fallback') { rep = await page.evaluate(`window.__rig.loadScript(${JSON.stringify(src)}, ${JSON.stringify(tp.name)}, 'classic')`, { timeoutMs: 90000 }); attempts.push({ mode: 'classic', ok: rep.ok, error: rep.error }); }
      reports.thirdparty.push({ ...rep, attempts });
    }
    for (const [tag, b] of Object.entries(opts.bundles || {})) {
      const src = read(b.file);
      const rep = await page.evaluate(`window.__rig.loadScript(${JSON.stringify(src)}, ${JSON.stringify(tag)}, 'module')`, { timeoutMs: 60000 });
      reports.bundles.push({ ...rep, file: b.file });
    }
    if (opts.fixture !== undefined) {
      if (opts.fixtureDefine) await page.evaluate(opts.fixtureDefine);     // elements are defined BEFORE the markup is inserted, so hass reaches their setter
      await page.evaluate(`window.__rig.setFixture(${JSON.stringify(opts.fixture)})`);
      if (opts.fixtureSetup) await page.evaluate(opts.fixtureSetup);
    }
    else if (opts.view) {
      const view = JSON.parse(JSON.stringify(opts.view));
      if (opts.perf || opts.motion) injectConfig(view, { ...(opts.perf ? { perf: opts.perf } : {}), ...(opts.motion ? { motion: opts.motion } : {}) });
      reports.mount = await page.evaluate(`window.__rig.mount(${JSON.stringify({ view, viewport: { w: vp.w, h: vp.h }, chrome: opts.chrome !== false, sidebar: vp.sidebar || 'auto', columns: opts.columns })})`, { timeoutMs: 90000 });
    }
    await page.evaluate(`window.__rig.settle(${opts.settleMs || 400})`);
    this.viewport = vp; this.theme = theme; this.reports = reports;
    return reports;
  }

  async screenshot(path, { fullPage = true } = {}) {
    const png = await this.page.screenshot({ fullPage });
    writeFileSync(path, png);
    return png.length;
  }
  evaluate(expr, o) { return this.page.evaluate(expr, o); }
  summary() { return this.page.evaluate('window.__rig.summary()'); }
}

/** perf and motion are card config keys (UI_SPEC 3.0 item 4); only the ECCO cards read them, other cards ignore an unknown key. */
function injectConfig(view, extra) {
  for (const s of view.sections || []) for (const c of s.cards || []) if (c && typeof c.type === 'string' && c.type.startsWith('custom:ecco-')) Object.assign(c, extra);
}
export { resolve };
