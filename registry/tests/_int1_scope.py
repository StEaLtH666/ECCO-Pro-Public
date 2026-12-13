"""int1 (the coordinator's integration entry for the v1 release candidate, part A). Read only, offline, nothing installed.
CHAIN-PINNED edit: the deployment manifest (one package stanza for the WP6 intent package, three frontend_assets stanzas for the WP7 cards and two dashboard stanzas for the WP7
generated dashboards: WP6 handover section 4 and WP7 CCR-2). FROZEN edits (PEX), each an exact allow-list addition made by the integrator and nothing else:
registry/tests/test_free_power_recovery_evidence.py (WP7 CCR-1: the two Gentle recovery button ids are exempt from the recovery-token scan in the ONE file
home-assistant/dashboards/ecco_geek.yaml, by exact id, with two new checks) and registry/tests/test_fallback_recovery_dashboard.py (WP7 CCR-3: the two generated dashboards are named
holders of the reserved fall-back words and the Geek dashboard an arm-switch holder, line for line like ecco_pro.yaml; WP5 SV-003: the start-inhibit sync is the fourth named
esphome caller, restricted to set_start_inhibit). BANNED_FILES: the two generated dashboards, which reuse the legacy Overview's cards byte for byte and so spell the same reserved
fall-back ids as ecco_pro.yaml. ADDED: this module and WP6's intent package with its simulator and suite (the folder pins of the packages suites read the pub0-era package SET; an
undeclared new package fails them). ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair, generated from the real diff and round-trip checked; each
reverter raises unless each of its edits is present exactly once. The post-export chain entry `int1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py)
carries them; its fingerprint is sealed with _pex.sealed and must be sealed again if another entry merges before it (the integrator re-links and re-seals in merge order), and its
manifest checkpoint recomputed.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'int1'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_intent.yaml',
    'home-assistant/tests/_intent_sim.py',
    'home-assistant/tests/test_ecco_intent_package.py',
    'registry/tests/_int1_scope.py',
})

# The files that may carry the reserved fall-back / fail-back tokens in addition to those the earlier entries declare.
BANNED_FILES = frozenset({
    'home-assistant/dashboards/ecco_geek.yaml',
    'home-assistant/dashboards/ecco_production.yaml',
})


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"{ID} scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def _revert(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in reversed(list(enumerate(edits))):
        out = _swap(out, after, before, f"{what} edit {k}", "present")
    for k, (before, _after) in enumerate(edits):
        n = out.count(before)
        if n != 1:
            raise AssertionError(f"{ID} scope: {what} anchor {k} must be unique once the edits are removed, found {n}x")
    return out


def _apply(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in enumerate(edits):
        if after in out:
            raise AssertionError(f"{ID} scope: {what} edit {k} is already present")
        out = _swap(out, before, after, f"{what} anchor {k}", "found")
    return out


# ---- (chain-pinned edit) deployment/ha-manifest.yaml -------------------------------------------------------------
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""



dashboard:
"""),
     _blk(r"""


  # Intent layer - int1 (WP6, contract ids HA-120 to HA-124; READ-ONLY; NOT installed, NOT LIVE-PROVEN). Five display and advice template sensors that hand
  # Intelligence's tonight target, latest finish, status, Dump window and PV dampening factor to the control side (the Gentle nightly scheduler reads the target and
  # falls back to the configured target when they are unavailable or STALE). Template sensors only: no helper, script, automation, service call or write of any kind,
  # and no dongle entity is read. Install = copy the file and reload Template entities; no restart. The v1 Intelligence integration (custom_components/ecco_intelligence,
  # the 61-file kit with the scoring block of the diagnostics download) installs by its own kit route, as the SHADOW, Ghost and power-balance kits did, and is not listed here.
  - source: home-assistant/packages/ecco_intent.yaml
    destination: /config/packages/ecco_intent.yaml
    method: ssh_file_copy
    restart_required: false


dashboard:
""")),
    (_blk(r"""
    resource_url: /local/ecco/ecco-intelligence-card.js

firmware:
"""),
     _blk(r"""
    resource_url: /local/ecco/ecco-intelligence-card.js
  # Status strip card - int1 (WP7; NOT installed, NOT LIVE-PROVEN): one plain-language state, tonight's plan, the recovery banner while the latch is on and, only while a
  # lease, an owed stop, the dead-man or the latch is on, the one F4 stop control. A single dependency-free ES module (no dist build step). Copying the file and
  # registering the resource stay deliberate manual steps.
  - source: frontend/ecco-status-strip-card/ecco-status-strip-card.js
    destination: /config/www/ecco/ecco-status-strip-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-status-strip-card.js
  # Power Flow chart card - int1 (WP7; NOT installed, NOT LIVE-PROVEN; read-only): ONE chart definition with six periods (Today, Yesterday, This week, This month, This year,
  # Last year), previous / next navigation, recorder history for the day views and long-term statistics of the energy counters for the long periods. Replaces the three
  # ApexCharts copies in the new dashboards. A single dependency-free ES module (no dist build step). Resource registration stays a manual step.
  - source: frontend/ecco-power-flow-chart-card/ecco-power-flow-chart-card.js
    destination: /config/www/ecco/ecco-power-flow-chart-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-power-flow-chart-card.js
  # Recovery panel card - int1 (WP7; NOT installed, NOT LIVE-PROVEN): the Universal Recovery state, record, journal and readiness checks, and the operator controls (restore
  # the saved profile, re-activate, accept, set mode, END, the two Gentle recovery buttons) which act ONLY through the contract's guarded scripts and buttons and always behind
  # a confirmation naming the event or profile generation. Admin Geek dashboard only. A single dependency-free ES module (no dist build step). Resource registration stays manual.
  - source: frontend/ecco-recovery-panel-card/ecco-recovery-panel-card.js
    destination: /config/www/ecco/ecco-recovery-panel-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-recovery-panel-card.js

firmware:
""")),
    (_blk(r"""


# Committed Lovelace custom-card dist assets. Only the Energy Actions card
"""),
     _blk(r"""


# Production and Geek dashboards - int1 (WP7; NOT installed, NOT LIVE-PROVEN). Both are GENERATED from ecco_pro.yaml by home-assistant/dashboards/build_product_dashboards.py
# (run it with --write after any change to ecco_pro.yaml), so every existing card is reused byte for byte; ecco_pro.yaml itself is not edited. Production is the everyday
# view (Overview, Intelligence, Settings and Scheduling, System Health); Geek is registered with "Require admin". Each destination needs its own host dashboard-guard policy
# entry (tools/ecco_dashboard_guard.py make-policy) and the three new card resources registered first; neither dashboard replaces the live one.
production_dashboard:
  source: home-assistant/dashboards/ecco_production.yaml
  destination: /config/ecco/dashboards/ecco_production.yaml
  method: ssh_file_copy_staged
  restart_required: false
  activation_required: true
geek_dashboard:
  source: home-assistant/dashboards/ecco_geek.yaml
  destination: /config/ecco/dashboards/ecco_geek.yaml
  method: ssh_file_copy_staged
  restart_required: false
  activation_required: true

# Committed Lovelace custom-card dist assets. Only the Energy Actions card
""")),
)


