/*
 * ECCO Fold card: one folded group of READ-ONLY display tiles under a visible heading (UI4, dashboard phone-height lane).
 *
 * The Production dashboard keeps a few older display tiles (tariff tiles, the electrical detail, the daily totals). They are useful, but on a
 * phone they are about a thousand pixels of scrolling that nobody needs on every visit. This card hosts them (the same cards, unchanged) behind
 * ONE heading that says what is inside and how many tiles there are. A tap opens them; a second tap closes them.
 *
 * What it will fold, and what it never folds:
 *   - It folds a tile only when the tile is a plain display: type heading, markdown, custom:apexcharts-card or custom:button-card, with no
 *     template (a template could add a control the card cannot see), no action other than "none" or "more-info" anywhere in its
 *     configuration (a button-card must say so explicitly: its default tap is a toggle), no service, navigation or confirmation key, and no
 *     script text that calls a service, the API or the network, and no entity whose id carries a health, alarm, fault, warning, latch or alert
 *     state (H-02: the name patterns of HEALTH_DOMAINS and HEALTH_NAME_PARTS, read in every text and key of the tile). Any other tile is NEVER
 *     folded: it is drawn above the heading, always open, whatever the configuration asked for. So a control, a guarded action, STOP GRID
 *     CHARGING, a recovery state or an alert cannot be hidden by this card, even by a mistake in a dashboard. An entity with an unusual name that
 *     none of the patterns knows is not caught: the generated dashboards are held to the same list by their own test.
 *   - Nothing is deleted: the tiles are created on the first opening (so they draw at their real width), kept alive afterwards and only
 *     hidden when the fold is closed. Every entity and card stays configured and reachable with one tap.
 *
 * Open or closed: "auto" (the default) starts closed and starts open on a wide screen (the card is 1600 px wide or more, the design package's
 * wall width); "closed" and "open" fix the start. A person's own tap wins for as long as the page view lives. The choice is kept in this element
 * only: no storage, no cookie, no entity, no helper, no service call.
 *
 * A tile's `visibility` of the kind `screen` (a media query) is honoured here, because a hosted card does not get Home Assistant's own card
 * wrapper (the wide-screen and narrow-screen variants of one tile must not both show). Any other kind of condition is not evaluated and the
 * tile shows (an unknown condition never hides a tile). The count in the heading is the number of tiles that are visible now.
 *
 * One dependency-free ES module: no build step, no npm packages, no network, no CDN, no web fonts, no images. Home Assistant loads it as a
 * JavaScript module resource; the node tests in ./test import the same file, so the pure core is EXPORTED. Its one import-time side effect
 * registers the custom element (guarded) and the picker entry. It reads no entity, calls no service and never touches hass except to hand it
 * to the tiles it hosts. No entity id is spelled in this file.
 *
 * Layout: 1 constants; 2 configuration; 3 what may be folded; 4 visibility and state; 5 stylesheet and markup; 6 the custom element.
 */

// ===========================================================================
// 1. constants
// ===========================================================================
export const TAG = 'ecco-fold-card';
export const VERSION = '0.1.0';
/** The width from which an "auto" fold starts open: the design package's wall width (WALL_MIN_WIDTH). */
export const WIDE_OPEN_FROM = 1600;
/** The card types a fold may hold. Everything else is drawn open above the heading. */
export const FOLDABLE_TYPES = Object.freeze(['heading', 'markdown', 'custom:apexcharts-card', 'custom:button-card']);
/** The only tap, hold or double-tap actions a folded tile may carry. */
export const SAFE_ACTIONS = Object.freeze(['none', 'more-info']);
export const REGISTER_WAIT_MS = 3000;
/** Home Assistant's own card wrapper applies these; a hosted card does not get the wrapper, and a strict card refuses a key it does not know. They are not forwarded. */
export const WRAPPER_OPTIONS = Object.freeze(['visibility', 'grid_options', 'layout_options', 'view_layout']);

const KNOWN_KEYS = Object.freeze(['type', 'title', 'contents', 'cards', 'default', 'open_from', 'theme', 'grid_options', 'layout_options', 'view_layout', 'visibility', 'card_mod']);
const MODES = Object.freeze(['auto', 'closed', 'open']);

export const WORDS = Object.freeze({
  show: 'Show',
  hide: 'Hide',
  tileOne: '1 tile',
  tileMany: '{n} tiles',
  notInstalled: 'This tile could not be shown: its card is not installed.',
  notBuilt: 'This tile could not be shown: its card did not accept its configuration.',
});

// ===========================================================================
// 2. configuration
// ===========================================================================
const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isPlainText = (s) => typeof s === 'string' && /^[\x20-\x7e]+$/.test(s);

/** Validates a configuration. Never throws; returns { ok, errors, config }. */
export function validateConfig(cfg) {
  const errors = [];
  if (!isObj(cfg)) return { ok: false, errors: ['The card needs a configuration.'], config: null };
  for (const k of Object.keys(cfg)) if (!KNOWN_KEYS.includes(k)) errors.push(`${k} is not a known option.`);
  const title = cfg.title;
  if (typeof title !== 'string' || !title.trim()) errors.push('title is required: the heading that says what is inside.');
  else if (!isPlainText(title) || title.length > 80) errors.push('title must be plain text of at most 80 characters.');
  const contents = cfg.contents;
  if (contents !== undefined && (!isPlainText(contents) || contents.length > 200)) errors.push('contents must be plain text of at most 200 characters.');
  const mode = cfg.default === undefined ? 'auto' : cfg.default;
  if (!MODES.includes(mode)) errors.push('default must be auto, closed or open.');
  const openFrom = cfg.open_from === undefined ? WIDE_OPEN_FROM : cfg.open_from;
  if (typeof openFrom !== 'number' || !Number.isFinite(openFrom) || openFrom < 320 || openFrom > 4000) errors.push('open_from must be a width in pixels between 320 and 4000.');
  const theme = cfg.theme === undefined ? 'auto' : cfg.theme;
  if (!['auto', 'light', 'dark'].includes(theme)) errors.push('theme must be auto, light or dark.');
  if (!Array.isArray(cfg.cards) || cfg.cards.length === 0) errors.push('cards must list at least one card.');
  else cfg.cards.forEach((c, i) => { if (!isObj(c) || typeof c.type !== 'string' || !c.type) errors.push(`cards[${i}] needs a type.`); });
  if (errors.length) return { ok: false, errors, config: null };
  return { ok: true, errors: [], config: { title: title.trim(), contents: contents ? contents.trim() : '', cards: cfg.cards, mode, openFrom, theme } };
}

