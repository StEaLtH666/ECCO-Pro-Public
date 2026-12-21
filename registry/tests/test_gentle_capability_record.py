#!/usr/bin/env python3
"""gcr1: the capability-registry record of the Gentle charge executor (`gentle_charge_transaction`, register 230 only).

Offline and static: it reads the registry, the firmware source, the Gentle header and the chain; it never talks to Home Assistant, a
dongle or an inverter. It proves what the RECORD says and that it says nothing more than the repository supports. It is not evidence that
the executor works on hardware (it has never been flashed or armed), and the record says so.

  [1] the record       one record, W2 / read_write / documented_not_live_proven, recovery implemented_not_live_proven, every required field
  [2] register 230     one whole-register claim, shared_with declared on all three claimants, and no other claimant
  [3] bounds           every number the record states equals the constant of the Gentle header / firmware substitution it describes
  [4] firmware         the entities, scripts and API action the record lists exist; the write surface of the executor is register 230 only
  [5] nothing else     no other record changed (only one added shared_with line on each of the two register 230 partners); no evidence promoted
  [6] the scope        gcr1's exact edits, round trip, checkpoint, the chain entry and its fingerprint (with negative controls)
  [7] mutants          the checks above fail on a record that claims more than it may (live proof, a wider surface, a dropped sharing line, ...)
  [8] validator        the registry validator rejects the same overclaims
"""
from __future__ import annotations

import copy
import hashlib
import re
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import _gcr1_scope as G  # noqa: E402
import _gcs1_scope as G3  # noqa: E402  (gcs1 edits the same record after gcr1: the floor and the genuine suspend)
import _pex  # noqa: E402  (PEX: the post-export chain, to prove gcr1's own entry)
import _scope_chain as sc  # noqa: E402
import analyze_write_surface as aws  # noqa: E402
import validate_capability_registry as vcr  # noqa: E402

FAILURES: list[str] = []
PASSES = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global PASSES
    if ok:
        PASSES += 1
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


REG_PATH = ROOT / "registry" / "inverter_capabilities.yaml"
FW_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
HDR_PATH = ROOT / "firmware" / "include" / "ecco_gentle_charge.h"
LIVE = REG_PATH.read_text(encoding="utf-8")
# gcr1 sealed the registry as of ITS state; gcs1 (Phase 3a) edits the same record afterwards, so gcr1's own scope checks look at the registry as of gcr1
LIVE_AT_GCR1 = sc.CHAIN.as_of(sc.CAPABILITIES, "gcr1", LIVE)
LIVE_AT_GCS1 = sc.CHAIN.as_of(sc.CAPABILITIES, "gcs1", LIVE)   # r1fw1 edits the registry AFTER gcs1 (the renamed END entity): gcs1's checkpoint is the registry as of gcs1
FW = FW_PATH.read_text(encoding="utf-8")
HDR = HDR_PATH.read_text(encoding="utf-8")
DATA = yaml.safe_load(LIVE)
BY_ID = {c["id"]: c for c in DATA["capabilities"]}
RID = G.RECORD_ID
REC = BY_ID.get(RID, {})


def const(name: str) -> int:
    m = re.search(r"constexpr\s+u?int(?:8|16|32)_t\s+" + re.escape(name) + r"\s*=\s*(-?\d+)", HDR)
    assert m, f"constant {name} not found in the Gentle header"
    return int(m.group(1))


def text_of(rec: dict) -> str:
    """Every string of a record, joined (the claims the prose makes)."""
    out: list[str] = []

    def walk(v):
        if isinstance(v, str):
            out.append(" ".join(v.split()))
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)

    walk(rec)
    return " ".join(out)


REQUIRED = ("name", "category", "current_access", "write_policy", "write_policy_reason", "live_proof_status", "implementation_status",
            "safety_impact", "recovery_implementation_status", "modbus", "firmware_evidence", "safe_min", "safe_max", "bounds_note",
            "exact_reread_verification_possible", "verification_tolerance", "multi_register_write", "snapshot_required",
            "restoration_possible", "dependencies", "limits", "transaction_limit", "notes", "description")


