// A small Chrome DevTools protocol client for the render rig: no package, Node's global WebSocket, headless Chrome only.
//
// Chrome listens on a loopback port of its own that it picks itself (--remote-debugging-port=0); the port is read from the
// DevToolsActivePort file in the throw-away profile. Every request to a network address is failed at the browser (Fetch domain), so a
// page can only ever read local files: the rig makes no network call of any kind.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';

export const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export class Cdp {
  constructor(ws) {
    this.ws = ws; this.nextId = 1; this.pending = new Map(); this.handlers = [];
    ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(typeof ev.data === 'string' ? ev.data : Buffer.from(ev.data).toString('utf8'));
      if (msg.id !== undefined) {
        const p = this.pending.get(msg.id);
        if (!p) return;
        this.pending.delete(msg.id);
        if (msg.error) p.reject(new Error(`${p.method}: ${msg.error.message}`)); else p.resolve(msg.result);
      } else for (const h of this.handlers) h(msg.method, msg.params || {}, msg.sessionId || null);
    });
    ws.addEventListener('close', () => { for (const p of this.pending.values()) p.reject(new Error('DevTools socket closed')); this.pending.clear(); });
  }
  static async connect(url, timeoutMs = 10000) {
    const ws = new WebSocket(url);
    await new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error('DevTools connect timed out')), timeoutMs);
      ws.addEventListener('open', () => { clearTimeout(t); resolve(); });
      ws.addEventListener('error', () => { clearTimeout(t); reject(new Error('DevTools connect failed')); });
    });
    return new Cdp(ws);
  }
  send(method, params = {}, sessionId = undefined, timeoutMs = 60000) {
    const id = this.nextId++;
    const msg = { id, method, params };
    if (sessionId) msg.sessionId = sessionId;
    return new Promise((resolve, reject) => {
      const t = setTimeout(() => { this.pending.delete(id); reject(new Error(`${method}: timed out after ${timeoutMs} ms`)); }, timeoutMs);
      this.pending.set(id, { method, resolve: (v) => { clearTimeout(t); resolve(v); }, reject: (e) => { clearTimeout(t); reject(e); } });
      this.ws.send(JSON.stringify(msg));
    });
  }
  on(handler) { this.handlers.push(handler); return () => { this.handlers = this.handlers.filter((h) => h !== handler); }; }
  close() { try { this.ws.close(); } catch { /* already closed */ } }
}

/** Launch headless Chrome with its own throw-away profile. Returns {cdp, proc, close}. */
export async function launchChrome({ userDataDir, chrome = CHROME, extraArgs = [], timeoutMs = 30000 }) {
  if (!existsSync(chrome)) throw new Error('Chrome is not installed at the expected path');
  mkdirSync(userDataDir, { recursive: true });
  const portFile = join(userDataDir, 'DevToolsActivePort');
  rmSync(portFile, { force: true });
  const args = [
    '--headless=new', '--remote-debugging-port=0', `--user-data-dir=${userDataDir}`, '--no-first-run', '--no-default-browser-check',
    '--disable-extensions', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-default-apps',
    '--metrics-recording-only', '--mute-audio', '--hide-scrollbars', '--disable-gpu', '--force-color-profile=srgb',
    '--disable-features=Translate,OptimizationHints,MediaRouter', '--password-store=basic', '--use-mock-keychain', ...extraArgs, 'about:blank',
  ];
  const proc = spawn(chrome, args, { stdio: 'ignore', windowsHide: true });
  let exited = false;
  proc.on('exit', () => { exited = true; });
  const t0 = Date.now();
  let port = null, path = null;
  while (Date.now() - t0 < timeoutMs) {
    if (exited) throw new Error('Chrome exited before it opened its DevTools port');
    if (existsSync(portFile)) {
      const lines = readFileSync(portFile, 'utf8').split(/\r?\n/).filter(Boolean);
      if (lines.length >= 2) { port = lines[0]; path = lines[1]; break; }
    }
    await sleep(100);
  }
  if (!port) { try { proc.kill(); } catch { /* ignore */ } throw new Error('Chrome did not open its DevTools port in time'); }
  const cdp = await Cdp.connect(`ws://127.0.0.1:${port}${path}`);
  const close = async () => {
    try { await cdp.send('Browser.close', {}, undefined, 5000); } catch { /* the socket drops as Chrome closes */ }
    cdp.close();
    const t1 = Date.now();
    while (!exited && Date.now() - t1 < 8000) await sleep(100);
    if (!exited && proc.pid) { spawnSync('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' }); }   // only the process this run started
  };
  return { cdp, proc, close };
}

