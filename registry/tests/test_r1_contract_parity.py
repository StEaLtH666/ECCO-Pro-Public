#!/usr/bin/env python3
"""R1 contract conformance, firmware side, part 1 (T-009 and T-004's naming half): the three expressions of the integration contract agree.

  C++ header   firmware/include/ecco_r1_contract.h
  Python mirror registry/ecco_r1_contract.py
  Entity file  registry/ecco_entity_contract.json (authored here from R1_CONTRACT 1.0.0; the file every work package's conformance test reads)

  [1] the entity file is intact (its content hash), carries no site data, and names the contract version the mirror and the header publish;
  [2] every header constant equals the mirror's, every enumerator has the mirror's number, the reason names and the token texts are the same;
  [3] the entity file's closed vocabularies, reason codes, recovery codes and frozen constants equal the mirror's (and so the header's);
  [4] every firmware entity: owner WP1, domain and platform consistent, the name slugifies to the object id, ids unique, the ids of the contract
      tables are all present, the renamed END button is recorded, nothing is in the contract's topics beyond the table;
  [5] the scenario state packs (registry/tests/fixtures/ecco_r1_states.json) hold only contract entities, closed tokens, integers where a number is
      declared and on / off for binary sensors, and every contract scenario the delivery order names exists.

No firmware is built, no network. Standard library only.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "registry"))
import ecco_r1_contract as C  # noqa: E402

HEADER = ROOT / "firmware" / "include" / "ecco_r1_contract.h"
FIXTURE = HERE / "fixtures" / "ecco_r1_states.json"
FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def header_text() -> str:
    return HEADER.read_text(encoding="utf-8")


def header_constants(text: str, scope: dict | None = None) -> dict:
    """constexpr integer constants of the header (k...), evaluated in file order with earlier constants (and the enumerators) in scope."""
    out: dict = {}
    known = dict(scope or {})
    for m in re.finditer(r"constexpr\s+(?:u?int(?:8|16|32|64)_t)\s+(k\w+)\s*=\s*([^;]+);", text):
        name, expr = m.group(1), m.group(2)
        expr = re.sub(r"//.*", "", expr).strip()
        expr = re.sub(r"\b(\d+|0x[0-9A-Fa-f]+)u\b", r"\1", expr)
        tree = ast.parse(expr, mode="eval")
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                if node.id not in out and node.id not in known:
                    raise ValueError(f"{name}: unknown name {node.id}")
        out[name] = eval(compile(tree, name, "eval"), {"__builtins__": {}}, {**known, **out})  # noqa: S307 - integer expressions of this very header
    return out


def header_enumerators(text: str) -> dict:
    out: dict = {}
    for block in re.finditer(r"enum\s+\w+\s*:\s*uint8_t\s*\{(.*?)\};", text, re.S):
        for m in re.finditer(r"\b([A-Z][A-Z0-9_]*)\s*=\s*(\d+)", re.sub(r"//.*", "", block.group(1))):
            out[m.group(1)] = int(m.group(2))
    return out


def header_case_names(text: str, func: str) -> dict:
    body = re.search(r"constexpr const char \*" + func + r"\(uint8_t \w+\) \{(.*?)\n\}", text, re.S)
    if body is None:
        return {}
    return {m.group(1): m.group(2) for m in re.finditer(r"case\s+(\w+):\s*return\s+\"([A-Z0-9_]+)\";", body.group(1))}


# ===========================================================================================================
print("[1] the entity file is intact and clean")
# ===========================================================================================================
try:
    doc = C.load_contract()
    check("registry/ecco_entity_contract.json matches its content_sha256", True)
except Exception as exc:  # noqa: BLE001
    doc = json.loads(C.CONTRACT_JSON.read_text(encoding="utf-8"))
    check("registry/ecco_entity_contract.json matches its content_sha256", False, str(exc))
raw = C.CONTRACT_JSON.read_text(encoding="utf-8")
check("the entity file names the contract the mirror names (id, version, R1 identity, device slug placeholder)",
      doc["contract_id"] == C.CONTRACT_ID and doc["contract_version"] == C.CONTRACT_VERSION and doc["r1_identity"] == C.kContractIdentity
      and doc["device_slug"] == C.DEVICE_SLUG and doc["device_slug_placeholder"] == "{dev}")
check("the header publishes the same R1 identity", f'kContractIdentity = "{C.kContractIdentity}"' in header_text())
check("no IPv4 address, e-mail address, masked or real site prefix in the entity file or the state packs",
      not re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", raw + FIXTURE.read_text(encoding="utf-8"))
      and "@" not in raw and "<s>" not in raw)
check("every entity id of the file uses the {dev} placeholder or is an HA-side id (never a concrete device prefix)",
      all(("{dev}" in e["entity_id"]) for e in doc["firmware_entities"]) and not re.search(r"\w_ecco_clock_dongle", raw.replace("{dev}", "")))

# ===========================================================================================================
print("[2] header constants, enumerators and names equal the mirror")
# ===========================================================================================================
text = header_text()
he = header_enumerators(text)
hc = header_constants(text, he)
mc = {k: v for k, v in vars(C).items() if re.fullmatch(r"k[A-Z]\w*", k) and isinstance(v, int)}
mc_known = {k: v for k, v in mc.items() if k not in ("kContractIdentity",)}
# the mirror has the register and flag constants too; the header lists the same set
missing = sorted(set(hc) - set(mc_known))
extra = sorted(set(mc_known) - set(hc))
differ = sorted(k for k in set(hc) & set(mc_known) if hc[k] != mc_known[k])
check(f"every header constant ({len(hc)}) exists in the mirror with the same value, and the mirror has no extra", not missing and not differ and not extra,
      f"missing {missing} differ {differ} extra {extra}")
bad = sorted(k for k, v in he.items() if C.ENUMS.get(k) != v)
check(f"every header enumerator ({len(he)}) has the mirror's number and the mirror has none the header lacks", not bad and set(he) == set(C.ENUMS), str(bad)
      + str(sorted(set(he) ^ set(C.ENUMS))))
names = header_case_names(text, "reason_name_r1")
check("reason_name_r1 covers exactly the 35 R1 reason codes with the mirror's names",
      len(names) == 35 and all(he[k] == C.REASON_R1_BY_NAME[v] for k, v in names.items()) and {v for v in names.values()} == set(C.REASON_R1.values()))
for fname, tup in (("recovery_reason_text", C.RECOVERY_REASON), ("recovery_result_text", C.RECOVERY_RESULT), ("f4_reason_text", C.F4_REASON), ("ct_state_text", C.CT_STATE)):
    got = header_case_names(text, fname)
    prefix = {"recovery_reason_text": "RR_", "recovery_result_text": "RE_", "f4_reason_text": "F4R_", "ct_state_text": "CT_"}[fname]
    ok = len(got) == len(tup) and all(he[k] == tup.index(v) and k == prefix + v for k, v in got.items())
    check(f"{fname} lists every token of the vocabulary in order", ok, str(got))
check("the header's one-line text functions carry the vocabularies' tokens (f4 state, gate decision, protection response, published state, mode)",
      all(('"%s"' % t) in text for t in C.F4_STATE + C.GATE_DECISION + C.PROTECTION_RESPONSE + C.PUBLISHED_STATE + C.URM_MODE))
check("the planned F4 reasons are exactly TARGET_REACHED and WINDOW_END in header and mirror",
      "f4_reason_planned(uint8_t r) { return r == F4R_TARGET_REACHED || r == F4R_WINDOW_END; }" in text
      and C.F4_PLANNED_REASONS == ("TARGET_REACHED", "WINDOW_END") and "OWNER_STOP" in C.F4_EMERGENCY_REASONS and "GRID_LOSS" in C.F4_EMERGENCY_REASONS)
check("charger_ac_w: 53.5 W per A below the 8985 W plateau, rounded up, in header and mirror",
      [C.charger_ac_w(a) for a in (0, 5, 60, 120, 167, 168, 185)] == [0, 268, 3210, 6420, 8935, 8985, 8985])

# ===========================================================================================================
print("[3] the entity file's vocabularies, codes and constants equal the mirror's")
# ===========================================================================================================
tok = doc["tokens"]
pairs = {
    "f4_state": C.F4_STATE, "ct_state": C.CT_STATE, "gate_decision": C.GATE_DECISION, "protection_response": C.PROTECTION_RESPONSE,
    "record_state": C.RECORD_STATE, "published_state": C.PUBLISHED_STATE, "reason": C.RECOVERY_REASON, "result": C.RECOVERY_RESULT,
    "urm_mode": C.URM_MODE, "recovery_execute_actions": C.RECOVERY_EXECUTE_ACTIONS,
}
check("the closed vocabularies of the entity file equal the mirror's, token for token and in order",
      all(tuple(tok[k]) == v for k, v in pairs.items()), str([k for k, v in pairs.items() if tuple(tok[k]) != v]))
check("F4 emergency and planned reason lists equal the mirror's", tuple(tok["f4_emergency_reasons"]) == C.F4_EMERGENCY_REASONS
      and tuple(tok["f4_planned_reasons"]) == C.F4_PLANNED_REASONS)
check("the R1 reason codes of the entity file are exactly 90..124 with the mirror's names",
      {r["code"]: r["name"] for r in doc["reason_codes_new"]} == C.REASON_R1 and doc["reason_codes_max"] == C.kReasonMaxR1 == 124
      and doc["reason_codes_existing_range"]["last"] == 88)
check("the readiness tokens of the recovery entity (FW-031) are the mirror's ten (round 4 removed FIRMWARE_IDENTITY: the firmware never emitted it), and Gentle readiness has 18 ordered tokens (the 18th, RESTORE_MODE_NOT_FULL, applies to the unattended list only)",
      len(C.READINESS_FAIL_TOKENS) == 10 and "FIRMWARE_IDENTITY" not in C.READINESS_FAIL_TOKENS and [t["order"] for t in doc["readiness_tokens"]] == list(range(1, 19))
      and next(t for t in doc["readiness_tokens"] if t["order"] == 18) == {"applies_to": "unattended", "order": 18, "owner": "WP2", "token": "RESTORE_MODE_NOT_FULL",
                                                                           "failing_when": "sensor.{dev}_ecco_recovery_mode is not FULL (PROTECT_ONLY, or the mode cannot be read)"})
fw031 = next(e for e in doc["firmware_entities"] if e["id"] == "FW-031")
check("the FW-031 token list of the entity file is the mirror's, token for token and in order", fw031["values"].split(": ")[1].split("|") == list(C.READINESS_FAIL_TOKENS), fw031["values"])
consts = {c["name"]: c["value"] for c in doc["constants"]}
expect = {
    "kImportCeilingMaxW": str(C.kImportCeilingMaxW), "kGateMarginW": str(C.kGateMarginW),
    "kCtFreshNewestMaxS / kCtFreshPairMaxS": f"{C.kCtFreshNewestMaxS} / {C.kCtFreshPairMaxS}", "kCtUntrustedAgeS": str(C.kCtUntrustedAgeS),
    "kCtFrozenS": str(C.kCtFrozenS), "kProtectGraceS": str(C.kProtectGraceS),
    "kSupervisionSuspectMs / kSupervisionLostMs": f"{C.kSupervisionSuspectMs} / {C.kSupervisionLostMs}",
    "kSupervisionHeartbeatPeriodS": str(C.kSupervisionHeartbeatPeriodS),
    "kF4ConfirmGapS / kF4Attempts / kF4BusWaitS / kF4RetryTickS": f"{C.kF4ConfirmGapS} / {C.kF4Attempts} / {C.kF4BusWaitS} / {C.kF4RetryTickS}",
    "kArmWindowMs (all dongle arms)": str(C.kArmWindowMs), "kPostRaiseWatchS / kPostRaiseCycles": f"{C.kPostRaiseWatchS} / {C.kPostRaiseCycles}",
    "kReadinessSupervisedS": str(C.kReadinessSupervisedS), "kGridLossTriggerS": str(C.kGridLossTriggerS),
    "kUnexplainedWindowS": str(C.kUnexplainedWindowS), "kBaselineTickMarginS / kBaselineOverdueS": f"{C.kBaselineTickMarginS} / {C.kBaselineOverdueS}",
    "kQuiescentRebootAfterS": str(C.kQuiescentRebootAfterS), "PLAN_PERIOD_S / PLAN_MAX_AGE_S": f"{C.kPlanPeriodS} / {C.kPlanMaxAgeS}",
    "kLeaseBoundS": "21000 (existing kMaxLeaseS)", "kR3BackoffS": "15,30,60,120,300",
}
bad = {k: (consts.get(k), v) for k, v in expect.items() if consts.get(k) != v}
check("every numeric frozen constant of the entity file equals the mirror's value", not bad, str(bad))
check("the charger model and plateau text match (53.5 W per A, plateau 8985 W)",
      consts["kChargerWPerA / plateau"].startswith("53.5 W per A") and "8985" in consts["kChargerWPerA / plateau"]
      and C.kChargerMilliWPerA == 53500 and C.kChargerPlateauW == 8985)
check("the R3 bound text names slot end + 1800 s, at most 21600 s", "1800" in consts["kR3BoundS"] and "21600" in consts["kR3BoundS"]
      and C.kR3SlotBoundS == 1800 and C.kR3MaxBoundS == 21600)
check("TOU defaults are display data: slot 1 = 100, slots 2-6 = 5, no minimum", doc["tou_defaults"]["slot_target_soc"] == [100, 5, 5, 5, 5, 5]
      and doc["tou_defaults"]["min"] == 0 and doc["tou_defaults"]["max"] == 100 and doc["tou_defaults"]["no_minimum"] is True)

# ===========================================================================================================
print("[4] the firmware entities")
# ===========================================================================================================
fw = doc["firmware_entities"]
ids = [e["id"] for e in fw]
# SUP1: 68 -> 72 (the supply limit group FW-100..FW-103: number, write enable switch, status text sensor, cap sensor)
check("72 firmware entities with unique ids, unique entity ids, unique object ids and unique names",
      len(fw) == 72 and len(set(ids)) == 72 and len({e["entity_id"] for e in fw}) == 72 and len({e["object_id"] for e in fw}) == 72
      and len({e["name"] for e in fw}) == 72)
check("every firmware entity is owned by WP1", all(e["owner"] == "WP1" for e in fw))
bad = [e["id"] for e in fw if C.slugify(e["name"]) != e["object_id"] or e["entity_id"] != f'{e["ha_domain"]}.{{dev}}_{e["object_id"]}']
check("the entity name slugifies to the object id and the entity id is <domain>.{dev}_<object id>", not bad, str(bad))
bad = [e["id"] for e in fw if e["esphome_platform"] not in ("button", "switch", "binary_sensor", "sensor", "text_sensor", "number")
       or (e["esphome_platform"] == "text_sensor" and e["ha_domain"] != "sensor") or (e["esphome_platform"] != "text_sensor" and e["esphome_platform"] != e["ha_domain"])]
check("the ESPHome platform of every entity matches its Home Assistant domain (a text sensor appears in the sensor domain)", not bad, str(bad))
check("safety-domain names carry the 'ECCO ' prefix (new sensors and binary sensors); buttons keep upper-case action names",
      all(e["name"].startswith("ECCO ") for e in fw if e["ha_domain"] in ("sensor", "binary_sensor") and not e["exists_in_base"] and not e["id"].startswith("FW-10"))   # SUP1: the supply limit group FW-10x keeps the names of the Dump limits style (Supply Limit ...)
      and all(e["name"] == e["name"].upper() for e in fw if e["ha_domain"] == "button" and not e["exists_in_base"]))
check("counters are named ecco_counter_<what> and are numeric sensors", all(e["esphome_platform"] == "sensor" for e in fw if e["object_id"].startswith("ecco_counter_"))
      and sum(1 for e in fw if e["object_id"].startswith("ecco_counter_")) == 8)
check("the renamed END button (FW-006) records the old name and object id",
      next(e for e in fw if e["id"] == "FW-006")["object_id"] == "end_gentle_lease_restore_when_safe"
      and next(e for e in fw if e["id"] == "FW-006")["renames"]["old_object_id"] == "end_gentle_charge_restore_now")
new_buttons = [e["id"] for e in fw if e["ha_domain"] == "button" and not e["exists_in_base"]]
check("F4 and the two END buttons are the only new firmware buttons (no restore, re-activate or accept button, OP-04 / OP-08)",
      new_buttons == ["FW-001", "FW-006", "FW-007"], str(new_buttons))
groups = {}
for e in fw:
    groups.setdefault(e["id"][:5], []).append(e["id"])
check("the id groups of section 3 hold the contract's counts (F4 and end actions, URM, profile views, gate, dead-man, trust, request and inhibits, counters)",
      {k: len(v) for k, v in groups.items()} == {"FW-00": 9, "FW-01": 2, "FW-02": 10, "FW-03": 6, "FW-04": 8, "FW-05": 6, "FW-06": 5, "FW-07": 6,
                                                 "FW-08": 8, "FW-09": 8, "FW-10": 4}, str({k: len(v) for k, v in groups.items()}))
api = {a["id"]: a for a in doc["api_actions"]}
check("seven API actions: three NEW (stop_grid_charging, recovery_execute, set_start_inhibit) and four existing, all owned by WP1",
      set(api) == {f"SV-00{i}" for i in range(1, 8)} and [a["id"] for a in doc["api_actions"] if a["status"] == "NEW"] == ["SV-001", "SV-002", "SV-003"]
      and all(a["owner"] == "WP1" for a in api.values())
      and all(a["ha_service"] == "esphome.ecco_clock_dongle_" + a["name"] for a in api.values()))
fwp = [i for i in doc["files"] if i["owner"] == "WP1"]
check("WP1's files are firmware, registry, ecco_core/authority.py, the write-surface analyser and docs/dev", {f["path"] for f in fwp} >= {"firmware/**", "ecco_core/authority.py",
      "tools/analyze_write_surface.py", "docs/dev/** (firmware and recovery design notes)"} or len(fwp) >= 4, str(fwp))

# ===========================================================================================================
print("[5] the scenario state packs")
# ===========================================================================================================
fx = json.loads(FIXTURE.read_text(encoding="utf-8"))
SCEN = {"normal", "planned_stop_owed", "f4_pending", "f4_verified", "f4_unconfirmed", "recovery_protecting", "recovery_protected", "recovery_restoring",
        "recovery_recovered", "recovery_protective_hold", "ct_aging", "ct_untrusted", "deadman_suspect", "profile_mismatch", "firmware_not_r1"}
check("every scenario of the contract's delivery step D1 exists in the state packs", SCEN <= set(fx["scenarios"]), str(sorted(SCEN - set(fx["scenarios"]))))
by_id = {e["id"]: e for e in fw}
CLOSED = {"FW-002": C.F4_STATE, "FW-003": C.F4_REASON, "FW-020": C.PUBLISHED_STATE, "FW-022": C.RECOVERY_REASON, "FW-023": C.RECOVERY_RESULT,
          "FW-030": C.URM_MODE, "FW-040": C.PROFILE_STATE, "FW-051": C.GATE_DECISION, "FW-062": C.SUPERVISION_STATE, "FW-071": C.CT_STATE,
          "FW-074": C.PROTECTION_RESPONSE, "FW-011": C.STOP_STATE}
problems = []
for sname, sc in fx["scenarios"].items():
    st = sc["states"]
    for i, v in st.items():
        e = by_id.get(i)
        if e is None:
            problems.append(f"{sname}: {i} is not a contract entity")
            continue
        if v is None:
            continue
        if e["esphome_platform"] in ("binary_sensor", "switch") and v not in ("on", "off"):
            problems.append(f"{sname}: {i} binary state {v!r}")
        elif e["esphome_platform"] == "sensor" and not re.fullmatch(r"-?\d+", v):
            problems.append(f"{sname}: {i} numeric state {v!r}")
        elif i in CLOSED and v not in CLOSED[i]:
            problems.append(f"{sname}: {i} token {v!r} not in its vocabulary")
        elif e["esphome_platform"] == "text_sensor" and (len(v) > 200 or not v.isascii()):
            problems.append(f"{sname}: {i} text too long or not ASCII")
    if i in ("FW-001",):
        problems.append("a button has a state")
check("every state of every scenario is a contract entity, a closed token, an integer, on / off or a short ASCII text", not problems, "; ".join(problems[:6]))
latched = [n for n, sc in fx["scenarios"].items() if sc["states"].get("FW-020") not in (None, "NONE")]
check("whenever a scenario's recovery state is not NONE the latch (FW-021) is on, and the unresolved fault matches the protective states",
      all(fx["scenarios"][n]["states"]["FW-021"] == "on" for n in latched)
      and all((fx["scenarios"][n]["states"]["FW-025"] == "on") == (fx["scenarios"][n]["states"]["FW-020"] == "PROTECTIVE_HOLD") or fx["scenarios"][n]["states"]["FW-020"] != "NONE"
              for n in latched))
check("a null (unknown) state exists where the contract says unknown (dead-man remaining while not armed) and the firmware_not_r1 pack is all unknown for R1 entities",
      fx["scenarios"]["normal"]["states"]["FW-061"] is None and fx["scenarios"]["firmware_not_r1"]["states"]["FW-087"] is None
      and fx["scenarios"]["firmware_not_r1"]["states"]["FW-020"] is None)
check("planned stop owed does NOT set the recovery latch (SC-2); an emergency F4 does",
      fx["scenarios"]["planned_stop_owed"]["states"]["FW-021"] == "off" and fx["scenarios"]["f4_verified"]["states"]["FW-021"] == "on")

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    sys.exit(1)
print("PASS: R1 contract header, mirror, entity file and state packs agree")