def pre_int1_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly int1's edits undone (a reverter of chain entry int1, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_int1_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_int1_manifest(text: str) -> str:
    """Applies int1's edits to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_int1_manifest,
}

# ---- (PEX frozen edit) registry/tests/test_free_power_recovery_evidence.py (WP7 CCR-1) -----------------------------------------
FPRE_REL = 'registry/tests/test_free_power_recovery_evidence.py'
FPRE_EDITS = (
    (_blk(r"""
)
if HA_DIR.is_dir():
"""),
     _blk(r"""
)
# 2026-12-13 (R1 integration, WP7 CCR-1; contract FW-008 and FW-009, OP-04): the ONE further exception, again exact entity-id strings inside a dashboard (a human-operated
# UI), is the Gentle charge Force restore original / Accept current state BUTTONS on the admin Geek Recovery panel (home-assistant/dashboards/ecco_geek.yaml). Narrower
# than the Dump pair: it is granted to that ONE file by name, so the Production dashboard (and any other file) carrying either id still fails, and no package or
# automation may name them. The buttons stay behind the arm switch and a confirmation naming the event or profile generation (the Recovery panel card's own rule).
GEEK_DASHBOARD_REL = "home-assistant/dashboards/ecco_geek.yaml"
GEEK_DASHBOARD_ALLOWED_GENTLE_RECOVERY_ENTITIES = (
    "button.ecco_clock_dongle_gentle_charge_force_restore_original",
    "button.ecco_clock_dongle_gentle_charge_accept_current_state",
)
if HA_DIR.is_dir():
""")),
    (_blk(r"""
                contents = contents.replace(allowed, "")
        for token in FORBIDDEN_IN_HA_TOKENS:
