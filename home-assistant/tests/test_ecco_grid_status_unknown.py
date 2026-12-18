#!/usr/bin/env python3
"""The Overview's Grid Status card says GRID OUTAGE only when an outage is positively established (offline; stdlib + PyYAML + node; nothing here runs Home Assistant or a browser).

Owner direction 1 of 14 Dec 2026: GRID OUTAGE is shown only when an outage is positively established; unknown or unavailable telemetry is shown as unknown, never as an outage. The
isolated Home Assistant run of lane D2 (finding D2-28) showed the installed Overview's Grid Status button-card reading ANY state other than "on" of the grid-connection flag as an outage:
an unavailable flag (the dongle down, Home Assistant just restarted) raised a red GRID OUTAGE / "Mains supply lost" banner, a false power-cut alarm. The package side already tested
`== 'off'`; the status strip and the scene shell of the Production dashboards already did the right thing. This suite proves:

  [1] the card's own JavaScript, run under node against a fake `states` object: a flag that reads off is the ONLY outage; unavailable, unknown, missing and any other word are GRID STATUS
      UNKNOWN (amber), never GRID OUTAGE and never "Mains supply lost"; on shows the normal flow words; the chip row says Disconnected / Unknown / Connected accordingly;
  [2] the text: one `known` constant (the flag reads exactly on or off), the unknown branch comes before the outage branch, and the outage sentence is reachable only through it;
  [3] the generated Production and Geek dashboards carry no Grid Status card of their own and no outage sentence: the grid state there is the status strip's and the scene shell's, both of which
      are configured with the one flag and have their own node suites (frontend/ecco-status-strip-card, frontend/ecco-scene-shell) for the exact-off rule.

This suite FAILS on the release candidate 419a49e (the card had no `known` constant: an unavailable flag drew GRID OUTAGE).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DASH = REPO / "home-assistant" / "dashboards"
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"   [{detail}]"))
    if not ok:
        FAILURES.append(name)


GRID = "binary_sensor.ecco_clock_dongle_ecco_grid_connected"
legacy_text = (DASH / "ecco_pro.yaml").read_bytes().decode("utf-8")
legacy = yaml.safe_load(legacy_text)


def cards(node, out):
    if isinstance(node, dict):
        if node.get("type") == "custom:button-card" and node.get("name") == "Grid Status":
            out.append(node)
        for v in node.values():
            cards(v, out)
    elif isinstance(node, list):
        for v in node:
            cards(v, out)
    return out


grid_cards = cards(legacy["views"], [])
print("[0] the card")
check("the installed Overview has exactly one Grid Status button-card with a body template", len(grid_cards) == 1 and "body" in grid_cards[0].get("custom_fields", {}), str(len(grid_cards)))
body = grid_cards[0]["custom_fields"]["body"] if grid_cards else ""

# ------------------------------------------------------------------------------------------------------------------------------
print("[1] the card's JavaScript under node")
NODE = shutil.which("node")
check("node is available (required, never skipped)", NODE is not None, "install Node 20 or newer")

RUNNER = r"""
const spec = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const code = spec.body.trim().replace(/^\[\[\[/, '').replace(/\]\]\]$/, '');
const fn = new Function('states', code);
const out = [];
for (const c of spec.cases) {
  const states = {};
  for (const [k, v] of Object.entries(c.states)) states[k] = { state: v, attributes: {} };
  let html = null, err = null;
  try { html = fn(states); } catch (e) { err = String(e); }
  out.push({ name: c.name, html, err });
}
process.stdout.write(JSON.stringify(out));
"""
BASE = {
    "sensor.ecco_clock_dongle_ecco_grid_voltage_l1": "231.4",
    "sensor.ecco_clock_dongle_ecco_grid_frequency": "50.01",
    "sensor.ecco_clock_dongle_ecco_grid_power_ct_clamp": "1200",
    "sensor.ecco_clock_dongle_ecco_battery_output_power": "0",
}
CASES = [{"name": n, "states": ({**BASE, GRID: v} if v is not None else dict(BASE))} for n, v in
         (("on", "on"), ("off", "off"), ("unavailable", "unavailable"), ("unknown", "unknown"), ("missing", None), ("empty", ""), ("other word", "maybe"), ("upper case off", "OFF"))]
res = {}
if NODE and body:
    p = subprocess.run([NODE, "-e", RUNNER], input=json.dumps({"body": body, "cases": CASES}).encode("utf-8"), capture_output=True, timeout=60)
    check("the card's template runs under node for every case without an error", p.returncode == 0, p.stderr.decode("utf-8", "replace")[:300])
    if p.returncode == 0:
        res = {r["name"]: r for r in json.loads(p.stdout.decode("utf-8"))}
        check("no case threw", all(r["err"] is None for r in res.values()), str([r for r in res.values() if r["err"]]))
text_of = lambda n: re.sub(r"<[^>]+>", " ", (res.get(n) or {}).get("html") or "")
html_of = lambda n: (res.get(n) or {}).get("html") or ""
check("a flag that reads off is the outage: GRID OUTAGE and 'Mains supply lost', in red, with the chip 'Grid disconnected'",
      "GRID OUTAGE" in text_of("off") and "Mains supply lost" in text_of("off") and "#ff5f6d" in html_of("off") and "Grid disconnected" in text_of("off") and "GRID STATUS UNKNOWN" not in text_of("off"))
check("a flag that reads on is the normal flow (importing 1.20 kW), no outage, no unknown, chip 'Grid connected'",
      "IMPORTING 1.20 kW" in text_of("on") and "GRID OUTAGE" not in text_of("on") and "GRID STATUS UNKNOWN" not in text_of("on") and "Grid connected" in text_of("on"))
for n in ("unavailable", "unknown", "missing", "empty", "other word", "upper case off"):
    t, h = text_of(n), html_of(n)
    check(f"{n}: GRID STATUS UNKNOWN in amber with its sentence, never GRID OUTAGE, never 'Mains supply lost', chip 'Unknown'",
          "GRID STATUS UNKNOWN" in t and "The grid connection reading is not available" in t and "#ffbd3d" in h and "GRID OUTAGE" not in t and "Mains supply lost" not in t and "#ff5f6d" not in h
          and re.search(r">\s*Unknown\s*<", h) is not None, t.strip()[:160])
check("the amber unknown banner is the same amber as the card's other unknown banner (GRID POWER UNKNOWN)", "#ffbd3d" in body and body.count("rgba(255,189,61,.10)") == 2)

# ------------------------------------------------------------------------------------------------------------------------------
print("[2] the text of the card")
check("one constant `known` says the flag reads exactly on or off", body.count("const known = gridState === 'on' || gridState === 'off';") == 1)
i_known, i_unknown, i_outage = body.find("if (!known) {"), body.find("GRID STATUS UNKNOWN"), body.find("flow = 'GRID OUTAGE';")
check("the unknown branch comes first and the outage sentence is reachable only through `else if (!on)` behind it", 0 < i_known < i_unknown < i_outage and body.count("} else if (!on) {") == 1
      and body.find("} else if (!on) {") < i_outage and body.count("GRID OUTAGE") == 1 and body.count("Mains supply lost") == 1)
check("no branch tests the flag with a bare `if (!on)` any more (that was the false outage)", "if (!on) {" not in body.replace("else if (!on) {", ""))

# ------------------------------------------------------------------------------------------------------------------------------
print("[3] the generated dashboards")
prod_text = (DASH / "ecco_production.yaml").read_bytes().decode("utf-8")
geek_text = (DASH / "ecco_geek.yaml").read_bytes().decode("utf-8")
for nm, t in (("production", prod_text), ("geek", geek_text)):
    check(f"{nm}: no Grid Status button-card, no outage banner and no outage sentence of its own (the grid state is the strip's and the shell's)",
          not cards(yaml.safe_load(t)["views"], []) and "GRID OUTAGE" not in t and "Mains supply lost" not in t, nm)
prod = yaml.safe_load(prod_text)
strips, shells = [], []


def walk(node):
    if isinstance(node, dict):
        if node.get("type") == "custom:ecco-status-strip-card":
            strips.append(node)
        if node.get("type") == "custom:ecco-scene-shell":
            shells.append(node)
        for v in node.values():
            walk(v)
    elif isinstance(node, list):
        for v in node:
            walk(v)


walk(prod["views"])
check("every Production strip and every scene shell reads the one grid-connection flag (the cards decide GRID OUTAGE on an exact off; their node suites prove it)",
      # CHANGED DELIBERATELY (the owner's decision of 18 Dec 2026, the real house on the main page): the eighth Production view, Real House, is gone (SEVEN strips, one per view), and the Overview no longer hosts a
      # scene shell (FOUR shells: Gentle, Charge and export, Intelligence, Power flow); the strips and the remaining shells all still read the one grid-connection flag
      len(strips) == 7 and all(s["entities"].get("grid_connected") == GRID for s in strips) and len(shells) == 4 and all(s["nodes"].get("grid_outage") == GRID for s in shells),
      f"{len(strips)} strips, {len(shells)} shells")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for n in FAILURES:
        print(f"  - {n}")
    sys.exit(1)
print("All Grid Status checks passed.")