def record_claims(rec: dict, by_id: dict) -> list[str]:
    """Names of the claims about a gentle_charge_transaction record that do NOT hold (empty = all hold). Used on the live record and,
    in [7], on mutated copies (each overclaim must be caught)."""
    bad: list[str] = []
    t = text_of(rec)
    regs = (rec.get("modbus") or {}).get("registers") or []
    if rec.get("write_policy") != "W2":
        bad.append("write_policy is W2")
    if rec.get("current_access") != "read_write":
        bad.append("current_access is read_write (a write path exists in the source)")
    if rec.get("live_proof_status") != "documented_not_live_proven":
        bad.append("live_proof_status is documented_not_live_proven (never live-proven)")
    if rec.get("recovery_implementation_status") != "implemented_not_live_proven":
        bad.append("recovery is implemented_not_live_proven")
    if rec.get("implementation_status") != "implemented":
        bad.append("implementation_status is implemented")
    if rec.get("category") != "grid_charge":
        bad.append("category is grid_charge")
    if [r.get("address") for r in regs] != [230] or any(r.get("bits") is not None for r in regs):
        bad.append("exactly one whole-register claim, address 230")
    if (rec.get("modbus") or {}).get("register_width_words") != 1 or rec.get("multi_register_write") is not False:
        bad.append("one word, no multi-register write")
    if sorted((regs[0].get("shared_with") if regs else None) or []) != sorted(["grid_charge_current", "free_power_transaction"]):
        bad.append("shared_with is exactly the two other register 230 claimants")
    if rec.get("snapshot_required") is not True or rec.get("restoration_possible") != "yes_via_dedicated_persisted_snapshot":
        bad.append("a durable snapshot is required and restoration goes through it")
    if rec.get("exact_reread_verification_possible") is not True or not str(rec.get("verification_tolerance", "")).startswith("exact"):
        bad.append("exact reread, no tolerance")
    if (rec.get("safe_min"), rec.get("safe_max")) != (const("kFloorDefaultA"), const("kOriginalMaxA")):
        bad.append("safe_min / safe_max are the header's commissioning floor and original maximum")
    if (rec.get("limits") or {}).get("effective", {}).get("rule") != "operating_only" or "value" in ((rec.get("limits") or {}).get("hardware") or {}):
        bad.append("no hardware maximum is claimed (operating limit only)")
    if "ABSOLUTE HARDWARE MAXIMUM NOT ESTABLISHED" not in text_of((rec.get("limits") or {}).get("hardware") or {}):
        bad.append("the hardware maximum is stated as not established")
    if not all(w in t for w in ("NEVER FLASHED", "NEVER ARMED", "NOT LIVE-PROVEN", "NOT CLAIMED")):
        bad.append("the record states that it was never flashed, never armed and not live-proven, and what it does not claim")
    # Phase 3a (gcs1): the genuine suspend is stated as what it is (one word of the running slot's grid-charge source, registers 274 to 279, only inside a lease,
    # register 230 never written to 0, no live proof) and the live minimum is stated to stay 120 A
    if not all(w in t for w in ("gentle_charge_stop_source", "registers 274 to 279", "Register 230 is never written to 0", "GENUINE SUSPEND (offline only)",
                                "the live minimum stays 120 A", "a stop never outlives the lease", "is never written over")):
        bad.append("the record states the stop surface: one source word of the running slot, 274 to 279, register 230 never 0, a stop never outlives the lease")
    if "ecco_gentle_stop_state" not in t or "script.gentle_charge_stop_source" not in (rec.get("esphome_component") or []):
        bad.append("the record lists the stop state sensor and the stop writer")
    if not all(d in by_id for d in (rec.get("dependencies") or {}).get("capabilities") or []):
        bad.append("every dependency is a registry record")
    return bad