"""),
     _blk(r"""
                contents = contents.replace(allowed, "")
            if path.relative_to(ROOT).as_posix() == GEEK_DASHBOARD_REL:
                for allowed in GEEK_DASHBOARD_ALLOWED_GENTLE_RECOVERY_ENTITIES:
                    contents = contents.replace(allowed, "")
        for token in FORBIDDEN_IN_HA_TOKENS:
""")),
    (_blk(r"""
    check("no Home Assistant package/automation file references any recovery-execute action token", not offenders, f"{offenders}")
else:
"""),
     _blk(r"""
    check("no Home Assistant package/automation file references any recovery-execute action token", not offenders, f"{offenders}")
    # R1 integration (WP7 CCR-1): the allowance is real and exact. Both Gentle recovery button ids are spelled in the Geek dashboard (so it is not a dead exception),
    # no other file under home-assistant/ spells either, and the allowance covers nothing but those two exact ids (a variant id in the Geek dashboard still offends).
    gentle_holders = sorted({path.relative_to(ROOT).as_posix() for path in HA_DIR.rglob("*") if path.is_file()
                             for allowed in GEEK_DASHBOARD_ALLOWED_GENTLE_RECOVERY_ENTITIES
                             if allowed in path.read_text(encoding="utf-8", errors="ignore")})
    check("R1 integration (WP7 CCR-1): both Gentle recovery button ids are spelled in the Geek dashboard and in no other file under home-assistant/",
          gentle_holders == [GEEK_DASHBOARD_REL] and all(
              a in (ROOT / GEEK_DASHBOARD_REL).read_text(encoding="utf-8") for a in GEEK_DASHBOARD_ALLOWED_GENTLE_RECOVERY_ENTITIES), str(gentle_holders))
    check("R1 integration (WP7 CCR-1): the Gentle allowance is exactly two ids of the form button.ecco_clock_dongle_gentle_charge_<force_restore_original|accept_current_state>",
          GEEK_DASHBOARD_ALLOWED_GENTLE_RECOVERY_ENTITIES == (
              "button.ecco_clock_dongle_gentle_charge_force_restore_original", "button.ecco_clock_dongle_gentle_charge_accept_current_state"))
else:
""")),
)


def pre_int1_fpre(text: str) -> str:
    """test_free_power_recovery_evidence.py with exactly int1's allow-list edits undone: its text as of the entry before."""
    return _revert(text, FPRE_EDITS, FPRE_REL)


pre_int1_fpre.edits = FPRE_EDITS

