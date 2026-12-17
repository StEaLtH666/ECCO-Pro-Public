// Offline preview harness for the ECCO scene shell (local tool, not part of the card).
//
// Writes ONE self-contained HTML file: the built bundle, stand-in child cards (plain custom elements that draw a dock from the
// specification's stylesheets: they are NOT the real cards of lanes A, B and C), a stand-in of Home Assistant's loadCardHelpers and a
// fake `hass` with synthetic states. It proves the shell's own markup and CSS in Chrome; it proves NOTHING about the real
// Home Assistant frontend (gate F1 stays unproven until it runs there).
//
//   node preview/make-harness.mjs --out C:/scratch/h.html [--mode home] [--width 390] [--state calm] [--probe] [--no-children]
//        [--missing ecco-strategy-card] [--perf low] [--plate synthetic|broken] [--bundle dist/ecco-scene-shell.js] [--now 2026-12-13T02:10:00Z]
// States: calm (Gentle charging, import 4.4 kW), latched (recovery latch on), outage, unknown, free (Free Power running), idle (day, solar).
//
// Capture (headless Chrome clamps a window to about 500 px wide: render a phone frame left-aligned in a 520 px window and crop):
//   chrome --headless=new --screenshot=out.png --window-size=520,1400 --virtual-time-budget=2500 file:///.../h.html
//   chrome --headless=new --dump-dom --virtual-time-budget=3000 file:///.../h.html        (with --probe: JSON in <pre id="probe-out">)

import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const arg = (name, def) => {
  const i = process.argv.indexOf(`--${name}`);
  return i < 0 ? def : process.argv[i + 1] && !process.argv[i + 1].startsWith("--") ? process.argv[i + 1] : true;
};
const out = arg("out", null);
if (!out || out === true) throw new Error("--out <file.html> is required");
const mode = arg("mode", "home");
const width = Number(arg("width", 1184));
const state = arg("state", "calm");
const probe = process.argv.includes("--probe");
const noChildren = process.argv.includes("--no-children");
const missing = arg("missing", "");
const perf = arg("perf", "auto");
const plate = arg("plate", ""); // "synthetic": a drawn gradient picture as the plate; "broken": a plate that cannot load (the drawn scene must take over)
const bundlePath = arg("bundle", join(root, "dist", "ecco-scene-shell.js"));
const now = arg("now", "2026-12-13T02:10:00Z");

const bundle = readFileSync(bundlePath, "utf8").replace(/<\/script/gi, "<\\/script");
const css = ["tokens.css", "components.css"].map((f) => readFileSync(join(root, "src", "design-copy", f), "utf8").replace(/\r\n/g, "\n")).join("\n");

const NODES = { solar: "sensor.ecco_pv_power", house: "sensor.ecco_house_power", battery_power: "sensor.ecco_battery_power", battery_soc: "sensor.ecco_battery_soc", grid_power: "sensor.ecco_grid_power", grid_outage: "binary_sensor.ecco_clock_dongle_ecco_grid_connected", solar_forecast_today: "sensor.ecco_solar_forecast_today", solar_forecast_tomorrow: "sensor.ecco_solar_forecast_tomorrow" };
const STRIP = { recovery_latch: "binary_sensor.ecco_recovery_latch", recovery_banner: "sensor.ecco_recovery_banner", f4_state: "sensor.ecco_clock_dongle_ecco_f4_state", f4_button: "button.ecco_clock_dongle_stop_grid_charging", deadman_armed: "binary_sensor.ecco_clock_dongle_ecco_deadman_armed", gentle_active: "binary_sensor.ecco_clock_dongle_gentle_charge_active", free_power_active: "binary_sensor.ecco_clock_dongle_free_power_active", dump_active: "binary_sensor.ecco_clock_dongle_dump_to_grid_active", plan_export_hold: "sensor.ecco_plan_export_hold", intent_status: "sensor.ecco_intent_tonight_status", intent_target: "sensor.ecco_intent_tonight_target_soc" };
const TODAY = { pv: "sensor.ecco_energy_pv_today", load: "sensor.ecco_energy_load_today", grid_import: "sensor.ecco_energy_grid_import_today", grid_export: "sensor.ecco_energy_grid_export_today", battery_charge: "sensor.ecco_energy_battery_charge_today", battery_discharge: "sensor.ecco_energy_battery_discharge_today", solar_forecast: "sensor.ecco_solar_forecast_today", tariff_band: "sensor.ecco_tariff_band", import_rate: "sensor.ecco_import_rate" };
const PROT = { import_trusted: "binary_sensor.ecco_clock_dongle_ecco_import_data_trusted", reserve: "sensor.ecco_plan_effective_reserve" };

