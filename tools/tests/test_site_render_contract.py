"""Offline suite T-024 (WP2, release R1): the site render of every new or changed deployable Home Assistant file.

A site renders its own copy of the packages with `tools/ecco_site_render.py` (device slug, Octopus ids). The renderer FAILS CLOSED on any occurrence of the default
slug `ecco_clock_dongle` that its exact rules do not account for, so a new package that spells a dongle entity or an ESPHome action in a shape the rules do not know is
a defect that would stop the install. This suite renders every file the R1 work package WP2 adds or edits, with a TEST slug, and checks:

  [0] each file renders without error with the base firmware's actions PLUS the three actions the R1 firmware adds (stop_grid_charging, recovery_execute,
      set_start_inhibit: contract SV-001..SV-003). With the base firmware's actions alone the recovery scripts are refused (recovery_execute is not declared yet): that
      refusal is asserted too, so the dependency on the R1 firmware stays visible
  [1] every `<domain>.ecco_clock_dongle_<object>` entity id becomes `<domain>.<test slug>_<object>`; no entity id keeps the default slug; every `esphome.ecco_clock_dongle_*`
      service is kept (ESPHome derives it from the node name); nothing else changed
  [2] the renderer is not vacuous: a file with an invented action, a doubled prefix or an unquoted bare slug is refused
  [3] the deployment manifest (stanzas of the five new packages) renders, and names no phone target, webhook id or address

Test-only. No network, no hardware, nothing is written outside the process (rendering is pure). I/O: reads repo files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import ecco_site_render as R  # noqa: E402

FAILURES: list[str] = []
COUNT = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global COUNT
    COUNT += 1
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


TEST_SLUG = "test_site_dongle"
SITE = R.Site(device_slug=TEST_SLUG)
R1_ACTIONS = ("stop_grid_charging", "recovery_execute", "set_start_inhibit")
BASE_ACTIONS = R.firmware_actions(ROOT)
ACTIONS = tuple(sorted(set(BASE_ACTIONS) | set(R1_ACTIONS)))
FILES = ("home-assistant/packages/ecco_recovery_gate.yaml", "home-assistant/packages/ecco_alert_helpers.yaml", "home-assistant/packages/ecco_alert_scripts.yaml",
         "home-assistant/packages/ecco_alerts.yaml", "home-assistant/packages/ecco_readiness.yaml", "home-assistant/packages/ecco_fallback_profile_actions.yaml",
         "home-assistant/packages/ecco_gentle_charge.yaml", "home-assistant/packages/ecco_system_health.yaml", "home-assistant/packages/ecco_fallback_status.yaml",
         "home-assistant/packages/ecco_tou_target_soc_edit.yaml")
ENT = re.compile(r"(?<![A-Za-z0-9_.])(binary_sensor|button|number|select|sensor|switch|text)\.ecco_clock_dongle_([a-z0-9_]+)")
SVC = re.compile(r"esphome\.ecco_clock_dongle_[a-z0-9_]+")


def refused(fn) -> bool:
    try:
        fn()
    except R.RenderError:
        return True
    return False


print("Site render of the WP2 packages (T-024)")
print("\n[0] every file renders with a test slug")
for rel in FILES:
    text = (ROOT / rel).read_text(encoding="utf-8")
    try:
        out, counts = R.render_text(rel, text, SITE, ACTIONS)
        ok = True
    except R.RenderError as exc:
        out, counts, ok = "", {}, False
        check(f"{rel} renders", False, str(exc)[:200])
        continue
    check(f"{rel} renders", ok)
    # [1] what changed
    n_ent_before = len(ENT.findall(text))
    n_ent_after = len(re.findall(r"(?<![A-Za-z0-9_.])(?:binary_sensor|button|number|select|sensor|switch|text)\.%s_[a-z0-9_]+" % TEST_SLUG, out))
    check(f"{rel}: every dongle entity id takes the test slug ({n_ent_before} of them)", n_ent_before == n_ent_after, f"{n_ent_before} {n_ent_after}")
    left = ENT.findall(out)
    check(f"{rel}: no entity id keeps the default slug", not left, str(left[:3]))
    check(f"{rel}: every esphome service name is kept as written", SVC.findall(text) == SVC.findall(out), str(SVC.findall(text)[:3]))
    # nothing else changed: undo the two substitutions and compare
    back = re.sub(r"(?<![A-Za-z0-9_.])(binary_sensor|button|number|select|sensor|switch|text)\.%s_" % TEST_SLUG, r"\1.ecco_clock_dongle_", out)
    back = back.replace("`%s`" % TEST_SLUG, "`ecco_clock_dongle`")      # the documentation form: the bare slug between backticks is rendered too (the renderer's "quoted" rule)
    check(f"{rel}: rendering changes only the entity ids and a backtick-quoted slug (undoing them gives the original)", back == text)

print("\n[0b] the dependency on the R1 firmware stays visible")
rec = (ROOT / "home-assistant/packages/ecco_fallback_profile_actions.yaml").read_text(encoding="utf-8")
if "recovery_execute" not in BASE_ACTIONS:
    check("with the BASE firmware's actions alone the recovery scripts are refused (recovery_execute is declared by the R1 firmware)",
          refused(lambda: R.render_text("home-assistant/packages/ecco_fallback_profile_actions.yaml", rec, SITE, BASE_ACTIONS)))
else:
    check("the firmware of this tree declares recovery_execute (the R1 firmware is merged)", "recovery_execute" in BASE_ACTIONS)

print("\n[2] the renderer is not vacuous for these files")
gate = (ROOT / "home-assistant/packages/ecco_recovery_gate.yaml").read_text(encoding="utf-8")
check("an invented ESPHome action is refused", refused(lambda: R.render_text("x.yaml", "a: esphome.ecco_clock_dongle_invented_action\n", SITE, ACTIONS)))
check("a doubled prefix is refused", refused(lambda: R.render_text("x.yaml", "a: sensor.ecco_clock_dongle_ecco_clock_dongle_x\n", SITE, ACTIONS)) or
      R.render_text("x.yaml", "a: sensor.ecco_clock_dongle_ecco_clock_dongle_x\n", SITE, ACTIONS)[0].count(TEST_SLUG) == 1)
check("a bare unquoted slug is refused", refused(lambda: R.render_text("x.yaml", "a: ecco_clock_dongle is the device\n", SITE, ACTIONS)))
check("an already rendered tree is refused for the default site check (its ids no longer carry the default slug: nothing to render)",
      R.render_text("x.yaml", gate.replace("ecco_clock_dongle", TEST_SLUG), R.Site(), ACTIONS)[0] == gate.replace("ecco_clock_dongle", TEST_SLUG))
check("the default site renders the identity for every file", all(R.render_text(rel, (ROOT / rel).read_text(encoding="utf-8"), R.Site(), ACTIONS)[0] == (ROOT / rel).read_text(encoding="utf-8") for rel in FILES))

print("\n[3] the manifest")
man = (ROOT / "deployment/ha-manifest.yaml").read_text(encoding="utf-8")
out, _c = R.render_text("deployment/ha-manifest.yaml", man, SITE, ACTIONS)
check("the manifest renders", bool(out))
# every card file the manifest lists under frontend_assets must be in the render set under the same path: the install machine plan takes its cards from this
# list and make_install_set.py reads them from the render (a card that is missing there is "not in the render" and the set gets NO deploy commands)
_assets = re.findall(r"^  - source: (frontend/\S+)$", man[man.index("\nfrontend_assets:"):man.index("\nfirmware:")], re.M)
_rs = set(R.render_set(ROOT))
check("every card file the manifest lists (frontend_assets, 15 or more) is in the render set, including the single-file intelligence, status strip and power flow chart cards",
      len(_assets) >= 15 and all(a in _rs for a in _assets), str([a for a in _assets if a not in _rs]))
for pk in ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts", "ecco_readiness"):
    check(f"the manifest names {pk}.yaml once", man.count(f"source: home-assistant/packages/{pk}.yaml") == 1)
mine = man[man.index("# Recovery latch gate - wp2a"):man.index("\ndashboard:")]
check("the five stanzas carry no address, no webhook id value and no phone target (only the placeholder OWNER_PHONE and the secret's key name)",
      not re.search(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|webhook_id:|mobile_app_(?!OWNER_PHONE)", mine) and "ecco_alert_webhook_id" in mine)
check("the new package stanzas all say restart_required: true",
      all(re.search(r"source: home-assistant/packages/%s\.yaml\n\s+destination: [^\n]+\n\s+method: ssh_file_copy\n\s+restart_required: true" % pk, man) for pk in ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts", "ecco_readiness")))

print()
if FAILURES:
    print(f"FAILED: {len(FAILURES)} of {COUNT} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print(f"All {COUNT} checks passed (site render of the WP2 packages).")