# ---- (PEX frozen edit) registry/tests/test_fallback_recovery_dashboard.py (WP7 CCR-3, WP5 SV-003) ------------------------------
FRD_REL = 'registry/tests/test_fallback_recovery_dashboard.py'
FRD_EDITS = (
    (_blk(r"""
    dash_rel = "home-assistant/dashboards/ecco_pro.yaml"
    check("home-assistant/ files were read", len(holders) > 5 and dash_rel in holders, str(len(holders)))
    # FB-B3: exact, counted allowlists. HA reads the arm state (status package: the save-available gates) and a human may toggle it from the
"""),
     _blk(r"""
    dash_rel = "home-assistant/dashboards/ecco_pro.yaml"
    # R1 integration (WP7 CCR-3): the two GENERATED dashboards (home-assistant/dashboards/build_product_dashboards.py) carry the legacy Overview's cards byte for byte,
    # so they hold the same reserved tokens as ecco_pro.yaml; they are declared here as exact holders (never a pattern) and the chain entry int1 declares them as banned_files.
    GEEK_DASH_REL = "home-assistant/dashboards/ecco_geek.yaml"
    PROD_DASH_REL = "home-assistant/dashboards/ecco_production.yaml"
    check("home-assistant/ files were read", len(holders) > 5 and dash_rel in holders and GEEK_DASH_REL in holders and PROD_DASH_REL in holders, str(len(holders)))
    # FB-B3: exact, counted allowlists. HA reads the arm state (status package: the save-available gates) and a human may toggle it from the
""")),
    (_blk(r"""
    arm_files = {rel: text.count("fallback_profile_arm") for rel, text in holders.items() if "fallback_profile_arm" in text}
    check("only the dashboard (3: the card config value, the Safety read, the Safety entities row) and the status package (3: reads) name the arm switch",
          arm_files == {dash_rel: 3, STATUS_PKG: 3}, str(arm_files))
    arm_ctx = [m.group(0) for m in re.finditer(r"[^\n]*fallback_profile_arm[^\n]*", holders[dash_rel])]
"""),
     _blk(r"""
    arm_files = {rel: text.count("fallback_profile_arm") for rel, text in holders.items() if "fallback_profile_arm" in text}
    check("only the dashboard (3: the card config value, the Safety read, the Safety entities row), its generated Geek copy (the same 3, R1 integration, WP7 CCR-3) and "
          "the status package (3: reads) name the arm switch; the generated Production dashboard names it not at all",
          arm_files == {dash_rel: 3, GEEK_DASH_REL: 3, STATUS_PKG: 3}, str(arm_files))
    arm_ctx = [m.group(0) for m in re.finditer(r"[^\n]*fallback_profile_arm[^\n]*", holders[dash_rel])]
""")),
    (_blk(r"""
          and sum(1 for c in arm_ctx if "is_state(" in c) == 1 and sum(1 for c in arm_ctx if c.strip().startswith("- entity: switch.")) == 1, str(arm_ctx))
    status_arm = [m.group(0).strip() for m in re.finditer(r"[^\n]*fallback_profile_arm[^\n]*", holders[STATUS_PKG])]
"""),
     _blk(r"""
          and sum(1 for c in arm_ctx if "is_state(" in c) == 1 and sum(1 for c in arm_ctx if c.strip().startswith("- entity: switch.")) == 1, str(arm_ctx))
    arm_ctx_geek = [m.group(0) for m in re.finditer(r"[^\n]*fallback_profile_arm[^\n]*", holders[GEEK_DASH_REL])]
    check("R1 integration (WP7 CCR-3): the Geek dashboard's three arm references are the legacy dashboard's three lines, line for line (no action key on them)",
          arm_ctx_geek == arm_ctx, str(arm_ctx_geek))
    status_arm = [m.group(0).strip() for m in re.finditer(r"[^\n]*fallback_profile_arm[^\n]*", holders[STATUS_PKG])]
""")),
    (_blk(r"""
    banned_holders = sorted(rel for rel, text in holders.items() if BANNED.search(acs0_view(rel, text)))
    check("FB-B3: the reserved entity-id tokens live only in the five declared HA files (dashboard, status / actions / system-health packages)",
          banned_holders == sorted([dash_rel, STATUS_PKG, ACTIONS_PKG, HEALTH_PKG]), str(banned_holders))
    packages_calling_esphome = sorted(rel for rel, text in holders.items() if rel.startswith("home-assistant/packages/") and re.search(r"\besphome\.", text))
"""),
     _blk(r"""
    banned_holders = sorted(rel for rel, text in holders.items() if BANNED.search(acs0_view(rel, text)))
    check("FB-B3: the reserved entity-id tokens live only in the declared HA files (the dashboard and, R1 integration, its two generated copies Geek and Production; "
          "the status / actions / system-health packages)",
          banned_holders == sorted([dash_rel, GEEK_DASH_REL, PROD_DASH_REL, STATUS_PKG, ACTIONS_PKG, HEALTH_PKG]), str(banned_holders))
    packages_calling_esphome = sorted(rel for rel, text in holders.items() if rel.startswith("home-assistant/packages/") and re.search(r"\besphome\.", text))
""")),
    (_blk(r"""
    GENTLE_PKG = "home-assistant/packages/ecco_gentle_charge.yaml"   # gha1: the Gentle charge package's ONE esphome call is the plan action; it carries no fallback logic
    check("FB-B3: exactly three packages call an esphome action: the supervision heartbeat (unchanged), the operator actions package and (gha1) the Gentle charge package, "
          "which carries no fallback token",
          packages_calling_esphome == sorted([HB_PKG, ACTIONS_PKG, GENTLE_PKG])
          and not re.search(r"fallback_profile|ecco_fallback|failback_shadow", holders[GENTLE_PKG], re.I), str(packages_calling_esphome))
    hb_private = _pub0.private_view(HB_PKG, holders[HB_PKG])   # PUB0: the pin is the private package's
"""),
     _blk(r"""
    GENTLE_PKG = "home-assistant/packages/ecco_gentle_charge.yaml"   # gha1: the Gentle charge package's ONE esphome call is the plan action; it carries no fallback logic
    INHIBIT_PKG = "home-assistant/packages/ecco_start_inhibit_sync.yaml"   # R1 integration (WP5, contract SV-003 / OP-14, safety-critical choice SC-7): its ONLY esphome call is the restrictive set_start_inhibit
    check("FB-B3: exactly four packages call an esphome action: the supervision heartbeat (unchanged), the operator actions package, (gha1) the Gentle charge package and "
          "(R1 integration, SC-7) the start-inhibit sync, none of the last two carrying a fallback token",
          packages_calling_esphome == sorted([HB_PKG, ACTIONS_PKG, GENTLE_PKG, INHIBIT_PKG])
          and not re.search(r"fallback_profile|ecco_fallback|failback_shadow", holders[GENTLE_PKG], re.I)
          and not re.search(r"fallback_profile|ecco_fallback|failback_shadow", holders[INHIBIT_PKG], re.I), str(packages_calling_esphome))
    check("R1 integration (SC-7): the start-inhibit sync names exactly one esphome action, esphome.ecco_clock_dongle_set_start_inhibit (no END, Force, Accept, recovery or plan call)",
          set(re.findall(r"esphome\.[a-z0-9_]+", holders[INHIBIT_PKG])) == {"esphome.ecco_clock_dongle_set_start_inhibit"}, str(set(re.findall(r"esphome\.[a-z0-9_]+", holders[INHIBIT_PKG]))))
    hb_private = _pub0.private_view(HB_PKG, holders[HB_PKG])   # PUB0: the pin is the private package's
""")),
)


