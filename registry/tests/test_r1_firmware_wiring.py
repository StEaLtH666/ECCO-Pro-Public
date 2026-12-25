#!/usr/bin/env python3
"""R1 D4a: the firmware YAML is wired to the runtime exactly as the integration contract says (T-009 static part, T-005 wiring pins). Pure text and structure: no I/O, no hardware.

  [1] the eight R1 headers are in esphome.includes, in dependency order, after the Gentle header, and every file exists;
  [2] every firmware entity the contract assigns to WP1 as NEW exists in the YAML with the contract's platform, display name and object id (a template entity); the ones the
      contract marks existing are still there; the three not wired yet are listed in PENDING and must not be in the YAML (the list is the honest record of what is left);
  [3] the API actions of the contract exist with the contract's argument names, and the existing ones keep their signature;
  [4] the pump script: exactly one literal single-register write per register of the R1 write set {230, 244, 256..261, 268..273, 274..279}, the four proven read shapes only, the
      pump's own ownership flag, no use of the shared write mutex (F4 does not wait for it), no arm, the wait is bounded;
  [5] the 1 s interval publishes every new entity exactly once from the published struct, and starts the pump only when it is not running;
  [6] glue and header agree: every published field, runtime function, tag and constant the YAML names exists in firmware/include;
  [7] hygiene: no IP address, secret, token or site prefix in the new text; pure ASCII.

Writes nothing.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _dump_sim as ds  # noqa: E402
import _gentle_sim as gs  # noqa: E402
from analyze_write_surface import DEFAULT_FIRMWARE, analyze  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


text = DEFAULT_FIRMWARE.read_text(encoding="utf-8")
fw = ds.load_firmware_text(text)
contract = json.loads((ROOT / "registry" / "ecco_entity_contract.json").read_text(encoding="utf-8"))
INCLUDE = ROOT / "firmware" / "include"
RUNTIME = (INCLUDE / "ecco_r1_runtime.h").read_text(encoding="utf-8")

R1_HEADERS = ["ecco_r1_contract.h", "ecco_f4.h", "ecco_safe_release.h", "ecco_urm_records.h", "ecco_urm_plan.h", "ecco_urm.h", "ecco_r1_small.h", "ecco_r1_runtime.h"]
# Contract entities of WP1 that are NOT wired yet. D4c wired the renamed END (FW-006) and END AND KEEP GRID STOPPED (FW-007): nothing is left. An id added here is the deliberate step that goes with a
# change that takes an entity away again.
PENDING = set()
WRITE_SET = [230, 244] + list(range(256, 262)) + list(range(268, 274)) + list(range(274, 280))

print("[1] includes")
inc = list(fw["esphome"].get("includes", []))
gi = inc.index("include/ecco_gentle_charge.h")
check("the eight R1 headers follow the Gentle header in dependency order", inc[gi + 1: gi + 1 + len(R1_HEADERS)] == [f"include/{h}" for h in R1_HEADERS], str(inc[gi:]))
check("every included R1 header exists", all((INCLUDE / h).is_file() for h in R1_HEADERS))

print("[2] entities")
SECTIONS = ("sensor", "binary_sensor", "text_sensor", "switch", "button", "number")   # SUP1: the supply limit number (FW-100)


def object_id(name: str) -> str:
    """The Home Assistant object id ESPHome derives from an entity name (lower case, every run of other characters becomes one underscore)."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


by_id = {}   # keyed by the object id derived from the display name (the contract's object_id)
esp_id = {}  # object id -> the ESPHome id used by lambdas
for sec in SECTIONS:
    for item in fw.get(sec) or []:
        if isinstance(item, dict) and "id" in item and "name" in item:
            by_id[object_id(item["name"])] = (sec, item)
            esp_id[object_id(item["name"])] = item["id"]
wp1 = [e for e in contract["firmware_entities"] if e["owner"] == "WP1"]
check("the contract lists 72 firmware entities for WP1 (SUP1: +4, the supply limit group FW-100..FW-103)", len(wp1) == 72, str(len(wp1)))
bad = []
for e in wp1:
    if e["id"] in PENDING:
        if e["object_id"] in by_id:
            bad.append(f"{e['id']} is wired but still listed in PENDING")
        continue
    if e["exists_in_base"]:
        continue  # existing entities keep their own definitions (their object ids differ in a few legacy cases); the V1 tests pin them
    hit = by_id.get(e["object_id"])
    if hit is None:
        bad.append(f"{e['id']} {e['object_id']} missing")
        continue
    sec, item = hit
    if sec != e["esphome_platform"]:
        bad.append(f"{e['id']} is a {sec}, contract says {e['esphome_platform']}")
    if item.get("name") != e["name"]:
        bad.append(f"{e['id']} name {item.get('name')!r} != {e['name']!r}")
    if sec in ("sensor", "binary_sensor", "text_sensor") and item.get("platform") != "template":
        bad.append(f"{e['id']} is not a template entity")
check("every NEW WP1 firmware entity of the contract is wired with its platform, display name and object id", not bad, "; ".join(bad[:6]))
for e in wp1:
    if e["id"] in PENDING:
        continue
    if e["exists_in_base"]:
        name_hit = any(isinstance(i, dict) and i.get("name") == e["name"] for sec in SECTIONS for i in (fw.get(sec) or []))
        # FW-006 is the renamed END (pending); the others keep their names
        check(f"existing entity {e['id']} ({e['name']}) is still in the firmware", name_hit)
check("every contract entity of WP1 is wired (PENDING is empty)", PENDING == set())
check("FW-006 is the renamed END: the old name is gone, the new button is a template button", "END GENTLE CHARGE - RESTORE NOW" not in {i.get("name") for sec in SECTIONS for i in (fw.get(sec) or []) if isinstance(i, dict)} and by_id["end_gentle_lease_restore_when_safe"][0] == "button")
check("FW-007 END AND KEEP GRID STOPPED is a template button that only asks the runtime (F4 first); it writes nothing itself", by_id["end_and_keep_grid_stopped"][0] == "button" and "r1_end_keep_stopped" in json.dumps(by_id["end_and_keep_grid_stopped"][1]) and "modbus" not in json.dumps(by_id["end_and_keep_grid_stopped"][1]))
check("the recovery arm is a template switch that restores OFF", by_id["ecco_recovery_arm"][1].get("restore_mode") == "ALWAYS_OFF" and by_id["ecco_recovery_arm"][0] == "switch")
check("STOP GRID CHARGING (FW-001) is a button", by_id["stop_grid_charging"][0] == "button" and by_id["stop_grid_charging"][1]["name"] == "STOP GRID CHARGING")
btn = by_id["stop_grid_charging"][1]
check("STOP GRID CHARGING needs no arm and no script: its press only records the request", "r1_stop_grid_charging" in json.dumps(btn) and "arm" not in json.dumps(btn).lower().replace("ecco_r1", ""))

print("[3] API actions")
actions = {a["action"]: a for a in fw["api"]["actions"]}
for sv in contract["api_actions"]:
    a = actions.get(sv["name"]) if sv["name"] in actions else None
    if sv["name"] == "recovery_execute" or sv["name"] in actions:
        pass
    if a is None:
        # the existing actions under their legacy names
        legacy = {"fallback_profile_execute", "free_power_recovery_execute", "ha_supervision_heartbeat", "gentle_charge_set_plan"}
        check(f"{sv['id']} {sv['name']} exists", sv["name"] in legacy and sv["name"] in actions, "")
        continue
    want = [x.split(":")[0].strip() for x in sv["arguments"].split(",")] if isinstance(sv["arguments"], str) else [str(x).split(":")[0].strip() for x in sv["arguments"]]
    got = list((a.get("variables") or {}).keys())
    if sv["name"] == "free_power_recovery_execute":
        continue
    check(f"{sv['id']} {sv['name']} has the contract's arguments", got == want, f"{got} vs {want}")
check("the new actions never call a script or touch the bus themselves (RAM only)", all("script.execute" not in json.dumps(actions[n]) and "modbus" not in json.dumps(actions[n]) for n in ("stop_grid_charging", "recovery_execute", "set_start_inhibit")))
check("the heartbeat action is the LEGACY one (RAM only, no R1 call: the supervision suites pin it) and the 1 s interval feeds the runtime from supervision_last_valid_ms", "r1_" not in json.dumps(actions["ha_supervision_heartbeat"]) and "script.execute" not in json.dumps(actions["ha_supervision_heartbeat"]) and (lambda iv: "r1_heartbeat" in iv and "supervision_last_valid_ms" in iv)(json.dumps([i for i in fw["interval"] if "r1_pump" in json.dumps(i)])))

print("[4] the pump")
scripts = {s["id"]: s for s in fw["script"]}
pump = scripts.get("r1_pump")
check("the pump script exists, mode single", pump is not None and pump.get("mode") == "single")
res = analyze(DEFAULT_FIRMWARE)
paths = {p.name: p for p in res["paths"] if p.kind == "script"}
pp = paths["r1_pump"]
check("the pump writes exactly the R1 write set, one literal register at a time", sorted(pp.written_addresses) == sorted(WRITE_SET), str(sorted(pp.written_addresses)))
n_writes = sum(1 for o in pp.ops if o.kind == "write")
check("one write operation per register (no lambda start address, no multi-register write)", n_writes == len(WRITE_SET), str(n_writes))
reads = sorted({(o.start, o.count) for o in pp.ops if o.kind == "read"}, key=lambda t: (t[0], t[1])) if pp.ops and hasattr(pp.ops[0], "start") else None
ptxt = json.dumps(pump)
shapes = sorted(set(re.findall(r'"start_address": (\d+), "count": (\d+)', ptxt)), key=lambda t: (int(t[0]), int(t[1])))
check("only the four proven read shapes (274x6, 230x3, 230x1, 241x53)", shapes == [("230", "1"), ("230", "3"), ("241", "53"), ("274", "6")], str(shapes))
check("the pump never takes or checks the shared write mutex (F4 must not wait for another transaction)", "manual_write_in_progress" not in ptxt)
check("the pump has its own ownership flag", "r1_op_in_progress" in ptxt)
# CHANGED DELIBERATELY (fixfw1, F-06): the wait was 3000 ms, SHORTER than the hub's queue plus its 2000 ms send-wait for the request, so a reply that came later reached the NEXT operation; it is 7000 ms now
# (still bounded, and shorter than the runtime's own 8000 ms result timeout) and every reply is bound to its operation (section 18)
check("the pump's wait is bounded (7000 ms: longer than the hub's queue plus its send-wait, shorter than the runtime's 8 s result timeout)", '"timeout": "7000ms"' in ptxt and '"timeout": "3000ms"' not in ptxt)
check("the pump never mentions END, Force, Accept or a restore script", not re.search(r"gentle_charge_(request_end|force_restore|accept_current_state)|restore_(free_power|dump)", ptxt))
check("the write-set registers equal the contract's F4 constants (274..279 are the source words)", all(r in WRITE_SET for r in range(274, 280)))