# ===========================================================================
print("[1] the record")
check("the registry carries exactly one record gentle_charge_transaction",
      [c["id"] for c in DATA["capabilities"]].count(RID) == 1 and bool(REC))
check("every required field of the schema (and every field the record documents) is filled", all(REC.get(k) not in (None, "", [], {}) for k in REQUIRED),
      str([k for k in REQUIRED if REC.get(k) in (None, "", [], {})]))
check("the record's own claims all hold (policy, access, evidence, recovery, register, sharing, bounds, non-claims)", not record_claims(REC, BY_ID),
      str(record_claims(REC, BY_ID)))
check("the registry validator accepts the registry", vcr.validate(REG_PATH) == [], str(vcr.validate(REG_PATH)[:3]))
check("the record sits between dump_to_grid_transaction and battery_soc",
      [c["id"] for c in DATA["capabilities"]][[c["id"] for c in DATA["capabilities"]].index("dump_to_grid_transaction") + 1:][:2] == [RID, "battery_soc"])

# ===========================================================================
print("")
print("[2] register 230")
claimants = sorted(c["id"] for c in DATA["capabilities"]
                   if any(r.get("address") == 230 for r in (c.get("modbus") or {}).get("registers") or []))
check("the claimants of register 230 are exactly the three declared ones", claimants == sorted(G.REGISTER_230_CLAIMANTS), str(claimants))


def shared(cid: str) -> set:
    return {s for r in BY_ID[cid]["modbus"]["registers"] if r["address"] == 230 for s in r.get("shared_with", [])}


check("each claimant declares the other two as shared_with on register 230 (mutual, the validator's rule)",
      all(shared(c) == set(G.REGISTER_230_CLAIMANTS) - {c} for c in G.REGISTER_230_CLAIMANTS),
      str({c: sorted(shared(c)) for c in G.REGISTER_230_CLAIMANTS}))
check("the three claims are the same whole 16-bit register (no bits on any of them)",
      all(r.get("bits") is None for c in G.REGISTER_230_CLAIMANTS for r in BY_ID[c]["modbus"]["registers"] if r["address"] == 230))
check("the grid-charge side keeps its own evidence: grid_charge_current and free_power_transaction are still live_proven_write",
      BY_ID["grid_charge_current"]["live_proof_status"] == BY_ID["free_power_transaction"]["live_proof_status"] == "live_proven_write")

# ===========================================================================
print("")
print("[3] bounds and constants: what the record states equals the header / firmware")
t = text_of(REC)
subst = dict(re.findall(r'^\s+(ecco_gentle_[a-z_]+):\s*"(\d+)"', FW, re.M))
check("the write-enable window is the firmware substitution ecco_gentle_arm_window_ms (60 s)",
      subst.get("ecco_gentle_arm_window_ms") == "60000" and "no more than 60 s earlier (ecco_gentle_arm_window_ms" in t)
check("original 120..185 A in 5 A steps (kOriginalMinA / kOriginalMaxA / kStepA)",
      (const("kOriginalMinA"), const("kOriginalMaxA"), const("kStepA")) == (120, 185, 5)
      and (REC["transaction_limit"]["original_value_accepted"]["min"], REC["transaction_limit"]["original_value_accepted"]["max"]) == (120, 185)
      and "120 to 185 A in 5 A steps" in t)
check("floor 120 A default (the live minimum) and 5 A hard floor (kFloorDefaultA / kHardFloorA, Phase 3a); nothing below 120 A is claimed validated",
      (const("kFloorDefaultA"), const("kHardFloorA")) == (120, 5) and "floor of 120 A" in t and "hard design floor in the firmware is 5 A" in t
      and "nothing below 120 A is validated on hardware" in t and "below 20 A is a trickle" in t)