def pre_int1_frd(text: str) -> str:
    """test_fallback_recovery_dashboard.py with exactly int1's holder and caller edits undone: its text as of the entry before."""
    return _revert(text, FRD_EDITS, FRD_REL)


pre_int1_frd.edits = FRD_EDITS

# ---- (PEX frozen edit) registry/tests/test_fallback_profile_schema.py (WP7 CCR-3: the declared holder list gains the two generated dashboards) ----
FPS_REL = 'registry/tests/test_fallback_profile_schema.py'
FPS_EDITS = (
    (_blk(r"""
      str({f: strict_hits(f, t) for f, t in _acs0_text.items()}))
check("FB-B3 / FB-C3 / acs0: frontend/ carries no reserved token at all, and the declared allowlist is exactly the eleven named files (exact paths, no directory "
      "exemption; the eighth is FB-C3's HA suite, which spells ecco_fallback entity ids; the last three are acs0's editor package, model and suite, "
      "which read six reserved ids)",
      not [l for l in leaks if l.startswith("frontend/")] and sorted(CH.declared_banned_files()) == sorted([
"""),
     _blk(r"""
      str({f: strict_hits(f, t) for f, t in _acs0_text.items()}))
check("FB-B3 / FB-C3 / acs0 / int1: frontend/ carries no reserved token at all, and the declared allowlist is exactly the thirteen named files (exact paths, no directory "
      "exemption; the eighth is FB-C3's HA suite, which spells ecco_fallback entity ids; the next three are acs0's editor package, model and suite, "
      "which read six reserved ids; the last two are int1's generated Geek and Production dashboards, which reuse the legacy Overview's cards byte for byte)",
      not [l for l in leaks if l.startswith("frontend/")] and sorted(CH.declared_banned_files()) == sorted([
""")),
    (_blk(r"""
          "home-assistant/packages/ecco_tou_target_soc_edit.yaml", "home-assistant/tests/_manual_tou_sim.py",
          "home-assistant/tests/test_ecco_tou_target_soc_edit.py"])
      and CH.entry("acs0").banned_files == ACS0_FILES, str(sorted(CH.declared_banned_files())))
check("...and the LIVE firmware YAML carries exactly the banned-token occurrences that chain entries declare (none today)",
"""),
     _blk(r"""
          "home-assistant/packages/ecco_tou_target_soc_edit.yaml", "home-assistant/tests/_manual_tou_sim.py",
          "home-assistant/tests/test_ecco_tou_target_soc_edit.py",
          "home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_production.yaml"])
      and CH.entry("acs0").banned_files == ACS0_FILES
      and CH.entry("int1").banned_files == {"home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_production.yaml"}, str(sorted(CH.declared_banned_files())))
check("...and the LIVE firmware YAML carries exactly the banned-token occurrences that chain entries declare (none today)",
""")),
)


