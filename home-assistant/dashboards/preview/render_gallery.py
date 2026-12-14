#!/usr/bin/env python3
"""Offline render gallery for the three WP7 cards (status strip, Power Flow chart, Recovery panel).

    python render_gallery.py --out DIR            # write the standalone HTML pages (no browser started)
    python render_gallery.py --out DIR --capture  # also run the local headless Chrome and write PNGs plus SHA256SUMS

LOCAL ONLY. No server, no network and no Home Assistant: every page is one standalone HTML file that inlines the card source, a
small stand-in for Lovelace (theme variables and a grid) and SYNTHETIC data. The card configurations are read from the generated
dashboards (`ecco_production.yaml`, `ecco_geek.yaml`), so the entity ids on the pages are the ones the dashboards use (the
repository's test slug, never a real site). A page shows what the card draws; it does not prove anything about a live system.

The headless Chrome runs with its own throw-away profile folder (`--profile`), a fixed clock (Date.now is replaced by the page) and
a 2x device scale. Windows only needs `chrome.exe` in its usual place. Captures are cropped with Pillow when it is installed.

Standard library plus PyYAML (and Pillow for the crop). Writes only into --out and --profile.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DASH = HERE.parent
ROOT = DASH.parent.parent
CARD_FILES = {
    "ecco-status-strip-card": ROOT / "frontend" / "ecco-status-strip-card" / "ecco-status-strip-card.js",
    "ecco-power-flow-chart-card": ROOT / "frontend" / "ecco-power-flow-chart-card" / "ecco-power-flow-chart-card.js",
    "ecco-recovery-panel-card": ROOT / "frontend" / "ecco-recovery-panel-card" / "ecco-recovery-panel-card.js",
}
CHROME_CANDIDATES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]

# 12 Dec 2026 (a Saturday): 15:00 UTC for the chart, 20:00 UTC for the evening cards (winter: London time equals UTC).
NOW_AFTERNOON = 1797087600000
NOW_EVENING = 1797105600000
NOW_NIGHT = 1797127800000   # 13 Dec 02:10 UTC, inside tonight's window

THEMES = {
    "dark": dict(bg="#10131a", page="#0b0e13", text="#e7ecf3", text2="#9aa6b8", card="#161b24", divider="rgba(255,255,255,0.12)", primary="#03a9f4"),
    "light": dict(bg="#eef1f6", page="#e6eaf1", text="#1a2230", text2="#5b6678", card="#ffffff", divider="rgba(0,0,0,0.12)", primary="#0288d1"),
}


# ---------------------------------------------------------------------------------------------------------------------------
# card configurations (from the generated dashboards)
# ---------------------------------------------------------------------------------------------------------------------------
def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def card_config(dashboard: str, card_type: str) -> dict:
    d = yaml.safe_load((DASH / dashboard).read_text(encoding="utf-8"))
    for o in _walk(d):
        if o.get("type") == card_type:
            return json.loads(json.dumps(o))
    raise SystemExit(f"{card_type} not found in {dashboard}")


# ---------------------------------------------------------------------------------------------------------------------------
# synthetic states, keyed by the card's own configuration keys
# ---------------------------------------------------------------------------------------------------------------------------
BUTTON_OK = "2026-12-12T19:00:00+00:00"   # a button's state is the time it was last pressed

STRIP_BASE = dict(
    recovery_latch="off", recovery_banner="NONE", recovery_status="ECCO is idle and supervised.", f4_state="NONE", f4_button=BUTTON_OK,
    deadman_armed="off", gentle_active="off", free_power_active="off", dump_active="off", readiness="UNATTENDED_READY", readiness_blockers="NONE",
    target_soc="80", target_basis="CONFIGURED", window_start="2026-12-13T00:30:00+00:00", window_end="2026-12-13T05:30:00+00:00",
    auto_status="Waiting for the window.", start_inhibit="NONE", alert_active="off", plan_export_hold="clear", intent_status="VALID",
    intent_target="85", planned_stop_owed="off", baseline_tick_overdue="off",
)
STRIP_SCENARIOS = {
    "calm-evening": ("A calm evening before tonight's charge", {}),
    "gentle-charging": ("Gentle charging in progress (the F4 button is visible)", dict(
        gentle_active="on", deadman_armed="on", auto_status="Charging at 60 A (3.0 kW) towards 80 %."), NOW_NIGHT),
    "skip-tonight": ("Tonight's charge skipped by the owner", dict(start_inhibit="SKIP_TONIGHT", plan_export_hold="skip_tonight")),
    "recovery-latched": ("Recovery latched: the banner replaces the sentence", dict(
        recovery_latch="on", f4_state="VERIFIED", recovery_banner="Grid charging was stopped (supervision lost). ECCO is protecting the house; nothing needs doing right now.")),
    "owner-needed": ("An alert is active and a planned stop is owed", dict(alert_active="on", planned_stop_owed="on", baseline_tick_overdue="on")),
    "unavailable": ("Nothing reports (every ECCO entity unavailable)", "UNAVAILABLE"),
}

RECOVERY_BASE = dict(
    recovery_state="NONE", recovery_required="off", recovery_reason="NONE", recovery_result="NONE", recovery_held_back="NONE", recovery_unresolved_fault="off",
    recovery_fault_code="NONE", recovery_event_seq="4", recovery_event_epoch="1797000000", recovery_step="", recovery_mode="PROTECT_ONLY",
    recovery_readiness="READY", recovery_ready="off", urm_ready="on", recovery_status="ECCO is idle and supervised.", f4_state="NONE", f4_last_reason="NONE",
    f4_last_slots="NONE", f4_last_epoch="0", f4_button=BUTTON_OK, profile_state="VALID", profile_summary="g=7;id=a1b2c3d4e5f60718;hw=7;v=2;n230=185;sv=3",
    profile_live_match="m=MATCH;u=0;t=12", profile_targets="100,5,5,0,5,5", profile_normal_current="185", live_match="on",
    last_event="EV/1;seq=9;up=1234;k=F4;r=OWNER_STOP;x=VERIFIED;d=slots 1", counter_recoveries="4", counter_f4_runs="6", counter_unexplained_changes="0",
    end_lease=BUTTON_OK, end_keep_stopped=BUTTON_OK, gentle_recovery_arm="off", gentle_force_restore=BUTTON_OK, gentle_accept=BUTTON_OK,
)
RECOVERY_SCENARIOS = {
    "idle": ("Idle and healthy (the saved profile as saved, a deliberate 0 % target shown as 0)", {}, None),
    "protecting": ("Protecting: grid charging was stopped, the saved profile is being checked", dict(
        recovery_state="PROTECTING", recovery_required="on", recovery_reason="SUPERVISION_LOST", f4_state="VERIFIED", f4_last_reason="SUPERVISION_LOST", f4_last_slots="1",
        f4_last_epoch="1796500000", recovery_step="R1 step 2 of 3: verifying that every Grid source is off", recovery_readiness="SUPERVISION_NOT_STABLE,OBLIGATION_OPEN",
        recovery_status="Grid charging was stopped and is being checked. The house is safe.")),
    "protective-hold": ("Protective hold: some settings could not be restored and the panel says which", dict(
        recovery_state="PROTECTIVE_HOLD", recovery_required="on", recovery_unresolved_fault="on", recovery_held_back="r230:R_RAISE_NO_HEADROOM;s1src:CT_UNTRUSTED",
        recovery_fault_code="R_RAISE_NO_HEADROOM", recovery_reason="SUPERVISION_LOST", recovery_result="PROTECTED_PARTIAL", recovery_readiness="CT_NOT_FRESH,UNEXPLAINED_CHANGE",
        recovery_status="Protected. Two settings could not be put back; they are listed below.", recovery_step="")),
    "ready-to-reactivate": ("Recovered and ready: the owner may re-activate", dict(
        recovery_state="RECOVERED", recovery_required="on", recovery_result="APPLIED_VERIFIED", recovery_reason="SUPERVISION_LOST", recovery_ready="on", recovery_status="Recovered. Waiting for the owner to re-activate ECCO.", recovery_step="")),
    "restore-confirm": ("Restore fallback profile: the confirmation names the event number and what it does", dict(
        recovery_state="PROTECTED", recovery_required="on", recovery_reason="SUPERVISION_LOST", recovery_result="PROTECTED_COMPLETE", recovery_ready="on",
        recovery_status="Stopped and safe. Nothing is restored until the owner asks.", recovery_step=""), "restore"),
}

CHART_PERIODS = ["today", "yesterday", "week", "month", "year", "lastyear"]


def states_from(cfg: dict, base: dict, over: dict | str, extra: dict | None = None) -> dict:
    ids = cfg["entities"]
    states = {}
    for key, ident in ids.items():
        if over == "UNAVAILABLE":
            states[ident] = {"state": "unavailable", "attributes": {}}
            continue
        v = {**base, **over}.get(key)
        if v is None:
            continue
        states[ident] = {"state": v, "attributes": {}}
    for ident, v in (extra or {}).items():
        states[ident] = {"state": v, "attributes": {}}
    return states


# ---------------------------------------------------------------------------------------------------------------------------
# page text
# ---------------------------------------------------------------------------------------------------------------------------
DRIVER = r"""
const SC = JSON.parse(document.getElementById('sc').textContent);
// ---- synthetic house (deterministic): a winter-to-summer solar model, a 15 kWh battery, a night grid charge in the dark months ----
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const DAY = 86400000, STEP = 300000, CAP_KWH = 15;
function simDay(startMs) {
  const d = new Date(startMs); const doy = Math.floor((startMs - Date.UTC(d.getUTCFullYear(), 0, 0)) / DAY);
  const r = rng(Math.floor(startMs / DAY) * 7919 + 13);
  const s = 0.5 + 0.5 * Math.cos(2 * Math.PI * (doy - 172) / 365);
  const peak = 1.8 + 5.2 * s, len = 7.5 + 8.5 * s, cloud = 0.25 + 0.75 * r();
  let soc = 22 + 8 * r();
  const rows = [];
  for (let i = 0; i < 288; i++) {
    const h = i / 12, t = startMs + i * STEP;
    const x = (h - 12) / (len / 2);
    let pv = Math.abs(x) < 1 ? peak * cloud * Math.pow(Math.cos(Math.PI / 2 * x), 1.4) * (0.88 + 0.24 * r()) : 0;
    let house = 0.35 + 0.08 * r() + (h > 6.5 && h < 9 ? 0.55 : 0) + (h > 17 && h < 22.5 ? 1.15 + 0.5 * r() : 0) + (r() < 0.05 ? 1.8 + 1.4 * r() : 0) + (h > 11.5 && h < 13.5 ? 0.35 : 0);
    let bat = 0;
    const night = s < 0.6 && h >= 0.5 && h < 4.5;
    if (night && soc < 80) bat = 3.0;
    else if (pv > house) bat = soc < 100 ? Math.min(pv - house, 5) : 0;
    else if (h >= 6 && soc > 10) bat = -Math.min(house - pv, 5);
    soc = Math.max(0, Math.min(100, soc + (bat * (STEP / 3600000)) / CAP_KWH * 100));
    const grid = house + bat - pv;
    rows.push({ t, pv: pv * 1000, house: house * 1000, bat: bat * 1000, grid: grid * 1000, soc });
  }
  return rows;
}
const dayCache = new Map();
const simCached = (ms) => { if (!dayCache.has(ms)) dayCache.set(ms, simDay(ms)); return dayCache.get(ms); };
function kwhOf(rows, key, upTo) {
  const f = { solar: (r) => r.pv, house: (r) => r.house, import: (r) => Math.max(r.grid, 0), export: (r) => Math.max(-r.grid, 0), charge: (r) => Math.max(r.bat, 0), discharge: (r) => Math.max(-r.bat, 0) }[key];
  let s = 0; for (const r of rows) { if (r.t > upTo) break; s += f(r) * (STEP / 3600000) / 1000; } return s;
}
const midnight = (ms) => Math.floor(ms / DAY) * DAY;
function bucketsFor(startMs, endMs, period) {
  const out = [];
  if (period === 'month') { let d = new Date(startMs); d = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1); while (d < endMs) { const n = new Date(d); const e = Date.UTC(n.getUTCFullYear(), n.getUTCMonth() + 1, 1); out.push([d, e]); d = e; } }
  else for (let d = midnight(startMs); d < endMs; d += DAY) out.push([d, d + DAY]);
  return out;
}
const ENERGY_BY_ID = {}; for (const [k, id] of Object.entries(SC.chart ? SC.chart.energy : {})) ENERGY_BY_ID[id] = k;
const POWER_BY_ID = {}; if (SC.chart) for (const [k, id] of Object.entries(SC.chart.entities)) POWER_BY_ID[id] = k;
const POWER_FIELD = { solar: 'pv', house: 'house', battery: 'bat', grid: 'grid', soc: 'soc' };
// What the synthetic SENSOR reports. The simulation keeps charging positive; the dongle's real battery sensor reports DISCHARGE as positive, which the
// dashboards declare with battery_charge_positive: false on the chart (UI-03). The stand-in sensor follows that declaration, so the page shows what the
// card does with the real sensor's sign.
const rawOf = (k, r) => (k === 'battery' && SC.chart && SC.chart.battery_charge_positive === false ? -r.bat : r[POWER_FIELD[k]]);
async function callWS(msg) {
  const st = Date.parse(msg.start_time), en = Date.parse(msg.end_time), now = SC.nowMs;
  if (SC.noData) return {};
  if (msg.type === 'history/history_during_period') {
    const out = {};
    for (const id of msg.entity_ids) {
      const k = POWER_BY_ID[id]; if (!k) continue;
      const rows = [];
      for (let d = midnight(st); d < Math.min(en, now); d += DAY) for (const r of simCached(d)) { if (r.t >= st && r.t <= Math.min(en, now)) rows.push({ s: String(Math.round(rawOf(k, r) * (k === 'soc' ? 10 : 1)) / (k === 'soc' ? 10 : 1)), lu: r.t / 1000 }); }
      out[id] = rows;
    }
    return out;
  }
  if (msg.type === 'recorder/statistics_during_period') {
    const out = {};
    const bks = bucketsFor(st, Math.min(en, now + DAY), msg.period);
    for (const id of msg.statistic_ids) {
      const rows = [];
      for (const [b0, b1] of bks) {
        if (b0 > now) continue;
        let days = []; for (let d = midnight(b0); d < b1; d += DAY) if (d <= now) days.push(d);
        if (msg.period === 'hour') continue;
        if (ENERGY_BY_ID[id]) { let v = 0; for (const d of days) v += kwhOf(simCached(d), ENERGY_BY_ID[id], d + DAY - 1); rows.push({ start: b0, end: b1, change: Math.round(v * 100) / 100 }); }
        else { const k = POWER_BY_ID[id]; if (!k) continue; let v = 0, n = 0; for (const d of days) for (const r of simCached(d)) { v += rawOf(k, r); n++; } rows.push({ start: b0, end: b1, mean: n ? v / n : null }); }
      }
      out[id] = rows;
    }
    return out;
  }
  return {};
}
function todayStates() {
  const rows = simCached(midnight(SC.nowMs)); const out = {};
  if (SC.chart) {
    for (const [k, id] of Object.entries(SC.chart.today)) out[id] = { state: String(Math.round(kwhOf(rows, k, SC.nowMs) * 100) / 100), attributes: { unit_of_measurement: 'kWh' } };
    const last = rows.filter((r) => r.t <= SC.nowMs).pop();
    for (const [k, id] of Object.entries(SC.chart.entities)) out[id] = { state: String(Math.round(rawOf(k, last))), attributes: {} };
  }
  return out;
}
const hass = { states: { ...SC.states, ...(SC.chart ? todayStates() : {}) }, config: { time_zone: 'Europe/London' }, locale: { language: 'en' }, callService: () => {}, callWS };
document.documentElement.dataset.theme = SC.theme;
const stage = document.querySelector('.stage');
for (const spec of SC.cards) {
  const wrap = document.createElement('div'); wrap.className = 'cell'; stage.appendChild(wrap);
  const el = document.createElement(spec.tag);
  el.setConfig(spec.config);
  wrap.appendChild(el);
  el.hass = hass;
  if (spec.confirm) { el._confirm = spec.confirm; el._render(); }
}
document.title = 'ready';
"""


def page(title: str, cards: list[dict], theme: str, width: int, now_ms: int, states: dict, chart_cfg: dict | None, no_data: bool = False) -> str:
    th = THEMES[theme]
    sc = {"theme": theme, "nowMs": now_ms, "cards": cards, "states": states, "chart": ({"entities": chart_cfg["entities"], "energy": chart_cfg["energy"], "today": chart_cfg["today"]} if chart_cfg else None), "noData": no_data}
    used = sorted({c["tag"] for c in cards})
    parts = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">', f"<title>{html.escape(title)}</title>",
             '<meta name="viewport" content="width=device-width,initial-scale=1">', "<style>",
             f":root{{--primary-text-color:{th['text']};--secondary-text-color:{th['text2']};--card-background-color:{th['card']};--ha-card-background:{th['card']};"
             f"--divider-color:{th['divider']};--primary-color:{th['primary']};--ha-card-border-radius:16px;--lovelace-background:{th['bg']};"
             "--paper-font-body1_-_font-family:Roboto,'Segoe UI',system-ui,sans-serif}",
             f"html,body{{margin:0;background:{th['bg']};color:{th['text']};font-family:Roboto,'Segoe UI',system-ui,sans-serif}}",
             f".stage{{box-sizing:border-box;width:{width}px;padding:12px;display:grid;gap:12px}}",
             ".cap{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--secondary-text-color);margin:0 2px}", ".cell{min-width:0}",
             "</style>", f'<script id="sc" type="application/json">{json.dumps(sc).replace("<", chr(92) + "u003c")}</script>',
             f"<script>(function(){{var n={now_ms};Date.now=function(){{return n}};}})();</script>", "</head><body>",
             f'<div class="stage"><p class="cap">{html.escape(title)}</p></div>']
    for tag in used:
        src = CARD_FILES[tag].read_text(encoding="utf-8")
        assert "</script" not in src.lower() and "<!--" not in src
        parts.append(f'<script type="module">\n{src}\n</script>')
    parts.append(f'<script type="module">\n{DRIVER}\n</script>')
    parts.append("</body></html>")
    return "\n".join(parts)


def build_pages(out: Path) -> list[dict]:
    strip_cfg = card_config("ecco_production.yaml", "custom:ecco-status-strip-card")
    chart_cfg = card_config("ecco_production.yaml", "custom:ecco-power-flow-chart-card")
    rec_cfg = card_config("ecco_geek.yaml", "custom:ecco-recovery-panel-card")
    jobs: list[dict] = []

    def add(name, title, cards, theme, width, now_ms, states, chart=None, no_data=False, height=900):
        path = out / f"{name}.html"
        path.write_text(page(title, cards, theme, width, now_ms, states, chart, no_data), encoding="utf-8", newline="\n")
        jobs.append(dict(name=name, html=path, theme=theme, width=width, height=height))

    for key, (title, over, *rest) in STRIP_SCENARIOS.items():
        now_ms = rest[0] if rest else NOW_EVENING
        for theme, width in (("dark", 390), ("dark", 1100), ("light", 390)):
            cfg = json.loads(json.dumps(strip_cfg)); cfg.pop("grid_options", None)
            add(f"strip-{key}-{theme}-{width}", f"Status strip: {title}", [dict(tag="ecco-status-strip-card", config=cfg)], theme, width, now_ms,
                states_from(strip_cfg, STRIP_BASE, over), height=520)
    for key, (title, over, *rest) in RECOVERY_SCENARIOS.items():
        confirm = rest[0] if rest else None
        for theme, width in (("dark", 390), ("dark", 1100), ("light", 390)):
            cfg = json.loads(json.dumps(rec_cfg)); cfg.pop("grid_options", None)
            add(f"recovery-{key}-{theme}-{width}", f"Recovery panel: {title}", [dict(tag="ecco-recovery-panel-card", config=cfg, confirm=confirm)], theme, width, NOW_EVENING,
                states_from(rec_cfg, RECOVERY_BASE, over), height=3700 if width < 600 else 2100)
    for period in CHART_PERIODS:
        for theme, width in (("dark", 390), ("dark", 1100), ("light", 390)):
            cfg = json.loads(json.dumps(chart_cfg)); cfg.pop("grid_options", None); cfg["default_period"] = period
            add(f"chart-{period}-{theme}-{width}", f"Power Flow chart: {period}", [dict(tag="ecco-power-flow-chart-card", config=cfg)], theme, width, NOW_AFTERNOON, {}, chart_cfg, height=900)
    cfg = json.loads(json.dumps(chart_cfg)); cfg.pop("grid_options", None)
    add("chart-no-history-dark-390", "Power Flow chart: no history held", [dict(tag="ecco-power-flow-chart-card", config=cfg)], "dark", 390, NOW_AFTERNOON, {}, chart_cfg, no_data=True, height=700)
    # the Production Overview top as a phone sees it: the strip, then the chart
    scfg = json.loads(json.dumps(strip_cfg)); scfg.pop("grid_options", None)
    ccfg = json.loads(json.dumps(chart_cfg)); ccfg.pop("grid_options", None)
    for theme in ("dark", "light"):
        add(f"overview-top-day-{theme}-390", "Production Overview, top (phone, afternoon)", [dict(tag="ecco-status-strip-card", config=scfg), dict(tag="ecco-power-flow-chart-card", config=ccfg)], theme, 390,
            NOW_AFTERNOON, states_from(strip_cfg, STRIP_BASE, {}), chart_cfg, height=1500)
    add("overview-top-night-dark-390", "Production Overview, top (phone, Gentle charging at night: the F4 button shows)",
        [dict(tag="ecco-status-strip-card", config=scfg), dict(tag="ecco-power-flow-chart-card", config=ccfg)], "dark", 390, NOW_NIGHT,
        states_from(strip_cfg, STRIP_BASE, STRIP_SCENARIOS["gentle-charging"][1]), chart_cfg, height=1500)
    return jobs


# ---------------------------------------------------------------------------------------------------------------------------
# capture
# ---------------------------------------------------------------------------------------------------------------------------
def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    raise SystemExit("no Chrome found for the headless capture")


def capture(jobs: list[dict], out: Path, profile: Path, only: str | None) -> list[Path]:
    chrome = find_chrome()
    try:
        from PIL import Image, ImageChops
    except Exception:  # noqa: BLE001
        Image = None
    shots = []
    profile.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        if only and only not in j["name"]:
            continue
        png = out / f"{j['name']}.png"
        win_w = 520 if j["width"] < 500 else 1280
        args = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
                "--force-device-scale-factor=2", f"--window-size={win_w},{j['height']}", "--virtual-time-budget=4000", f"--screenshot={png}", j["html"].as_uri()]
        subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120, check=False)
        if not png.exists():
            print("FAILED", png.name)
            continue
        if Image is not None:
            im = Image.open(png).convert("RGB")
            bg = tuple(int(THEMES[j["theme"]]["bg"][i:i + 2], 16) for i in (1, 3, 5))
            box = ImageChops.difference(im, Image.new("RGB", im.size, bg)).getbbox()
            bottom = min(im.height, (box[3] + 24) if box else im.height)
            right = min(im.width, (j["width"] + 4) * 2)
            im.crop((0, 0, right, bottom)).save(png)
        shots.append(png)
        print("captured", png.name)
    return shots


def write_index(out: Path, shots: list[Path]) -> Path:
    """One contact-sheet page (index.html) over the captured PNGs, grouped by card, for the owner's later look."""
    groups = {"overview": "Production Overview, top", "strip": "Status strip", "chart": "Power Flow chart", "recovery": "Recovery panel (Geek)"}
    parts = ["<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>ECCO WP7 render gallery</title><style>",
             "body{font-family:system-ui,sans-serif;background:#0b0e13;color:#e7ecf3;margin:16px}h2{margin:28px 0 8px}",
             ".row{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start}figure{margin:0;max-width:420px}figure.wide{max-width:900px}",
             "img{max-width:100%;border:1px solid #2a3140;border-radius:8px}figcaption{font-size:12px;color:#9aa6b8;margin-top:4px}",
             "</style></head><body><h1>ECCO WP7: Production and Geek cards, offline render gallery</h1>",
             "<p>Synthetic data, fixed clock (12 Dec 2026), the dashboards' own card configurations. Nothing here ran on a live system.</p>"]
    for key, title in groups.items():
        sel = [p for p in sorted(shots) if p.name.startswith(key + "-")]
        if not sel:
            continue
        parts.append(f"<h2>{html.escape(title)}</h2><div class=\"row\">")
        for p in sel:
            wide = p.name.endswith("-1100.png")
            parts.append(f"<figure class=\"{'wide' if wide else ''}\"><a href=\"{p.name}\"><img loading=\"lazy\" src=\"{p.name}\" alt=\"{html.escape(p.stem)}\"></a><figcaption>{html.escape(p.stem)}</figcaption></figure>")
        parts.append("</div>")
    parts.append("</body></html>")
    idx = out / "index.html"
    idx.write_text("\n".join(parts), encoding="utf-8", newline="\n")
    return idx


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--capture", action="store_true")
    ap.add_argument("--profile", type=Path, default=None, help="throw-away Chrome profile folder (default: <out>/_profile; delete afterwards)")
    ap.add_argument("--only", default=None, help="capture only pages whose name contains this text")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = build_pages(a.out)
    print(f"wrote {len(jobs)} pages to {a.out}")
    if a.capture:
        shots = capture(jobs, a.out, a.profile or (a.out / "_profile"), a.only)
        sums = a.out / "SHA256SUMS"
        sums.write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(shots)), encoding="ascii", newline="\n")
        if not a.only:
            write_index(a.out, shots)
        print(f"{len(shots)} captures, SHA256SUMS written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