check("ceiling 185 A operating limit (kOriginalMaxA), recorded as an ECCO limit, not an inverter maximum",
      REC["limits"]["operating"]["value"] == const("kOriginalMaxA") == 185 and "not an inverter maximum" in t)
check("slew 40 A, dwell 10 minutes, 8 ordinary + 3 forced changes, plan age 20 minutes, last hour, taper 2 points",
      (const("kSlewA"), const("kDwellS"), const("kMaxOrdinaryChanges"), const("kMaxForcedDecreases"), const("kPlanMaxAgeS"), const("kLastHourS"),
       const("kTaperPoints")) == (40, 600, 8, 3, 1200, 3600, 2)
      and all(p in t for p in ("at most 40 A per change", "at least 10 minutes between ordinary changes", "8 ordinary and 3 forced changes per lease",
                               "no older than 20 minutes", "last hour", "within 2 SOC points")))
# supply limit change (21 Dec 2026): kImportCeilingMaxW is the compile-time hard ENVELOPE (19000 W = the cap of the 100 A hard maximum), NOT the limit in force. The limit in force is derived from the persisted
# supply limit in amps (factory 63 A = 11000 W = kImportCeilingDefaultW); a plan above it is still refused, never clamped. The record's wording (an 11 kW limit) is the factory value; the registry text is B3's.
check("import limit 11 kW at the factory 63 A (the default operating ceiling kImportCeilingDefaultW), the envelope above it is a compile-time bound only, a plan above the limit in force is refused, never clamped",
      const("kImportCeilingDefaultW") == 11000 and const("kImportCeilingMaxW") == 19000 and "import limit of 11 kW" in t and "refused, never clamped" in t)
check("lease bound: plan window at most 5 h 40 min ahead plus a 10 minute hold (kMaxWindowAheadS / kHoldGraceS)",
      (const("kMaxWindowAheadS"), const("kHoldGraceS")) == (20400, 600) and "at most 5 h 40 min ahead" in t and "hold of at most 10 minutes" in t)
check("the original value is never exceeded (the executor only lowers and restores)",
      "never raise it above what the register held when the lease started" in t)

# ===========================================================================
print("")
print("[4] firmware: the listed entities, scripts and API action exist; the executor writes register 230 only")
names: dict[tuple, str] = {}
domain = None
for line in FW.splitlines():
    m = re.match(r"^([a-z_]+):\s*$", line)
    if m:
        domain = m.group(1)
    m = re.match(r'^\s+name:\s+"([^"]*gentle[^"]*)"', line, re.I)
    if m and domain in {"number", "switch", "binary_sensor", "text_sensor", "sensor", "button"}:
        slug = "ecco_clock_dongle_" + re.sub(r"[^a-z0-9]+", "_", m.group(1).lower()).strip("_")
        names[(domain, slug)] = m.group(1)
listed = {tuple(e.split(".", 1)) for e in REC.get("entity_ha_raw") or []}
check("entity_ha_raw is exactly the 31 Gentle entities of the firmware (domain and slugified name; Phase 3a adds ECCO Gentle Stop State and Gentle Charge Stop Needs Owner; integration part B adds Gentle Charge Latched Minimum, WP2 CCR-WP2-1)", listed == set(names) and len(names) == 31
      and ("text_sensor", "ecco_clock_dongle_ecco_gentle_stop_state") in names,
      f"missing {sorted(set(names) - listed)} extra {sorted(listed - set(names))}")
script_ids = set(re.findall(r"^  - id: (gentle_charge_[a-z_]+)\s*$", FW, re.M))
comp = [c for c in REC.get("esphome_component") or [] if c.startswith("script.")]
check("every listed script exists in the firmware and every gentle_charge script is listed",
      {c.split(".", 1)[1] for c in comp} == script_ids and len(script_ids) == 10 and "gentle_charge_stop_source" in script_ids,
      f"{sorted(script_ids ^ {c.split('.', 1)[1] for c in comp})}")