/** One page (tab) with the recorders the probes read: console, exceptions, failed and blocked requests. */
export class Page {
  constructor(cdp, sessionId, targetId) {
    this.cdp = cdp; this.sid = sessionId; this.targetId = targetId;
    this.console = []; this.exceptions = []; this.blocked = []; this.failed = []; this.logs = []; this.requestUrls = new Map();
    this.dpr = 1; this.viewport = { w: 0, h: 0 };
    cdp.on((method, p, sid) => {
      if (sid !== this.sid) return;
      if (method === 'Runtime.consoleAPICalled') this.console.push({ type: p.type, text: (p.args || []).map((a) => a.value !== undefined ? String(a.value) : (a.description || a.type)).join(' ').slice(0, 400) });
      else if (method === 'Runtime.exceptionThrown') { const d = p.exceptionDetails || {}; this.exceptions.push({ text: String((d.exception && d.exception.description) || d.text || 'exception').split('\n')[0].slice(0, 400), url: d.url || '', line: d.lineNumber || 0 }); }
      else if (method === 'Log.entryAdded') this.logs.push({ level: p.entry.level, source: p.entry.source, text: String(p.entry.text || '').slice(0, 300), url: p.entry.url || '' });
      else if (method === 'Network.requestWillBeSent') this.requestUrls.set(p.requestId, String(p.request.url).replace(/[?#].*$/, '').slice(0, 160));
      else if (method === 'Network.loadingFailed') this.failed.push({ url: this.requestUrls.get(p.requestId) || '', error: p.errorText, canceled: !!p.canceled });
      else if (method === 'Fetch.requestPaused') {
        this.blocked.push({ url: String(p.request.url).replace(/[?#].*$/, '').slice(0, 120), type: p.resourceType });
        this.cdp.send('Fetch.failRequest', { requestId: p.requestId, errorReason: 'BlockedByClient' }, this.sid).catch(() => {});
      }
    });
  }
  static async open(cdp) {
    const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    const page = new Page(cdp, sessionId, targetId);
    await page.send('Page.enable'); await page.send('Runtime.enable'); await page.send('Log.enable'); await page.send('Network.enable');
    // the rig never reaches a network address: any http, https, ws or wss request is failed here and recorded
    await page.send('Fetch.enable', { patterns: [{ urlPattern: 'http://*' }, { urlPattern: 'https://*' }, { urlPattern: 'ws://*' }, { urlPattern: 'wss://*' }, { urlPattern: 'ftp://*' }] });
    return page;
  }
  send(method, params = {}, timeoutMs = 60000) { return this.cdp.send(method, params, this.sid, timeoutMs); }

  async viewportSet({ w, h, dpr = 1, mobile = false }) {
    this.dpr = dpr; this.viewport = { w, h };
    await this.send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: dpr, mobile, screenWidth: w, screenHeight: h });
  }
  async emulate({ colorScheme = 'dark', reducedMotion = false, reducedTransparency = false, timezone = 'Europe/London', locale = 'en-GB' } = {}) {
    const features = [{ name: 'prefers-color-scheme', value: colorScheme }, { name: 'prefers-reduced-motion', value: reducedMotion ? 'reduce' : 'no-preference' },
      { name: 'prefers-reduced-transparency', value: reducedTransparency ? 'reduce' : 'no-preference' }];
    await this.send('Emulation.setEmulatedMedia', { features });
    await this.send('Emulation.setTimezoneOverride', { timezoneId: timezone });
    await this.send('Emulation.setLocaleOverride', { locale });
  }
  async addInitScript(source) { return this.send('Page.addScriptToEvaluateOnNewDocument', { source }); }
  async navigate(url, timeoutMs = 30000) {
    const loaded = new Promise((resolve) => { const off = this.cdp.on((m, p, sid) => { if (sid === this.sid && m === 'Page.loadEventFired') { off(); resolve(); } }); });
    const r = await this.send('Page.navigate', { url });
    if (r.errorText) throw new Error('navigate failed: ' + r.errorText);
    await Promise.race([loaded, sleep(timeoutMs).then(() => { throw new Error('page load timed out'); })]);
  }
  /** Evaluate an expression; awaits promises; throws on an exception in the page. */
  async evaluate(expression, { timeoutMs = 60000 } = {}) {
    const r = await this.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: false }, timeoutMs);
    if (r.exceptionDetails) { const d = r.exceptionDetails; throw new Error('page exception: ' + String((d.exception && d.exception.description) || d.text).split('\n')[0]); }
    return r.result ? r.result.value : undefined;
  }
  async call(fnName, ...args) { return this.evaluate(`window.__probes.${fnName}(${args.map((a) => JSON.stringify(a === undefined ? null : a)).join(',')})`); }
  async screenshot({ clip = null, fullPage = false, format = 'png' } = {}) {
    const params = { format, captureBeyondViewport: !!(fullPage || clip) };
    if (clip) params.clip = { x: clip.x, y: clip.y, width: clip.w, height: clip.h, scale: 1 };
    else if (fullPage) {
      const m = await this.send('Page.getLayoutMetrics');
      const cs = m.cssContentSize || m.contentSize;
      // a capture larger than about 16000 device pixels a side is refused or cut by Chrome: scale a very tall page down (never crop it)
      const scale = Math.min(1, 15800 / (Math.ceil(cs.height) * this.dpr), 15800 / (Math.ceil(cs.width) * this.dpr));
      params.clip = { x: 0, y: 0, width: Math.ceil(cs.width), height: Math.ceil(cs.height), scale };
    }
    const r = await this.send('Page.captureScreenshot', params, 90000);
    return Buffer.from(r.data, 'base64');
  }
  async press(key, code, vk) {
    const base = { key, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk };
    await this.send('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...base });
    await this.send('Input.dispatchKeyEvent', { type: 'keyUp', ...base });
  }
  async close() { try { await this.cdp.send('Target.closeTarget', { targetId: this.targetId }); } catch { /* closed with the browser */ } }
}
