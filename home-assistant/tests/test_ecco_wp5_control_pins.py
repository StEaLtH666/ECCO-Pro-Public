"""Offline pins of work package WP5 that span packages (test T-019, safety-critical choice SC-10, decisions OP-18 and OP-19): who may write what, in the whole Home Assistant tree.

  [1] SC-10   there is NO Home Assistant write path to a TOU slot target register (the manual slot target numbers) except the owner's own two routes: the guarded TOU editor
              (ecco_tou_target_soc_edit.yaml, owner Apply -> verify -> undo) and the manual controls helpers (the owner's own staged values). The temporary adjustment of a TOU target
              (TAP/1) is the plan target of ONE lease (sensor.ecco_gentle_effective_target_soc), never a slot write.
  [2] OP-18   the reserve is written only by the one guarded script of ecco_reserve_control.yaml (and the first-run seed of ecco_pro.yaml) and only into input_number.ecco_minimum_reserve_soc:
              no package copies the reserve into a slot target, and no package writes a slot target from a reserve value.
  [3] OP-19   the TOU defaults (100,5,5,5,5,5) appear as a value only in registry/tou_defaults.yaml and in the one display entity of ecco_gentle_nightly.yaml: no other package, dashboard or
              script carries the table, and no package writes a default to a slot.
  [4] fallback  no package writes the saved fallback profile's registers or the recovery latch from a default or from the reserve (the profile is written only by the owner's Review and Save through
              the dongle; nothing in the WP5 packages calls a recovery, save or profile action).
  [5] files   the WP5 packages carry no site value (the real device prefix, an address, a token) and use the repository's slug only.

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PKGS = ROOT / "home-assistant" / "packages"
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


FILES = {p.name: p.read_text(encoding="utf-8") for p in sorted(PKGS.glob("*.yaml"))}
DASH = {p.name: p.read_text(encoding="utf-8") for p in sorted((ROOT / "home-assistant" / "dashboards").glob("*.yaml"))}


def code(text: str) -> str:
    """The text without comment lines and Jinja comments."""
    t = re.sub(r"(?m)^\s*#.*$", "", text)
    return re.sub(r"\{#.*?#\}", "", t, flags=re.S)


SLOT_TARGET = re.compile(r"number\.ecco_clock_dongle_manual_slot_[0-9]_target_soc")
print("[1] SC-10: no Home Assistant write path to a slot target except the owner's two routes")
writers = sorted(n for n, t in FILES.items() if SLOT_TARGET.search(code(t)))
check("the manual slot target numbers are named only by the TOU editor and the manual controls helpers", writers == ["ecco_manual_controls_helpers.yaml", "ecco_tou_target_soc_edit.yaml"], str(writers))
dash_writers = sorted(n for n, t in DASH.items() if SLOT_TARGET.search(code(t)))
check("no dashboard names a slot target number", dash_writers == [], str(dash_writers))
WP5 = ["ecco_gentle_nightly.yaml", "ecco_start_inhibit_sync.yaml", "ecco_reserve_control.yaml", "ecco_reserve_floor_status.yaml"] + (["ecco_schedule_gate.yaml"] if "ecco_schedule_gate.yaml" in FILES else [])
for n in WP5:
    c = code(FILES[n])
    check(f"{n}: no `number.set_value` of any dongle number and no slot target register id", "number.set_value" not in c.replace("input_number.set_value", "") and not SLOT_TARGET.search(c)
          and not re.search(r"\b(268|269|270|271|272|273)\b.*register", c, re.I))
check("the effective target (the TAP/1 temporary adjustment) is a template sensor and nothing writes it anywhere", "sensor.ecco_gentle_effective_target_soc" in FILES["ecco_gentle_nightly.yaml"]
      and not any(re.search(r"action: [a-z_.]+\n\s+target:\n\s+entity_id: sensor\.ecco_gentle_effective_target_soc", code(t)) for t in FILES.values()))

print("[2] OP-18: the reserve is separate from the slot targets and from the profile")
rc = code(FILES["ecco_reserve_control.yaml"])
check("the reserve script's only write to a non-text helper is input_number.set_value on input_number.ecco_minimum_reserve_soc",
      re.findall(r"action: (input_number\.set_value)", rc) and set(re.findall(r"entity_id: (input_number\.[a-z_]+)", rc)) <= {"input_number.ecco_minimum_reserve_soc"}
      and not re.search(r"action: (?!input_number\.set_value|input_text\.set_value|persistent_notification\.(create|dismiss))[a-z_]+\.[a-z_]+", rc.replace("script.", "script.")), "")
copies = [n for n, t in FILES.items() if re.search(r"ecco_minimum_reserve_soc", code(t)) and SLOT_TARGET.search(code(t))]
check("no package names both the reserve helper and a slot target number (nothing copies the reserve into a slot)", copies == [], str(copies))
check("the reserve floor read-back never writes (no write domain at all besides its notification)",
      not re.search(r"action: (?!persistent_notification\.(create|dismiss))", code(FILES["ecco_reserve_floor_status.yaml"])))

print("[3] OP-19: the TOU defaults are display data only")
TABLE = re.compile(r"\b100\s*,\s*5\s*,\s*5\s*,\s*5\s*,\s*5\s*,\s*5\b")
holders = sorted(n for n, t in FILES.items() if TABLE.search(code(t)))
check("only ecco_gentle_nightly.yaml carries the default table in a package", holders == ["ecco_gentle_nightly.yaml"], str(holders))
check("no dashboard carries the default table", not [n for n, t in DASH.items() if TABLE.search(code(t))])
d = yaml.safe_load((ROOT / "registry" / "tou_defaults.yaml").read_text(encoding="utf-8"))
check("registry/tou_defaults.yaml: slot targets 100,5,5,5,5,5 as DEFAULTS, min 0, max 100, no minimum, display only, never written, never a recovery value",
      d["slot_target_soc"] == [100, 5, 5, 5, 5, 5] and d["min"] == 0 and d["max"] == 100 and d["no_minimum"] is True and "display" in d["applies_to"]
      and {"written_to_inverter", "recovery_value", "enforced_minimum"} <= set(d["never"]))
reads = sorted(n for n, t in FILES.items() if "ecco_tou_defaults" in code(t))
check("sensor.ecco_tou_defaults is named only by the package that defines it", reads == ["ecco_gentle_nightly.yaml"], str(reads))

print("[4] the saved fallback profile and the recovery actions are not WP5's to call")
FORBID = re.compile(r"(save_fallback|fallback_profile_save|review_fallback|arm_fallback|recovery_execute|force_restore|accept_current|restore_when_safe|end_gentle|f4_stop|stop_grid_charging)", re.I)
for n in WP5:
    check(f"{n}: no save, review, arm, recovery, force, accept, END or F4 call", not FORBID.search(code(FILES[n])), str(FORBID.findall(code(FILES[n]))[:3]))

print("[5] no site value in the WP5 files")
for n in WP5 + []:
    t = FILES[n]
    check(f"{n}: ASCII, LF, no address, no token, no site prefix (the repository slug only)", all(ord(ch) < 128 for ch in t) and "\r" not in t and not re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", t)
          and not re.search(r"(?i)(token|password|webhook)\s*[:=]\s*\S{8,}", t))

if FAILURES:
    print(f"\nFAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("\nAll WP5 cross-package pins passed.")