check("the API action gentle_charge_set_plan exists and is listed", re.search(r"^\s+- action: gentle_charge_set_plan\s*$", FW, re.M) is not None
      and "api.gentle_charge_set_plan" in (REC.get("esphome_component") or []))
res = aws.analyze()
writers = {p.name: p for p in res["paths"] if p.kind == "script" and p.writes}
gentle = {n: p for n, p in writers.items() if n.startswith("gentle_charge_")}
check("the analyzer finds exactly three Gentle writers: gentle_charge_apply and gentle_charge_restore write register 230 only; (Phase 3a) gentle_charge_stop_source writes the "
      "TOU source words 274..279 only and never register 230",
      sorted(gentle) == ["gentle_charge_apply", "gentle_charge_restore", "gentle_charge_stop_source"]
      and all(set(gentle[n].written_addresses) == {230} for n in ("gentle_charge_apply", "gentle_charge_restore"))
      and set(gentle["gentle_charge_stop_source"].written_addresses) == set(range(274, 280)),
      str({n: sorted(p.written_addresses) for n, p in gentle.items()}))
check("the analyzer is clean (no unknown extent, no unmodelled bus access), so that comparison means something",
      not res["unknown_extent_writes"] and not res["bus_access_findings"])
from ecco_core import authority as au  # noqa: E402
check("ecco_core's write authority for gentle_charge is register 230 plus (Phase 3a) the source words 274..279, and the stop writer is one of its three writing scripts",
      au.authority_for("gentle_charge").registers == frozenset({230}) | frozenset(range(274, 280))
      and au.authority_for("gentle_charge").scripts == frozenset({"gentle_charge_apply", "gentle_charge_restore", "gentle_charge_stop_source"}))

# ===========================================================================
print("")
print("[5] nothing else changed: the registry as of gcl1 differs by the new record and two shared_with lines")
base_text = G.pre_gcr1_capabilities(LIVE_AT_GCR1)
base = yaml.safe_load(base_text)
base_by = {c["id"]: c for c in base["capabilities"]}
check("the base registry has 165 records, the live one 166, and the base lacks the record",
      len(base["capabilities"]) == 165 and len(DATA["capabilities"]) == 166 and RID not in base_by)
changed = sorted(i for i in base_by if base_by[i] != BY_ID[i])
check("exactly grid_charge_current and free_power_transaction differ from the base", changed == ["free_power_transaction", "grid_charge_current"], str(changed))
for pid in changed:
    a, b = copy.deepcopy(base_by[pid]), copy.deepcopy(BY_ID[pid])
    for rec in (a, b):
        for r in rec["modbus"]["registers"]:
            if r["address"] == 230:
                r["shared_with"] = sorted(s for s in r["shared_with"] if s != RID)
    check(f"{pid}: the ONLY difference is the added shared_with entry (evidence, policy, bounds, text all identical)", a == b)
check("record order is preserved (the base order with the new record inserted)",
      [c["id"] for c in DATA["capabilities"] if c["id"] != RID] == [c["id"] for c in base["capabilities"]])
proof = lambda d: sorted((i, c.get("live_proof_status"), c.get("recovery_implementation_status"), c.get("write_policy"), c.get("current_access"))
                         for i, c in d.items() if i != RID)
check("no other record's live_proof_status, recovery status, write policy or access moved", proof(base_by) == proof(BY_ID))
check("the live-proven lists are unchanged by the new record (it is in none of them)",
      RID not in [i for i, c in BY_ID.items() if c.get("live_proof_status") == "live_proven_write"]
      and RID not in [i for i, c in BY_ID.items() if c.get("recovery_implementation_status") == "live_proven"])

# ===========================================================================
print("")
print("[6] the scope: gcr1's exact edits, the chain entry and its fingerprint")
check("the reverter reproduces the registry as of gcl1 byte for byte (BASE_SHA = the pub0 checkpoint); the live file is NEW_SHA",
      G.sha(base_text) == G.BASE_SHA == sc.CHAIN.checkpoint(sc.CAPABILITIES, "gcl1") == sc.PUB0.checkpoints[sc.CAPABILITIES]
      and G.sha(LIVE_AT_GCR1) == G.NEW_SHA)