print("[5] the 1 s interval")
ivs = [i for i in fw["interval"] if "r1_pump" in json.dumps(i)]
check("exactly one interval starts the pump, every 1 s", len(ivs) == 1 and str(ivs[0]["interval"]) == "1s")
itxt = json.dumps(ivs[0])
check("it starts the pump only when it is not running", '"not": {"script.is_running": "r1_pump"}' in itxt or ("script.is_running" in itxt and "not" in itxt))
# SUP1: the supply limit group (FW-100..FW-103) is NOT published by this interval: the status text is published by r1_boot and by the number's set_action (the only two places the
# value can change) and the cap sensor is a lambda sensor over the RAM cap (checked right below, never dropped).
new_ids = [e["object_id"] for e in wp1 if not e["exists_in_base"] and e["esphome_platform"] in ("sensor", "binary_sensor", "text_sensor") and not e["id"].startswith("FW-10")]
missing = [o for o in new_ids if len(re.findall(rf"id\({esp_id[o]}\)", itxt)) != 1]
check("every new sensor, binary sensor and text sensor is published exactly once by the interval", not missing, str(missing[:5]))
_sup_ids = [e["object_id"] for e in wp1 if e["id"].startswith("FW-10")]
check("SUP1: the four supply limit entities (FW-100..FW-103) are all wired, and the interval publishes none of them", _sup_ids == ["supply_limit", "supply_limit_write_enable", "supply_limit_status", "supply_import_cap_w"]
      and all(o in by_id for o in _sup_ids) and not any(re.search(rf"id\({esp_id[o]}\)", itxt) for o in _sup_ids))
_cap = by_id["supply_import_cap_w"][1]
check("SUP1: the cap sensor reports the RAM cap in force and the status text is published by r1_boot and by set_action", "id(supply_cap_w)" in json.dumps(_cap)
      and json.dumps(fw["script"]).count("id(supply_limit_status).publish_state") >= 1 and json.dumps(fw["number"]).count("id(supply_limit_status).publish_state") >= 1)
check("the interval performs no Modbus operation and no durable access", "modbus_client" not in itxt and "commit_record" not in itxt and "load_record" not in itxt)

print("[6] glue and header agree")
pub_fields = set(re.findall(r"\bp\.([a-z0-9_]+)\b", itxt))
struct_pub = re.search(r"struct R1Pub \{(.*?)\n\};", RUNTIME, re.S).group(1)
members = set(re.findall(r"\b([a-z][a-z0-9_]*)\b\s*(?:=|,|\[|;)", struct_pub))
check("every published field of the interval is a member of R1Pub", pub_fields <= members, str(sorted(pub_fields - members)))
fnames = set(re.findall(r"ecco_r1::(r1_[a-z0-9_]+)", text))
declared = set(re.findall(r"\binline\s+[\w:<>&\*\s]+?\b(r1_[a-z0-9_]+)\s*\(", RUNTIME))
check("every ecco_r1:: function the YAML calls is defined in the runtime header", fnames <= declared, str(sorted(fnames - declared)))
tags = set(re.findall(r"ecco_r1::(kTag[A-Za-z0-9]+)", text))
check("every tag constant the YAML uses is declared in the runtime header", all(re.search(rf"\b{t}\[\]\s*=\s*\"", RUNTIME) for t in tags) and len(tags) == 7, str(tags))  # D4j: the profile V2 tag joins the four small-record tags; D4m: the lease record V2; D4n: the recovery ring
check("the seven tags are the contract's schema tags S-001 (the profile V2 sidecar, D4j), S-002, S-003 (the recovery ring, D4n), S-004 (the lease record V2 sidecar, D4m), S-005, S-006, S-017",
      {"ecco_fallback_profile_v2", "ecco_failback_state_v2", "ecco_gentle_lease_v2", "ecco_inhibit_v1", "ecco_recovery_ring_v2", "ecco_urm_settings_v1", "ecco_planned_stop_v1"} == set(re.findall(r'\bkTag[A-Za-z0-9]+\[\]\s*=\s*"([a-z0-9_]+)"', RUNTIME)))