// ===========================================================================
// 3. what may be folded
// ===========================================================================
const UNSAFE_TEXT = /callService|call-service|perform-action|perform_action|\bhass\s*\.\s*call|callApi|fetch\s*\(|XMLHttpRequest|navigate\s*\(|window\s*\.\s*open|location\s*\.|localStorage|sessionStorage|toggle/i;
const CONTROL_KEYS = Object.freeze(['perform_action', 'service', 'service_data', 'call-service', 'navigation_path', 'url_path', 'confirmation', 'template']);

/**
 * VD-02 (review of 15 Dec 2026). The guard looked only at the top-level type and action keys, so a folded button-card that EMBEDS a card (custom_fields.<name>.card holding an
 * entities card or a tile card with the STOP button) or opens the more-info dialog of a button, switch or script entity hid a control. Two rules close it:
 *  - A card or badge nested ANYWHERE inside a tile (an object under a card slot key, or any nested object whose type is a custom card or a Home Assistant card) must itself be
 *    a foldable type, and a nested button-card must say tap_action none or more-info: the same rule as the tile's own, applied again at every depth.
 *  - more-info is a read only for an entity that has nothing to operate. The dialog of a button, switch, script, input helper, number, select, light, lock and so on carries
 *    the control, so a more-info action is accepted only when the entity it opens (its own `entity`, else the entity of the card or badge that holds the action) is of a
 *    read-only kind, and a more-info on an entity this guard cannot read is refused (it fails closed). A more-info with no entity opens nothing.
 */
/** Where a card or a badge can sit inside another card's configuration (a nested object with a type under one of these keys is a card). */
const CARD_SLOTS = Object.freeze(['card', 'cards', 'badges', 'elements', 'entities', 'header', 'footer']);
/**
 * The ApexCharts option blocks: their objects carry a `type` of their own (line, area, column ...), which is a series kind and not a card. H-01 (independent review of 16 Dec 2026): the
 * exemption belongs to a card whose type is custom:apexcharts-card and to nothing else. It used to be keyed on the option NAME anywhere in a tile, so a button-card custom field called
 * series, yaxis, apex_config or all_series_config could embed an entities card or the STOP button and still be folded.
 */
const APEX_OPTION_KEYS = Object.freeze(['series', 'all_series_config', 'apex_config', 'yaxis']);
const APEX_CARD_TYPE = 'custom:apexcharts-card';
/** Home Assistant's own card types: an object that carries one of them as its `type` is a card wherever it sits. (ApexCharts series types such as line or area are not in the list.) */
const HA_CARD_TYPES = Object.freeze(['alarm-panel', 'area', 'button', 'calendar', 'conditional', 'distribution', 'entities', 'entity', 'entity-filter', 'gauge', 'glance', 'grid',
  'heading', 'history-graph', 'horizontal-stack', 'humidifier', 'iframe', 'light', 'logbook', 'map', 'markdown', 'media-control', 'picture', 'picture-elements', 'picture-entity',
  'picture-glance', 'plant-status', 'sensor', 'shopping-list', 'statistic', 'statistics-graph', 'thermostat', 'tile', 'todo-list', 'vertical-stack', 'weather-forecast', 'clock',
  'simple-entity', 'section', 'call-service', 'perform-action', 'button-row', 'attribute', 'buttons', 'divider', 'weblink', 'select', 'toggle']);
/** The entity kinds whose more-info dialog is a display only. Everything else (button, switch, script, input helpers, number, select, light, lock, cover, ...) can carry a control. */
const READ_ONLY_DOMAINS = Object.freeze(['sensor', 'binary_sensor', 'weather', 'sun', 'person', 'zone', 'device_tracker', 'calendar', 'event', 'image', 'proximity', 'air_quality', 'geo_location']);
const ENTITY_ID = /^[a-z0-9_]+\.[a-z0-9_]+$/;

/**
 * H-02 (independent review of 16 Dec 2026): the entity ids that carry a health, alarm, fault, warning, latch or alert state. The README and this header said the card refuses such a tile by
 * itself; only the build-time test of the generated dashboards did, so a tile added in the Home Assistant interface could fold one. The same two lists are spelled in the dashboard test
 * (home-assistant/tests/test_ecco_product_dashboards.py, HEALTH_DOMAINS and HEALTH_NAME_PARTS) and a test there compares them with these, name for name and in order: change them together.
 * An id is health when its domain is in HEALTH_DOMAINS and its object id contains one of HEALTH_NAME_PARTS.
 */
export const HEALTH_DOMAINS = Object.freeze(['binary_sensor', 'sensor', 'input_boolean', 'input_text', 'switch', 'event', 'update']);
export const HEALTH_NAME_PARTS = Object.freeze(['inverter_system_state', 'inverter_warning', 'inverter_fault', 'alarm', 'fault', 'warning', 'alert', 'health', 'latch', 'recovery',
  'rtc_stall', 'ntp_synced', 'telemetry_online', 'configuration_online', 'read_failures', 'grid_connected', 'deadman', 'supervision', 'stop_owed', 'problem', 'error']);
const HEALTH_ID = new RegExp(`\\b(?:${HEALTH_DOMAINS.join('|')})\\.[a-z0-9_]*(?:${HEALTH_NAME_PARTS.join('|')})[a-z0-9_]*`);   // not global: exec keeps no state

/** The first health entity id named anywhere in a text (a configuration value, a key, a script or a template), or null. Text that is not a string names nothing. */
export function healthEntityIn(text) {
  if (typeof text !== 'string') return null;
  const m = HEALTH_ID.exec(text);
  return m ? m[0] : null;
}

/** True when the more-info dialog of this entity id is a display only. An id this guard cannot read is not. */
export function moreInfoReadOnly(entityId) {
  return typeof entityId === 'string' && ENTITY_ID.test(entityId) && READ_ONLY_DOMAINS.includes(entityId.split('.')[0]);
}

/** The reasons a tile may not be folded, from the tile's own configuration. Empty means it is a plain display. */
export function foldBlockers(cfg) {
  const why = [];
  if (!isObj(cfg) || typeof cfg.type !== 'string') return ['it is not a card configuration'];
  if (!FOLDABLE_TYPES.includes(cfg.type)) why.push(`${cfg.type} is not a display type that may be folded`);
  const tapRule = (card, where) => {
    const t = card.tap_action;
    if (!isObj(t) || !SAFE_ACTIONS.includes(t.action)) why.push(`${where}a button-card must say tap_action none or more-info (its default tap is a toggle)`);
  };
  if (cfg.type === 'custom:button-card') tapRule(cfg, '');
  // a nested object is a card (or a badge) when it sits in a card slot, or carries a custom card type or one of Home Assistant's own card types
  const isNestedCard = (v, slot) => isObj(v) && typeof v.type === 'string' && (slot || v.type.startsWith('custom:') || HA_CARD_TYPES.includes(v.type));
  const nested = (v, here) => {
    if (!FOLDABLE_TYPES.includes(v.type)) why.push(`${here} is a nested ${v.type} card, which is not a display type that may be folded`);
    if (v.type === 'custom:button-card') tapRule(v, `${here}: `);
  };
  const healthRule = (here, text) => {
    const id = healthEntityIn(text);
    if (id) why.push(`${here} names ${id}, an entity that carries a health, alarm, fault, warning, latch or alert state, which is never folded`);
  };
  // walk(value, path, entity of the nearest card or badge above, sits in a card slot, type of the nearest enclosing card, inside an ApexCharts option block of an ApexCharts card)
  (function walk(v, path, entity, slot, host, apex) {
    if (typeof v === 'string') {
      if (UNSAFE_TEXT.test(v)) why.push(`${path} holds script text that could act`);
      healthRule(path, v);
    } else if (Array.isArray(v)) {
      v.forEach((x, i) => walk(x, `${path}[${i}]`, entity, slot, host, apex));
    } else if (isObj(v)) {
      const own = v.entity !== undefined ? v.entity : entity;
      // H-01: the card that encloses everything below this object (the top level is the tile itself; a nested object is a card when it sits in a slot or carries a card type)
      const me = typeof v.type === 'string' && (path === '' || (!apex && isNestedCard(v, slot))) ? v.type : host;
      for (const [k, x] of Object.entries(v)) {
        const here = path ? `${path}.${k}` : k;
        healthRule(here, k);
        if (CONTROL_KEYS.includes(k)) why.push(`${here} is a control option`);
        else if (k === 'action' || /(^|_)action$/.test(k)) {
          if (k === 'action') { if (typeof x !== 'string' || !SAFE_ACTIONS.includes(x)) why.push(`${here} is an action other than none or more-info`); }
          else if (!isObj(x)) why.push(`${here} is not a recognised action`);
          else {
            if (x.action === 'more-info') {
              const target = x.entity !== undefined ? x.entity : own;
              if (target !== undefined && !moreInfoReadOnly(target)) why.push(`${here} opens the more-info dialog of an entity that can carry a control (${typeof target === 'string' ? target : 'unreadable'})`);
            }
            walk(x, here, own, false, me, apex);
          }
        } else walk(x, here, own, CARD_SLOTS.includes(k), me, apex || (me === APEX_CARD_TYPE && APEX_OPTION_KEYS.includes(k)));
      }
      if (path && !apex && isNestedCard(v, slot)) nested(v, path);
    }
  })(cfg, '', undefined, false, cfg.type, false);
  return why;
}

/** { foldable, reasons } for one tile. */
export function foldability(cfg) {
  const reasons = foldBlockers(cfg);
  return { foldable: reasons.length === 0, reasons };
}

/** Splits the configured tiles into the ones that may fold and the ones that stay open above the heading (order kept inside each group). */
export function partition(cards) {
  const folded = [];
  const kept = [];
  cards.forEach((c, i) => {
    const f = foldability(c);
    (f.foldable ? folded : kept).push({ index: i, cfg: c, reasons: f.reasons });
  });
  return { folded, kept };
}

/** The tile's configuration as it is handed to the card helper: without the options of Home Assistant's own wrapper. */
export function childConfig(cfg) {
  const own = { ...cfg };
  for (const k of WRAPPER_OPTIONS) delete own[k];
  return own;
}

// ===========================================================================
// 4. visibility and state
// ===========================================================================
/** The media queries of the `screen` conditions of a tile (the only condition kind this card evaluates). */
export function screenQueries(cfg) {
  const v = cfg && cfg.visibility;
  if (!Array.isArray(v)) return [];
  return v.filter((c) => isObj(c) && c.condition === 'screen' && typeof c.media_query === 'string' && c.media_query.trim()).map((c) => c.media_query);
}

/** True when every `screen` condition of the tile matches. No condition, or one of another kind, never hides a tile. `matches(query)` is the environment's matchMedia. */
export function isVisible(cfg, matches) {
  for (const q of screenQueries(cfg)) {
    let ok = true;
    try { ok = matches(q) !== false; } catch { ok = true; }
    if (!ok) return false;
  }
  return true;
}

/** Whether an automatic fold starts open at this width. */
export function defaultOpen(mode, widthPx, openFrom = WIDE_OPEN_FROM) {
  if (mode === 'open') return true;
  if (mode === 'closed') return false;
  return typeof widthPx === 'number' && Number.isFinite(widthPx) && widthPx >= openFrom;
}

/** The person's own choice (true, false, or null for none yet) wins over the default. */
export function resolveOpen(userChoice, mode, widthPx, openFrom = WIDE_OPEN_FROM) {
  return userChoice === true || userChoice === false ? userChoice : defaultOpen(mode, widthPx, openFrom);
}

export function countText(n) {
  return n === 1 ? WORDS.tileOne : WORDS.tileMany.replace('{n}', String(n));
}

// ===========================================================================
// 5. stylesheet and markup
// ===========================================================================
// <ecco-design:begin parts=tokens const=DESIGN_CSS>
// Generated by frontend/ecco-design/tools/sync_design.mjs (tokens=5679b3d1c92d). Do not edit by hand.
const DESIGN_CSS = String.raw`:host,
:root {
  --ecco-s-1: 4px;
  --ecco-s-2: 8px;
  --ecco-s-3: 12px;
  --ecco-s-4: 16px;
  --ecco-s-5: 20px;
  --ecco-s-6: 24px;
  --ecco-s-8: 32px;
  --ecco-s-10: 40px;
  --ecco-s-12: 48px;
  --ecco-r-card: var(--ecco-theme-radius-card, 24px);
  --ecco-r-panel: 20px;
  --ecco-r-sub: 16px;
  --ecco-r-tile: 14px;
  --ecco-r-field: 12px;
  --ecco-r-bar: 6px;
  --ecco-r-chip: 999px;
  --ecco-tap: 44px;
  --ecco-tap-lg: 56px;
  --ecco-icon: 22px;
  --ecco-icon-sm: 16px;
  --ecco-icon-lg: 28px;
  --ecco-badge: 36px;
  --ecco-stroke: 1.9;
  --ecco-font: var(--ecco-theme-font, var(--ha-font-family-body, var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif)));
  --ecco-font-mono: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, "Liberation Mono", monospace;
  --ecco-fs-eyebrow: 11px;
  --ecco-fs-caption: 12px;
  --ecco-fs-sm: 13px;
  --ecco-fs-base: 14px;
  --ecco-fs-md: 16px;
  --ecco-fs-lg: 19px;
  --ecco-fs-xl: 24px;
  --ecco-fs-2xl: 32px;
  --ecco-fs-display: clamp(40px, 7cqi + 16px, 68px);
  --ecco-fw-body: 500;
  --ecco-fw-label: 600;
  --ecco-fw-strong: 700;
  --ecco-fw-num: 800;
  --ecco-fw-brand: 900;
  --ecco-ls-tight: -0.02em;
  --ecco-ls-num: -0.01em;
  --ecco-ls-eyebrow: 0.08em;
  --ecco-ls-wordmark: 0.34em;
  --ecco-lh-tight: 1.1;
  --ecco-lh-snug: 1.25;
  --ecco-lh-body: 1.4;
  --ecco-lh-loose: 1.55;
  --ecco-dur-fast: 160ms;
  --ecco-dur: 280ms;
  --ecco-dur-slow: 600ms;
  --ecco-dur-fade: 900ms;
  --ecco-breathe: 4.5s;
  --ecco-ease: cubic-bezier(0.2, 0.7, 0.2, 1);
  --ecco-ease-inout: cubic-bezier(0.45, 0, 0.25, 1);
  --ecco-glass-blur: 6px;
}
:host,
:root,
[data-ecco-theme="dark"] {
  color-scheme: dark;
  --ecco-bg-top: #14213a;
  --ecco-bg-mid: #0a1220;
  --ecco-bg-low: #0d1626;
  --ecco-panel: rgba(255, 255, 255, 0.045);
  --ecco-panel-2: rgba(255, 255, 255, 0.07);
  --ecco-tile: rgba(255, 255, 255, 0.035);
  --ecco-border: rgba(255, 255, 255, 0.09);
  --ecco-border-strong: rgba(255, 255, 255, 0.16);
  --ecco-hairline: rgba(255, 255, 255, 0.05);
  --ecco-track: rgba(255, 255, 255, 0.1);
  --ecco-glass: rgba(9, 14, 26, 0.84);
  --ecco-scrim: rgba(3, 7, 16, 0.62);
  --ecco-sheen: rgba(255, 255, 255, 0.07);
  --ecco-text: #e9eefb;
  --ecco-text-2: #9aa7c2;
  --ecco-text-3: #6b7894;
  --ecco-on-solid: #07101d;
  --ecco-focus: #7fe3ff;
  --ecco-shadow-card: 0 18px 50px rgba(0, 0, 0, 0.45);
  --ecco-shadow-raised: 0 8px 24px rgba(0, 0, 0, 0.35);
  --ecco-shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.55);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  --ecco-tint: 22%;
  --ecco-tint-soft: 14%;
  --ecco-line-mix: 45%;
  --ecco-glow-mix: 42%;
  --ecco-solar: #f7c948;
  --ecco-solar-ink: #ffd96b;
  --ecco-battery: #35e08a;
  --ecco-battery-ink: #62eaa6;
  --ecco-house: #22d3ee;
  --ecco-house-ink: #5de2f5;
  --ecco-import: #3ea6ff;
  --ecco-import-ink: #7cc0ff;
  --ecco-export: #f472b6;
  --ecco-export-ink: #f79bc9;
  --ecco-gentle: #b8a4ff;
  --ecco-gentle-ink: #cdbfff;
  --ecco-free: #5eead4;
  --ecco-free-ink: #8ff2e1;
  --ecco-dump: #ff8a3d;
  --ecco-dump-ink: #ffa66b;
  --ecco-accent: var(--ecco-theme-accent, #5aa9ff);
  --ecco-accent-ink: #8cc2ff;
  --ecco-accent-2: #7a6bff;
  --ecco-ok: #35e08a;
  --ecco-ok-ink: #62eaa6;
  --ecco-info: var(--ecco-theme-accent, #5aa9ff);
  --ecco-info-ink: #8cc2ff;
  --ecco-warn: #f5b942;
  --ecco-warn-ink: #ffcf70;
  --ecco-alert: #ff6b6b;
  --ecco-alert-ink: #ff9a9a;
  --ecco-alert-solid: #ff5c6c;
  --ecco-neutral: #8e9bb7;
  --ecco-neutral-ink: #aab6cf;
  --ecco-state-live: #6fdca0;
  --ecco-state-stale: #f2bd5c;
  --ecco-state-unavailable: #ff9d94;
  --ecco-state-unknown: #b4bfce;
  --ecco-state-simulated: #c9b0ff;
  --ecco-state-unverified: #f2bd5c;
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  color-scheme: light;
  --ecco-bg-top: #ffffff;
  --ecco-bg-mid: #edf2fa;
  --ecco-bg-low: #e2eaf5;
  --ecco-panel: rgba(255, 255, 255, 0.78);
  --ecco-panel-2: rgba(255, 255, 255, 0.96);
  --ecco-tile: rgba(255, 255, 255, 0.62);
  --ecco-border: rgba(16, 38, 78, 0.13);
  --ecco-border-strong: rgba(16, 38, 78, 0.26);
  --ecco-hairline: rgba(16, 38, 78, 0.08);
  --ecco-track: rgba(16, 38, 78, 0.1);
  --ecco-glass: rgba(255, 255, 255, 0.9);
  --ecco-scrim: rgba(13, 26, 51, 0.38);
  --ecco-sheen: rgba(255, 255, 255, 0.85);
  --ecco-text: #0d1a33;
  --ecco-text-2: #475877;
  --ecco-text-3: #7a88a6;
  --ecco-on-solid: #ffffff;
  --ecco-focus: #0b57d0;
  --ecco-shadow-card: 0 14px 40px rgba(25, 50, 100, 0.14);
  --ecco-shadow-raised: 0 6px 18px rgba(25, 50, 100, 0.12);
  --ecco-shadow-pop: 0 12px 32px rgba(25, 50, 100, 0.2);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.9);
  --ecco-tint: 14%;
  --ecco-tint-soft: 11%;
  --ecco-line-mix: 55%;
  --ecco-glow-mix: 30%;
  --ecco-solar: #b58000;
  --ecco-solar-ink: #7a5200;
  --ecco-battery: #0f9a53;
  --ecco-battery-ink: #0a7340;
  --ecco-house: #0891b2;
  --ecco-house-ink: #0e6f8a;
  --ecco-import: #2477e0;
  --ecco-import-ink: #1a5fb8;
  --ecco-export: #db2777;
  --ecco-export-ink: #b0195f;
  --ecco-gentle: #7c5cf0;
  --ecco-gentle-ink: #5b3fd0;
  --ecco-free: #0d9488;
  --ecco-free-ink: #0d6b64;
  --ecco-dump: #c2410c;
  --ecco-dump-ink: #9a3412;
  --ecco-accent: var(--ecco-theme-accent, #1a66e6);
  --ecco-accent-ink: #1a5fb8;
  --ecco-accent-2: #5b3fd0;
  --ecco-ok: #0f9a53;
  --ecco-ok-ink: #0a7340;
  --ecco-info: var(--ecco-theme-accent, #1a66e6);
  --ecco-info-ink: #1a5fb8;
  --ecco-warn: #b58000;
  --ecco-warn-ink: #8a4b00;
  --ecco-alert: #d92d3a;
  --ecco-alert-ink: #b3261e;
  --ecco-alert-solid: #d92d3a;
  --ecco-neutral: #5b6c8a;
  --ecco-neutral-ink: #475877;
  --ecco-state-live: #13693b;
  --ecco-state-stale: #8a4b00;
  --ecco-state-unavailable: #a8201a;
  --ecco-state-unknown: #515c6b;
  --ecco-state-simulated: #5b32a8;
  --ecco-state-unverified: #7a4d00;
}
:host,
:root,
[data-ecco-theme] {
  --ecco-solar-soft: color-mix(in srgb, var(--ecco-solar) var(--ecco-tint-soft), transparent);
  --ecco-solar-line: color-mix(in srgb, var(--ecco-solar) var(--ecco-line-mix), transparent);
  --ecco-solar-glow: color-mix(in srgb, var(--ecco-solar) var(--ecco-glow-mix), transparent);
  --ecco-battery-soft: color-mix(in srgb, var(--ecco-battery) var(--ecco-tint-soft), transparent);
  --ecco-battery-line: color-mix(in srgb, var(--ecco-battery) var(--ecco-line-mix), transparent);
  --ecco-battery-glow: color-mix(in srgb, var(--ecco-battery) var(--ecco-glow-mix), transparent);
  --ecco-house-soft: color-mix(in srgb, var(--ecco-house) var(--ecco-tint-soft), transparent);
  --ecco-house-line: color-mix(in srgb, var(--ecco-house) var(--ecco-line-mix), transparent);
  --ecco-house-glow: color-mix(in srgb, var(--ecco-house) var(--ecco-glow-mix), transparent);
  --ecco-import-soft: color-mix(in srgb, var(--ecco-import) var(--ecco-tint-soft), transparent);
  --ecco-import-line: color-mix(in srgb, var(--ecco-import) var(--ecco-line-mix), transparent);
  --ecco-import-glow: color-mix(in srgb, var(--ecco-import) var(--ecco-glow-mix), transparent);
  --ecco-export-soft: color-mix(in srgb, var(--ecco-export) var(--ecco-tint-soft), transparent);
  --ecco-export-line: color-mix(in srgb, var(--ecco-export) var(--ecco-line-mix), transparent);
  --ecco-export-glow: color-mix(in srgb, var(--ecco-export) var(--ecco-glow-mix), transparent);
  --ecco-gentle-soft: color-mix(in srgb, var(--ecco-gentle) var(--ecco-tint-soft), transparent);
  --ecco-gentle-line: color-mix(in srgb, var(--ecco-gentle) var(--ecco-line-mix), transparent);
  --ecco-gentle-glow: color-mix(in srgb, var(--ecco-gentle) var(--ecco-glow-mix), transparent);
  --ecco-free-soft: color-mix(in srgb, var(--ecco-free) var(--ecco-tint-soft), transparent);
  --ecco-free-line: color-mix(in srgb, var(--ecco-free) var(--ecco-line-mix), transparent);
  --ecco-free-glow: color-mix(in srgb, var(--ecco-free) var(--ecco-glow-mix), transparent);
  --ecco-dump-soft: color-mix(in srgb, var(--ecco-dump) var(--ecco-tint-soft), transparent);
  --ecco-dump-line: color-mix(in srgb, var(--ecco-dump) var(--ecco-line-mix), transparent);
  --ecco-dump-glow: color-mix(in srgb, var(--ecco-dump) var(--ecco-glow-mix), transparent);
  --ecco-accent-soft: color-mix(in srgb, var(--ecco-accent) var(--ecco-tint-soft), transparent);
  --ecco-accent-line: color-mix(in srgb, var(--ecco-accent) var(--ecco-line-mix), transparent);
  --ecco-accent-glow: color-mix(in srgb, var(--ecco-accent) var(--ecco-glow-mix), transparent);
  --ecco-ok-soft: color-mix(in srgb, var(--ecco-ok) var(--ecco-tint-soft), transparent);
  --ecco-ok-line: color-mix(in srgb, var(--ecco-ok) var(--ecco-line-mix), transparent);
  --ecco-ok-glow: color-mix(in srgb, var(--ecco-ok) var(--ecco-glow-mix), transparent);
  --ecco-info-soft: color-mix(in srgb, var(--ecco-info) var(--ecco-tint-soft), transparent);
  --ecco-info-line: color-mix(in srgb, var(--ecco-info) var(--ecco-line-mix), transparent);
  --ecco-info-glow: color-mix(in srgb, var(--ecco-info) var(--ecco-glow-mix), transparent);
  --ecco-warn-soft: color-mix(in srgb, var(--ecco-warn) var(--ecco-tint-soft), transparent);
  --ecco-warn-line: color-mix(in srgb, var(--ecco-warn) var(--ecco-line-mix), transparent);
  --ecco-warn-glow: color-mix(in srgb, var(--ecco-warn) var(--ecco-glow-mix), transparent);
  --ecco-alert-soft: color-mix(in srgb, var(--ecco-alert) var(--ecco-tint-soft), transparent);
  --ecco-alert-line: color-mix(in srgb, var(--ecco-alert) var(--ecco-line-mix), transparent);
  --ecco-alert-glow: color-mix(in srgb, var(--ecco-alert) var(--ecco-glow-mix), transparent);
  --ecco-neutral-soft: color-mix(in srgb, var(--ecco-neutral) var(--ecco-tint-soft), transparent);
  --ecco-neutral-line: color-mix(in srgb, var(--ecco-neutral) var(--ecco-line-mix), transparent);
  --ecco-neutral-glow: color-mix(in srgb, var(--ecco-neutral) var(--ecco-glow-mix), transparent);
  --ecco-gradient-accent: linear-gradient(135deg, var(--ecco-accent), var(--ecco-accent-2));
  --ecco-page: radial-gradient(120% 90% at 20% 0%, var(--ecco-bg-top) 0%, var(--ecco-bg-mid) 48%, var(--ecco-bg-low) 100%);
  --ecco-a: var(--ecco-accent);
  --ecco-a-ink: var(--ecco-accent-ink);
  --ecco-a-soft: var(--ecco-accent-soft);
  --ecco-a-line: var(--ecco-accent-line);
  --ecco-a-glow: var(--ecco-accent-glow);
}
:host,
:root,
[data-ecco-theme] {
  --ecco-scene-lamp: 255, 178, 86;
  --ecco-scene-shadow: 5, 10, 22;
  --ecco-scene-bg: #050a14;
  --ecco-lip: 52px;
  --ecco-lip-narrow: 44px;
  --ecco-blur-dock: 16px;
  --ecco-blur-chrome: 46px;
  --ecco-wall-k: 1;
  --ecco-feature-fill: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
}
:host,
:root,
[data-ecco-theme="dark"] {
  --ecco-dock-fill-1: rgba(20, 30, 58, 0.92);
  --ecco-dock-fill-2: rgba(9, 14, 27, 0.90);
  --ecco-dock-solid: #0f1830;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 8%;
  --ecco-dock-border: rgba(255, 255, 255, 0.14);
  --ecco-dock-text-2: #b4c0d8;
  --ecco-pin-fill: rgba(9, 14, 26, 0.84);
  --ecco-chip-glass: rgba(9, 14, 26, 0.74);
  --ecco-strip-fill-1: rgba(26, 38, 70, 0.80);
  --ecco-strip-fill-2: rgba(9, 14, 27, 0.78);
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  --ecco-dock-fill-1: rgba(255, 255, 255, 0.94);
  --ecco-dock-fill-2: rgba(244, 248, 255, 0.92);
  --ecco-dock-solid: #ffffff;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 0%;
  --ecco-dock-border: rgba(16, 38, 78, 0.16);
  --ecco-dock-text-2: #475877;
  --ecco-pin-fill: rgba(255, 255, 255, 0.9);
  --ecco-chip-glass: rgba(255, 255, 255, 0.82);
  --ecco-strip-fill-1: rgba(255, 255, 255, 0.92);
  --ecco-strip-fill-2: rgba(244, 248, 255, 0.9);
}
`;
// <ecco-design:end>

const STYLE = DESIGN_CSS + `
:host{display:block;font-family:var(--ecco-font);color:var(--ecco-text)}
.fold{display:flex;flex-direction:column;gap:var(--ecco-s-2)}
.kept,.body{display:flex;flex-direction:column;gap:var(--ecco-s-2);min-width:0}
.kept:empty{display:none}
.kid{min-width:0}
.kid[hidden],.body[hidden],.head[hidden]{display:none}
.head{margin:0;font:inherit}
.toggle{appearance:none;-webkit-appearance:none;display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"line act" "contents contents";align-items:center;column-gap:var(--ecco-s-3);row-gap:2px;box-sizing:border-box;width:100%;min-height:52px;margin:0;padding:10px 14px;border:1px solid var(--ecco-border-strong);border-radius:var(--ecco-r-sub);background:var(--ecco-panel-2);color:var(--ecco-text);font:inherit;text-align:left;cursor:pointer}
.toggle:focus-visible{outline:3px solid var(--ecco-focus);outline-offset:2px}
.txt{display:contents}
.line{grid-area:line;min-width:0;display:flex;flex-wrap:wrap;align-items:center;gap:var(--ecco-s-2)}
.title{font-size:var(--ecco-fs-base);font-weight:var(--ecco-fw-strong);line-height:var(--ecco-lh-snug);overflow-wrap:anywhere}
.count{flex:none;font-size:var(--ecco-fs-caption);font-weight:var(--ecco-fw-label);line-height:var(--ecco-lh-snug);color:var(--ecco-text);padding:1px 10px;border:1px solid var(--ecco-border);background:var(--ecco-tile);border-radius:var(--ecco-r-chip);white-space:nowrap}
.contents{grid-area:contents;font-size:var(--ecco-fs-caption);line-height:var(--ecco-lh-snug);color:var(--ecco-text-2);overflow-wrap:anywhere}
.act{grid-area:act;display:flex;align-items:center;gap:var(--ecco-s-2)}
.state{font-size:var(--ecco-fs-sm);font-weight:var(--ecco-fw-strong);color:var(--ecco-text)}
.chev{width:22px;height:22px;flex:none;transition:transform var(--ecco-dur) var(--ecco-ease)}
.fold[data-open="true"] .chev{transform:rotate(90deg)}
.miss{margin:0;padding:10px 14px;border:1px dashed var(--ecco-border-strong);border-radius:var(--ecco-r-sub);font-size:var(--ecco-fs-sm);color:var(--ecco-text-2)}
@media (prefers-reduced-motion:reduce){.chev{transition:none}}
:host([data-ecco-motion="off"]) .chev{transition:none}
`;

export const esc = (s) => String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** The static markup of the card: the open parts (kept tiles), the heading button and the (closed) body. The live parts are set afterwards by the element. */
export function renderSkeleton(config) {
  return `<style>${STYLE}</style>`
    + '<section class="fold" data-open="false">'
    + '<div class="kept" data-region="kept"></div>'
    + '<h3 class="head" data-region="head">'
    + '<button type="button" class="toggle" id="toggle" aria-expanded="false" aria-controls="body" data-act="toggle">'
    + `<span class="txt"><span class="line"><span class="title" id="title">${esc(config.title)}</span><span class="count" data-slot="count"></span></span>`
    + (config.contents ? `<span class="contents">${esc(config.contents)}</span>` : '')
    + '</span>'
    + `<span class="act"><span class="state" data-slot="state">${esc(WORDS.show)}</span>`
    + '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path></svg></span>'
    + '</button></h3>'
    + '<div class="body" id="body" role="region" aria-labelledby="title" data-region="body" hidden></div>'
    + '</section>';
}

// ===========================================================================
// 6. the custom element
// ===========================================================================
const Base = typeof HTMLElement !== 'undefined' ? HTMLElement : class {};

/** The browser environment of the card (injected in the tests). */
export function browserEnv() {
  const w = typeof window !== 'undefined' ? window : {};
  return {
    loadCardHelpers: typeof w.loadCardHelpers === 'function' ? () => w.loadCardHelpers() : undefined,
    isDefined: (tag) => customElements.get(tag) !== undefined,
    whenDefined: (tag) => customElements.whenDefined(tag),
    createElement: (tag) => document.createElement(tag),
    delay: (ms) => new Promise((r) => setTimeout(() => r('timeout'), ms)),
    matches: (q) => (typeof matchMedia === 'function' ? matchMedia(q).matches : true),
    listen: (q, fn) => {
      if (typeof matchMedia !== 'function') return () => {};
      const m = matchMedia(q);
      if (typeof m.addEventListener !== 'function') return () => {};
      m.addEventListener('change', fn);
      return () => m.removeEventListener('change', fn);
    },
  };
}

const tagOf = (cfg) => (cfg.type.startsWith('custom:') ? cfg.type.slice(7) : `hui-${cfg.type}-card`);

/** Creates one tile through Home Assistant's own helper (else the registered element); never throws. */
export async function createTile(cfg, env) {
  const config = childConfig(cfg);
  const tag = tagOf(cfg);
  try {
    if (cfg.type.startsWith('custom:') && !env.isDefined(tag)) {
      await Promise.race([env.whenDefined(tag).then(() => 'defined'), env.delay(REGISTER_WAIT_MS)]);
      if (!env.isDefined(tag)) return { kind: 'placeholder', reason: 'not-installed' };
    }
    if (env.loadCardHelpers) {
      const helpers = await env.loadCardHelpers();
      const el = await helpers.createCardElement(config);
      if (!el || el.localName === 'hui-error-card') return { kind: 'placeholder', reason: 'not-built' };
      return { kind: 'element', element: el };
    }
    const el = env.createElement(tag);
    if (typeof el.setConfig === 'function') el.setConfig(config);
    return { kind: 'element', element: el };
  } catch {
    return { kind: 'placeholder', reason: 'not-built' };
  }
}

export class EccoFoldCard extends Base {
  constructor() {
    super();
    this._config = null;
    this._hass = null;
    this._root = null;
    this._el = null;
    this._env = null;
    this._w = 0;
    this._userOpen = null;        // the person's own choice for this page view: null until they tap
    this._open = false;
    this._folded = [];            // { index, cfg, wrap, result }
    this._kept = [];
    this._started = false;        // the folded tiles are created on the first opening
    this._keptStarted = false;
    this._unlisten = [];
    this._ro = null;
    this._wired = false;
  }

  static getStubConfig() {
    return { title: 'Details', contents: 'A read-only tile', cards: [{ type: 'markdown', content: 'A display tile.' }] };
  }

  setConfig(cfg) {
    const v = validateConfig(cfg);
    if (!v.ok) throw new Error(`ECCO fold card: ${v.errors.join(' ')}`);
    this._config = v.config;
    const p = partition(v.config.cards);
    this._folded = p.folded.map((x) => ({ ...x, wrap: null, result: null }));
    this._kept = p.kept.map((x) => ({ ...x, wrap: null, result: null }));
    this._started = false;
    this._keptStarted = false;
    this._build();
  }

  set hass(h) {
    this._hass = h;
    this._look();
    for (const k of this._kept) this._push(k);
    if (this._open) for (const k of this._folded) this._push(k);   // a closed fold costs nothing: its tiles get the newest hass the moment it opens
  }
  get hass() { return this._hass; }

  getCardSize() { return this._open ? 8 : 1; }
  getGridOptions() { return { columns: 'full', rows: 'auto' }; }

  /** For the tests and the hosting proof: what the card holds now. */
  get state() {
    return { open: this._open, userChoice: this._userOpen, width: this._w, kept: this._kept.length, folded: this._folded.length, visibleFolded: this._visibleFolded().length, started: this._started };
  }

  /** The shadow root, the click listener and the environment: made once, by whichever of setConfig and connectedCallback comes first. */
  _ensureRoot() {
    if (!this._root && this.attachShadow) this._root = this.attachShadow({ mode: 'open' });
    if (!this._env) this._env = browserEnv();
    if (this._root && this._root.addEventListener && !this._wired) {
      this._wired = true;
      this._root.addEventListener('click', (ev) => this._onClick(ev));
    }
    return !!this._root;
  }

  connectedCallback() {
    this._ensureRoot();
    if (this._config && !this._el) this._build();
    const w = this.getBoundingClientRect ? this.getBoundingClientRect().width : 0;
    if (w > 0) this._w = Math.round(w);
    if (typeof ResizeObserver === 'function' && !this._ro) {
      this._ro = new ResizeObserver((entries) => {
        const e = entries && entries[0];
        const nw = e && e.contentRect ? Math.round(e.contentRect.width) : 0;
        if (nw > 0 && nw !== this._w) { this._w = nw; this._applyOpen(); }
      });
      this._ro.observe(this);
    }
    this._listen();
    this._applyOpen();
    this._look();
  }

  disconnectedCallback() {
    if (this._ro) { this._ro.disconnect(); this._ro = null; }
    for (const u of this._unlisten) { try { u(); } catch { /* a listener that is already gone */ } }
    this._unlisten = [];
  }

  _q(sel) { return this._root && this._root.querySelector ? this._root.querySelector(sel) : null; }

  _build() {
    if (!this._config || !this._ensureRoot()) return;
    this._root.innerHTML = renderSkeleton(this._config);
    this._el = {
      fold: this._q('.fold'), kept: this._q('[data-region="kept"]'), head: this._q('[data-region="head"]'), toggle: this._q('.toggle'),
      body: this._q('[data-region="body"]'), count: this._q('[data-slot="count"]'), state: this._q('[data-slot="state"]'),
    };
    this._userOpen = this._userOpen === true || this._userOpen === false ? this._userOpen : null;
    this._listen();
    this._startKept();
    this._applyOpen();
    this._look();
  }

  _look() {
    if (typeof this.setAttribute !== 'function' || !this._config) return;
    const h = this._hass;
    const c = this._config;
    const theme = c.theme === 'light' || c.theme === 'dark' ? c.theme : (h && h.themes && h.themes.darkMode === false ? 'light' : 'dark');
    const cur = this.getAttribute('data-ecco-theme');
    if (cur !== theme) this.setAttribute('data-ecco-theme', theme);
  }

  _listen() {
    for (const u of this._unlisten) { try { u(); } catch { /* gone */ } }
    this._unlisten = [];
    if (!this._env || !this._config) return;
    const queries = new Set();
    for (const k of [...this._kept, ...this._folded]) for (const q of screenQueries(k.cfg)) queries.add(q);
    for (const q of queries) this._unlisten.push(this._env.listen(q, () => this._refreshVisibility()));
  }

  _matches(q) { return this._env ? this._env.matches(q) : true; }
  _visible(k) { return isVisible(k.cfg, (q) => this._matches(q)); }
  _visibleFolded() { return this._folded.filter((k) => this._visible(k)); }

  /** Re-evaluates which tiles show (a media query changed) and the count in the heading. */
  _refreshVisibility() {
    for (const k of [...this._kept, ...this._folded]) if (k.wrap) k.wrap.hidden = !this._visible(k);
    this._paintHead();
  }

  _paintHead() {
    const e = this._el;
    if (!e) return;
    const n = this._visibleFolded().length;
    if (e.count) e.count.textContent = countText(n);
    if (e.head) e.head.hidden = n === 0;
  }

  /** Applies the open state: the heading's words and aria-expanded, the body, and the first creation of the folded tiles. */
  _applyOpen() {
    const e = this._el;
    if (!e || !this._config) return;
    this._open = resolveOpen(this._userOpen, this._config.mode, this._w, this._config.openFrom);
    if (e.fold) e.fold.setAttribute('data-open', this._open ? 'true' : 'false');
    if (e.toggle) e.toggle.setAttribute('aria-expanded', this._open ? 'true' : 'false');
    if (e.state) e.state.textContent = this._open ? WORDS.hide : WORDS.show;
    if (e.body) e.body.hidden = !this._open;
    this._paintHead();
    if (this._open) {
      this._startFolded();
      for (const k of this._folded) this._push(k);
    }
  }

  _onClick(ev) {
    if (!ev) return;
    const t = ev.target && ev.target.closest ? ev.target.closest('[data-act]') : null;
    if (!t || !t.dataset || t.dataset.act !== 'toggle') return;
    this.toggle();
  }

  /** The person's tap: flips what is shown now and remembers the choice for this page view. */
  toggle() {
    this._userOpen = !this._open;
    this._applyOpen();
    return this._open;
  }

  _doc() { return (this._root && this._root.ownerDocument) || (typeof document !== 'undefined' ? document : null); }

  _wrap(k, host) {
    const d = this._doc();
    if (!d || !host) return;
    const w = d.createElement('div');
    w.className = 'kid';
    w.setAttribute('data-kid', String(k.index));
    w.hidden = !this._visible(k);
    host.appendChild(w);
    k.wrap = w;
  }

  _fill(k) {
    if (!k.wrap || !k.result) return;
    if (k.result.kind === 'element') {
      k.wrap.appendChild(k.result.element);
      this._push(k);
    } else {
      const d = this._doc();
      const p = d.createElement('p');
      p.className = 'miss';
      p.textContent = k.result.reason === 'not-installed' ? WORDS.notInstalled : WORDS.notBuilt;
      k.wrap.appendChild(p);
    }
  }

  _push(k) {
    if (!k.result || k.result.kind !== 'element') return;
    try { k.result.element.hass = this._hass; } catch { /* a tile that rejects hass is reported by its own errors */ }
  }

  _create(list, host) {
    for (const k of list) this._wrap(k, host);
    for (const k of list) {
      createTile(k.cfg, this._env).then((r) => {
        if (!this._alive(k)) return;
        k.result = r;
        this._fill(k);
        if (r.kind === 'placeholder' && r.reason === 'not-installed') this._lateRegistration(k);
      });
    }
  }

  /** A tile of the CURRENT configuration (a new setConfig drops the old tiles: a late answer for one of them is ignored). */
  _alive(k) { return this._kept.includes(k) || this._folded.includes(k); }

  /** A card whose bundle loads late (a slow Home Assistant start): when its tag registers, the placeholder is replaced by the tile. */
  _lateRegistration(k) {
    const env = this._env;
    env.whenDefined(tagOf(k.cfg)).then(() => createTile(k.cfg, env)).then((r2) => {
      if (!this._alive(k) || !k.wrap || r2.kind !== 'element') return;
      while (k.wrap.children && k.wrap.children.length) k.wrap.removeChild(k.wrap.children[0]);
      k.result = r2;
      this._fill(k);
    });
  }

  /** The kept tiles (never folded) are created at once: they are always open. */
  _startKept() {
    if (this._keptStarted || !this._el || !this._el.kept || !this._env) return;
    this._keptStarted = true;
    this._create(this._kept, this._el.kept);
  }

  /** The folded tiles are created on the first opening (so they draw at their real width) and kept alive afterwards. */
  _startFolded() {
    if (this._started || !this._el || !this._el.body || !this._env) return;
    this._started = true;
    this._create(this._folded, this._el.body);
  }
}

if (typeof customElements !== 'undefined' && typeof HTMLElement !== 'undefined') {
  if (!customElements.get(TAG)) customElements.define(TAG, EccoFoldCard);
  if (typeof window !== 'undefined') {
    window.customCards = window.customCards || [];
    if (!window.customCards.some((c) => c && c.type === TAG)) {
      window.customCards.push({ type: TAG, name: 'ECCO Fold', description: 'Folds read-only display tiles under one heading. Display only: a tile with a control is never folded.' });
    }
  }
}