check("applying the edits to the base gives the registry as of gcr1 exactly (round trip)", G.add_gcr1_capabilities(base_text) == LIVE_AT_GCR1)
check("every edit's before is unique in the base and its after unique in the registry as of gcr1",
      all(base_text.count(e.before) == 1 and LIVE_AT_GCR1.count(e.after) == 1 for e in G.EDITS) and len(G.EDITS) == 3)
check("the new record text is the third edit and is ASCII only, with no private literal marker and no reserved token",
      all(ord(ch) < 128 for e in G.EDITS for ch in e.after) and not sc.BANNED.search(G.EDITS[2].after))
for what, bad_text in (("an altered after-line", LIVE_AT_GCR1.replace("      - gentle_charge_transaction\n    - address: 232", "      - gentle_charge_transactionX\n    - address: 232", 1)),
                       ("the record twice", LIVE_AT_GCR1.replace("- id: battery_soc\n", G.EDITS[2].after.split("\n", 1)[1] + "- id: battery_soc\n", 1)),
                       ("a base file (nothing to undo)", base_text)):
    try:
        G.pre_gcr1_capabilities(bad_text)
        check(f"negative control: the reverter refuses {what}", False, "it applied")
    except AssertionError:
        check(f"negative control: the reverter refuses {what}", True)
E = sc.CHAIN.entry("gcr1")
post = _pex.post_export()   # PEX: the post-export entries
POST_IDS = [e.id for e in post]
check("gcr1 is a post-export entry AFTER gcl1 (an entry merged in between, such as gha1, is allowed: the second of two sibling entries is re-sealed) and edits exactly the registry (no firmware, header, state machine or manifest)",
      "gcl1" in POST_IDS and "gcr1" in POST_IDS and POST_IDS.index("gcr1") > POST_IDS.index("gcl1") and set(E.reverts) == {sc.CAPABILITIES} and not E.frozen_reverts
      and E.checkpoints == {sc.CAPABILITIES: G.NEW_SHA} and E.reverts[sc.CAPABILITIES] is G.pre_gcr1_capabilities)
check("gcr1 declares no counted delta, op path, include, substitution, tag or banned token (it edits no firmware)",
      not E.deltas and not E.op_paths_changed and not E.includes_added and not E.subst_added and not E.subst_changed and not E.subst_removed
      and not E.tags_declared and not E.tags_promoted and not E.banned_fw_added and not E.banned_files and not E.fbh_includers)
check("gcr1's added files are its scope module and this suite, and both exist",
      E.added_files == G.ADDED_FILES and all((ROOT / f).is_file() for f in E.added_files))
_CHAIN_IDS = sc.CHAIN.ids()
_PREV = sc.CHAIN.entries[_CHAIN_IDS.index("gcr1") - 1]   # the entry just before gcr1 in the chain (gcl1, or an entry merged after it)
check("the fingerprint is the sha256 of the canonical record, hash-linked to the entry just before it in the chain (gcl1 or a later sibling)", _pex.fingerprint(E) == E.fingerprint   # PEX: hash link
      and _pex.record(E)["parent"] == _PREV.fingerprint and _PREV.id in POST_IDS[POST_IDS.index("gcl1"):POST_IDS.index("gcr1")])
check("the chain's as_of undoes gcr1 exactly: the registry as of gcl1 is the base, and as of pub0 it is the pub0 export state",
      sc.CHAIN.as_of(sc.CAPABILITIES, "gcl1", LIVE) == base_text
      and _pex.as_of_pub0(sc.CAPABILITIES, LIVE) == G.pre_gcr1_capabilities(LIVE_AT_GCR1))   # PEX: the registry as of pub0
