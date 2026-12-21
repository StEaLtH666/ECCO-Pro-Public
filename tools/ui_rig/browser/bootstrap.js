// ECCO render rig: the page side. SYNTHETIC DATA, NOT A LIVE SYSTEM. Nothing here talks to a network.
//
// Injected by the Node side (lib/harness.mjs) with `window.__RIG_BOOT` and `SynthDay` already defined, before any card runs. It holds
//   1. a frozen clock (Date), so every render of one scenario is the same picture;
//   2. labelled stand-ins for the Home Assistant frontend pieces the cards use (ha-card, ha-icon, loadCardHelpers, native cards);
//   3. a hass object that serves one deterministic synthetic day: states, services RECORDED NOT EXECUTED, websocket history and statistics;
//   4. the mount, state push, script loading and text dump entry points of `window.__rig`.
// A stand-in is marked `data-rig-standin` and the probes skip its subtree: only real card code is judged.
(function () {
  'use strict';
  const BOOT = window.__RIG_BOOT || {};
  const SD = window.SynthDay;
  const RealDate = Date;
  const realSetTimeout = window.setTimeout.bind(window);
  const DAY = 86400000, HOUR = 3600000;

  const rig = {
    version: 1,
    boot: BOOT,
    calls: [],            // every hass.callService / callWS / subscribe, recorded, never executed
    errors: [],           // window errors and unhandled rejections
    defined: [],          // every custom element name defined so far, in order
    cards: [],            // {el, cfg, type, tag, ok, error}
    standins: new Set(),  // native card types that were drawn by a stand-in
    nowMs: BOOT.nowMs || SD.D13 + (2 * 60 + 10) * 60000,
    theme: BOOT.theme || 'dark',
    renderCounts: {},
    flatHistory: new Set(),   // entities whose history was served as a flat line because the synthetic day has no series for them
  };
  window.__rig = rig;

  // ---------------------------------------------------------------- 1. clock
  function FDate() {
    const a = arguments;
    if (!(this instanceof FDate)) return new RealDate(rig.nowMs).toString();
    if (a.length === 0) return new RealDate(rig.nowMs);
    return new (Function.prototype.bind.apply(RealDate, [null].concat(Array.prototype.slice.call(a))))();
  }
  FDate.prototype = RealDate.prototype;
  FDate.now = () => rig.nowMs;
  FDate.UTC = RealDate.UTC;
  FDate.parse = RealDate.parse;
  window.Date = FDate;

  window.addEventListener('error', (e) => rig.errors.push({ kind: 'error', message: String(e.message || e), source: e.filename || '', line: e.lineno || 0 }));
  window.addEventListener('unhandledrejection', (e) => rig.errors.push({ kind: 'rejection', message: String((e.reason && e.reason.message) || e.reason) }));

  const realDefine = customElements.define.bind(customElements);
  customElements.define = function (name, ctor, opts) {
    rig.defined.push(name);
    return realDefine(name, ctor, opts);
  };

  // ---------------------------------------------------------------- 2. stand-ins for the Home Assistant frontend
  const mark = (el) => { el.setAttribute('data-rig-standin', ''); return el; };
  function defineOnce(name, ctor) { if (!customElements.get(name)) customElements.define(name, ctor); }

  class HaCard extends HTMLElement {
    constructor() {
      super();
      const r = this.attachShadow({ mode: 'open' });
      r.innerHTML = '<style>:host{display:block;position:relative;background:var(--ha-card-background,var(--card-background-color,#fff));'
        + 'border-radius:var(--ha-card-border-radius,12px);border:var(--ha-card-border-width,1px) solid var(--ha-card-border-color,var(--divider-color,#e0e0e0));'
        + 'box-shadow:var(--ha-card-box-shadow,none);color:var(--primary-text-color);box-sizing:border-box;overflow:visible}'
        + '.card-header{color:var(--ha-card-header-color,var(--primary-text-color));font-size:var(--ha-card-header-font-size,24px);line-height:32px;padding:24px 16px 16px;display:block;margin:0}'
        + '</style><slot></slot>';
    }
    connectedCallback() { if (this.header !== undefined && this.header !== null && this.header !== '' && !this._h) { this._h = true; } }
  }
  class HaIcon extends HTMLElement {
    // The Material Design icon set is not available offline: an icon is a quiet ring of the right size. Decorative: the probes skip it.
    static get observedAttributes() { return ['icon']; }
    constructor() {
      super();
      const r = this.attachShadow({ mode: 'open' });
      r.innerHTML = '<style>:host{display:inline-flex;align-items:center;justify-content:center;width:var(--mdc-icon-size,24px);height:var(--mdc-icon-size,24px);vertical-align:middle;flex:none}'
        + 'span{display:block;box-sizing:border-box;width:58%;height:58%;border:2px solid currentColor;border-radius:50%;opacity:.5}</style><span></span>';
    }
    connectedCallback() { this.setAttribute('data-rig-standin', ''); }
  }
  class HaSvgIcon extends HaIcon {}
  class HaStateIcon extends HaIcon {}
  class HaIconButton extends HTMLElement {
    constructor() {
      super();
      const r = this.attachShadow({ mode: 'open' });
      r.innerHTML = '<style>:host{display:inline-flex;align-items:center;justify-content:center;width:48px;height:48px;cursor:pointer;color:var(--primary-text-color)}</style><slot></slot>';
    }
    connectedCallback() { this.setAttribute('data-rig-standin', ''); this.setAttribute('role', 'button'); }
  }
  class HaSwitch extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: 'open' }).innerHTML = '<style>:host{display:inline-block;width:36px;height:20px;border-radius:10px;background:#888;vertical-align:middle}</style>';
    }
    connectedCallback() { this.setAttribute('data-rig-standin', ''); }
  }
  class HaPassive extends HTMLElement {
    constructor() { super(); this.attachShadow({ mode: 'open' }).innerHTML = '<slot></slot>'; }
    connectedCallback() { this.setAttribute('data-rig-standin', ''); }
  }
  class HuiErrorCard extends HTMLElement {
    constructor() { super(); this.attachShadow({ mode: 'open' }); }
    setConfig(cfg) { this._cfg = cfg || {}; this.setAttribute('data-rig-error', ''); this._draw(); }
    set hass(h) { this._h = h; }
    _draw() {
      const c = this._cfg;
      this.shadowRoot.innerHTML = '<style>:host{display:block}ha-card{display:block;padding:12px 16px;background:var(--ha-card-background,#fff);color:#e45e65;border:1px solid #e45e65;'
        + 'border-radius:var(--ha-card-border-radius,12px);font:14px/1.4 var(--paper-font-body1_-_font-family,sans-serif)}</style><ha-card role="alert">'
        + esc(c.error || 'Card error') + '</ha-card>';
    }
    getCardSize() { return 2; }
  }
  const esc = (s) => String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // Native Home Assistant cards cannot run without Home Assistant. This is ONE labelled stand-in for all of them: a hatched box with the
  // card type, its title and a plain text rendition of its rows. It is never evidence that the real card renders (AC-9 needs the real frontend).
  class RigNativeCard extends HTMLElement {
    constructor() { super(); this.attachShadow({ mode: 'open' }); this._cfg = null; this._hass = null; this._kids = []; }
    connectedCallback() { this.setAttribute('data-rig-standin', ''); }
    setConfig(cfg) { this._cfg = cfg; this._draw(); }
    set hass(h) { this._hass = h; this._draw(); for (const k of this._kids) { try { k.hass = h; } catch (e) { /* a child card that rejects hass is reported by its own errors */ } } }
    get hass() { return this._hass; }
    getCardSize() { return 3; }
    _rows() {
      const c = this._cfg || {}, st = (this._hass && this._hass.states) || {};
      const list = (c.entities || c.entity ? (Array.isArray(c.entities) ? c.entities : [c.entity]) : []).map((e) => (typeof e === 'string' ? { entity: e } : e)).filter(Boolean);
      return list.map((r) => {
        const o = r.entity ? st[r.entity] : null;
        const name = r.name || (o && o.attributes && o.attributes.friendly_name) || r.entity || r.type || '';
        const val = o ? (o.state + (o.attributes && o.attributes.unit_of_measurement ? ' ' + o.attributes.unit_of_measurement : '')) : (r.entity ? 'not available' : '');
        return '<div class="r"><span>' + esc(name) + '</span><b>' + esc(val) + '</b></div>';
      });
    }
    _draw() {
      const c = this._cfg || {};
      const t = c.type || 'native';
      let body = '';
      if (t === 'markdown') body = '<div class="md">' + esc(String(c.content || '').replace(/\{\{[^}]*\}\}|\{%[^%]*%\}/g, '...').slice(0, 600)) + '</div>';
      else if (t === 'heading') body = '<div class="hd">' + esc(c.heading || c.title || '') + '</div>';
      else if (t === 'grid' || t === 'vertical-stack' || t === 'horizontal-stack') body = '<div class="kids" part="kids"></div>';
      else body = this._rows().join('') || '<div class="md">' + esc(c.name || c.title || '') + '</div>';
      this.shadowRoot.innerHTML = '<style>:host{display:block}.b{box-sizing:border-box;border:1.5px dashed var(--rig-hatch-line,rgba(128,128,128,.55));border-radius:12px;'
        + 'background:repeating-linear-gradient(135deg,rgba(128,128,128,.07) 0 10px,transparent 10px 20px);color:var(--secondary-text-color,#889);padding:10px 12px;font:12px/1.45 var(--paper-font-body1_-_font-family,sans-serif)}'
        + '.l{font-size:10.5px;letter-spacing:.07em;text-transform:uppercase;opacity:.8;margin-bottom:4px}.r{display:flex;justify-content:space-between;gap:12px;padding:3px 0;color:var(--primary-text-color)}'
        + '.hd{font-size:16px;color:var(--primary-text-color);font-weight:600}.md{white-space:pre-wrap;color:var(--primary-text-color)}'
        + '.kids{display:grid;gap:8px;grid-template-columns:repeat(var(--n,1),minmax(0,1fr))}</style>'
        + '<div class="b"><div class="l">native Home Assistant card, drawn by a stand-in (' + esc(t) + ')</div>' + (c.title && t !== 'heading' ? '<div class="hd">' + esc(c.title) + '</div>' : '') + body + '</div>';
      rig.standins.add(t);
      if (t === 'grid' || t === 'vertical-stack' || t === 'horizontal-stack') {
        const holder = this.shadowRoot.querySelector('.kids');
        if (t === 'grid') holder.style.setProperty('--n', String(c.columns || 2));
        else if (t === 'horizontal-stack') holder.style.setProperty('--n', String((c.cards || []).length || 1));
        else holder.style.setProperty('--n', '1');
        if (!this._built || this._built !== this._cfg) {
          this._built = this._cfg; this._kids = [];
          Promise.all((c.cards || []).map((cc) => createCardElement(cc))).then((els) => {
            els.forEach((el) => { holder.appendChild(el); this._kids.push(el); if (this._hass) el.hass = this._hass; });
          });
        }
      }
    }
  }

  defineOnce('ha-card', HaCard); defineOnce('ha-icon', HaIcon); defineOnce('ha-svg-icon', class extends HaSvgIcon {}); defineOnce('ha-state-icon', class extends HaStateIcon {});
  defineOnce('ha-icon-button', HaIconButton); defineOnce('ha-switch', HaSwitch); defineOnce('hui-error-card', HuiErrorCard);
  for (const n of ['ha-ripple', 'ha-tooltip', 'ha-relative-time', 'ha-circular-progress', 'ha-alert', 'ha-markdown', 'state-badge', 'ha-control-button', 'ha-list-item']) defineOnce(n, class extends HaPassive {});
  for (const t of ['entities', 'markdown', 'heading', 'tile', 'button', 'history-graph', 'statistics-graph', 'weather-forecast', 'gauge', 'grid', 'vertical-stack', 'horizontal-stack', 'entity', 'glance', 'sensor', 'conditional', 'picture-entity']) {
    const tag = 'hui-' + t + '-card';
    if (!customElements.get(tag)) realDefine(tag, class extends RigNativeCard {});
  }

  // ---------------------------------------------------------------- 3. loadCardHelpers and card creation
  function errorCard(message, cfg) {
    const el = document.createElement('hui-error-card');
    el.setConfig({ error: message, origConfig: cfg });
    return el;
  }
  async function createCardElement(cfg) {
    const type = cfg && cfg.type;
    if (typeof type !== 'string') return errorCard('No card type configured.', cfg);
    const custom = type.startsWith('custom:');
    const tag = custom ? type.slice(7) : 'hui-' + type + '-card';
    if (!customElements.get(tag)) {
      // Home Assistant waits a moment for a lazily loaded card before it gives up
      await Promise.race([customElements.whenDefined(tag), new Promise((res) => realSetTimeout(res, custom ? 1500 : 50))]);
    }
    if (!customElements.get(tag)) return errorCard(custom ? "Custom element doesn't exist: " + tag + '.' : 'Unknown card type: ' + type, cfg);
    const el = document.createElement(tag);
    try { if (typeof el.setConfig === 'function') el.setConfig(cfg); }
    catch (e) { return errorCard(String((e && e.message) || e), cfg); }
    return el;
  }
  window.loadCardHelpers = async () => ({
    createCardElement, createHuiElement: createCardElement,
    createRowElement: async (cfg) => createCardElement({ type: 'entity', ...cfg }),
    importMoreInfoControl: async () => undefined,
  });

  // ---------------------------------------------------------------- 4. the hass stand-in
  const num = (v) => { const n = Number(v); return Number.isFinite(n) ? n : null; };
  const unitOf = (o) => (o && o.attributes && o.attributes.unit_of_measurement) || '';
  const iso = (ms) => new RealDate(ms).toISOString();

  // which entity carries which series of the synthetic day (power in W: house convention, battery positive = DISCHARGE, grid positive = import)
  function seriesFor(id) {
    const m = (rig.world && rig.world.series) || {};
    return m[id] || null;
  }
  function powerAt(row, spec) {
    switch (spec.field) {
      case 'pv': return row.pv; case 'house': return row.house; case 'grid': return row.grid; case 'soc': return row.soc;
      case 'battery_out': return -row.bat;      // the sensor is positive while DISCHARGING
      default: return null;
    }
  }
  function energyOf(spec) { return (rig.world && rig.world.energy && rig.world.energy[spec]) || null; }

  function historyDuring(msg) {
    const st = Date.parse(msg.start_time), en = Date.parse(msg.end_time), cap = Math.min(en, rig.nowMs);
    const out = {};
    for (const id of msg.entity_ids || []) {
      const spec = seriesFor(id);
      if (!spec) {
        // no series of the synthetic day for this entity: a numeric sensor is served as a FLAT line at its current value, hourly (a stand-in so a history card draws; never a claim)
        const o = rig.states && rig.states[id];
        if (o && num(o.state) !== null) {
          rig.flatHistory.add(id);
          const flat = [];
          for (let t = Math.ceil(st / HOUR) * HOUR; t <= cap; t += HOUR) flat.push({ s: String(o.state), lu: t / 1000 });
          out[id] = flat;
        }
        continue;
      }
      const rows = [];
      for (let d = SD.midnightUtc(st); d <= cap; d += DAY) {
        for (const r of rig.sim.day(d)) {
          if (r.t < st || r.t > cap) continue;
          const v = powerAt(r, spec);
          const q = spec.field === 'soc' ? Math.round(v * 10) / 10 : Math.round(v);
          rows.push({ s: String(q), lu: r.t / 1000 });
        }
      }
      out[id] = rows;
    }
    return out;
  }
  function bucketsFor(startMs, endMs, period) {
    const out = [];
    if (period === 'month') {
      let d = RealDate.UTC(new RealDate(startMs).getUTCFullYear(), new RealDate(startMs).getUTCMonth(), 1);
      while (d < endMs) { const n = new RealDate(d); const e = RealDate.UTC(n.getUTCFullYear(), n.getUTCMonth() + 1, 1); out.push([d, e]); d = e; }
    } else if (period === 'week') {
      let d = SD.midnightUtc(startMs); while (new RealDate(d).getUTCDay() !== 1) d -= DAY;      // weeks start on Monday
      while (d < endMs) { out.push([d, d + 7 * DAY]); d += 7 * DAY; }
    } else if (period === 'hour') {
      for (let d = Math.floor(startMs / HOUR) * HOUR; d < endMs; d += HOUR) out.push([d, d + HOUR]);
    } else if (period === '5minute') {
      for (let d = Math.floor(startMs / 300000) * 300000; d < endMs; d += 300000) out.push([d, d + 300000]);
    } else {
      for (let d = SD.midnightUtc(startMs); d < endMs; d += DAY) out.push([d, d + DAY]);
    }
    return out;
  }
  function energyBetween(key, b0, b1) {
    let v = 0;
    for (let d = SD.midnightUtc(b0); d < b1; d += DAY) {
      if (d > rig.nowMs) break;
      for (const r of rig.sim.day(d)) {
        if (r.t < b0 || r.t >= b1 || r.t > rig.nowMs) continue;
        v += ({ solar: r.pv, house: r.house, import: Math.max(r.grid, 0), export: Math.max(-r.grid, 0), charge: Math.max(r.bat, 0), discharge: Math.max(-r.bat, 0) }[key]) / 12000;
      }
    }
    return v;
  }
  function statisticsDuring(msg) {
    const st = Date.parse(msg.start_time), en = Math.min(Date.parse(msg.end_time), rig.nowMs + DAY);
    const bks = bucketsFor(st, en, msg.period || 'day');
    const out = {};
    for (const id of msg.statistic_ids || []) {
      const rows = [];
      const e = energyOf(id);
      for (const [b0, b1] of bks) {
        if (b0 > rig.nowMs) continue;
        if (e) rows.push({ start: b0, end: b1, change: Math.round(energyBetween(e, b0, b1) * 100) / 100 });
        else {
          const spec = seriesFor(id);
          if (!spec) continue;
          let s = 0, n = 0;
          for (let d = SD.midnightUtc(b0); d < b1; d += DAY) for (const r of rig.sim.day(d)) { if (r.t >= b0 && r.t < b1 && r.t <= rig.nowMs) { s += powerAt(r, spec); n++; } }
          rows.push({ start: b0, end: b1, mean: n ? s / n : null });
        }
      }
      if (rows.length || e || seriesFor(id)) out[id] = rows;
    }
    return out;
  }
  async function callWS(msg) {
    rig.calls.push({ kind: 'ws', type: msg.type, id: msg.entity_ids || msg.statistic_ids || null });
    switch (msg.type) {
      case 'history/history_during_period': return historyDuring(msg);
      case 'recorder/statistics_during_period': return statisticsDuring(msg);
      case 'recorder/get_statistics_metadata': return [];
      case 'recorder/list_statistic_ids': return [];
      case 'media_source/resolve_media': throw new Error('no scene plate in this run (the drawn fallback applies)');
      case 'config/entity_registry/list': return [];
      default: return {};
    }
  }
  function forecastFor(kind) {
    const w = (rig.world && rig.world.forecast) || {};
    return kind === 'hourly' ? (w.hourly || []) : (w.daily || []);
  }
  const connection = {
    haVersion: '2026.12.2',
    async subscribeMessage(cb, msg) {
      rig.calls.push({ kind: 'subscribe', type: msg.type, forecast: msg.forecast_type || null });
      realSetTimeout(() => cb({ forecast: forecastFor(msg.forecast_type) }), 30);
      return () => {};
    },
    async subscribeEvents() { return () => {}; },
    async sendMessagePromise(msg) { return callWS(msg); },
    addEventListener() {}, removeEventListener() {},
    socket: { readyState: 1, addEventListener() {}, removeEventListener() {} },
  };
  function formatState(o) {
    if (!o) return '';
    const s = String(o.state);
    if (s === 'unavailable') return 'Unavailable';
    if (s === 'unknown') return 'Unknown';
    if (/^binary_sensor\./.test(o.entity_id || '')) return s === 'on' ? 'On' : s === 'off' ? 'Off' : s;
    const u = unitOf(o);
    return u && num(s) !== null ? s + ' ' + u : s;
  }
  function buildHass() {
    const w = rig.world || {};
    return {
      states: rig.states,
      config: { time_zone: BOOT.timeZone || 'Europe/London', latitude: SD.LAT, longitude: SD.LON, elevation: 40, unit_system: { temperature: '°C', length: 'km', mass: 'kg', volume: 'L' }, state: 'RUNNING', version: '2026.12.2', currency: 'GBP' },
      locale: { language: 'en', time_format: '24', number_format: 'language', date_format: 'language', first_weekday: 'monday' },
      language: 'en', selectedLanguage: 'en',
      themes: { darkMode: rig.theme === 'dark', theme: 'default', themes: {}, default_theme: 'default' },
      user: { id: 'rig-user', name: 'Rig', is_admin: w.isAdmin !== false, is_owner: false },
      connected: w.connected !== false, devices: {}, areas: {}, panels: {}, services: {}, resources: {}, kioskMode: false,
      // the entity registry display list: one entry per entity, from no device and no area (cards such as Mushroom read hass.entities[id]); a stand-in
      entities: Object.fromEntries(Object.keys(rig.states || {}).map((id) => [id, { entity_id: id, platform: 'ecco_sim', has_entity_name: false }])),
      localize: (key) => String(key),
      formatEntityState: (o) => formatState(o),
      translationMetadata: { fragments: [], translations: { en: { nativeName: 'English', isRTL: false, hash: '' } } },
      formatEntityName: (o) => String((o && o.attributes && o.attributes.friendly_name) || (o && o.entity_id) || ''),
      formatEntityAttributeName: (o, a) => String(a),
      formatEntityAttributeValue: (o, a) => String((o.attributes || {})[a]),
      hassUrl: (p) => p || '', callApi: () => Promise.reject(new Error('no api in the rig')), fetchWithAuth: () => Promise.reject(new Error('no network in the rig')),
      // SERVICES ARE RECORDED, NEVER EXECUTED: a probe or a test reads window.__rig.calls
      callService(domain, service, data, target) {
        rig.calls.push({ kind: 'service', domain, service, data: data || {}, target: target || null, nowMs: rig.nowMs });
        return Promise.resolve({ context: { id: 'rig' } });
      },
      callWS, connection,
    };
  }

  function stateObject(id, s, nowMs) {
    const ageS = s.ageS === undefined ? 8 : s.ageS;
    const ts = iso(nowMs - ageS * 1000);
    const domain = id.split('.')[0];
    const attrs = Object.assign({}, s.attributes || {});
    return { entity_id: id, state: String(s.state), attributes: attrs, last_changed: s.changedS === undefined ? ts : iso(nowMs - s.changedS * 1000), last_updated: ts, context: { id: 'rig', parent_id: null, user_id: null }, _domain: domain };
  }

  // ---------------------------------------------------------------- 5. the rig API
  rig.sim = SD.makeWorld(BOOT.days || undefined);

  /** Install a world (see lib/scenarios.mjs): states, series maps for history, forecast, now. Rebuilds hass; keeps unchanged state objects. */
  rig.setWorld = function (world, opts) {
    opts = opts || {};
    rig.world = world;
    if (world.nowMs) rig.nowMs = world.nowMs;
    const prev = rig.states || {};
    const next = {};
    for (const [id, s] of Object.entries(world.states || {})) {
      const o = prev[id];
      const fresh = stateObject(id, s, rig.nowMs);
      // keep the object identity when nothing changed: the fingerprint gate of a card must see a quiet push as quiet
      next[id] = (o && !opts.fresh && o.state === fresh.state && JSON.stringify(o.attributes) === JSON.stringify(fresh.attributes) && o.last_updated === fresh.last_updated) ? o : fresh;
    }
    rig.states = next;
    rig.hass = buildHass();
    rig.pushHass();
  };
  rig.pushHass = function () {
    rig.hass = Object.assign({}, rig.hass, { states: rig.states });
    for (const c of rig.cards) { try { c.el.hass = rig.hass; } catch (e) { rig.errors.push({ kind: 'hass-set', message: String(e && e.message || e), tag: c.tag }); } }
  };
  /** Change a few entities and push one new hass, as Home Assistant does on a state change. */
  rig.setStates = function (patch) {
    const next = Object.assign({}, rig.states);
    for (const [id, s] of Object.entries(patch)) {
      if (s === null) delete next[id]; else next[id] = stateObject(id, s, rig.nowMs);
    }
    rig.states = next;
    rig.pushHass();
  };
  rig.setTheme = function (theme) {
    rig.theme = theme;
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    if (rig.hass) { rig.hass = Object.assign({}, rig.hass, { themes: Object.assign({}, rig.hass.themes, { darkMode: theme === 'dark' }) }); rig.pushHass(); }
  };

  // Columns of the sections view by viewport width (LAYOUT_BRIEF 5.1, INFERRED, to be measured in the real frontend: task F3)
  rig.layoutFor = function (w, sidebar) {
    const docked = sidebar === 'docked' || (sidebar !== 'hidden' && w >= 870);
    const content = docked ? w - 256 : w;
    let cols;
    if (!docked) cols = content < 720 ? 1 : 2;
    else if (w < 976) cols = 1; else if (w < 1336) cols = 2; else if (w < 1696) cols = 3; else cols = 4;
    if (sidebar === 'hidden' && w >= 1440) cols = 4;
    return { docked, content, cols };
  };

  rig.mount = async function (spec) {
    const view = spec.view || { sections: [] };
    const w = spec.viewport ? spec.viewport.w : window.innerWidth;
    const lay = rig.layoutFor(w, spec.sidebar || 'auto');
    const maxCols = view.max_columns || 4;
    const cols = Math.max(1, Math.min(spec.columns || lay.cols, maxCols));
    rig.cards = [];
    const root = document.getElementById('rig-root');
    root.innerHTML = '';
    root.dataset.cols = String(cols); root.dataset.docked = lay.docked ? '1' : '0';
    if (spec.chrome !== false) {
      if (lay.docked) { const sb = mark(document.createElement('aside')); sb.className = 'rig-sidebar'; sb.textContent = 'Home Assistant sidebar (stand-in)'; root.appendChild(sb); }
      const bar = mark(document.createElement('header')); bar.className = 'rig-appbar'; bar.textContent = 'Home Assistant app bar (stand-in)   |   SYNTHETIC DATA - OFFLINE RENDER - NOT A LIVE SYSTEM'; root.appendChild(bar);
    }
    const main = document.createElement('main');
    main.className = 'rig-view'; main.style.setProperty('--cols', String(cols));
    main.style.marginLeft = lay.docked && spec.chrome !== false ? '256px' : '0';
    root.appendChild(main);
    const report = [];
    for (const sec of view.sections || []) {
      const s = document.createElement('section');
      s.className = 'rig-sec'; s.style.setProperty('--span', String(Math.min(sec.column_span || 1, cols))); s.style.setProperty('--rspan', String(Math.max(1, Math.floor(sec.row_span || 1))));   // K1: a section's row_span, as in Home Assistant
      main.appendChild(s);
      for (const cfg of sec.cards || []) {
        const slot = document.createElement('div');
        slot.className = 'rig-slot';
        const gc = cfg.grid_options && cfg.grid_options.columns;
        slot.style.gridColumn = 'span ' + (typeof gc === 'number' ? Math.max(1, Math.min(12, gc)) : 12);
        s.appendChild(slot);
        const entry = { type: cfg.type, cfg, tag: cfg.type && cfg.type.startsWith('custom:') ? cfg.type.slice(7) : 'hui-' + cfg.type + '-card', ok: true, error: null, el: null };
        try {
          const el = await createCardElement(cfg);
          entry.el = el; entry.ok = !el.hasAttribute('data-rig-error');
          if (!entry.ok) entry.error = (el._cfg && el._cfg.error) || 'card error';
          slot.appendChild(el);
          if (rig.hass) el.hass = rig.hass;
          rig.cards.push(entry);
        } catch (e) { entry.ok = false; entry.error = String((e && e.message) || e); }
        report.push({ type: entry.type, tag: entry.tag, ok: entry.ok, error: entry.error });
      }
    }
    return { cols, docked: lay.docked, content: lay.content, cards: report };
  };

  /** Fixtures (seeded failing cases) and any raw page: replace the root content. */
  rig.setFixture = function (html) {
    const root = document.getElementById('rig-root');
    rig.cards = [];
    if (root.setHTMLUnsafe) root.setHTMLUnsafe(html); else root.innerHTML = html;      // setHTMLUnsafe parses declarative shadow roots
    root.querySelectorAll('[data-rig-hass]').forEach((el) => {
      const tag = el.tagName.toLowerCase();
      rig.cards.push({ el, type: tag, tag, ok: true, error: null });
      if (rig.hass) el.hass = rig.hass;
    });
    return true;
  };

  /** Run a script source as an ES module (inline), wait for it or for its error. Returns what it defined. */
  let loadSeq = 0;
  rig.loadScript = async function (source, name, mode) {
    const before = rig.defined.length, errBefore = rig.errors.length;
    const id = '__rig_done_' + (++loadSeq);
    const res = { name, mode: mode || 'module', ok: false, error: null, defined: [] };
    await new Promise((resolve) => {
      const s = document.createElement('script');
      const done = () => resolve();
      if (res.mode === 'module') { s.type = 'module'; s.textContent = source + '\n;globalThis.' + id + ' = true;'; }
      else { s.textContent = source + '\n;globalThis.' + id + ' = true;'; }
      document.head.appendChild(s);
      const t0 = performance.now();
      (function poll() {
        if (window[id] === true || rig.errors.length > errBefore || performance.now() - t0 > 8000) return done();
        realSetTimeout(poll, 20);
      })();
    });
    res.ok = window[id] === true;
    if (!res.ok) res.error = (rig.errors[rig.errors.length - 1] || { message: 'timed out' }).message;
    res.defined = rig.defined.slice(before);
    return res;
  };

  /** Wait until the page has been quiet for `ms` real milliseconds and three animation frames have passed. */
  rig.settle = function (ms) {
    return new Promise((resolve) => {
      let n = 0;
      (function frame() { if (++n < 3) return requestAnimationFrame(frame); realSetTimeout(resolve, ms || 300); })();
    });
  };

  // shadow-piercing walk, shared by the dump and the probes (browser/probes.js re-uses it)
  rig.walk = function (visit, start, opts) {
    opts = opts || {};
    const skipStandin = opts.standins !== true;
    (function go(node, depth) {
      if (!node) return;
      if (node.nodeType === 1) {
        if (skipStandin && node.hasAttribute('data-rig-standin')) return;
        if (visit(node, depth) === false) return;
        if (node.shadowRoot) for (const c of node.shadowRoot.children) go(c, depth + 1);
        // slotted light DOM children are walked as ordinary children
      }
      for (const c of node.children || []) go(c, depth + 1);
    })(start || document.documentElement, 0);
  };

  /** The visible text of the page, one entry per text node: {text, tag, cls, card}. For the text lint (6.4). */
  rig.textDump = function (scope) {
    const out = [];
    const root = scope ? document.querySelector(scope) : document.getElementById('rig-root');
    const cardOf = (el) => { let n = el; while (n) { if (n.tagName && n.tagName.includes('-') && n.parentNode && n.parentNode.classList && n.parentNode.classList.contains('rig-slot')) return n.tagName.toLowerCase(); n = n.parentNode || n.host; } return ''; };
    rig.walk((el) => {
      if (['STYLE', 'SCRIPT', 'TEMPLATE', 'SVG-DEFS'].includes(el.tagName) || el.tagName === 'style') return false;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') return false;
      for (const n of el.childNodes) {
        if (n.nodeType === 3) {
          const t = n.textContent.replace(/\s+/g, ' ').trim();
          if (t) out.push({ text: t, tag: el.tagName.toLowerCase(), cls: String(el.getAttribute('class') || ''), card: cardOf(el) });
        }
      }
      for (const a of ['aria-label']) { const v = el.getAttribute(a); if (v) out.push({ text: v, tag: el.tagName.toLowerCase(), cls: 'aria:' + a, card: cardOf(el) }); }
      return true;
    }, root);
    return out;
  };

  rig.summary = function () {
    return { cards: rig.cards.map((c) => ({ type: c.type, ok: c.ok, error: c.error })), errors: rig.errors.slice(0, 50), calls: rig.calls.length, standins: Array.from(rig.standins), flatHistory: Array.from(rig.flatHistory), defined: rig.defined.length, nowMs: rig.nowMs };
  };
})();