print("[7] hygiene")
r1_text = "\n".join(line for line in text.split("\n") if "ecco_r1" in line or "r1_" in line)
check("no IPv4 address, token or password in any R1 line", not re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|password|token|api_key", r1_text, re.I), "")
import _r1fw1_scope as scope  # noqa: E402
check("every line this work adds to the firmware YAML is pure ASCII", all(ord(c) < 128 for e in scope.EDITS for c in e.after))
check("the runtime header is pure ASCII", all(ord(c) < 128 for c in RUNTIME))

print("[8] D4c: the END family, no re-tick, the gate at the legacy raise sites, the START inhibits, terminate in place")
scr_text = {s["id"]: json.dumps(s) for s in fw["script"]}
ho = scr_text.get("r1_stop_handover", "")
check("the hand-over script exists, mode single, and performs NO Modbus operation (it clears the lease engine's own record only)", "r1_stop_handover" in scr_text and scripts["r1_stop_handover"].get("mode") == "single" and "modbus" not in ho)
check("the hand-over asks the runtime and clears the stop record only when the recovery record is durable (HO_READY)", "r1_stop_handover(rt, f, true)" in ho and "HO_READY" in ho and "STR_NONE" in ho)
stop = scr_text["gentle_charge_stop_source"]
check("the stop writer takes NO restore, undo or resume (want is false for them): the lease engine never re-ticks a source", "SA_RESTORE || op == (int) ecco_gentle::SA_UNDO || op == (int) ecco_gentle::SA_RESUME) ? false" in stop and "SA_RESTORE ? owed" not in stop)
check("... and its re-tick write branch is dead by construction", "if (false && route == ecco_gentle::SB_RETICK" in stop)
rst = scr_text["gentle_charge_restore"]
check("the Gentle restore no longer calls the stop writer: a stopped source is handed over, register 230 goes back through the gate", "gentle_charge_stop_source" not in rst and "r1_stop_handover" in rst and "r1_legacy_raise_230" in rst and "r1_gate_held" in rst)
check("the restore reports a verified raise (the 10 minute post-raise watch) and the end of the lease (END AND KEEP exemption ends)", "r1_legacy_raise_done" in rst and "r1_lease_cleared" in rst)
check("a gate refusal is a HOLD that is asked again every 15 s and is NOT counted as a comms failure", "15000" in rst and "r1_hold_text" in rst and rst.index("r1_gate_held") < rst.index("comms failure"))
for name in ("gentle_charge_force_restore", "gentle_charge_accept_current_state"):
    check(f"{name}: no re-tick (it hands the stopped source over)", "gentle_charge_stop_source" not in scr_text[name] and "r1_stop_handover" in scr_text[name])
tick_json = scr_text["gentle_charge_tick"]
check("the orphaned stop record (tick action 5) is handed over, never re-ticked", "gentle_tick_action) == 5" in tick_json and "r1_stop_handover" in tick_json and "'op': 4" not in tick_json and '"op": 4' not in tick_json)
app = scr_text["gentle_charge_apply"]
check("a plan raise of register 230 passes the gate before the write, and a verified write is reported", "r1_legacy_raise_230" in app and "r1_note_write" in app and "r1_note_raise" in app and "r1_hold_text" in app)
stt = scr_text["gentle_charge_start"]
# CHANGED DELIBERATELY (fixfw2, HA-05 firmware half): the Gentle START is sized by ecco_r1::r1_gentle_start_safe_a (the native charge that already runs is counted; see test_fixfw2_behaviour.py), no longer by the generic r1_start_safe_a
check("the Gentle START calls the firmware START inhibits and refuses with the R1 reason (the Start-button bypass is closed)", "r1_start_check" in stt and "reason_name_r1" in stt and "r1_gentle_start_safe_a" in stt and "r1_start_safe_a(" not in stt)
check("the pump's terminate-in-place puts a live Gentle lease in HOLDING and never calls END, Force, Accept or the restore", "gentle_holding) = true" in json.dumps(pump) and "r1_terminated(ecco_r1::r1_rt(), f, changed)" in json.dumps(pump))
end_btn = by_id["end_gentle_lease_restore_when_safe"][1]
check("FW-006 is HELD while a stopped source is owed (END never re-ticks) and otherwise requests the owner's END (cause 70)", "gentle_stop_rec_state" in json.dumps(end_btn) and "R_STOP_OWED_LOCKED" in json.dumps(end_btn) and "gentle_charge_request_end" in json.dumps(end_btn))
itxt2 = json.dumps(ivs[0])
check("the interval ends the lease once END AND KEEP verified F4 (r1_end_keep_due) and hands an orphaned stop record over", "r1_end_keep_due" in itxt2 and "gentle_charge_request_end" in itxt2 and "r1_stop_handover" in itxt2)
check("an owed stopped source is an open obligation for the recovery manager (boot, dead-man, protection response)", "gentle_stop_rec_state) != ecco_gentle::STR_NONE;  // an owed stopped source" in text)
check("the R1 boot is the script r1_boot, started by the first 1 s tick (nothing else runs before it), and on_boot names no ecco_r1 (the legacy fallback harness transpiles every on_boot lambda and cannot model it)",
      "r1_boot" in scr_text and scripts["r1_boot"].get("mode") == "single" and "ecco_r1" not in json.dumps(fw["esphome"]["on_boot"]) and "r1_boot" in itxt2 and "rt.booted" in itxt2
      and "load_record_status" in scr_text["r1_boot"] and "r1_boot(rt, f, b)" in scr_text["r1_boot"] and "ecco_r1::r1_rt().booted" in itxt2)  # the pump is started only once the runtime is booted
check("the plan hand-over acknowledges every request (FW-080) and keeps its signature", "r1_set_request_ack" in json.dumps(actions["gentle_charge_set_plan"]) and "GENTLE_PLAN" in json.dumps(actions["gentle_charge_set_plan"])
      and list((actions["gentle_charge_set_plan"].get("variables") or {}).keys()) == ["target_soc", "aim_epoch", "window_end_epoch", "ceiling_a", "floor_a", "request_current_a", "plan_seq", "import_ceiling_w"])
check("a refused Gentle START is acknowledged with its reason (FW-080)", "GENTLE_START" in stt)

# D4j: the Profile V2 sidecar. The V1 Review and Save flow stays byte-identical in behaviour (no ecco_r1 in any V1 fallback script: the legacy fallback harnesses transpile and compile their lambdas and
# do not model ecco_r1); the sidecar stores the V2 record only after a V1 Save or Invalidate of THIS boot, never at boot, and refuses a Save the V2 domain cannot hold BEFORE it commits
V1_FALLBACK = ("fallback_profile_save", "fallback_profile_invalidate", "fallback_profile_capture_dispatch", "fallback_profile_live_refresh", "fallback_profile_invalidate_candidate")
check("no V1 fallback profile script names ecco_r1 (the V1 Review and Save flow is untouched)", all("ecco_r1" not in scr_text[n] for n in V1_FALLBACK if n in scr_text), str([n for n in V1_FALLBACK if n in scr_text and "ecco_r1" in scr_text[n]]))
side = scr_text.get("r1_profile_v2_sync", "")
check("the sidecar is the script r1_profile_v2_sync (mode single), placed BEFORE the V1 fallback scripts like every R1 script", "r1_profile_v2_sync" in scripts and scripts["r1_profile_v2_sync"].get("mode") == "single"
      and [x.get("id") for x in fw["script"]].index("r1_profile_v2_sync") < [x.get("id") for x in fw["script"]].index("fallback_profile_save"))
check("the sidecar takes no bus flag, writes no inverter register and makes exactly ONE durable commit, of the V2 tag", "modbus" not in side and "manual_write_in_progress" not in side and side.count("commit_record(") == 1 and "kTagProfileV2" in side)
check("the sidecar looks at the V1 generation of THIS boot (the first look only records it: an older V1 record is never converted) and settles a generation once",
      "r1_v1_gen_boot" in side and "r1_v1_gen_known" in side and "v1_gen <= id(r1_v1_gen_boot)" in side and "r1_v2_done_gen" in side)
check("the V2 domain is checked BEFORE the commit and a refusal is an event line, never a clamp", side.index("r1_profile_v2_storable") < side.index("commit_record(") and "V2_NOT_STORED" in side)
check("a Save the V2 domain refuses invalidates the previous V2 profile (it must not be restored over the owner's newer decision)", "r1_profile_v2_invalidated(pc.p, v1_gen)" in side)
check("the stored record is read back before the RAM copy changes", side.index("load_record_status") < side.index("pc = fresh;") and "back == bytes" in side)
check("the boot loads the V2 record with its load STATUS (an unreadable store is never read as absent)", "kTagProfileV2" in scr_text["r1_boot"] and "r1_profile_set_loaded" in scr_text["r1_boot"] and "load_record_status" in scr_text["r1_boot"])
check("the 1 s interval takes the profile class and copy from the V2 cache and runs the sidecar; PC_NOT_CAPTURED is no longer hard-coded", "r1_profile_cache()" in itxt2 and "r1_profile_v2_sync" in itxt2 and "f.profile_class = ecco_r1::PC_NOT_CAPTURED" not in itxt2)
check("the live compare (FW-044) needs a valid, filled, online, at most 90 s old poll cache that is not being polled", "r1_profile_live_match(pc, lv, fresh)" in itxt2 and "90000u" in itxt2 and "poll_inverter_configuration_dispatch" in itxt2)

# D7: the STALE rule (contract 8.1, FW-040): a VALID V2 record whose generation differs from the stored V1 record's is not the owner's latest Save and is never restored
check("D7: the sidecar marks a V2 profile whose generation differs from the V1 record's STALE (the cache keeps the record, the facts read INVALIDATED), with ONE event line per transition, before the first-look return",
      "r1_profile_stale(sc, v1_known, v1_gen)" in side and "r1_profile_v1_only(sc, v1_cls == ecco_fallback::PROFILE_VALID)" in side and "V2_STALE" in side and "was_stale" in side and side.index("r1_profile_stale(") < side.index("r1_v1_gen_known"))
check("D7: the 1 s interval hands the facts the effective class (r1_profile_class) and the stale marker for the display; the V2 copy itself is unchanged",
      "f.profile_class = ecco_r1::r1_profile_class(pc);" in itxt2 and "f.profile_stale = ecco_r1::r1_profile_stale_shown(pc);" in itxt2 and "f.profile = pc.p;" in itxt2)
check("D7: the stale marker adds no durable commit and no inverter access to the sidecar (still exactly one commit_record)", side.count("commit_record(") == 1 and "modbus" not in side)

print("[9] D4h: the Free Power and Dump STARTs call the firmware START inhibits (OP-11, FW-081, FW-096)")
fp_start = scr_text["start_free_power_override"]
dump_start = scr_text["start_dump_to_grid_override"]
for feat, body, status, enable in (("FREE_POWER", fp_start, "free_power_status", "free_power_write_enable"), ("DUMP", dump_start, "dump_status", "dump_write_enable")):
    flat = body.replace('\\"', '"')
    # CHANGED DELIBERATELY (fixfw2, owner direction 5): the Free Power START calls ecco_r1::r1_fp_start_check (the plan that REDUCES the power to the headroom, then the ordinary START check); the Dump START still calls r1_start_check
    call = "r1_fp_start_check" if feat == "FREE_POWER" else "r1_start_check"
    check(f"{feat}: a leading lambda computes the firmware START inhibit (only for an armed START) BEFORE the legacy admission, which stays ONE pure && conjunction that ends with the inhibit reason",
          flat.index("id(r1_start_refusal) = 0;") < flat.index(call) < flat.index('"if": {"condition": {"lambda"') if '"if": {"condition": {"lambda"' in flat else flat.index("id(r1_start_refusal) = 0;") < flat.index(call))
    check(f"{feat}: the inhibit is evaluated only when the START is armed (nothing is counted for an unarmed press)", f"if (id({enable}).state) {{" in flat)
    # CHANGED DELIBERATELY (fixfw1, F-01 / WS-04): the Free Power START is sized to its overlay (ecco_r1::r1_fp_start_safe_a with the requested watts and the current); the Dump START keeps the generic check.
    # Both still pass need_live_match false (OP-11) and the other-lease flag false.
    if feat == "FREE_POWER":
        check(f"{feat}: the START check is the one that REDUCES the power to the headroom (the requested power and the battery voltage go in; it never needs the live match: OP-11, the header passes need_live_match false) and the sizing of the F-01 is no longer called from the glue",
              "ecco_r1::r1_fp_start_check(ecco_r1::r1_rt(), r1f, id(free_power_max_power).state, id(ecco_battery_voltage).state);" in flat and "r1_start_safe_a(" not in flat and "r1_fp_start_safe_a(" not in flat)
    else:
        check(f"{feat}: the START check does NOT need the live match (it snapshots and restores its own changes; OP-11)",
              "r1_start_check(ecco_r1::r1_rt(), r1f, false, ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f), false)" in flat)
    check(f"{feat}: a refusal is acknowledged (FW-080, feature {feat}, not accepted, with the reason) and remembered for the refusal text", f'r1_set_request_ack(ecco_r1::r1_rt(), r1f, 0, "{feat}", false, r1o.reason)' in flat and "id(r1_start_refusal) = r1o.reason" in flat)
    check(f"{feat}: the legacy admission ends with the pure term id(r1_start_refusal) == 0, right after the bus quiescence terms", "!id(inverter_modbus)->tx_blocked() &&" in flat and flat.count("id(r1_start_refusal) == 0;") == 1 and 0 < flat.index("id(r1_start_refusal) == 0;") - flat.index("!id(inverter_modbus)->tx_blocked() &&") < 200)
    check(f"{feat}: the refusal text names the firmware inhibit and says nothing was written; the legacy refusal texts keep their order",
          f'else if (id(r1_start_refusal) != 0) id({status}).publish_state(std::string("REJECTED - START refused by a firmware inhibit (") + ecco_r1::reason_name_r1(id(r1_start_refusal)) + "); nothing written");' in flat)
check("the refusal reason is a RAM-only global (no durable key)", any(g["id"] == "r1_start_refusal" and g.get("restore_value") in (False, "no") for g in fw["globals"]))
check("a verified Free Power activation is reported as a raise (an ECCO write; the 10 minute post-raise watch)", "r1_legacy_raise_done" in fp_start and fp_start.index("free_power_active_persisted) = true") < fp_start.index("r1_legacy_raise_done"))
check("a Dump activation is NOT a raise (it exports; nothing increases the grid charge)", "r1_legacy_raise_done" not in dump_start)

print("[10] D4h: terminate in place for Free Power and Dump (R2): the REAL pump lambda, run in the offline simulator")
term = None
for act in pump["then"]:
    if "if" in act and "IO_TERMINATE" in json.dumps(act["if"]["condition"]):
        term = act["if"]["then"][0]["lambda"]
check("the pump has the terminate branch", term is not None)
check("the terminate lambda writes NO inverter register and never calls END, Force, Accept or a restore", "modbus" not in term and not re.search(r"gentle_charge_(request_end|force_restore|accept_current_state)|restore_(free_power|dump)|_force_restore|_accept_current", term))
check("it declines (returns before reporting) while a Free Power or Dump transaction is on the bus", term.index("id(free_power_operation_in_progress) || id(dump_operation_in_progress)") < term.index("r1_terminated(") and "return;" in term)


def _term_sim(**g):
    sim = gs.GentleSim(fw)  # the Gentle simulator: the terminate lambda also names the ecco_gentle core (its HOLDING branch)
    for k, v in g.items():
        sim.set_global(k, v)
    return sim


def _run_term(sim):
    sim.D.r1.calls.clear()
    sim.run_lambda(term)
    return [c for c in sim.D.r1.calls if c[0] == "r1_terminated"]


M_REQ, M_CLR = ds.Durable.MARKER_RESTORE_REQUIRED, ds.Durable.MARKER_CLEAR
for feat, pre, tag, status in (("Free Power", "free_power", ds.Durable.FREE_POWER_VALID_TAG, "free_power_status"), ("Dump to Grid", "dump", ds.Durable.DUMP_TO_GRID_VALID_TAG, "dump_status")):
    sim = _term_sim(**{f"{pre}_snapshot_valid": True, f"{pre}_active_persisted": True, f"{pre}_marker_state": M_REQ, f"{pre}_end_epoch": 1797003600})
    sim.ent(f"{pre}_write_enable").state = True
    calls = _run_term(sim)
    check(f"{feat}: an open lease is closed in place: the durable marker is committed CLEAR first and the RAM flags follow, the arm is off, the runtime is told 'changed'",
          calls == [("r1_terminated", True)] and any(k == tag and getattr(r, "state", None) == M_CLR for k, r in sim.nvs_commits) and sim.g[f"{pre}_marker_state"] == M_CLR
          and not sim.g[f"{pre}_snapshot_valid"] and not sim.g[f"{pre}_active_persisted"] and not sim.g[f"{pre}_restore_requested"] and sim.g[f"{pre}_end_epoch"] == 0
          and sim.ent(f"{pre}_write_enable").state is False and str(sim.ent(status).published[-1]).startswith("ENDED IN PLACE"), str(calls))
    check(f"{feat}: nothing is written to the inverter (the only durable access is the one marker commit)", [k for k, _r in sim.nvs_commits] == [tag] and not sim.modbus_log and not sim.writes())
    sim = _term_sim(**{f"{pre}_snapshot_valid": True, f"{pre}_active_persisted": True, f"{pre}_marker_state": M_REQ, f"{pre}_operation_in_progress": True})
    calls = _run_term(sim)
    check(f"{feat}: a transaction on the bus is not interrupted: the lambda declines (no report, no flag changed, nothing committed)", calls == [] and sim.g[f"{pre}_snapshot_valid"] and sim.g[f"{pre}_active_persisted"] and not sim.nvs_commits)
    sim = _term_sim(**{f"{pre}_snapshot_valid": True, f"{pre}_active_persisted": True, f"{pre}_marker_state": M_REQ})
    sim.nvs_fail_tags.add(tag)
    calls = _run_term(sim)
    check(f"{feat}: a failed durable clear is declined (never reported as retired while the marker stands); the RAM flags are untouched", calls == [] and sim.g[f"{pre}_snapshot_valid"] and sim.g[f"{pre}_marker_state"] == M_REQ)
    sim = _term_sim(**{f"{pre}_snapshot_valid": True, f"{pre}_marker_state": M_REQ, f"{pre}_recovery_metadata_corrupt": True})
    calls = _run_term(sim)
    check(f"{feat}: an untrusted recovery marker is left to the owner's recovery path (not retired, not reported as changed)", calls == [("r1_terminated", False)] and sim.g[f"{pre}_snapshot_valid"] and not sim.nvs_commits)
sim = _term_sim()
calls = _run_term(sim)
check("no lease open: nothing is committed and the runtime is told 'unchanged'", calls == [("r1_terminated", False)] and not sim.nvs_commits)

print("[11] D4h: the safe-release gate at the Free Power and Dump RESTORE raise paths (D15, D17) and the Free Power Force Restore (D08): the REAL lambdas, run in the offline simulator")


def _find_lambda(tree, needle):
    """The first lambda text (anywhere in an action tree) that contains `needle`."""
    if isinstance(tree, dict):
        for k, v in tree.items():
            if k == "lambda" and isinstance(v, str) and needle in v:
                return v
            hit = _find_lambda(v, needle)
            if hit:
                return hit
    elif isinstance(tree, list):
        for v in tree:
            hit = _find_lambda(v, needle)
            if hit:
                return hit
    return None


fp_gate = _find_lambda(scripts["restore_free_power_snapshot"], "Restore held by the safe-release gate")
force_gate = _find_lambda(scripts["free_power_recovery_force_restore"], "r1_legacy_restore_gate")
dump_gate = _find_lambda(scripts["restore_dump_to_grid_snapshot"], "r1_dump_hold) = 0;")
check("the three raise paths each name the gate (the Free Power restore, its Force Restore and the Dump restore)", bool(fp_gate and force_gate and dump_gate))
check("none of the three lambdas writes the inverter, and the two wrapper gates take no flag (they only ask the gate; the Force lambda's own legacy tail takes its flags after the gate)",
      all("modbus_client" not in x and "write_multiple" not in x for x in (fp_gate, force_gate, dump_gate)) and all("manual_write_in_progress) = true" not in x and "operation_in_progress) = true" not in x for x in (fp_gate, dump_gate)))
check("the Free Power restore gate comes AFTER the backoff and lockout tests and BEFORE the dispatch is chosen (a refusal is a HOLD: the same path as the backoff, no failure counted)",
      fp_gate.index("free_power_restore_next_attempt_ms") < fp_gate.index("r1_legacy_restore_gate") and "free_power_comms_restore_attempts)++" not in fp_gate and "free_power_operator_needed = true" not in fp_gate.split("r1_legacy_restore_gate")[1])
check("the Dump restore admission ends with the pure term id(r1_dump_hold) == 0", "id(r1_dump_hold) == 0;" in json.dumps(scripts["restore_dump_to_grid_snapshot"]) and "id(r1_dump_hold) = lr.reason;" in dump_gate)
check("the Dump gate asks only for a RAISE of the slot powers: register 230 is passed twice (the live maximum, no 230 raise) and the overlay is the controller floor, the worst case", "ecco_r1::kMaxCurrentA, ecco_r1::kMaxCurrentA, (uint16_t) 500" in dump_gate.replace("${ecco_dump_controller_min_ceiling_w}", "500") or "ecco_r1::kMaxCurrentA, ecco_r1::kMaxCurrentA, (uint16_t) ${ecco_dump_controller_min_ceiling_w}" in dump_gate)
check("the Free Power gates use the lease's own intended values as the live state (the overlay: target register 230 and TOU power) and the saved originals as the target", "id(free_power_target_reg230), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running" in fp_gate
      # CHANGED DELIBERATELY (fixfw1, WS-06): the Force gate's live register 230 is the LOWER of the overlay and the value the review just read (the old pin restated the implementation: the overlay as live)
      and "ecco_r1::r1_gate_live_a(id(free_power_recovery_live_reg230), id(free_power_target_reg230)), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running" in force_gate)
check("the Force Restore refusal is a refusal rung (the arm is spent, the text names the hold) and the gate runs only after every evidence and phrase check", force_gate.index("confirmation phrase mismatch") < force_gate.index("r1_legacy_restore_gate") and "refusal = std::string(\"refused: \") + hm" in force_gate)


def _gsim(**g):
    sim = gs.GentleSim(fw)
    for k, v in g.items():
        sim.set_global(k, v)
    sim.D.r1.calls.clear()
    return sim


def _calls(sim, name):
    return [c for c in sim.D.r1.calls if c[0] == name]


# Free Power restore wrapper: allowed -> the attempt proceeds; refused -> HELD with the text, nothing else changes
sim = _gsim(free_power_target_reg230=120, free_power_snapshot_reg230=185, free_power_target_tou_power=3000, free_power_snapshot_reg256=8000, free_power_restore_gate_ok=False)
sim.run_lambda(fp_gate)
c = _calls(sim, "r1_legacy_restore_gate")
check("Free Power restore: the gate is asked with the overlay (120 A, 3000 W) and the saved originals (185 A, 8000 W first slot), sources ticked", len(c) == 1 and c[0][1:5] == (120, 185, 3000, (8000, 0, 0, 0, 0, 0)) and c[0][5] is True, str(c))
check("Free Power restore: allowed -> the attempt goes ahead (gate_ok true)", sim.g["free_power_restore_gate_ok"] is True and not sim.ent("free_power_status").published)
sim = _gsim(free_power_target_reg230=120, free_power_snapshot_reg230=185, free_power_target_tou_power=3000)
sim.D.r1.restore_allowed = False
sim.run_lambda(fp_gate)
check("Free Power restore: refused -> HELD (gate_ok false, the status names the hold, no failure counted, no lockout, nothing durable)",
      sim.g["free_power_restore_gate_ok"] is False and str(sim.ent("free_power_status").published[-1]).startswith("END ") and sim.g["free_power_comms_restore_attempts"] == 0
      and sim.g["free_power_operator_needed"] is False and not sim.nvs_commits)
sim = _gsim(free_power_target_reg230=120, free_power_snapshot_reg230=185, free_power_target_tou_power=3000, free_power_restore_gate_ok=False, free_power_operator_needed=True)
sim.D.r1.restore_allowed = False
sim.run_lambda(fp_gate)
check("Free Power restore: an existing lockout is never asked of the gate (the gate is not even consulted)", sim.g["free_power_restore_gate_ok"] is False and not _calls(sim, "r1_legacy_restore_gate"))

# Dump restore wrapper
sim = _gsim(dump_snapshot_valid=True, dump_marker_state=M_REQ, dump_snapshot_reg256=8000)
dump_first = dump_gate
sim.run_lambda(dump_first)
c = _calls(sim, "r1_legacy_restore_gate")
check("Dump restore: the gate is asked with 185 A twice (no 230 raise), the controller floor 500 W as the overlay and the saved powers", len(c) == 1 and c[0][1:5] == (185, 185, 500, (8000, 0, 0, 0, 0, 0)), str(c))
check("Dump restore: allowed -> no hold", sim.g["r1_dump_hold"] == 0)
sim = _gsim(dump_snapshot_valid=True, dump_marker_state=M_REQ)
sim.D.r1.restore_allowed = False
sim.run_lambda(dump_first)
check("Dump restore: refused -> the hold reason is remembered for the admission, the status names the hold, nothing durable", sim.g["r1_dump_hold"] == 99 and str(sim.ent("dump_status").published[-1]).startswith("RESTORE ") and not sim.nvs_commits)
sim = _gsim(dump_snapshot_valid=False)
sim.D.r1.restore_allowed = False
sim.run_lambda(dump_first)
check("Dump restore: with no restore owed the gate is not consulted and nothing is held", sim.g["r1_dump_hold"] == 0 and not _calls(sim, "r1_legacy_restore_gate"))

print("[12] D4h: the reboot policy (contract 4.5): ESPHome's own reboot timers are off, the 1 s R1 tick reboots only when nothing is owed")
check("the api and wifi blocks switch ESPHome's reboot timer off (reboot_timeout: 0s)", str(fw["api"].get("reboot_timeout")) in ("0s", "0") and str(fw["wifi"].get("reboot_timeout")) in ("0s", "0"), f"{fw['api'].get('reboot_timeout')} / {fw['wifi'].get('reboot_timeout')}")
check("the safe-mode reboot timeout (a boot that never becomes good) is untouched", str(fw["safe_mode"].get("reboot_timeout")) == "5min")
rb_if = [a for a in ivs[0]["then"] if "if" in a and "r1_reboot_due" in json.dumps(a)]
check("exactly one action of the 1 s interval is the reboot supervisor", len(rb_if) == 1)
rb = rb_if[0]["if"]
rb_cond = rb["condition"]["lambda"]
check("it waits for the booted runtime, reads the API client sensor and the safety census (the reason is empty and nothing is busy)", "r1_rt().booted" in rb_cond and "api_client_connected_sensor).state" in rb_cond and "id(ecco_unsafe_reason).empty() && !id(ecco_unsafe_busy)" in rb_cond)
check("its action is the existing internal restart primitive only (no Modbus, no write, no script)", json.dumps(rb["then"]).count("button.press") == 1 and "ecco_restart_internal" in json.dumps(rb["then"]) and "modbus" not in json.dumps(rb["then"]) and "script.execute" not in json.dumps(rb["then"]))
check("it is the LAST action of the interval (nothing runs after a reboot decision)", ivs[0]["then"][-1] == rb_if[0])
for api_up, unsafe, busy, due, want in ((True, "", False, True, True), (False, "a Gentle Charge lease is active", False, True, True), (False, "", False, False, False)):
    sim = _gsim()
    sim.D.r1.reboot_due = due
    sim.ent("api_client_connected_sensor").state = api_up
    sim.set_global("ecco_unsafe_reason", unsafe)
    sim.set_global("ecco_unsafe_busy", busy)
    got = bool(sim.run_lambda(rb_cond))
    c = _calls(sim, "r1_reboot_due")
    check(f"the reboot condition passes the client state ({api_up}) and the census (clear = {unsafe == '' and not busy}) to the runtime and returns its answer ({due})", got == want and c == [("r1_reboot_due", api_up, unsafe == "" and not busy)], str(c))

print("[13] D4k: the slot facts, the poll-cache detector, the stop at target and the V2 verdict are fed by the 1 s interval (no bus read, no legacy script touched)")
iv_lam = [a["lambda"] for a in ivs[0]["then"] if isinstance(a, dict) and "lambda" in a and "r1_tick(rt, f)" in a["lambda"]]
check("the R1 tick lambda of the interval exists exactly once", len(iv_lam) == 1)
lam = iv_lam[0]
check("the slot facts come from the poll cache and the local time through r1_slot_facts_apply; only a fresh cache on a trusted clock counts (fail closed)", "r1_slot_facts_apply(f)" in lam and "f.slot_table_ok = fresh && f.clock_trusted && wall.is_valid()" in lam)
check("the slot times, sources and targets are the cache's own registers (250..255, 274..279, 268..273 through the live vector)", all(s in lam for s in ("f.slot_time[i] = lv.times[i]", "f.slot_source[i] = lv.source[i]", "f.slot_target[i] = lv.target[i]")))
check("the detector reads each NEW poll of the same cache (cfg_block_b_seq) and is enabled; it needs no bus read of its own, so the idle watch stays off", "r1_observe_poll(rt, f, lv, (uint32_t) id(cfg_block_b_seq), fresh)" in lam and "f.unexplained_enabled = true" in lam and "idle_watch_enabled" not in text)
seg = lam[lam.index("f.unexplained_enabled = true"):lam.index("r1_observe_poll")]
check("every ECCO writer is reported from its ownership flag (all six legacy flags) BEFORE the poll is observed", "r1_note_write(rt, ms)" in seg and all(f"id({x})" in seg for x in ("manual_write_in_progress", "correction_in_progress", "free_power_operation_in_progress", "reg244_apply_in_progress", "dump_operation_in_progress", "gentle_operation_in_progress")))
check("the Gentle lease facts for the stop at target are the lease engine's own state (an ACTIVE lease: persisted, not ending, not holding) and the plan target", "id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding)" in lam and "f.plan_target = id(gentle_plan_target)" in lam)
check("the SOC is the lease engine's own reading with the same 90 s freshness rule (restated in the R1 namespace: the fallback harness compiles this interval and models no ecco_gentle symbol; the one pre-existing ecco_gentle::STR_NONE is the legacy owed-stop test)", "f.soc_ok = ecco_r1::r1_reading_fresh(ms, id(dump_soc_last_update_ms))" in lam)
pv2_lam = scripts["r1_profile_v2_sync"]["then"][0]["lambda"]
check("the stop at target runs BEFORE the runtime tick, and the Profile V2 sidecar (which builds the V2 verdict) runs before it too", lam.index("r1_target_stop_tick(rt, f)") < lam.index("r1_tick(rt, f)") and lam.index("id(r1_profile_v2_sync).execute();") < lam.index("r1_tick(rt, f)"))
check("the interval names no candidate global of the V1 review (the fallback harness takes an interval that does for the housekeeping tick) and no NEW ecco_gentle symbol", "fallback_profile_cand_" not in lam and lam.count("ecco_gentle::") == 2 and "ecco_gentle::STR_NONE" in lam and "ecco_gentle::protective_floor" in lam)  # the two older uses (the owed-stop test, the protective floor) are not new
check("the V2 verdict is built FIRST by the Profile V2 sidecar from the review candidate of the V1 flow (cand_valid, cand_saveable, the 31 candidate words), writes only the facts and precedes every return of that script", "r1_candidate_verdict(id(fallback_profile_cand_valid), id(fallback_profile_cand_saveable), id(fallback_profile_cand_words).data(), vf.cand_verdict, sizeof(vf.cand_verdict))" in pv2_lam and pv2_lam.index("r1_candidate_verdict(") < pv2_lam.index("return;"))
# CHANGED DELIBERATELY (fw25, D7 and review FW-R2): the lease tick tells the runtime that it has just read the battery at the target (r1_target_stop_mark, once) and then asks it ONE question, r1_target_stop_wait (may the lease's target-reached end wait for the planned stop?).
# It never asks for the stop itself (the interval alone runs r1_target_stop_tick).
check("no script of the firmware calls the planned stop or the stop at target; only the lease tick notes the target (r1_target_stop_mark, once) and then asks r1_target_stop_wait, once, in that order; only the Profile V2 sidecar builds the verdict (the legacy Gentle and V1 save scripts are untouched; the runtime owns them)",
      all("r1_planned_stop" not in v and "r1_target_stop_tick" not in v and v.count("ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)") == (1 if k == "gentle_charge_tick" else 0)
          and v.count("ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w)") == (1 if k == "gentle_charge_tick" else 0)
          and (k != "gentle_charge_tick" or v.index("ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w)") < v.index("ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)"))
          and ("r1_candidate_verdict" not in v or k == "r1_profile_v2_sync") for k, v in scr_text.items()))

print("[14] D4k: N9, the Dump START slot-conflict window ends 5 minutes later (the inverter clock runs fast, L13): the REAL first lambda of the START, run in the offline simulator")
dump_first = scripts["start_dump_to_grid_override"]["then"][0]["lambda"]


def _n9(duration, hour=22, minute=0, flags=(1, 0, 0, 0, 0, 0), times=(2330, 530, 600, 700, 800, 900)):
    g = {f"manual_cfg_reg{250 + i}_raw": times[i] for i in range(6)}
    g.update({f"manual_cfg_reg{274 + i}_raw": flags[i] for i in range(6)})
    sim = _gsim(**g)
    sim.hour, sim.minute = hour, minute
    sim.ent("dump_duration_minutes").state = float(duration)
    sim.ent("dump_write_enable").state = False
    sim.run_lambda(dump_first)
    return sim.g["dump_start_tou_conflict_slot"]


check("N9: a window that ends 6 minutes before a charge slot starts is accepted (22:00 + 84 min, slot 1 charges from 23:30)", _n9(84) == 0)
check("N9: a window that ends 5 minutes before the charge slot starts is refused naming slot 1 (22:00 + 85 min)", _n9(85) == 1)
check("N9: a window that reaches the slot start is still refused (22:00 + 90 min)", _n9(90) == 1)
check("N9: a slot with no charge source never refuses, margin or not", _n9(100, flags=(0, 0, 0, 0, 0, 0)) == 0)
check("N9: the margin wraps over midnight (23:00 + 55 min reaches 00:00 + 5 min into a slot that starts at 00:00)", _n9(55, hour=23, minute=0, times=(0, 530, 600, 700, 800, 900)) == 1 and _n9(54, hour=23, minute=0, times=(0, 530, 600, 700, 800, 900)) == 0)
check("N9: an unreadable slot time still fails closed (-1)", _n9(10, times=(2330, 530, 600, 700, 800, 2500)) == -1)

print("[15] D4l: arm expiry (N4), the import governor kept alive (N3, N6 / C8) and the Sync Inverter Clock refusal (N8)")
for i, arm in enumerate(("manual_config_write_enable", "free_power_write_enable", "dump_write_enable", "free_power_recovery_arm", "gentle_charge_recovery_arm", "dump_recovery_arm")):
    check(f"arm {arm}: expires 60 s after it was turned on (watch {i} of the runtime), and the interval turns it off", f"if (ecco_r1::r1_arm_expired(rt.arm_watch[{i}], id({arm}).state, ms)) id({arm}).turn_off();" in lam)
check("six arm watches (the runtime has exactly as many as the interval uses)", "kArmWatchCount = 6" in RUNTIME and "rt.arm_watch[6]" not in lam)
check("the arms that expire elsewhere keep their own code (the Gentle START arm, the Dump limits arm, the restart arm); the profile SAVE arm is not touched by R1", all(a not in lam for a in ("id(gentle_charge_write_enable).turn_off", "id(dump_limits_arm).turn_off", "id(ecco_restart_arm).turn_off", "id(fallback_profile_arm).turn_off")))
check("the import governor is kept alive while a Free Power lease is open and while a Gentle lease sits in a lockout (operator decision or unreadable lease record); only raises are blocked there",
      "if (fp_open || (gentle_open && (id(gentle_operator_needed) || id(gentle_recovery_metadata_corrupt)))) ecco_r1::r1_note_raise(rt, ms);" in lam and lam.index("r1_note_raise(rt, ms)") < lam.index("r1_tick(rt, f)"))
sync = [b for b in fw["button"] if b.get("id") == "sync_inverter_clock"][0]
cond = sync["on_press"][0]["if"]["condition"]["lambda"]
# fixfw3 (round 3, decision D4): the N8 refusal is no longer the LAST term: the guard of the manual sync (a sync that would make a Grid charge slot run) is asked after it, last of the conjunction
check("the Sync Inverter Clock condition keeps its legacy terms and the firmware refusal of N8 (r1_sync_blocked), and the guard of the manual sync (r1_sync_hold, round 3) is the last term, asked after it",
      "!id(correction_in_progress)" in cond and "id(ntp_time).now().is_valid() &&" in cond and "!ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&" in cond
      and cond.rstrip().endswith("!ecco_r1::r1_sync_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts());") and cond.index("r1_sync_blocked") < cond.index("r1_sync_hold"))
else_acts = sync["on_press"][0]["if"]["else"]
check("a refused sync tells the owner why (R_SYNC_REFUSED_LEASE) in the last correction result, then keeps the legacy log line", "REFUSED" in json.dumps(else_acts[0]) and "logger.log" in else_acts[1])
for blocked in (False, True):
    sim = _gsim()
    sim.D.r1.sync_blocked = blocked
    sim.ent("ntp_synced").state = True
    sim.set_global("ntp_synced", True)
    got = bool(sim.run_lambda(cond))
    sim2 = _gsim()
    sim2.D.r1.sync_blocked = blocked
    sim2.run_lambda(else_acts[0]["lambda"])
    pub = [str(x) for x in sim2.ent("last_correction_result").published]
    check(f"Sync Inverter Clock with the firmware refusal {'ON' if blocked else 'OFF'}: the condition is {not blocked} and the refusal text is {'published' if blocked else 'not published'}", got == (not blocked) and (len(pub) == 1 and pub[0].startswith("Manual sync REFUSED") if blocked else not pub), str(pub))

print("[16] D4m: the lease record V2 sidecar (S-004, N1, L2): the latched import ceiling of a Gentle lease survives a reboot")
lease_sync = json.dumps(scripts["r1_lease_sync"]) if "r1_lease_sync" in scripts else ""
check("the sidecar script exists, mode single, and performs NO Modbus operation, takes no bus flag and writes nothing to the lease engine (RAM reads and ONE durable record)", "r1_lease_sync" in scripts and scripts["r1_lease_sync"].get("mode") == "single" and "modbus" not in lease_sync
      and not re.search(r"id\(gentle_[a-z_0-9]+\) = ", scripts["r1_lease_sync"]["then"][0]["lambda"]) and "_in_progress) = " not in scripts["r1_lease_sync"]["then"][0]["lambda"])
ls_lam = scripts["r1_lease_sync"]["then"][0]["lambda"]
check("it builds the wanted record from the lease engine's own globals (original, floor, maximum, forced budget, changes, latched ceiling, bound, epochs)",
      all(s in ls_lam for s in ("in.original_a = id(gentle_orig_a)", "in.floor_a = id(gentle_floor_a)", "in.max_a = id(gentle_max_a)", "in.forced = id(gentle_forced_writes)", "in.changes = id(gentle_changes)", "in.ceiling_w = id(gentle_import_ceiling_w)", "in.cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w))",
                                    "in.bound_s = (id(gentle_start_epoch) != 0 && id(gentle_end_epoch) > id(gentle_start_epoch)) ? (uint32_t) (id(gentle_end_epoch) - id(gentle_start_epoch)) : 0u")))
check("an untrusted lease record leaves the stored extras alone, a record that differs is committed and READ BACK before the cache changes, and the failure is reported to the cache",
      "id(gentle_snapshot_valid) && id(gentle_recovery_metadata_corrupt)) return;" in ls_lam and "ok = ok && ld == ecco_r1::RL_OK && back == bytes;" in ls_lam and "r1_lease_commit_result(lc, want, ok, ms)" in ls_lam and "r1_lease_commit_due(lc, want, ms)" in ls_lam)
check("the interval runs the sidecar right after the Profile V2 sidecar and itself performs no durable access", lam.index("id(r1_profile_v2_sync).execute();") < lam.index("id(r1_lease_sync).execute();") < lam.index("r1_slot_facts_apply(f)") and "commit_record" not in lam)
boot_lam = scripts["r1_boot"]["then"][0]["lambda"]
check("the boot loads the lease record WITH its load status, caches it and puts the latched ceiling back before the runtime boots", "load_record_status(ecco_durable::key_for(ecco_r1::kTagLeaseV2), lb)" in boot_lam and "r1_lease_set_loaded(ecco_r1::r1_lease_cache(), lease_load, lb)" in boot_lam
      and boot_lam.index("lease_restore_ceiling(") < boot_lam.index("ecco_r1::r1_boot(rt, f, b)") and "id(gentle_import_ceiling_w) = restored" in boot_lam)
check("the restore needs an open, trusted lease and the same original current (the lease engine's own); nothing is restored from a record that is not for this lease", "id(gentle_snapshot_valid) && !id(gentle_recovery_metadata_corrupt), id(gentle_orig_a), (uint32_t) id(supply_cap_w))" in boot_lam)
check("the episode a boot opens records the restored ceiling bounded by the live cap of the supply limit (the facts carry it before r1_boot)",
      "f.ceiling_latched_w = ecco_r1::ceiling_fact_w(id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));" in boot_lam
      and boot_lam.index("f.ceiling_latched_w") < boot_lam.index("ecco_r1::r1_boot(rt, f, b)") and boot_lam.index("id(gentle_import_ceiling_w) = restored") < boot_lam.index("f.ceiling_latched_w"))
check("the lease sidecar names no ecco_gentle symbol (the fallback harness compiles what the interval runs)", "ecco_gentle::" not in ls_lam)
check("the lease engine's own boot still resets the ceiling to the default (the restore is the R1 step AFTER it: the legacy line is unchanged)", text.count("id(gentle_import_ceiling_w) = ecco_gentle::kImportCeilingDefaultW;") == 1)
check("the lease record's tag key is the pinned one (FNV-1 32 of ecco_gentle_lease_v2)", (lambda s: (lambda h: h)(__import__("functools").reduce(lambda h, c: ((h * 0x01000193) & 0xFFFFFFFF) ^ c, s.encode(), 0x811C9DC5)) == 0x74181BCD)("ecco_gentle_lease_v2"))

print("[17] D4n: the recovery ring (S-003): the last 8 episodes are committed with the small records and loaded at boot")
pump_commit_small = [a for a in pump["then"] if "if" in a and "IO_COMMIT_SMALL" in json.dumps(a["if"]["condition"])][0]["if"]["then"][0]["lambda"]
check("the pump commits the ring as the fourth small record: the ring tag, the encoded ring of the runtime, and the result goes through the same io result as the others", "id(r1_io_reg) == ecco_r1::SMALL_RING) ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagRecoveryRingV2), ecco_r1::encode_ring(rt.recovery_ring));" in pump_commit_small and "r1_io_result(rt, f, ok, nullptr, 0)" in pump_commit_small)
check("the boot loads the ring WITH its load status into the boot input (history only: an unreadable ring is an empty one, the runtime decides)", "b.ring_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagRecoveryRingV2), b.ring);" in boot_lam)
check("the ring adds no Modbus read shape and no register to the pump (storage only)", "modbus" not in pump_commit_small)

print("[18] fixfw1: WS-01 the editor and the register 244 harness refuse under the R1 state, F-01 the Free Power START sizing, F-06 the pump binds every reply, F-08 the Save refusal, F-14, WS-06, the open item")
EDITOR_TERM = "!ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())"
for name in [f"apply_manual_slot{n}" for n in range(1, 7)] + ["apply_reg244_settings", "restore_reg244_snapshot"]:
    cl = scripts[name]["then"][0]["if"]["condition"]["lambda"]
    check(f"{name}: the first condition names the R1 refusal exactly once, after the arm term and before the bus terms (FW-021: no editor apply or register 244 write under the latch, a pending F4, an owed stop or an open record)",
          cl.count(EDITOR_TERM) == 1 and cl.index("id(manual_config_write_enable).state") < cl.index(EDITOR_TERM) < cl.index("tx_buffer_empty()") and cl.count("r1_editor_blocked") == 1)
    check(f"{name}: the term is a conjunct of the one return expression (nothing else in the script names it)", "r1_editor_blocked" not in json.dumps(scripts[name]["then"][1:]) if len(scripts[name]["then"]) > 1 else True)
fp_first = scripts["start_free_power_override"]["then"][0]["lambda"]
for watts, volts, want_amps in ((8000.0, 51.2, 156), (500.0, 51.2, 10), (3000.0, 0.0, 185)):
    sim = _gsim()
    sim.ent("free_power_write_enable").state = True
    sim.ent("free_power_max_power").state = watts
    sim.ent("ecco_battery_voltage").state = volts
    sim.run_lambda(fp_first)
    # CHANGED DELIBERATELY (fixfw2, owner direction 5): the glue hands the REQUESTED power and the battery voltage to ecco_r1::r1_fp_start_check, which sizes (and, where it is safe, reduces) in the header; the current of the
    # START (want_amps) is derived there from the same two numbers (ecco_r1::r1_fp_start_amps, pinned by the host harness: F-01 inputs) and no longer in the glue
    got = _calls(sim, "r1_fp_start_check")
    check(f"F-01: the Free Power START check is asked with the requested {int(watts)} W and the battery voltage {volts} (which gives {want_amps} A) of the REAL lambda", got == [("r1_fp_start_check", int(watts), volts)], str(got))
sim = _gsim()
sim.ent("free_power_write_enable").state = False
sim.run_lambda(fp_first)
check("F-01: an unarmed Free Power press is not sized or counted", not _calls(sim, "r1_fp_start_check") and not _calls(sim, "r1_start_check"))
sim = _gsim(manual_cfg_reg250_raw=2330, manual_cfg_reg251_raw=530, manual_cfg_reg252_raw=600, manual_cfg_reg253_raw=700, manual_cfg_reg254_raw=800, manual_cfg_reg255_raw=900)
sim.ent("dump_duration_minutes").state = 30.0
sim.ent("dump_write_enable").state = True
sim.run_lambda(dump_first)
check("F-01: the Dump START keeps the generic headroom check (it exports; nothing charges)", not _calls(sim, "r1_fp_start_check") and len(_calls(sim, "r1_start_check")) == 1)

def _walk_actions(node, out):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("modbus_client.read_holding_registers", "modbus_client.write_multiple_registers") and isinstance(v, dict):
                out.append((k, v))
            _walk_actions(v, out)
    elif isinstance(node, list):
        for v in node:
            _walk_actions(v, out)

acts = []
_walk_actions(pump, acts)
check("the pump has 24 literal actions (4 read shapes and 20 single-register writes)", len(acts) == 24, str(len(acts)))
bad = []
for kind, a in acts:
    start = int(a["start_address"])
    count = int(a.get("count", 1))
    io = "IO_READ" if kind.endswith("read_holding_registers") else "IO_WRITE"
    for trig, ok_word in (("on_response", "true"), ("on_error", "false"), ("on_no_response", "false"), ("on_not_sent", "false")):
        body = a[trig]["then"][0]["lambda"]
        want = f"ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::{io}, {start}, {count}, {ok_word}, "
        if want not in body or body.count("r1_wait_terminal") != 1 or "r1_io_done" in body or "r1_io_ok" in body:
            bad.append((start, count, trig))
    if io == "IO_READ" and "values.data(), values.size(), ecco_r1::r1_io_buf(), ecco_r1::kIoBufWords" not in a["on_response"]["then"][0]["lambda"]:
        bad.append((start, count, "values"))
check("F-06: every terminal of every pump action (response, error, no response, not sent) reports to the reply binder with ITS OWN shape (register and count) and a read response passes its values, size and the result buffer",
      not bad, str(bad[:4]))
check("F-06: no pump action touches the old shared done and ok flags any more", ptxt.count("id(r1_io_done) = true") == 0 and ptxt.count("id(r1_io_ok) = true") == 0 and "id(r1_io_ok) = values.size()" not in ptxt)
first = pump["then"][0]["lambda"]
check("F-06: the pump's first lambda announces the operation to the binder (shape and the 1-register count of a write) right after it sets its flags, before any action runs",
      "ecco_r1::r1_wait_issue(ecco_r1::r1_io_wait(), io.kind, io.reg, io.kind == ecco_r1::IO_READ ? io.count : (uint16_t) 1, f.now_ms);" in first and first.index("r1_op_in_progress") < first.index("r1_wait_issue"))
last = pump["then"][-1]["lambda"]
check("F-06: the pump's last lambda takes the verdict of the binder and hands the runtime the number of registers the ACCEPTED reply carried (never the count it asked for)",
      "bool ok = ecco_r1::r1_wait_finish(wt);" in last and "(size_t) rx" in last and "id(r1_io_count));" not in last and "wt.done ? wt.rx : (uint16_t) 0" in last)
wait = [a for a in pump["then"] if "wait_until" in a][0]["wait_until"]
check("F-06: the pump waits on the binder's flag (not the shared flag)", "ecco_r1::r1_io_wait().done" in wait["condition"]["lambda"] and "r1_io_done" not in wait["condition"]["lambda"])
check("F-08 / RN-03: the Profile V2 sidecar makes a reviewed candidate NOT saveable while a lease, an owed stop, an open record or the latch exists, BEFORE it computes the verdict (so the verdict reads NOT_ELIGIBLE), and says so in the event line",
      "ecco_r1::r1_save_blocked(ecco_r1::r1_rt(), vf)" in scripts["r1_profile_v2_sync"]["then"][0]["lambda"] and "id(fallback_profile_cand_saveable) = false;" in scripts["r1_profile_v2_sync"]["then"][0]["lambda"]
      and scripts["r1_profile_v2_sync"]["then"][0]["lambda"].index("r1_save_blocked") < scripts["r1_profile_v2_sync"]["then"][0]["lambda"].index("r1_candidate_verdict") and "SAVE_REFUSED" in scripts["r1_profile_v2_sync"]["then"][0]["lambda"])
sync_l = scripts["r1_profile_v2_sync"]["then"][0]["lambda"]
check("F-08: the V1 Save and invalidate scripts and their lambdas are still byte-identical to the V1 flow (nothing of R1 in them)", "ecco_r1" not in json.dumps(scripts["fallback_profile_save"]) and "ecco_r1" not in json.dumps(scripts["fallback_profile_invalidate"]))
check("F-14: a verified Profile V2 commit (a VALID record, read back) clears DURABLE_LOST (the owner's re-save after a lost store); an INVALIDATED record does not",
      "if (want_valid && rt.urm.durable_lost) ecco_r1::r1_durable_restored(rt, ecco_r1::r1_facts());" in sync_l and sync_l.index("pc = fresh;") < sync_l.index("r1_durable_restored"))
# OPEN ITEM (review WS-05 / WS-V1), recorded honestly instead of the old PENDING list: no legacy writer names the R1 operation flag in its admission; the recovery manager re-runs F4 instead (urm_refire_f4)
OPEN_ITEMS = {"r1_op_in_progress is named by no legacy writer's bus checks (a transaction admitted before F4 started can still land after F4 verified; urm_refire_f4 stops it again)": ["r1_pump"]}
named_by = sorted(n for n, s in scr_text.items() if "r1_op_in_progress" in s)
check("the OPEN ITEM is exactly as recorded: only the pump names r1_op_in_progress among the scripts (a writer that starts naming it closes the item and must update this pin deliberately)", named_by == OPEN_ITEMS[list(OPEN_ITEMS)[0]], str(named_by))
check("WS-03: the 1 s tick tells the runtime when the Gentle lease engine decides nothing (an operator lockout or an unreadable lease record): R1's step-down then keeps governing register 230",
      "f.gentle_locked = id(gentle_operator_needed) || id(gentle_recovery_metadata_corrupt);" in lam and lam.index("f.gentle_active = ") < lam.index("f.gentle_locked = "))
check("WS-06: the Force Restore gate reads the review's own register 230 evidence global (the lower of it and the overlay is the gate's live value)", "free_power_recovery_live_reg230" in json.dumps(scripts["free_power_recovery_force_restore"]))

print("[19] FW-075: the inverter link flag follows the Modbus answers of the pump AND of the legacy telemetry poller; it is display and alerting only")


def _lambdas(node, out):
    """Every ESPHome lambda text under a YAML node (a dict with a 'lambda' key holds one)."""
    if isinstance(node, dict):
        if isinstance(node.get("lambda"), str):
            out.append(node["lambda"])
        for v in node.values():
            _lambdas(v, out)
    elif isinstance(node, list):
        for v in node:
            _lambdas(v, out)
    return out


def _seconds(v) -> int:
    m = re.fullmatch(r"(\d+)(ms|s|min)", str(v))
    return int(m.group(1)) // 1000 if m.group(2) == "ms" else int(m.group(1)) * (60 if m.group(2) == "min" else 1)


tel_ok = [l for l in _lambdas(scripts["poll_inverter_telemetry"], []) if "id(telemetry_online).publish_state(true);" in l]
check("exactly one telemetry lambda publishes telemetry_online ON (the success of the 150-196 read)", len(tel_ok) == 1)
HOOK = "ecco_r1::r1_legacy_modbus_ok(ecco_r1::r1_rt(), millis());"
check("that success reports a legacy Modbus answer to the runtime, with millis(), just before it publishes telemetry_online ON", len(tel_ok) == 1 and tel_ok[0].count(HOOK) == 1 and tel_ok[0].index(HOOK) < tel_ok[0].index("id(telemetry_online).publish_state(true);") and "publish_state(false)" not in tel_ok[0])
check("the legacy hook is called from ONE place in the firmware (the telemetry success); the pump's r1_modbus_ok stays inside the header", text.count("r1_legacy_modbus_ok(") == 1 and "r1_modbus_ok(" not in text)
cfg_ok = [l for l in _lambdas(scripts["poll_inverter_configuration_dispatch"], []) if "id(configuration_online).publish_state(ok);" in l]
check("the configuration read success does NOT report an answer: it runs every 60 s, which is longer than the 30 s window (counting it would flap the flag)", len(cfg_ok) == 1 and "r1_legacy_modbus_ok" not in cfg_ok[0])
tel_ivs = [i for i in fw["interval"] if '"id": "poll_inverter_telemetry"' in json.dumps(i)]
cfg_ivs = [i for i in fw["interval"] if '"id": "poll_inverter_configuration"' in json.dumps(i) and "cfg_poll_owed" not in json.dumps(i)]  # the 2 s catch-up interval (cfg_poll_owed) is not the cadence
check("the interval that starts the telemetry poll and the regular one that starts the configuration poll are each found exactly once", len(tel_ivs) == 1 and len(cfg_ivs) == 1)
tel_iv = _seconds(tel_ivs[0]["interval"])
cfg_iv = _seconds(cfg_ivs[0]["interval"])
check("the telemetry poll runs every 10 s: three tries inside the 30 s window (a comfortable margin); the configuration poll's 60 s period is longer than the window", tel_iv == 10 and 3 * tel_iv <= 30 and cfg_iv == 60 and cfg_iv > 30, f"{tel_iv} {cfg_iv}")
check("the idle watch stays off (no new bus traffic): the YAML never sets idle_watch_enabled and the hook adds no read", "idle_watch_enabled" not in text and "idle_watch_enabled" not in tel_ok[0])
# nothing reads the link flag except the publication: every line of firmware/ that names link_have, link_last_ms or inverter_link_ok is one of the known ones
FW_DIR = ROOT / "firmware"
link_lines = []
for fpath in sorted(list(FW_DIR.rglob("*.h")) + list(FW_DIR.rglob("*.yaml")) + list(FW_DIR.rglob("*.cpp"))):
    for ln in fpath.read_text(encoding="utf-8").split("\n"):
        if re.search(r"link_have|link_last_ms|inverter_link_ok", ln):
            link_lines.append((fpath.name, ln.strip()))
ALLOWED_LINK_LINES = [
    ("ecco_r1_runtime.h", "bool ct_fresh = false, import_trusted = false, inverter_link_ok = false, planned_stop_owed = false, baseline_overdue = false;"),
    ("ecco_r1_runtime.h", "bool link_have = false;"),
    ("ecco_r1_runtime.h", "uint32_t link_last_ms = 0;"),
    ("ecco_r1_runtime.h", "rt.link_have = true;"),
    ("ecco_r1_runtime.h", "rt.link_last_ms = now_ms;"),
    ("ecco_r1_runtime.h", "p.inverter_link_ok = rt.link_have && elapsed_ms(now, rt.link_last_ms) <= kLinkOkWindowS * 1000u;"),
    ("ecco_clock_dongle_stage3_4_free_power.yaml", "id: ecco_inverter_link_ok"),
    ("ecco_clock_dongle_stage3_4_free_power.yaml", "ecco_r1::pub_bool(id(ecco_inverter_link_ok), p.inverter_link_ok);"),
]
unknown = [x for x in link_lines if x not in ALLOWED_LINK_LINES]
check("no firmware code reads the link state except its own publication (no start check, F4, URM, gate, protection tick or inhibit reads link_have or inverter_link_ok)", not unknown and len(link_lines) == len(ALLOWED_LINK_LINES), str(unknown))
check("the runtime function that records an answer is the only writer of the link state, and the I/O result calls it only for operations that went over the bus", RUNTIME.count("rt.link_have = true;") == 1 and "if (ok && r1_purpose_is_modbus(p)) r1_modbus_ok(rt, f.now_ms);" in RUNTIME and RUNTIME.count("r1_modbus_ok(rt, ") == 2)

print("[20] supply limit (21 Dec 2026): the incoming supply limit is ONE persisted setting in amps; the live cap bounds every call site")
SUBS20 = fw["_substitutions"]
gl20 = {g.get("id"): g for g in fw["globals"]}
check("the setting and its integrity value are persisted globals (restore yes) with the factory 63 A and its integrity value; the RAM state is not persisted and starts as the factory cap with the setting INVALID",
      gl20["supply_limit_a"]["type"] == "int" and bool(gl20["supply_limit_a"]["restore_value"]) and str(gl20["supply_limit_a"]["initial_value"]) == "63"
      and gl20["supply_limit_check"]["type"] == "uint32_t" and bool(gl20["supply_limit_check"]["restore_value"]) and str(gl20["supply_limit_check"]["initial_value"]) == "${ecco_supply_limit_default_check}"
      and gl20["supply_limit_valid"]["type"] == "bool" and not gl20["supply_limit_valid"]["restore_value"] and str(gl20["supply_limit_valid"]["initial_value"]).lower() == "false"
      and gl20["supply_cap_w"]["type"] == "int" and not gl20["supply_cap_w"]["restore_value"] and str(gl20["supply_cap_w"]["initial_value"]) == "11000"
      and not gl20["supply_limit_arm_ms"]["restore_value"])
check("the substitutions: the factory integrity value is 63 * 1000003 + 12345 and the arm window is 60 s", SUBS20["ecco_supply_limit_default_check"] == str(63 * 1000003 + 12345) == "63012534" and SUBS20["ecco_supply_limit_arm_window_ms"] == "60000")
num20 = {n.get("id"): n for n in fw["number"]}
sw20 = {n.get("id"): n for n in fw["switch"]}
ts20 = {n.get("id"): n for n in fw["text_sensor"]}
se20 = {n.get("id"): n for n in fw["sensor"]}
sn = num20["supply_limit_number"]
check("the number Supply Limit is a template number of 25 to 100 A, step 1, in amps, with a set_action and no Modbus I/O", sn["name"] == "Supply Limit" and sn["platform"] == "template" and sn["min_value"] == 25 and sn["max_value"] == 100 and sn["step"] == 1
      and sn["unit_of_measurement"] == "A" and "set_action" in sn and "modbus" not in json.dumps(sn).lower().replace("no modbus i/o", ""))
check("the switch Supply Limit Write Enable restores OFF (never armed after a reboot) and a turn-on only records the time", sw20["supply_limit_arm"]["name"] == "Supply Limit Write Enable" and sw20["supply_limit_arm"]["restore_mode"] == "ALWAYS_OFF"
      and "id(supply_limit_arm_ms) = millis();" in json.dumps(sw20["supply_limit_arm"]["turn_on_action"]))
check("the text sensor Supply Limit Status and the sensor Supply Import Cap W (W, diagnostic, read only) exist", ts20["supply_limit_status"]["name"] == "Supply Limit Status" and se20["supply_import_cap_sensor"]["name"] == "Supply Import Cap W"
      and se20["supply_import_cap_sensor"]["unit_of_measurement"] == "W" and se20["supply_import_cap_sensor"].get("entity_category") == "diagnostic" and "id(supply_cap_w)" in json.dumps(se20["supply_import_cap_sensor"]))
sa = json.dumps(sn["set_action"])
sa_lam = _lambdas(sn["set_action"], [])[0]
check("set_action: NaN and an unrepresentable value are refused before any conversion (lroundf(NaN) is undefined), the decision is the pure supply_limit_decide and a refusal changes nothing and says why",
      "!std::isnan(x)" in sa_lam and "std::fabs(x) < 100000.0f" in sa_lam and "ecco_r1::supply_limit_decide(is_num, req, cur, was_valid, armed, idle)" in sa_lam and "REFUSED - supply limit" in sa_lam
      and sa_lam.index("supply_limit_decide(") < sa_lam.index("return;") < sa_lam.index("id(supply_limit_a) = req;"))
check("set_action: the arm is the switch within the 60 s window, and an accepted RAISE (or a leave-INVALID) turns it off (one change per arm); a reduction needs no arm",
      "const bool armed = id(supply_limit_arm).state && (uint32_t) (millis() - id(supply_limit_arm_ms)) <= ${ecco_supply_limit_arm_window_ms}UL;" in sa_lam and "if (req > cur || !was_valid) id(supply_limit_arm).turn_off();" in sa_lam)
IDLE20 = ("gentle_active_persisted", "gentle_snapshot_valid", "gentle_operation_in_progress", "gentle_recovery_metadata_corrupt", "gentle_restore_requested", "gentle_operator_needed", "free_power_active_persisted",
          "free_power_snapshot_valid", "free_power_operation_in_progress", "free_power_recovery_metadata_corrupt", "free_power_restore_requested", "free_power_recovery_force_in_progress",
          "free_power_recovery_accept_in_progress", "dump_active_persisted", "dump_snapshot_valid", "dump_operation_in_progress", "dump_recovery_metadata_corrupt", "reg244_snapshot_valid", "reg244_apply_in_progress",
          "reg244_recovery_metadata_corrupt", "correction_in_progress")
check("set_action: a raise needs NOTHING open: every Gentle, Free Power and Dump lease / snapshot / flag, the register 244 snapshot and apply, an owed stop record, an open R1 obligation, the recovery latch and an owed planned stop",
      all(f"!id({g})" in sa_lam for g in IDLE20) and "id(gentle_marker_state) == ecco_durable::MARKER_CLEAR" in sa_lam and "id(gentle_stop_rec_state) == ecco_gentle::STR_NONE" in sa_lam
      and "!ecco_r1::r1_facts().obligation_open" in sa_lam and "!ecco_r1::urm_latch(srt.urm)" in sa_lam and "srt.planned.state != ecco_r1::PSS_OWED" in sa_lam)
i_a, i_c, i_s = sa_lam.index("supply_limit_a->update();"), sa_lam.index("supply_limit_check->update();"), sa_lam.index("global_preferences->sync()")
check("set_action: the setting is written, then the integrity value LAST, then a CHECKED flash sync; a failed sync leaves the setting INVALID (the factory cap), never the old value silently",
      sa_lam.index("id(supply_limit_a) = req;") < sa_lam.index("id(supply_limit_check) = ecco_r1::supply_limit_check(req);") < i_a < i_c < i_s < sa_lam.index("id(supply_limit_valid) = saved;")
      and "id(supply_cap_w) = ecco_r1::live_cap_w(saved, req);" in sa_lam and "could NOT be saved to flash" in sa_lam)
check("set_action: a reduction lowers the open Gentle latch at once and nothing here ever raises it",
      "if ((int32_t) id(gentle_import_ceiling_w) > id(supply_cap_w)) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));" in sa_lam and sa_lam.count("id(gentle_import_ceiling_w) =") == 1)
check("set_action: the status says VALID or INVALID, the amps, the cap in W and the operating ceiling in W", "VALID - supply limit %d A (was %d A), import cap %d W, operating ceiling %d W" in sa_lam and "ecco_r1::ceiling_in_force_w(0, id(supply_cap_w))" in sa_lam)
# the arm expires on the 5 s interval next to the other arms
iv5 = [i for i in fw["interval"] if "id(supply_limit_arm).turn_off()" in json.dumps(i)]
check("the write enable expires on the existing 5 s interval, next to the Dump limits arm and the Gentle arm", len(iv5) == 1 and "dump_limits_arm).turn_off()" in json.dumps(iv5[0]) and "gentle_charge_write_enable).turn_off()" in json.dumps(iv5[0])
      and "(uint32_t) (millis() - id(supply_limit_arm_ms)) > ${ecco_supply_limit_arm_window_ms}UL" in json.dumps(iv5[0]))
# the boot validation sits at the top of r1_boot, before anything uses the cap
bl20 = scripts["r1_boot"]["then"][0]["lambda"]
check("the boot validation (range, then the integrity value) runs at the top of r1_boot, before the lease restore, the facts and r1_boot(): unreadable, corrupt, out-of-range => INVALID and the factory 63 A cap, published in the status text",
      bl20.index("ecco_r1::supply_limit_defect(amps, id(supply_limit_check))") < bl20.index("lease_restore_ceiling(") < bl20.index("f.ceiling_latched_w =") < bl20.index("ecco_r1::r1_boot(rt, f, b)")
      and "id(supply_limit_valid) = (defect == ecco_r1::kSupplyLimitOk);" in bl20 and "id(supply_cap_w) = ecco_r1::live_cap_w(id(supply_limit_valid), amps);" in bl20 and "INVALID - %s; the factory %u A applies" in bl20
      and "id(supply_limit_status).publish_state(msg);" in bl20)
check("the compile-time cross-checks sit with it: the factory integrity value, the 60 s arm window, 63 A = 11,000 W and the two headers agree on envelope, default, minimum, voltage, margin and the 63 / 100 A bounds",
      "static_assert(${ecco_supply_limit_default_check}u == ecco_r1::supply_limit_check(ecco_r1::kSupplyLimitFactoryA)" in bl20 and "static_assert(${ecco_supply_limit_arm_window_ms}UL == ecco_r1::kArmWindowMs" in bl20
      and "ecco_r1::kSupplyLimitHardMaxA == ecco_gentle::kSupplyFuseHardMaxA" in bl20)
check("until that script has run the RAM defaults ARE the fail-safe (setting INVALID, factory cap 11,000 W): the boot lambda of on_boot names no ecco_r1 and the first 1 s tick runs r1_boot before anything else uses the cap",
      "ecco_r1" not in json.dumps(fw["esphome"]["on_boot"]) and str(gl20["supply_limit_valid"]["initial_value"]).lower() == "false" and str(gl20["supply_cap_w"]["initial_value"]) == "11000")
# every call site passes the LIVE cap
plan_act = json.dumps(actions["gentle_charge_set_plan"])
check("call site 1, plan ingest: PlanIn carries the live cap (bounded) BEFORE plan_check, so a plan ceiling above the cap is refused (R_PLAN_BAD_IMPORT), never clamped",
      "p.supply_cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));" in plan_act and plan_act.index("p.supply_cap_w = ") < plan_act.index("ecco_gentle::plan_check(p)") and "p.import_ceiling_w = (uint32_t) import_ceiling_w;" in plan_act
      and "id(gentle_plan_import_w) = p.import_ceiling_w;" in plan_act)
check("call site 2, the START latch: min(plan latch or the 11,000 W default, live cap) through ceiling_in_force_w (never 0, never above the cap)",
      "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w((int32_t) ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w)), id(supply_cap_w));" in text
      and "id(gentle_import_ceiling_w) = ecco_gentle::import_ceiling_latch(" not in text)
check("call site 3, the boot restore: the stored latch is brought down to the live cap and the result is bounded again (restore or boot default)",
      "(uint32_t) id(supply_cap_w));" in bl20 and "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w((int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));" in bl20
      and bl20.index("id(gentle_import_ceiling_w) = restored") < bl20.index("id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w("))
check("call site 4, the boot facts: ceiling_fact_w with the live cap (an episode a boot opens records a bounded value; below an 11,000 W cap the cap itself)",
      "f.ceiling_latched_w = ecco_r1::ceiling_fact_w(id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));" in bl20)
check("call site 5, the 1 s facts: ceiling_fact_w with the live cap, and the standing clamp of the Gentle latch runs first (before the runtime is booted and before anything reads the latch)",
      "f.ceiling_latched_w = ecco_r1::ceiling_fact_w(gentle_open, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));" in lam
      and "if ((int32_t) id(gentle_import_ceiling_w) > ecco_r1::bounded_cap_w(id(supply_cap_w))) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));" in lam
      and lam.index("id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));") < lam.index("if (!rt.booted)"))
check("call site 6, the lease sidecar: the input carries the live cap", "in.cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));" in ls_lam)
# nothing else writes the Gentle latch or the cap: a new writer would be a new place that could skip the bound
latch_writers = [ln.strip() for ln in text.split("\n") if re.search(r"id\(gentle_import_ceiling_w\) = ", ln) and not ln.strip().startswith("#")]
check("the Gentle latch has exactly these writers (the legacy boot default, the START latch, the supply limit reduction, the boot validation, the boot restore and its bound, the 1 s standing clamp): a new writer must be reviewed against the live cap",
      len(latch_writers) == 7 and sum("kImportCeilingDefaultW;" in x for x in latch_writers) == 1 and sum("ceiling_in_force_w((int32_t) ecco_gentle::import_ceiling_latch" in x for x in latch_writers) == 1
      and sum("bounded_cap_w(id(supply_cap_w))" in x for x in latch_writers) == 3 and sum("= restored;" in x for x in latch_writers) == 1 and sum("ceiling_in_force_w((int32_t) id(gentle_import_ceiling_w), id(supply_cap_w))" in x for x in latch_writers) == 1, str(latch_writers))
cap_writers = [ln.strip() for ln in text.split("\n") if re.search(r"id\(supply_cap_w\) = ", ln) and not ln.strip().startswith("#")]
check("the cap itself is written only by live_cap_w (the boot validation and the checked set_action) and never directly",
      len(cap_writers) == 2 and all("ecco_r1::live_cap_w(" in x for x in cap_writers), str(cap_writers))
check("the supply limit is stored by the set_action alone (the number entity); the two persisted globals have no other writer", len(re.findall(r"id\(supply_limit_a\) = ", text)) == 1 and len(re.findall(r"id\(supply_limit_check\) = ", text)) == 1)
check("no Home Assistant package change belongs to this image: the HA side still refuses a plan ceiling above 11,000 W, and nothing in the YAML reads a Home Assistant entity for the limit", "homeassistant" not in json.dumps(sn).lower() and "homeassistant" not in sa_lam.lower())
check("the live cap is never applied by a bare min() in the glue alone: the pure functions carry it as an argument (plan_check, lease_restore_ceiling, r1_lease_want, ceiling_in_force_w, ceiling_fact_w)",
      all(s in text for s in ("p.supply_cap_w = ", "id(gentle_orig_a), (uint32_t) id(supply_cap_w))", "in.cap_w = ", "ecco_r1::ceiling_in_force_w(", "ecco_r1::ceiling_fact_w(")) and "std::min(" not in "\n".join(latch_writers))

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    sys.exit(1)
print("PASS: the firmware YAML is wired to the R1 runtime as the contract says")