rows = _pex.report()   # PEX: every post-export entry, including gcr1
# gcs1 (Phase 3a): the same record edited AFTER gcr1, in exact hunks held by _gcs1_scope.CAP_EDITS; gcr1 is not resealed, the chain looks back through gcs1's reverter
check("gcs1: the exact reverter reproduces the registry as of gcr1 and its inverse regenerates the live registry byte for byte (BASE_CAP_SHA == gcr1's NEW_SHA; NEW_CAP_SHA == the live file)",
      G3.pre_gcs1_capabilities(LIVE_AT_GCS1) == LIVE_AT_GCR1 and G3.sha(LIVE_AT_GCR1) == G3.BASE_CAP_SHA == G.NEW_SHA
      and G3.add_gcs1_capabilities(LIVE_AT_GCR1) == LIVE_AT_GCS1 and G3.sha(LIVE_AT_GCS1) == G3.NEW_CAP_SHA == sc.CHAIN.entry("gcs1").checkpoints[sc.CAPABILITIES])
check("gcs1's capability edits are ASCII only, hold no reserved token and are eight exact hunks of the one record gentle_charge_transaction",
      len(G3.CAP_EDITS) == 8 and all(ord(ch) < 128 for e in G3.CAP_EDITS for ch in e.after) and not any(sc.BANNED.search(e.after) for e in G3.CAP_EDITS)
      and all(LIVE_AT_GCR1.count(e.before) == 1 and LIVE_AT_GCS1.count(e.after) == 1 for e in G3.CAP_EDITS))
try:
    G3.pre_gcs1_capabilities(LIVE_AT_GCR1)
    check("negative control: the gcs1 reverter refuses a registry that does not carry its edits", False, "it applied")
except AssertionError:
    check("negative control: the gcs1 reverter refuses a registry that does not carry its edits", True)
check("the whole post-export report passes (every entry, including gcr1)", all(ok for _n, ok, _d in rows) and any("gcr1" in n for n, _o, _d in rows),
      str([n for n, ok, _d in rows if not ok][:3]))
one = [n for n, ok, _d in rows if n.startswith("gcr1:")]
check("gcr1 has its own report rows (checkpoints, undo, fingerprint)", len(one) >= 6, str(len(one)))
# the entry gcr1 swapped in place (an entry merged after gcr1, such as gac1, stays where it is: its parent link then no longer matches either)
forged = sc.Chain(sc.ENTRIES + sc.EXPORT_ENTRIES + tuple((sc.replace_fingerprint(E, "f" * 64) if hasattr(sc, "replace_fingerprint")
                  else __import__("dataclasses").replace(E, fingerprint="f" * 64)) if e.id == "gcr1" else e for e in post))
check("negative control: a forged fingerprint fails the report", not all(ok for _n, ok, _d in _pex.report(forged)))   # PEX: report on a forged chain
tampered = sc.Chain(sc.ENTRIES + sc.EXPORT_ENTRIES + tuple(__import__("dataclasses").replace(E, checkpoints={sc.CAPABILITIES: "0" * 64}) if e.id == "gcr1" else e for e in post))
check("negative control: a wrong checkpoint fails the report", not all(ok for _n, ok, _d in _pex.report(tampered)))   # PEX: report on a tampered chain

# ===========================================================================
print("")
print("[7] mutants: a record that claims more than it may is caught")


def mutate(fn) -> dict:
    r = copy.deepcopy(REC)
    fn(r)
    return r