const DOCKS = {
  home: [{ type: "custom:ecco-charging-card", view: "tonight" }, { type: "custom:ecco-strategy-card", view: "tomorrow-dock" }],
  gentle: [{ type: "custom:ecco-charging-card", view: "gentle" }],
  masters: [{ type: "custom:ecco-charging-card", view: "master" }, { type: "custom:ecco-exporting-card" }],
  strategy: [{ type: "custom:ecco-strategy-card", view: "today" }, { type: "custom:ecco-strategy-card", view: "tomorrow" }],
  history: [{ type: "custom:ecco-power-flow-chart-card" }],
};

function plateMap() {
  if (plate === "broken") return Object.fromEntries(["day", "overcast", "night", "winter", "christmas"].map((f) => [f, "/local/example-scenes/does-not-exist.png"]));
  const svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1448 1086'><defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#102a5e'/><stop offset='1' stop-color='#1b4a3a'/></linearGradient></defs><rect width='1448' height='1086' fill='url(#g)'/><circle cx='1050' cy='140' r='46' fill='#e8eefc'/><rect x='300' y='480' width='520' height='260' fill='#8a7a5a'/></svg>";
  const url = "data:image/svg+xml;utf8," + encodeURIComponent(svg);
  return Object.fromEntries(["day", "overcast", "night", "winter", "christmas"].map((f) => [f, url]));
}

const config = {
  type: "custom:ecco-scene-shell",
  mode,
  perf,
  scene: { sun: "sun.sun", weather: "weather.forecast_home", ...(plate ? { pack: "/local/example-scenes/", plates: plateMap() } : {}) },
  strip_entities: STRIP,
  nodes: NODES,
  today: TODAY,
  protections: PROT,
  docks: noChildren ? [] : DOCKS[mode],
};

const base = {
  [NODES.solar]: "0", [NODES.house]: "1400", [NODES.battery_power]: "-3000", [NODES.battery_soc]: "57", [NODES.grid_power]: "4400", [NODES.grid_outage]: "on",
  [NODES.solar_forecast_today]: "3.8", [NODES.solar_forecast_tomorrow]: "4.4",
  [STRIP.recovery_latch]: "off", [STRIP.recovery_banner]: "none", [STRIP.f4_state]: "NONE", [STRIP.f4_button]: "unknown", [STRIP.deadman_armed]: "on",
  [STRIP.gentle_active]: "on", [STRIP.free_power_active]: "off", [STRIP.dump_active]: "off", [STRIP.plan_export_hold]: "clear", [STRIP.intent_status]: "VALID", [STRIP.intent_target]: "80",
  [TODAY.pv]: "0.0", [TODAY.load]: "2.1", [TODAY.grid_import]: "7.3", [TODAY.grid_export]: "0.0", [TODAY.battery_charge]: "5.3", [TODAY.battery_discharge]: "0.0",
  [TODAY.solar_forecast]: "3.8", [TODAY.tariff_band]: "Cheap", [TODAY.import_rate]: "7.5", [PROT.import_trusted]: "on", [PROT.reserve]: "5",
  "sun.sun": { state: "below_horizon", attributes: { elevation: -35, rising: false } },
  "weather.forecast_home": { state: "clear-night", attributes: { temperature: 3, temperature_unit: "C" } },
  "sensor.example_child_only": "1",
};
const SCEN = {
  calm: {},
  latched: { [STRIP.recovery_latch]: "on", [STRIP.recovery_banner]: "Recovery open" },
  outage: { [NODES.grid_outage]: "off", [NODES.grid_power]: "0" },
  unknown: { [NODES.solar]: "unavailable", [NODES.house]: "unavailable", [NODES.battery_power]: "unavailable", [NODES.battery_soc]: "unavailable", [NODES.grid_power]: "unavailable", [PROT.import_trusted]: "unavailable" },
  free: { [STRIP.gentle_active]: "off", [STRIP.free_power_active]: "on", [NODES.battery_power]: "-3000", [NODES.grid_power]: "3200" },
  idle: { [STRIP.gentle_active]: "off", [NODES.battery_power]: "20", [NODES.grid_power]: "10", [NODES.solar]: "2400", [NODES.house]: "1500", "sun.sun": { state: "above_horizon", attributes: { elevation: 40, rising: true } }, "weather.forecast_home": { state: "sunny", attributes: { temperature: 14, temperature_unit: "C" } } },
};
const states = { ...base, ...(SCEN[state] ?? {}) };
const nowMs = Date.parse(now);

