// Offline preview and geometry probe of the built card (headless Chrome, no network, no Home Assistant).
//
//   node preview/capture.mjs <outDir> [--only <substring>]
//
// For each job (a scenario, a configuration and a width) it writes a static HTML page that inlines dist/ecco-strategy-card.js, creates the card
// with a stand-in `hass` built from the golden contract fixtures (test/support.ts), runs a probe in the page (overflow, text size, tap targets,
// the lanes, the confidence meters), then takes a screenshot at the page's own height. The width is a wrapper around the card, not the window: the
// card uses container queries only, so a 390 px wrapper is what a 390 px column of Home Assistant gives it.
//
// What this proves: the card's own markup and CSS lay out and read correctly in a real browser engine. What it does NOT prove: anything that needs
// the real Home Assistant frontend (hosting by tag, the Companion app, a real forecast subscription, real recorder data).
// Renders contain no plate pixels (the card draws none) and are never committed; pass an output folder outside every repository.
import { spawnSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { ENTITIES, NOW, TZ, baseStates, richAdvice, s, statesWith, withAttr } from "../test/support.ts";

const here = path.dirname(fileURLToPath(import.meta.url));
const card = path.resolve(here, "..");
const CHROME = process.env.ECCO_CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const out = path.resolve(process.argv[2] ?? path.join(process.env.TEMP ?? ".", "ecco-strategy-preview"));
const only = process.argv.includes("--only") ? process.argv[process.argv.indexOf("--only") + 1] : "";
mkdirSync(out, { recursive: true });
const bundle = readFileSync(path.join(card, "dist", "ecco-strategy-card.js"), "utf8").replace(/<\/script/gi, "<\\/script");

const rich = (st) => richAdvice(st, { grid_charge_kwh: 3.8 });
const solcast = (day) => ({ detailedHourly: [7, 8, 9, 10, 11, 12, 13, 14, 15, 16].map((h, i) => ({ period_start: `${day}T${String(h).padStart(2, "0")}:00:00+00:00`, pv_estimate: [0.1, 0.4, 0.9, 1.3, 1.6, 1.7, 1.4, 1.0, 0.5, 0.1][i] })) });
const withSun = (st) => ({ ...st, [ENTITIES.solcast_today]: s("8.2", solcast("2030-01-16")), [ENTITIES.solcast_tomorrow]: s("4.4", solcast("2030-01-17")) });
const armed = { [ENTITIES.free_power_armed]: s("on"), [ENTITIES.free_power_start]: s("2030-01-17 12:00:00"), [ENTITIES.dump_armed]: s("on"), [ENTITIES.dump_start]: s("2030-01-17 16:30:00") };
const idleStates = (() => {
  let st = withAttr(baseStates(NOW), "sensor.ecco_intel_status", { status: "NO_ADVICE" }, "NO_ADVICE");
  return st;
})();

const SCEN = {
  planned: withSun(rich(baseStates(NOW, armed))),
  running: withSun(rich(baseStates(NOW, { ...armed, [ENTITIES.gentle_active]: s("on") }))),
  idle: idleStates,
  paused: statesWith("paused", NOW),
  stale: statesWith("stale", NOW),
  blocked: statesWith("all_open_blocked", NOW),
  nodata: statesWith("starting", NOW),
  unreadable: rich(baseStates(NOW, { [ENTITIES.gentle_auto_inputs]: s("BAD;SOC_UNKNOWN;x"), [ENTITIES.energy_pv_today]: s("unavailable"), [ENTITIES.free_power_armed]: s("unavailable"), [ENTITIES.dump_active]: s("unknown") })),
};

const FORECAST = [{ datetime: "2030-01-17T12:00:00+00:00", condition: "cloudy", temperature: 9, templow: 6, precipitation: 3.4 }];
const BASE = { type: "custom:ecco-strategy-card", plan: { entity_prefix: "ecco_clock_dongle" }, entities: { ...ENTITIES } };

/** [job name, scenario, card config, wrapper width, page theme] */
const JOBS = [
  ["both-flat-1184-planned", "planned", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-running", "running", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-idle", "idle", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-paused", "paused", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-stale", "stale", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-blocked", "blocked", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-nodata", "nodata", { view: "both" }, 1184, "dark"],
  ["both-flat-1184-unreadable", "unreadable", { view: "both" }, 1184, "dark"],
  ["both-flat-820-planned", "planned", { view: "both" }, 820, "dark"],
  ["both-flat-390-planned", "planned", { view: "both" }, 390, "dark"],
  ["both-flat-390-running", "running", { view: "both" }, 390, "dark"],
  ["both-flat-360-stale", "stale", { view: "both" }, 360, "dark"],
  ["both-dock-1184-planned", "planned", { view: "both", surface: "dock" }, 1184, "night"],
  ["today-dock-440-running", "running", { view: "today", surface: "dock" }, 440, "night"],
  ["tomorrow-dock-440-planned", "planned", { view: "tomorrow", surface: "dock" }, 440, "night"],
  ["small-dock-390-planned", "planned", { view: "tomorrow-dock", surface: "dock", link: "/dashboard-production/intelligence" }, 390, "night"],
  ["small-dock-390-stale", "stale", { view: "tomorrow-dock", surface: "dock", link: "/dashboard-production/intelligence" }, 390, "night"],
  ["both-flat-1184-planned-light", "planned", { view: "both", theme: "light" }, 1184, "light"],
  ["both-flat-390-planned-light", "planned", { view: "both", theme: "light" }, 390, "light"],
  ["both-geek-1184-planned", "planned", { view: "both", mode: "geek" }, 1184, "dark"],
  ["both-wall-1600-planned", "planned", { view: "both", surface: "dock", wall: true }, 1600, "night"],
];

const BG = { dark: "#0b1020", night: "#070d1c", light: "#eef1f6" };

function page(name, scen, cfgOver, width, theme) {
  const cfg = { ...BASE, ...cfgOver };
  const hass = { states: SCEN[scen], config: { time_zone: TZ, unit_system: { temperature: "\u00b0C", length: "km" } }, themes: { darkMode: theme !== "light" } };
  return `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>${name}</title>
<style>html,body{margin:0}body{background:${BG[theme]};padding:16px;font-family:system-ui,sans-serif}#host{width:${width}px}#probe{display:none}</style></head><body>
<div id="host"></div><pre id="probe"></pre>
<script type="module">${bundle}</script>
<script type="module">
await customElements.whenDefined("ecco-strategy-card");
const FORECAST = ${JSON.stringify(FORECAST)};
const connection = { subscribeMessage: async (cb) => { setTimeout(() => cb({ forecast: FORECAST }), 0); return () => {}; }, sendMessagePromise: async () => ({}) };
const el = document.createElement("ecco-strategy-card");
el._now = () => ${NOW};
el.setConfig(${JSON.stringify(cfg)});
el.hass = Object.assign(${JSON.stringify(hass)}, { connection });
document.getElementById("host").appendChild(el);
await new Promise((r) => setTimeout(r, 400));
const root = el.shadowRoot;
const host = document.getElementById("host").getBoundingClientRect();
const probe = { name: ${JSON.stringify(name)}, width: ${width}, height: Math.ceil(document.documentElement.scrollHeight), overflow: [], small: [], taps: [], lanes: 0, meters: 0, errors: window.__errs ?? [] };
for (const n of root.querySelectorAll("*")) {
  const r = n.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) continue;
  if (n.closest("svg.ecco-sprite")) continue;
  if (r.right > host.right + 1 || r.left < host.left - 1) probe.overflow.push(n.className ? String(n.className.baseVal ?? n.className).slice(0, 60) : n.tagName);
}
const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
let node;
while ((node = walker.nextNode())) {
  const txt = node.textContent.trim();
  if (!txt || !node.parentElement || node.parentElement.closest("style,svg")) continue;
  const cs = getComputedStyle(node.parentElement);
  const px = parseFloat(cs.fontSize);
  const caps = cs.textTransform === "uppercase" && parseFloat(cs.letterSpacing || "0") >= 0.06 * px;
  if (px < (caps ? 11 : 12)) probe.small.push(txt.slice(0, 30) + " " + px);
}
for (const n of root.querySelectorAll("a,summary,button")) { const r = n.getBoundingClientRect(); if (r.height < 44 || r.width < 44) probe.taps.push(n.tagName + " " + Math.round(r.width) + "x" + Math.round(r.height)); }
probe.lanes = root.querySelectorAll(".ecco-timeline__lane").length;
probe.meters = root.querySelectorAll('[role="meter"]').length;
probe.docks = root.querySelectorAll(".ecco-day").length;
probe.dockHeights = [...root.querySelectorAll(".ecco-day")].map((d) => Math.round(d.getBoundingClientRect().height));
probe.reasonsOpen = [...root.querySelectorAll("details.ecco-reasons")].map((d) => d.open);
probe.hostScroll = [host.width, document.getElementById("host").scrollWidth];
document.getElementById("probe").textContent = JSON.stringify(probe);
</script></body></html>`;
}

function chrome(args) {
  const r = spawnSync(CHROME, args, { encoding: "utf8", timeout: 90000, windowsHide: true, maxBuffer: 64 * 1024 * 1024 });
  return r;
}

const results = [];
const profile = path.join(out, "chrome-profile");
for (const [name, scen, cfg, width, theme] of JOBS) {
  if (only && !name.includes(only)) continue;
  const file = path.join(out, `${name}.html`);
  writeFileSync(file, page(name, scen, cfg, width, theme), "utf8");
  const url = "file:///" + file.replace(/\\/g, "/");
  const base = ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check"];
  const dump = chrome([...base, "--window-size=1700,1200", "--virtual-time-budget=4000", "--dump-dom", url]);
  const m = /<pre id="probe"[^>]*>([\s\S]*?)<\/pre>/.exec(dump.stdout ?? "");
  let probe = null;
  try {
    probe = m ? JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")) : null;
  } catch {
    probe = null;
  }
  const h = probe ? Math.min(Math.max(probe.height + 8, 300), 9000) : 1200;
  const shot = path.join(out, `${name}.png`);
  chrome([...base, `--window-size=1700,${h}`, "--virtual-time-budget=4000", `--screenshot=${shot}`, url]);
  const ok = probe && probe.overflow.length === 0 && probe.small.length === 0 && probe.taps.length === 0 && probe.errors.length === 0 && probe.docks > 0 && (probe.lanes > 0 || cfg.view === "tomorrow-dock");
  results.push({ name, ok: !!ok, probe });
  process.stdout.write(`${ok ? "PASS" : "FAIL"} ${name} ${probe ? `h=${probe.height} docks=${(probe.dockHeights || []).join("/")} open=${(probe.reasonsOpen || []).join("/")} overflow=${probe.overflow.length} small=${probe.small.length} taps=${probe.taps.length}` : "no probe"}\n`);
}
writeFileSync(path.join(out, "RESULTS.json"), JSON.stringify(results, null, 1), "utf8");
const failed = results.filter((r) => !r.ok).length;
process.stdout.write(`${results.length} jobs, ${failed} failed\n`);
process.exit(failed ? 1 : 0);