MUTANTS = {
    "claims live proof": lambda r: r.update(live_proof_status="live_proven_write"),
    "claims live-proven recovery": lambda r: r.update(recovery_implementation_status="live_proven"),
    "claims a read-only access": lambda r: r.update(current_access="read_only"),
    "is classed W1": lambda r: r.update(write_policy="W1"),
    "is classed W3": lambda r: r.update(write_policy="W3"),
    "claims a second register": lambda r: r["modbus"]["registers"].append({"address": 210}),
    "claims bits of 230": lambda r: r["modbus"]["registers"][0].update(bits="0-3"),
    "drops a sharing partner": lambda r: r["modbus"]["registers"][0].update(shared_with=["grid_charge_current"]),
    "claims a multi-register write": lambda r: r.update(multi_register_write=True),
    "lowers the floor to 60 A": lambda r: r.update(safe_min=60),
    "claims the suspend is live-proven": lambda r: r.update(description=r["description"].replace("GENUINE SUSPEND (offline only)", "GENUINE SUSPEND (live-proven)")),
    "claims register 230 is written to 0": lambda r: r.update(description=r["description"].replace("Register 230 is never written to 0", "Register 230 is written to 0")),
    "drops the stop writer from the component list": lambda r: r.update(esphome_component=[c for c in r["esphome_component"] if c != "script.gentle_charge_stop_source"]),
    "forgets that a stop never outlives the lease": lambda r: r.update(description=r["description"].replace("a stop never outlives", "a stop may outlive")),
    "raises the ceiling to 200 A": lambda r: r.update(safe_max=200),
    "claims a hardware maximum": lambda r: r["limits"]["hardware"].update(value=185),
    "needs no snapshot": lambda r: r.update(snapshot_required=False),
    "drops the exact reread": lambda r: r.update(verification_tolerance="within 5 A"),
    "forgets it was never flashed": lambda r: r.update(description=r["description"].replace("NEVER FLASHED", "flashed")),
    "forgets the non-claims": lambda r: r.update(notes=r["notes"].replace("NOT CLAIMED", "claimed")),
    "depends on a record that does not exist": lambda r: r["dependencies"]["capabilities"].append("no_such_record"),
}
for name, fn in MUTANTS.items():
    check(f"mutant killed: a record that {name}", bool(record_claims(mutate(fn), BY_ID)))

# ===========================================================================
print("")
print("[8] the registry validator rejects the same overclaims")


def validate_mutated(fn) -> list[str]:
    d = copy.deepcopy(DATA)
    for c in d["capabilities"]:
        if c["id"] == RID:
            fn(c)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "inverter_capabilities.yaml"
        p.write_text(yaml.safe_dump(d, sort_keys=False, width=1000), encoding="utf-8")
        return vcr.validate(p)


VALIDATOR_MUTANTS = {
    "is W3 and read_write without live proof": lambda r: r.update(write_policy="W3"),
    "is read_write with unknown evidence": lambda r: r.update(live_proof_status="unknown"),
    "is W2 but read_only": lambda r: r.update(current_access="read_only"),
    "needs a snapshot but claims none is required": lambda r: r.update(recovery_implementation_status="not_required"),
    "has no write_policy_reason": lambda r: r.pop("write_policy_reason"),
    "has no machine-checkable bound": lambda r: (r.pop("safe_min"), r.pop("safe_max")),
    "drops its sharing partner": lambda r: r["modbus"]["registers"][0].update(shared_with=["grid_charge_current"]),
    "shares with itself": lambda r: r["modbus"]["registers"][0].update(shared_with=["grid_charge_current", "free_power_transaction", RID]),
    "names an unknown dependency": lambda r: r["dependencies"]["capabilities"].append("no_such_record"),
}
check("the unmodified registry validates (control for the mutants below)", validate_mutated(lambda r: None) == [])
for name, fn in VALIDATOR_MUTANTS.items():
    errs = validate_mutated(fn)
    check(f"validator rejects a record that {name}", bool(errs), "no error")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED ({PASSES} passed):")
    for n in FAILURES:
        print(f"  - {n}")
    sys.exit(1)
print(f"All Gentle capability record checks PASSED ({PASSES}).")
print("")
print("This proves what the registry RECORD says and that every number in it matches the Gentle header, the firmware source and the write-surface")
print("analyzer. It is not hardware evidence: the executor has never been flashed or armed, and the record says so.")