const html = `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>ECCO scene shell preview (synthetic, offline)</title>
<style>html,body{margin:0;background:#050a14;color:#e9eefb;font-family:system-ui,sans-serif}
.ban{font:800 11px/1.3 sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#ffd76a;background:#3a2c0a;padding:7px 12px;text-align:center}
.frame{width:${width}px;margin:0;padding:0}</style></head>
<body><div class="ban">PREVIEW HARNESS - SYNTHETIC DATA - STAND-IN CHILD CARDS - NOT HOME ASSISTANT - NOT A LIVE SYSTEM</div>
<div class="frame" id="frame"></div><pre id="probe-out" style="display:none"></pre>
<script>
// frozen clock so renders are repeatable
(() => { const T = ${nowMs}; const D = Date; const t0 = D.now(); class FD extends D { constructor(...a) { if (a.length) super(...a); else super(T + (D.now() - t0)); } static now() { return T + (D.now() - t0); } } globalThis.Date = FD; })();
const CSS = ${JSON.stringify(css)};
const STATES = ${JSON.stringify(states)};
const CONFIG = ${JSON.stringify(config)};
const MISSING = ${JSON.stringify(missing === true ? "" : missing)};
const mk = (v) => (typeof v === "string" ? { state: v, attributes: {} } : v);
const hass = { states: Object.fromEntries(Object.entries(STATES).map(([k, v]) => [k, mk(v)])), config: { time_zone: "Europe/London" }, callWS: async () => { throw new Error("no websocket in the harness"); } };
// ---- stand-in child cards (NOT the real cards): a dock drawn from the specification's stylesheets ----
const BODIES = {
  "ecco-charging-card": (c, h) => c.view === "gentle"
    ? '<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint"></span><div class="ecco-dock__titles"><span class="ecco-eyebrow">Gentle Charging</span><h3 class="ecco-dock__title">Charging: 57 % of 80 %</h3></div><span class="ecco-pill ecco-pill--live ecco-pill--sm"><span class="ecco-pill__dot"></span>Charging</span></header><div data-own-gauge class="ecco-gauge" style="--ecco-gauge-size:220px;margin:auto;height:220px;border:1px dashed #556;display:grid;place-items:center">stand-in gauge</div><div class="ecco-metrics"><div class="ecco-metric ecco-metric--lg"><div class="ecco-metric__top"><span class="ecco-metric__label">Actual power</span><span class="ecco-kind">Measured</span></div><div class="ecco-metric__value">3.0<span class="ecco-unit">kW</span></div></div><div class="ecco-metric ecco-metric--lg"><div class="ecco-metric__top"><span class="ecco-metric__label">Expected finish</span><span class="ecco-kind">Estimate</span></div><div class="ecco-metric__value">~03:22</div></div></div><p style="font-size:13px">Child-only reading: <b data-live>' + (h.states["sensor.example_child_only"]?.state ?? "--") + '</b></p>'
    : c.view === "master"
      ? '<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint"></span><div class="ecco-dock__titles"><span class="ecco-eyebrow">Charging</span><h3 class="ecco-dock__title">No charging session is running.</h3></div><span class="ecco-pill ecco-pill--sm">Ready</span></header><p style="margin:0;font-size:13px">Free Power: ready. Gentle Charging: tonight 00:30 to 05:30, to 80 %.</p>'
      : '<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint"></span><div class="ecco-dock__titles"><span class="ecco-eyebrow">Tonight\\'s charge</span><h3 class="ecco-dock__title">Charging to 80 %</h3></div><span class="ecco-pill ecco-pill--live ecco-pill--sm"><span class="ecco-pill__dot"></span>Charging</span></header><div class="ecco-metric ecco-metric--lg"><div class="ecco-metric__value">about 03:22</div><div class="ecco-metric__sub">Expected to reach 80 %. Finish by 05:30.</div></div><p style="font-size:13px">ECCO asked for 60 A, enough to reach 80 % well before 05:30 without pushing the house near its import limit.</p><p style="font-size:13px">Child-only reading: <b data-live>' + (h.states["sensor.example_child_only"]?.state ?? "--") + '</b></p>',
  "ecco-strategy-card": (c) => '<div class="ecco-strat"><p class="ecco-strat__date">Tomorrow</p><h3 class="ecco-strat__h">Charge to 80 % in 00:30 to 05:30</h3><p style="font-size:13px;margin:6px 0 0">Cloudy, 9 / 6 C. Solar forecast 4.4 kWh. Confidence: Medium.</p></div>',
  "ecco-exporting-card": () => '<header class="ecco-dock__head"><span class="ecco-icon-badge ecco-icon-badge--tint"></span><div class="ecco-dock__titles"><span class="ecco-eyebrow">Exporting</span><h3 class="ecco-dock__title">Nothing is exporting.</h3></div><span class="ecco-pill ecco-pill--sm">Ready</span></header><p style="margin:0;font-size:13px">Your reserve is a planning limit inside ECCO.</p>',
  "ecco-power-flow-chart-card": () => '<header class="ecco-dock__head"><div class="ecco-dock__titles"><span class="ecco-eyebrow">Power flow</span><h3 class="ecco-dock__title">Today</h3></div></header><div style="height:300px;border:1px dashed #556;display:grid;place-items:center">stand-in chart</div>',
};
const ACCENT = { "ecco-charging-card": "ecco-a-gentle", "ecco-strategy-card": "ecco-a-gentle", "ecco-exporting-card": "ecco-a-dump", "ecco-power-flow-chart-card": "ecco-a-import" };
function defineStandIn(tag) {
  if (customElements.get(tag)) return;
  customElements.define(tag, class extends HTMLElement {
    setConfig(c) { this._c = c; this.setAttribute("data-standin-config", JSON.stringify(c)); this.paint(); }
    set hass(h) { this._h = h; this._pushes = (this._pushes || 0) + 1; this.paint(); }
    get hass() { return this._h; }
    paint() {
      if (!this._c) return;
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      const own = this.hasAttribute("data-scene-gauge");
      const html = '<style>' + CSS + ':host{display:block}</style><section class="ecco-dock ' + ACCENT[tag] + '" data-ecco-theme="dark">' + BODIES[tag](this._c, this._h || hass) + '</section>';
      if (this._html !== html) { this.shadowRoot.innerHTML = html; this._html = html; }
      const g = this.shadowRoot.querySelector("[data-own-gauge]"); if (g) g.style.display = own ? "none" : "grid";
      if (this.isConnected) this.emitGauge();
    }
    connectedCallback() { this.addEventListener("ecco-scene-gauge-request", () => this.emitGauge()); this.paint(); }
    emitGauge() { if (this._c && this._c.view === "gentle") this.dispatchEvent(new CustomEvent("ecco-scene-gauge", { bubbles: true, composed: true, detail: { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging, 57 percent of 80 percent, about 03:22" } })); }
    static get observedAttributes() { return ["data-scene-gauge"]; }
    attributeChangedCallback() { this.paint(); }
  });
}
for (const t of Object.keys(BODIES)) if (t !== MISSING) defineStandIn(t);
// ---- a stand-in of Home Assistant's loadCardHelpers (NOT the real one) ----
window.loadCardHelpers = async () => ({ createCardElement(cfg) { const tag = String(cfg.type).replace("custom:", ""); const el = document.createElement(tag); el.setConfig(cfg); return el; } });
</script>
<script type="module">
${bundle}
</script>
<script type="module">
await customElements.whenDefined("ecco-scene-shell");
const shell = document.createElement("ecco-scene-shell");
shell.setConfig(CONFIG);
document.getElementById("frame").appendChild(shell);
shell.hass = hass;
window.__shell = shell; window.__hass = hass;
const frames = (n) => new Promise((r) => { let done = false; const end = () => { if (!done) { done = true; r(); } }; const f = (i) => (i ? requestAnimationFrame(() => f(i - 1)) : end()); f(n); setTimeout(end, n * 60); });
if (${probe ? "true" : "false"}) {
  const out = { width: ${width}, mode: ${JSON.stringify(mode)}, state: ${JSON.stringify(state)}, errors: [], stage_: "start" };
  const put = (stage) => { out.stage_ = stage; document.getElementById("probe-out").textContent = JSON.stringify(out); };
  window.addEventListener("error", (e) => { out.errors.push(String(e.message)); put(out.stage_); });
  const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: Math.round(r.x * 10) / 10, y: Math.round(r.y * 10) / 10, w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10 }; };
  const sr = shell.shadowRoot;
  try {
    put("before-update");
    await shell.updateComplete; await frames(8);
    out.shell = R(sr.querySelector(".ecco-shell")); out.stage = R(sr.querySelector(".ecco-scene")); out.chip = R(sr.querySelector(".ecco-title-chip"));
    out.pins = Object.fromEntries([...sr.querySelectorAll("[data-pin]")].map((p) => [p.dataset.pin, R(p)]));
    out.slots = [...sr.querySelectorAll("[data-dock]")].map((s) => ({ rect: R(s), child: s.firstElementChild ? s.firstElementChild.localName : null, placeholder: !!s.querySelector("[data-placeholder]") }));
    out.docks = [...sr.querySelectorAll("[data-dock]")].map((s) => { const k = s.firstElementChild; const d = k && k.shadowRoot && k.shadowRoot.querySelector(".ecco-dock"); return d ? { rect: R(d), backdrop: getComputedStyle(d).backdropFilter || getComputedStyle(d).webkitBackdropFilter } : null; });
    const first = out.docks.find(Boolean);
    out.lipOverlap = first && out.stage ? Math.round((out.stage.y + out.stage.h) - first.rect.y) : null;
    out.renderCount = shell.renderCount;
    out.perfAttr = shell.getAttribute("data-ecco-perf");
    out.stopped = sr.querySelector(".ecco-shell").hasAttribute("data-stopped");
    out.gaugeOnScene = !!sr.querySelector(".ecco-scene__gauge");
    out.childAttrs = [...sr.querySelectorAll("[data-dock]")].map((s) => s.firstElementChild ? s.firstElementChild.getAttribute("data-scene-gauge") : null);
    out.scrollWidthOk = document.documentElement.scrollWidth <= innerWidth + 1;
    out.pageH = document.documentElement.scrollHeight;
    out.cls = sr.querySelector(".ecco-shell").dataset.cls; out.layout = sr.querySelector(".ecco-shell").dataset.layout;
    out.lip = R(sr.querySelector(".ecco-lip"));
    out.sceneMode = sr.querySelector(".ecco-scene").dataset.scene; out.plateImgs = sr.querySelectorAll(".ecco-scene__img").length;
    out.routes = Object.fromEntries([...sr.querySelectorAll("[data-route]")].map((g) => [g.dataset.route, g.dataset.state]));
    put("measured");
    // F1 style check (stand-in): a child-only entity changes; the shell must not re-render and the plate node must stay the same node
    const plateNode = sr.querySelector(".ecco-scene__plate"); const rc = shell.renderCount;
    const next = { ...hass, states: { ...hass.states, "sensor.example_child_only": { state: "2", attributes: {} } } };
    shell.hass = next; await frames(6);
    const liveEl = [...sr.querySelectorAll("[data-dock]")].map((s) => s.firstElementChild && s.firstElementChild.shadowRoot && s.firstElementChild.shadowRoot.querySelector("[data-live]")).find(Boolean);
    out.f1 = { renderCountBefore: rc, renderCountAfter: shell.renderCount, samePlateNode: plateNode === sr.querySelector(".ecco-scene__plate"), childText: liveEl ? liveEl.textContent : null };
    put("done");
  } catch (e) { out.errors.push(String(e && e.stack || e)); put("error"); }
}
</script></body></html>`;
writeFileSync(out, html, "utf8");
console.log(`harness written: ${out} (${Math.round(html.length / 1024)} KB)`);
