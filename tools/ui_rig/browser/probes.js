// ECCO render rig: the in-page collectors of the probes of UI_SPEC 6.3. They only MEASURE and return JSON; the verdicts are judged in Node
// (probes/*.mjs), so a verdict can be unit-tested without a browser and a collector can be proved against a seeded failing fixture.
// They walk every shadow root (rig.walk) and skip subtrees marked data-rig-standin (a stand-in is not card code).
(function () {
  'use strict';
  const rig = window.__rig;
  const P = {};
  const SKIP_TAGS = new Set(['STYLE', 'SCRIPT', 'TEMPLATE', 'HEAD', 'META', 'LINK', 'TITLE', 'NOSCRIPT', 'DEFS', 'LINEARGRADIENT', 'RADIALGRADIENT', 'STOP', 'SYMBOL', 'CLIPPATH', 'MASK', 'PATTERN', 'FILTER']);
  const r2 = (v) => Math.round(v * 100) / 100;

  const composedParent = (el) => el.parentElement || (el.parentNode && el.parentNode.host) || null;
  function composedClosest(el, sel) {
    for (let n = el; n; n = composedParent(n)) if (n.matches && n.matches(sel)) return n;
    return null;
  }
  function pathOf(el) {
    const parts = [];
    for (let n = el, i = 0; n && i < 12; n = n.parentElement || (n.parentNode && n.parentNode.host) || null, i++) {
      let s = n.tagName ? n.tagName.toLowerCase() : '?';
      if (n.id) s += '#' + n.id;
      const c = typeof n.className === 'string' ? n.className.trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.') : '';
      if (c) s += '.' + c;
      const inShadow = !n.parentElement && n.parentNode && n.parentNode.host;
      parts.unshift(s + (inShadow ? ' >>' : ''));
    }
    return parts.join(' ');
  }
  const box = (r) => ({ x: r2(r.left + window.scrollX), y: r2(r.top + window.scrollY), w: r2(r.width), h: r2(r.height) });
  function visible(el, cs) {
    cs = cs || getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.visibility === 'collapse') return false;
    if (parseFloat(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }
  function accName(el) {
    const a = el.getAttribute('aria-label');
    if (a && a.trim()) return a.trim();
    const lb = el.getAttribute('aria-labelledby');
    if (lb) {
      const root = el.getRootNode();
      const t = lb.split(/\s+/).map((id) => { const n = root.getElementById ? root.getElementById(id) : null; return n ? n.textContent : ''; }).join(' ').trim();
      if (t) return t;
    }
    // UI3: a form control is named by its label (a wrapping label or one that points at it), as the browser's own accessible name does
    if (el.labels && el.labels.length) { const lt = Array.from(el.labels).map((l) => (l.innerText || l.textContent || '')).join(' ').replace(/\s+/g, ' ').trim(); if (lt) return lt; }
    const txt = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
    if (txt) return txt;
    if (el.tagName === 'INPUT' && (el.value || '').trim() && /^(button|submit|reset)$/i.test(el.type)) return el.value.trim();
    const img = el.querySelector && el.querySelector('[aria-label],title');
    if (img) return (img.getAttribute('aria-label') || img.textContent || '').trim();
    return '';
  }

  // -------------------------------------------------------------- 1 overflow
  P.overflow = function (opts) {
    opts = opts || {};
    const tol = opts.tol === undefined ? 1.5 : opts.tol;
    const exempt = opts.exempt || ['.ecco-scene__plate', '.ecco-route', '.ecco-scene__veil', '.ecco-scene__aura', '.ecco-scene__rim', '[data-rig-ignore-overflow]'];
    const exSel = exempt.join(',');
    const doc = document.documentElement;
    const res = { innerWidth: window.innerWidth, scrollWidth: doc.scrollWidth, docOverflow: doc.scrollWidth > window.innerWidth + 0.5, checked: 0, offenders: [] };
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName) || el.tagName === 'SLOT') return false;
      if (el.ownerSVGElement) return false;           // paths and groups of a drawing are clipped by their svg
      const cs = getComputedStyle(el);
      if (cs.display === 'none') return false;
      if (cs.display === 'contents' || cs.position === 'fixed') return true;
      if (composedClosest(el, exSel)) return false;
      // decorative glow layers: absolute, inert and hidden from assistive technology
      if (cs.position === 'absolute' && cs.pointerEvents === 'none' && el.getAttribute('aria-hidden') === 'true') return false;
      // an inert absolute layer whose parent clips it (a glow, a veil) cannot be seen outside the parent: decoration, not overflow (R12: it never carries a control or a sentence)
      if (cs.position === 'absolute' && cs.pointerEvents === 'none' && !el.textContent.trim()) { const pp = composedParent(el); if (pp && /hidden|clip/.test(getComputedStyle(pp).overflow)) return false; }
      const parent0 = composedParent(el);
      if (!parent0 || parent0 === document.documentElement || parent0 === document.body) return true;
      // UI3 (lane A note 5a): the label of a window marker hangs off a zero-width marker BY DESIGN, so it is judged against the charging window it belongs to
      const parent = (el.classList && el.classList.contains('ecco-win__lab') && composedClosest(el, '.ecco-win')) || parent0;
      const r = el.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) return true;
      const pr = parent.getBoundingClientRect();
      if (pr.width === 0 && pr.height === 0) return true;
      res.checked++;
      const pcs = getComputedStyle(parent);
      const kinds = [];
      if (r.left < pr.left - tol || r.right > pr.right + tol) kinds.push(/auto|scroll/.test(pcs.overflowX) && !parent.hasAttribute('data-ecco-scroller') ? 'scroll-x' : 'x');
      if ((r.top < pr.top - tol || r.bottom > pr.bottom + tol) && /hidden|clip/.test(pcs.overflowY)) kinds.push('clipped-y');
      if (kinds.length && !composedClosest(el, '[data-ecco-scroller]')) {
        res.offenders.push({ path: pathOf(el), kinds, rect: box(r), container: box(pr), over: r2(Math.max(pr.left - r.left, r.right - pr.right, 0)) });
      }
      return true;
    });
    return res;
  };

  // -------------------------------------------------------------- 2 text size
  P.textSize = function () {
    const rows = [];
    const seen = new Set();
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName) || el.ownerSVGElement && el.tagName !== 'text' && el.tagName !== 'tspan') return false;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') return false;
      let hasText = false;
      for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim()) { hasText = true; break; }
      if (!hasText) return true;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) return true;                            // visually hidden text (screen reader only)
      if (cs.clip && cs.clip !== 'auto' && /rect\(0(px)?,? ?0(px)?,? ?0(px)?,? ?0(px)?\)/.test(cs.clip)) return true;
      const size = parseFloat(cs.fontSize);
      const ls = cs.letterSpacing === 'normal' ? 0 : parseFloat(cs.letterSpacing) || 0;
      const wall = !!composedClosest(el, '[data-ecco-density="wall"]');
      let kind = 'text';
      if (composedClosest(el, '.ecco-metric__value, .ecco-num--lg, .ecco-num--display, [data-ecco-figure]')) kind = 'figure';
      else if (composedClosest(el, '.ecco-metric__label, .ecco-kv__k, .ecco-field__k, label, [data-ecco-label]')) kind = 'label';
      const key = pathOf(el) + '|' + size;
      if (seen.has(key)) return true;
      seen.add(key);
      rows.push({ path: pathOf(el), text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 48), size: r2(size), upper: cs.textTransform === 'uppercase', trackEm: size ? r2(ls / size) : 0, wall, kind });
      return true;
    });
    return { checked: rows.length, rows: rows.slice(0, 6000) };
  };

  // -------------------------------------------------------------- 3 tap targets
  const TAP_SEL = 'button, a[href], a[role="button"], [role="button"], summary, input:not([type="hidden"]), select, textarea, .ecco-chip--btn, .ecco-seg__opt, .ecco-livechip';
  P.tapTargets = function () {
    const rows = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (el.matches && el.matches(TAP_SEL)) {
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden') return true;
        const r = el.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) return true;
        const name = accName(el);
        // an inline link inside running text is exempt (WCAG 2.5.8); it is listed, not judged
        const inline = el.tagName === 'A' && cs.display === 'inline';
        rows.push({ path: pathOf(el), tag: el.tagName.toLowerCase(), name: name.slice(0, 60), w: r2(r.width), h: r2(r.height), disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true', inline, f4: /^stop grid charging$/i.test(name) });
      }
      return true;
    });
    return { checked: rows.length, rows };
  };

  // -------------------------------------------------------------- 4 contrast (collect, hide, sample)
  let ctx2d = null;
  function parseColor(v) {
    if (!ctx2d) ctx2d = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    ctx2d.canvas.width = ctx2d.canvas.height = 1;
    ctx2d.clearRect(0, 0, 1, 1);
    ctx2d.fillStyle = '#000';
    ctx2d.fillStyle = v;
    ctx2d.fillRect(0, 0, 1, 1);
    const d = ctx2d.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  }
  function opacityChain(el) {
    let o = 1;
    for (let n = el; n; n = composedParent(n)) { const v = parseFloat(getComputedStyle(n).opacity); if (Number.isFinite(v)) o *= v; }
    return o;
  }
  P.contrastCollect = function (opts) {
    opts = opts || {};
    const bodySel = opts.bodySelectors || '.ecco-strip__title, .ecco-metric__value, .ecco-num--lg, .ecco-num--display, .ecco-hero__figure, [data-ecco-body]';
    const items = [];
    const skippedClipped = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') return false;
      for (const n of el.childNodes) {
        if (n.nodeType !== 3 || !n.textContent.trim()) continue;
        const range = document.createRange();
        range.selectNodeContents(n);
        const rects = Array.from(range.getClientRects()).filter((q) => q.width > 1 && q.height > 1);
        if (!rects.length) continue;
        const x0 = Math.min(...rects.map((q) => q.left)), y0 = Math.min(...rects.map((q) => q.top));
        const x1 = Math.max(...rects.map((q) => q.right)), y1 = Math.max(...rects.map((q) => q.bottom));
        const fill = cs.webkitTextFillColor && cs.webkitTextFillColor !== 'rgba(0, 0, 0, 0)' ? cs.webkitTextFillColor : cs.color;
        const c = parseColor(el.ownerSVGElement ? cs.fill : fill);
        const alpha = c[3] * opacityChain(el);
        if (alpha <= 0.01) continue;
        const size = parseFloat(cs.fontSize), weight = parseInt(cs.fontWeight, 10) || 400;
        const body = !!composedClosest(el, bodySel) || size >= 20;
        items.push({ path: pathOf(el), text: n.textContent.replace(/\s+/g, ' ').trim().slice(0, 40), x: r2(x0 + window.scrollX), y: r2(y0 + window.scrollY), w: r2(x1 - x0), h: r2(y1 - y0), color: [c[0], c[1], c[2]], alpha: r2(alpha), size: r2(size), weight, body });
      }
      return true;
    });
    return { checked: items.length, items: items.slice(0, 5000), pageW: document.documentElement.scrollWidth, pageH: document.documentElement.scrollHeight };
  };
  // graphics that carry meaning (rings, bars, gauge arcs, markers, icons): UI_SPEC 6.3 wants 3 : 1 against what is next to them. The element's own colour (stroke, else fill, else
  // border, else background) is read here; the surround is sampled by the Node side from the same screenshot, in four thin strips just outside the box.
  const GRAPHIC_SELECTORS = ['[data-ecco-meaning]', '.ecco-gauge__fill', '.ecco-gauge__pred', '.ecco-gauge__tick', '.ecco-gauge__flag-line', '.ecco-meter__fill', '.ecco-meter__limit', '.ecco-marker', '.ecco-orb'];
  P.graphicsCollect = function (opts) {
    const sel = ((opts && opts.selectors) || GRAPHIC_SELECTORS).join(',');
    const items = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (!(el.matches && el.matches(sel))) return true;
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') return true;
      const r = el.getBoundingClientRect();
      if (r.width < 2 && r.height < 2) return true;
      let raw = null, kind = '';
      if (el.ownerSVGElement || el.tagName === 'svg') {
        if (cs.stroke && cs.stroke !== 'none' && parseFloat(cs.strokeWidth) > 0) { raw = cs.stroke; kind = 'stroke'; } else if (cs.fill && cs.fill !== 'none') { raw = cs.fill; kind = 'fill'; }
      }
      if (!raw) {
        const bg = parseColor(cs.backgroundColor);
        if (bg[3] > 0.05) { raw = cs.backgroundColor; kind = 'background'; }
        else if (parseFloat(cs.borderTopWidth) >= 1 && cs.borderTopStyle !== 'none') { raw = cs.borderTopColor; kind = 'border'; }
        else { raw = cs.color; kind = 'current-colour'; }
      }
      const c = parseColor(raw);
      const alpha = c[3] * opacityChain(el);
      if (alpha <= 0.05) return true;
      items.push({ path: pathOf(el), kind, x: r2(r.left + window.scrollX), y: r2(r.top + window.scrollY), w: r2(r.width), h: r2(r.height), color: [c[0], c[1], c[2]], alpha: r2(alpha) });
      return true;
    });
    return { checked: items.length, items: items.slice(0, 3000), pageW: document.documentElement.scrollWidth, pageH: document.documentElement.scrollHeight };
  };
  let hideSheet = null, hideRoots = [];
  P.hideText = function (on) {
    if (on) {
      if (hideSheet) return hideRoots.length;
      hideSheet = new CSSStyleSheet();
      hideSheet.replaceSync('*,*::before,*::after{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;caret-color:transparent!important;'
        + 'text-decoration-color:transparent!important}text,tspan{fill:transparent!important;stroke:none!important}');
      hideRoots = [document];
      rig.walk((el) => { if (el.shadowRoot) hideRoots.push(el.shadowRoot); return true; }, document.documentElement, { standins: true });
      for (const r of hideRoots) r.adoptedStyleSheets = [...r.adoptedStyleSheets, hideSheet];
      return hideRoots.length;
    }
    if (!hideSheet) return 0;
    for (const r of hideRoots) r.adoptedStyleSheets = r.adoptedStyleSheets.filter((s) => s !== hideSheet);
    const n = hideRoots.length; hideSheet = null; hideRoots = [];
    return n;
  };
  /** Decode the PNG of the page with the text hidden and report the backdrop under every item (95th and 5th percentile luminance pixels). */
  P.sampleBackdrops = async function (b64, items, dpr) {
    const bin = atob(b64); const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const bmp = await createImageBitmap(new Blob([bytes], { type: 'image/png' }));
    const cv = new OffscreenCanvas(bmp.width, bmp.height);
    const c = cv.getContext('2d', { willReadFrequently: true });
    c.drawImage(bmp, 0, 0);
    const lum = (r, g, b) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
    const out = [];
    for (const it of items) {
      const x = Math.max(0, Math.floor(it.x * dpr)), y = Math.max(0, Math.floor(it.y * dpr));
      const w = Math.min(bmp.width - x, Math.max(1, Math.ceil(it.w * dpr))), h = Math.min(bmp.height - y, Math.max(1, Math.ceil(it.h * dpr)));
      if (w < 1 || h < 1) { out.push(null); continue; }
      const d = c.getImageData(x, y, w, h).data;
      const stride = Math.max(1, Math.floor((w * h) / 4000));
      const px = [];
      for (let i = 0; i < w * h; i += stride) px.push({ l: lum(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]), c: [d[i * 4], d[i * 4 + 1], d[i * 4 + 2]] });
      px.sort((a, b) => a.l - b.l);
      const at = (q) => px[Math.min(px.length - 1, Math.max(0, Math.floor(q * (px.length - 1))))];
      out.push({ p95: at(0.95).c, p05: at(0.05).c, med: at(0.5).c, n: px.length });
    }
    bmp.close();
    return out;
  };

  // -------------------------------------------------------------- 6 motion and perf
  P.animations = function () {
    const roots = [document];
    rig.walk((el) => { if (el.shadowRoot) roots.push(el.shadowRoot); return true; }, document.documentElement, { standins: true });
    const seen = new Set(), rows = [];
    for (const r of roots) {
      let list = [];
      try { list = r.getAnimations ? r.getAnimations() : []; } catch (e) { list = []; }
      for (const a of list) {
        if (seen.has(a)) continue;
        seen.add(a);
        let it = 1, name = '', target = '';
        try { it = a.effect.getComputedTiming().iterations; } catch (e) { /* no timing */ }
        name = a.animationName || a.transitionProperty || a.constructor.name;
        try { target = a.effect && a.effect.target ? pathOf(a.effect.target) : ''; } catch (e) { target = ''; }
        const standin = a.effect && a.effect.target && composedClosest(a.effect.target, '[data-rig-standin]');
        if (standin) continue;
        rows.push({ name: String(name), target, infinite: it === Infinity, playState: a.playState, kind: a.constructor.name });
      }
    }
    return { checked: rows.length, rows };
  };
  P.glass = function (sel) {
    const rows = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (el.matches && el.matches(sel)) {
        const cs = getComputedStyle(el);
        const solid = cs.getPropertyValue('--ecco-dock-solid').trim();
        rows.push({ path: pathOf(el), cls: String(el.getAttribute('class') || ''), backdrop: cs.backdropFilter || cs.webkitBackdropFilter || 'none', bg: cs.backgroundColor, bgImage: cs.backgroundImage.slice(0, 80), solid, solidRgb: solid ? parseColor(solid).slice(0, 3) : null, bgRgb: parseColor(cs.backgroundColor) });
      }
      return true;
    });
    return { checked: rows.length, rows };
  };

  // -------------------------------------------------------------- 7 theme
  P.surfaces = function () {
    const rows = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (el.hasAttribute && el.hasAttribute('data-ecco-theme')) {
        const cs = getComputedStyle(el);
        rows.push({ path: pathOf(el), theme: el.getAttribute('data-ecco-theme'), surface: el.getAttribute('data-surface') || el.getAttribute('data-ecco-surface') || (el.matches('.ecco-shell,.ecco-scene,.ecco-dock') ? 'scene' : 'flat'), bg: cs.backgroundColor, color: cs.color });
      }
      return true;
    });
    return { checked: rows.length, rows, haDark: !!(rig.hass && rig.hass.themes && rig.hass.themes.darkMode) };
  };

  // -------------------------------------------------------------- 8 geometry
  P.geometry = function () {
    const q = (sel) => { const out = []; rig.walk((el) => { if (el.matches && el.matches(sel)) out.push(el); return true; }); return out; };
    const shells = q('.ecco-shell, ecco-scene-shell');
    const shell = shells[0] || null;
    const stage = q('.ecco-scene')[0] || null;
    const lipEl = q('.ecco-lip')[0] || null;
    const lipVar = shell ? parseFloat(getComputedStyle(shell).getPropertyValue('--ecco-lip')) : NaN;
    return {
      shellWidth: shell ? r2(shell.getBoundingClientRect().width) : null,
      stage: stage ? box(stage.getBoundingClientRect()) : null,
      lipVar: Number.isFinite(lipVar) ? lipVar : null,
      lipBand: lipEl ? box(lipEl.getBoundingClientRect()) : null,
      docks: q('.ecco-dock').map((e) => ({ path: pathOf(e), r: box(e.getBoundingClientRect()) })),
      pins: q('.ecco-pin').map((e) => ({ path: pathOf(e), r: box(e.getBoundingClientRect()), label: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30) })),
      chips: q('.ecco-title-chip').map((e) => ({ path: pathOf(e), r: box(e.getBoundingClientRect()) })),
      shells: shells.length,
      crops: shells.map((s) => s.getAttribute('crop') || s.getAttribute('data-crop') || (s._config && s._config.crop) || null),
    };
  };

  // -------------------------------------------------------------- 9 F4
  P.f4 = function () {
    const buttons = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (el.matches && el.matches('button, [role="button"], input[type="button"], input[type="submit"]')) {
        const cs = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        buttons.push({ el, path: pathOf(el), name: accName(el), disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true', h: r2(r.height), w: r2(r.width), shown: cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 });
      }
      return true;
    });
    const f4 = buttons.filter((b) => /^stop grid charging$/i.test(b.name) && b.shown);
    const rows = f4.map((b) => {
      const region = composedClosest(b.el, '.ecco-emergency, [data-part="f4"], .f4');
      let beside = [];
      if (region) {
        const inner = [];
        const scan = (n) => { for (const c of n.children || []) { if (c.matches && c.matches('button, [role="button"], a[href]') && c !== b.el) inner.push(accName(c)); scan(c); if (c.shadowRoot) scan(c.shadowRoot); } };
        scan(region);
        beside = inner;
      }
      return { path: b.path, name: b.name, disabled: b.disabled, h: b.h, w: b.w, region: region ? pathOf(region) : null, beside };
    });
    return { buttonCount: buttons.length, f4: rows, stripPresent: (function () { let f = false; rig.walk((el) => { if (el.tagName && /ECCO-STATUS-STRIP-CARD$/.test(el.tagName)) f = true; return true; }); return f; })() };
  };

  // -------------------------------------------------------------- 10 scroll budget
  P.scroll = function () {
    const d = document.documentElement;
    const v = document.querySelector('.rig-view');      // the view container of the stand-in (the app bar is not part of the budget)
    return { scrollHeight: d.scrollHeight, viewHeight: v ? Math.round(v.getBoundingClientRect().height) : null, scrollWidth: d.scrollWidth, innerWidth: window.innerWidth, innerHeight: window.innerHeight };
  };

  // -------------------------------------------------------------- 11 hosting (F1) and backdrop roots
  const ROOT_PROPS = /filter|opacity|transform|mask|clip-path|mix-blend/;
  P.backdropRoots = function (dockSel) {
    const out = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (el.matches && el.matches(dockSel)) {
        const cs0 = getComputedStyle(el);
        const bad = [];
        for (let n = composedParent(el); n && n !== document.documentElement; n = composedParent(n)) {
          const cs = getComputedStyle(n);
          const why = [];
          if (cs.filter && cs.filter !== 'none') why.push('filter');
          if (parseFloat(cs.opacity) < 1) why.push('opacity');
          if (cs.maskImage && cs.maskImage !== 'none') why.push('mask');
          if (cs.clipPath && cs.clipPath !== 'none') why.push('clip-path');
          if (cs.mixBlendMode && cs.mixBlendMode !== 'normal') why.push('mix-blend-mode');
          if (cs.willChange && ROOT_PROPS.test(cs.willChange)) why.push('will-change:' + cs.willChange);
          if (cs.backdropFilter && cs.backdropFilter !== 'none') why.push('backdrop-filter');
          if (why.length) bad.push({ path: pathOf(n), why });
        }
        out.push({ dock: pathOf(el), backdrop: cs0.backdropFilter || cs0.webkitBackdropFilter || 'none', roots: bad });
      }
      return true;
    });
    return { checked: out.length, rows: out };
  };
  P.hostingBegin = function (cfg) {
    const find = (sel) => { let hit = null; rig.walk((el) => { if (!hit && el.matches && el.matches(sel)) hit = el; return !hit; }); return hit; };
    const shell = find(cfg.shell);
    if (!shell) return { ok: false, why: 'shell not found: ' + cfg.shell };
    const plate = find(cfg.plate);
    const child = find(cfg.child);
    if (!plate) return { ok: false, why: 'plate not found: ' + cfg.plate };
    if (!child) return { ok: false, why: 'child not found: ' + cfg.child };
    const state = { shell, plate, child, figureSel: cfg.figure, mut: 0, setConfigCalls: 0, renderCount0: typeof shell.renderCount === 'number' ? shell.renderCount : null };
    if (typeof child.setConfig === 'function') { const orig = child.setConfig; child.setConfig = function () { state.setConfigCalls++; return orig.apply(this, arguments); }; }
    const obs = new MutationObserver((list) => { for (const m of list) if (!child.contains(m.target) && !(child.shadowRoot && child.shadowRoot.contains(m.target))) state.mut++; });
    const root = shell.shadowRoot || shell;
    obs.observe(root, { subtree: true, childList: true, attributes: true, characterData: true });
    state.obs = obs;
    window.__hostingState = state;
    const fig = figureText(child, cfg.figure);
    return { ok: true, figure: fig };
  };
  function figureText(child, sel) {
    const root = child.shadowRoot || child;
    const el = sel ? root.querySelector(sel) : null;
    return el ? (el.textContent || '').replace(/\s+/g, ' ').trim() : null;
  }
  /** F1-1: every dock of the shell holds a live element of its configured tag; no placeholder; no Home Assistant error card anywhere below the shell. */
  P.hostingStructure = function (cfg) {
    let shell = null;
    rig.walk((el) => { if (!shell && el.matches && el.matches(cfg.shell)) shell = el; return !shell; });
    if (!shell) return { ok: false, why: 'shell not found: ' + cfg.shell };
    const sr = shell.shadowRoot || shell;
    const docks = Array.from(sr.querySelectorAll(cfg.dockAttr || '[data-dock]')).map((d) => ({ tag: d.firstElementChild ? d.firstElementChild.localName : null }));
    const placeholders = sr.querySelectorAll(cfg.placeholderAttr || '[data-placeholder]').length;
    let errors = 0;
    const scan = (root) => { for (const e of root.querySelectorAll('*')) { if (e.localName === 'hui-error-card') errors++; if (e.shadowRoot) scan(e.shadowRoot); } };
    scan(sr);
    return { ok: true, docks, placeholders, errors };
  };
  P.hostingEnd = function () {
    const s = window.__hostingState;
    if (!s) return { ok: false, why: 'hostingBegin was not called' };
    const recs = s.obs.takeRecords();
    for (const m of recs) if (!s.child.contains(m.target) && !(s.child.shadowRoot && s.child.shadowRoot.contains(m.target))) s.mut++;
    s.obs.disconnect();
    return { ok: true, figure: figureText(s.child, s.figureSel), shellMutations: s.mut, plateSame: s.plate.isConnected, plateConnected: s.plate.isConnected, setConfigCalls: s.setConfigCalls,
      renderCount0: s.renderCount0, renderCount1: typeof s.shell.renderCount === 'number' ? s.shell.renderCount : null, childHassNewest: s.child.hass === undefined ? null : s.child.hass === rig.hass };
  };

  // -------------------------------------------------------------- 12 accessibility basics
  P.a11y = function () {
    const strips = [], controls = [], gauges = [], tabindex = [], titleOnly = [];
    rig.walk((el) => {
      if (SKIP_TAGS.has(el.tagName)) return false;
      if (el.matches) {
        // UI3: a card root that carries its own data-level (the Recovery panel's clear, hold, fault) is a card, not a status strip: only the strip itself and the legacy bare [data-level] are judged
        if (el.matches('.ecco-strip, [data-level]:not(.ecco-card)')) {
          const role = el.getAttribute('role') || (el.querySelector('[role="status"],[role="alert"]') ? (el.querySelector('[role="alert"]') ? 'alert' : 'status') : null);
          strips.push({ path: pathOf(el), level: el.getAttribute('data-level') || (el.classList.contains('ecco-strip--loud') ? 'critical' : 'ok'), role, loud: el.classList.contains('ecco-strip--loud') });
        }
        if (el.matches('button, a[href], input:not([type="hidden"]), select, textarea, [role="button"], summary')) {
          const cs = getComputedStyle(el);
          if (cs.display !== 'none' && cs.visibility !== 'hidden') controls.push({ path: pathOf(el), tag: el.tagName.toLowerCase(), name: accName(el) });
        }
        if (el.matches('.ecco-ring, .ecco-gauge, [role="img"], [role="meter"], [role="progressbar"]')) {
          gauges.push({ path: pathOf(el), label: (el.getAttribute('aria-label') || '').trim(), role: el.getAttribute('role') || '' });
        }
        const ti = el.getAttribute('tabindex');
        if (ti !== null && parseInt(ti, 10) > 0) tabindex.push({ path: pathOf(el), tabindex: ti });
        if (el.hasAttribute('title') && !accName(el)) titleOnly.push({ path: pathOf(el), title: el.getAttribute('title').slice(0, 60) });
      }
      return true;
    });
    return { strips, controls, gauges, tabindex, titleOnly };
  };
  /** The element that has the keyboard focus (through shadow roots): its outline, for the focus ring check. */
  P.focused = function () {
    let a = document.activeElement;
    while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
    if (!a || a === document.body) return null;
    const cs = getComputedStyle(a);
    const r = a.getBoundingClientRect();
    return { path: pathOf(a), name: accName(a).slice(0, 40), outlineWidth: parseFloat(cs.outlineWidth) || 0, outlineStyle: cs.outlineStyle, outlineColor: cs.outlineColor, boxShadow: cs.boxShadow.slice(0, 80), focusVisible: a.matches(':focus-visible'), y: r2(r.top + window.scrollY), x: r2(r.left + window.scrollX) };
  };

  // -------------------------------------------------------------- 13 identity (the checkable parts of 1.4)
  P.identity = function () {
    const count = (sel) => { let n = 0; rig.walk((el) => { if (el.matches && el.matches(sel)) n++; return true; }); return n; };
    const shells = [];
    // UI5 (lane B): the focus view the shell was given (data-focus on its inner shell element, else its configuration); 'none' when the page names none
    const focusOf = (el) => { const inner = el.shadowRoot && el.shadowRoot.querySelector('[data-focus]'); return (inner && inner.getAttribute('data-focus')) || el.getAttribute('data-focus') || (el._config && el._config.focus) || null; };
    rig.walk((el) => { if (el.matches && el.matches('ecco-scene-shell')) shells.push({ crop: el.getAttribute('crop') || (el._config && el._config.crop) || null, focus: focusOf(el) }); return true; });
    const closedDetails = [];
    rig.walk((el) => { if (el.tagName === 'DETAILS' && !el.open) closedDetails.push({ path: pathOf(el), text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 200) }); return true; });
    return { shells, titleChips: count('.ecco-title-chip'), orbs: count('.ecco-orb'), closedDetails, stopped: count('[data-stopped]') };
  };

  window.__probes = P;
})();