def pre_int1_fps(text: str) -> str:
    """test_fallback_profile_schema.py with exactly int1's holder-list edit undone: its text as of the entry before."""
    return _revert(text, FPS_EDITS, FPS_REL)


pre_int1_fps.edits = FPS_EDITS

# ---- (PEX frozen edit) registry/tests/test_fallback_save_scope.py (WP7 CCR-3: the leak set equals the declared holders of the earlier entries and int1) ----
FSS_REL = 'registry/tests/test_fallback_save_scope.py'
FSS_EDITS = (
    (_blk(r"""
                                                     "home-assistant/tests/test_ecco_tou_target_soc_edit.py"}
          and set(leaks) == set(CH.entry("fbb1").banned_files) | set(CH.entry("fbb3").banned_files) | set(CH.entry("fbc3").banned_files)
"""),
     _blk(r"""
                                                     "home-assistant/tests/test_ecco_tou_target_soc_edit.py"}
          # int1 (R1 integration, WP7 CCR-3): its entry declares exactly the two generated dashboards (Geek, Production), nothing else
          and set(CH.entry("int1").banned_files) == {"home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_production.yaml"}
          and set(leaks) == set(CH.entry("fbb1").banned_files) | set(CH.entry("fbb3").banned_files) | set(CH.entry("fbc3").banned_files)
""")),
    (_blk(r"""
          and set(leaks) == set(CH.entry("fbb1").banned_files) | set(CH.entry("fbb3").banned_files) | set(CH.entry("fbc3").banned_files)
          | set(CH.entry("acs0").banned_files), str(leaks))
    scan_dirs = ("firmware", "registry", "tools", "home-assistant", "frontend", "deployment", "health", "influxdb", ".github")
"""),
     _blk(r"""
          and set(leaks) == set(CH.entry("fbb1").banned_files) | set(CH.entry("fbb3").banned_files) | set(CH.entry("fbc3").banned_files)
          | set(CH.entry("acs0").banned_files) | set(CH.entry("int1").banned_files), str(leaks))
    scan_dirs = ("firmware", "registry", "tools", "home-assistant", "frontend", "deployment", "health", "influxdb", ".github")
""")),
)


def pre_int1_fss(text: str) -> str:
    """test_fallback_save_scope.py with exactly int1's holder edit undone: its text as of the entry before."""
    return _revert(text, FSS_EDITS, FSS_REL)


pre_int1_fss.edits = FSS_EDITS

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    FPRE_REL: pre_int1_fpre,
    FRD_REL: pre_int1_frd,
    FPS_REL: pre_int1_fps,
    FSS_REL: pre_int1_fss,
}
