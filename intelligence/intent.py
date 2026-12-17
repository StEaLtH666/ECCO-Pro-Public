"""The intent layer (WP6, contract ids HA-120..HA-124): what Intelligence wants for tonight, as five small display and advice entities.

Intelligence NEVER writes a register and the dongle never plans (architecture 7.1). The intent layer is the hand-over between them:
a small set of Home Assistant entities that SAY what the plan wants (tonight's Gentle target and latest finish, a Dump window and
power, the PV forecast dampening in use). Nothing here is applied. The owner's acceptance (HA-103..HA-105) and the effective target
(HA-107) belong to WP5, which reads these entities by name (contract OP-17); the plan hand-over reads only HA-107.

THE ENTITIES (contract section 11, owner WP6)
  HA-120 sensor.ecco_intent_tonight_target_soc     percent 0..100, or unavailable. Advice only.
  HA-121 sensor.ecco_intent_tonight_latest_finish  timestamp: the window end minus the aim buffer (display).
  HA-122 sensor.ecco_intent_tonight_status         VALID | STALE | BLOCKED | NO_ADVICE | STARTING; the validity of HA-120.
  HA-123 sensor.ecco_intent_dump_window            NONE | "start;end;power_w" (display; Dump stays owner-initiated or scheduled).
  HA-124 sensor.ecco_intent_pv_dampening           factor 0.00..1.00 in use, or unavailable.
  (internal) sensor.ecco_intent_core               the one place the arithmetic is rendered; the five above read its `v` attribute.

THIS MODULE is the pure REFERENCE of that arithmetic (no I/O, no clock read: `now` is an argument, no Home Assistant import). The
Home Assistant package home-assistant/packages/ecco_intent.yaml renders the same arithmetic in Jinja; a differential test
(home-assistant/tests/test_ecco_intent_package.py) renders the package and compares every output with this reference over a grid of
scenarios, so the two cannot drift apart. The reference is also what the offline replay (intelligence/tools/intent_replay.py) runs
over recorded days.

RULES (all of them fail closed; an unknown token or a missing reading is never a number):
  * A target is numeric only when it is VALID. LIVE: the charge-target item is OK, its own validity (valid_until) has not passed and
    it was generated no more than CLOCK_AHEAD_S in the future. LAST_GOOD: Intelligence's status is exactly STALE (the next cycle is
    overdue, not paused, not failed its self-test) and the status entity's last_good values carry a charge target generated no more
    than INTENT_MAX_AGE_S (3600 s, the hourly slot cadence) ago. Older than that, the intent is STALE and WP5 falls back to the
    configured target (HA-107 basis INTENT_INVALID_FALLBACK). A BLOCKED, NO_ADVICE or INSUFFICIENT_DATA result never falls back to an
    older number: the null rule's last_good exists only under STALE, PAUSED, STARTING and SELF_TEST_FAILED, and only STALE is used.
  * Prepare for power cut (the owner's running override) raises the intent to 100 percent whatever Intelligence says (architecture
    7.3). It is the owner's own raised reserve made visible, not an Intelligence claim: basis POWER_CUT_PREPARE.
  * The target never goes below the effective reserve (sensor.ecco_plan_effective_reserve: the owner's reserve, raised only by
    Prepare for power cut) and never above 100. When the reserve is unreadable the target is shown without the clamp and
    `reserve_used` says unknown; HA-107 clamps again in WP5.
  * Forecast dampening is NOT applied twice. The advisor's PV credit already uses the corrected forecast (PvModel.ratio, a trailing
    median of actual / forecast per source, over the source's own auto-dampened Solcast figures). HA-124 shows that ratio, capped at
    1.00 (the intent layer only ever dampens, never boosts) so the owner can see how far the forecast is being pulled down.

EXTENSION POINTS (post-v1; NOTHING of them is built, contract ids are frozen, ledger rows F-25, F-35 and the owner's Gentle Discharging
and daytime Gentle requirements stay open): (1) a discharge window beside the Dump window would be one more entity read from the same
advisory envelope and one more branch in `compute_core` after the Dump block, with its own `basis` token; (2) daytime Gentle (with PV)
would add a target and a window the same way and would need the dongle-side proof of its own before any intent is shown; (3) AUTONOMOUS
authority is not an intent: the intent entities say what the plan wants and the owner's acceptance (WP5, HA-103..HA-105) is the only
road from a wish to an effective target. None of these may write a register: Intelligence advises, the dongle enforces.

Evidence: CODE-DERIVED from intelligence/advisory_contract.py (entity ids, null rule, last_good), intelligence/pv.py (ratio),
intelligence/charge_target.py (the advice fields), home-assistant/packages/ecco_plan_helpers.yaml (held_by, effective reserve).
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Mapping

INTENT_VERSION = "ecco-intent/1"

# --- frozen constants -------------------------------------------------------------------------------------------------------------
INTENT_MAX_AGE_S = 3600          # contract 4.6 (owner WP6): a stale intent falls back to the configured target
CLOCK_AHEAD_S = 120              # a generated_at further ahead of Home Assistant's clock is a clock fault (the watchdog's own bound)
DUMP_POWER_DEFAULT_W = 3000      # the only hardware-proven Dump level (ecco_dump_limits.yaml); used when the proven-level helper is unreadable
DUMP_POWER_STEP_W = 100
DUMP_POWER_MIN_W = 100
DUMP_POWER_MAX_W = 8000          # the Dump feature's own ceiling (architecture 2; contract 4.6 lists it only through the Dump limits)
AIM_BUFFER_MAX_MIN = 120         # the Gentle aim buffer helper's own range (ecco_gentle_charge.yaml)
TEXT_MAX = 200                   # contract 1.4: ASCII, at most 200 characters

# --- entity ids (the intent outputs, then everything read) ------------------------------------------------------------------------
OUT = {
    "core": "sensor.ecco_intent_core",
    "target": "sensor.ecco_intent_tonight_target_soc",
    "finish": "sensor.ecco_intent_tonight_latest_finish",
    "status": "sensor.ecco_intent_tonight_status",
    "dump": "sensor.ecco_intent_dump_window",
    "pv": "sensor.ecco_intent_pv_dampening",
}
# Intelligence's own advisory entities (contract ecco-intel-entities/1, intelligence/advisory_contract.ENTITY_IDS); they are written as
# one literal each here because this module is the reference of a consumer, and a test pins them against advisory_contract
IN_STATUS = "sensor.ecco_intel_status"
IN_CHARGE = "sensor.ecco_intel_charge_target"
IN_EVENT = "sensor.ecco_intel_export_event"
IN_PV = "sensor.ecco_intel_pv_tomorrow"
IN_HOLD = "sensor.ecco_plan_export_hold"
IN_RESERVE = "sensor.ecco_plan_effective_reserve"
IN_WINDOW_END = "sensor.ecco_gentle_window_end"          # HA-102 (WP5)
IN_AIM_BUFFER = "input_number.ecco_gentle_aim_buffer"
IN_DUMP_PROVEN = "input_number.ecco_dump_supervised_proven_w"
READS = (IN_STATUS, IN_CHARGE, IN_EVENT, IN_PV, IN_HOLD, IN_RESERVE, IN_WINDOW_END, IN_AIM_BUFFER, IN_DUMP_PROVEN)

# --- tokens -----------------------------------------------------------------------------------------------------------------------
VALID, STALE, BLOCKED, NO_ADVICE, STARTING = "VALID", "STALE", "BLOCKED", "NO_ADVICE", "STARTING"
STATUS_TOKENS = (VALID, STALE, BLOCKED, NO_ADVICE, STARTING)
BASIS_LIVE, BASIS_LAST_GOOD, BASIS_POWER_CUT = "INTELLIGENCE_LIVE", "INTELLIGENCE_LAST_GOOD", "POWER_CUT_PREPARE"
# the system statuses of sensor.ecco_intel_status in which an envelope was computed (items may be numeric)
COMPUTED = ("OK", "NO_ADVICE", "BLOCKED", "INSUFFICIENT_DATA")
UNREADABLE = ("unknown", "unavailable", "none", "")

_ISO = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})")


# --- readings ---------------------------------------------------------------------------------------------------------------------

def num(x: Any) -> float | None:
    """A finite number from a state text or a number; a bool, NaN, an infinity or any text that is not a plain number is None."""
    if isinstance(x, bool) or x is None:
        return None
    try:
        v = float(x)         # the same conversion as the Jinja float filter the package uses: text or number, NaN and infinity refused
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def ts(x: Any) -> int | None:
    """Whole epoch seconds of an ISO 8601 text WITH an offset (Z or +hh:mm); anything else (no offset, no text) is None."""
    if not isinstance(x, str) or not _ISO.fullmatch(x):
        return None
    try:
        return int(datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def _iso_utc(t: float) -> str:
    return datetime.fromtimestamp(int(t), tz=timezone.utc).isoformat()


def _state(views: Mapping[str, Mapping], eid: str) -> Any:
    v = views.get(eid)
    return None if not isinstance(v, Mapping) else v.get("state")


def _attrs(views: Mapping[str, Mapping], eid: str) -> Mapping:
    v = views.get(eid)
    a = None if not isinstance(v, Mapping) else v.get("attributes")
    return a if isinstance(a, Mapping) else {}


def _text(x: Any) -> str:
    return "" if x is None else str(x)


def readable(x: Any) -> bool:
    return x is not None and _text(x).strip().lower() not in UNREADABLE


def _held_by(views: Mapping[str, Mapping]) -> list[str]:
    """The kinds of the running owner overrides, from the export-hold sensor's `held_by` (a comma list), only while it reads held."""
    if _text(_state(views, IN_HOLD)).strip().lower() != "held":
        return []
    raw = _attrs(views, IN_HOLD).get("held_by")
    if isinstance(raw, (list, tuple)):
        parts = [str(p) for p in raw]
    else:
        parts = _text(raw).split(",")
    return [p.strip() for p in parts if p.strip()]


def _item_ok(views: Mapping[str, Mapping], eid: str, now: float) -> tuple[bool, float | None, float | None]:
    """(usable, generated_at, valid_until) of an advisory item: status OK, a computed system status, validity not passed, generated_at
    not in the future beyond CLOCK_AHEAD_S."""
    a = _attrs(views, eid)
    gen, vu = ts(a.get("generated_at")), ts(a.get("valid_until"))
    ok = (_text(_state(views, IN_STATUS)).strip() in COMPUTED and a.get("status") == "OK" and gen is not None and vu is not None
          and now <= vu and gen - now <= CLOCK_AHEAD_S)
    return ok, gen, vu


def _ascii(s: str) -> str:
    return s.encode("ascii", "replace").decode("ascii").replace("?", " ")[:TEXT_MAX]


def _round(x: float, nd: int) -> float:
    return round(x, nd)          # Python's round and Jinja's round filter (method common) are the same function


# --- the computation --------------------------------------------------------------------------------------------------------------

def compute_core(views: Mapping[str, Mapping], now: float) -> dict:
    """The one dict `v` of the core entity. `views` maps entity id to {"state": ..., "attributes": {...}} as Home Assistant shows
    them; `now` is the epoch second of the evaluation. Epochs in the result are whole seconds (contract OP-24). Pure and total: it
    never raises for any content of `views`."""
    sys_status = _text(_state(views, IN_STATUS)).strip()
    ct = _attrs(views, IN_CHARGE)
    held = _held_by(views)
    power_cut = "prepare_power_cut" in held

    # ---- the Intelligence target, LIVE or LAST_GOOD -------------------------------------------------------------------------------
    value, basis, gen = None, None, None
    live_ok, g, _vu = _item_ok(views, IN_CHARGE, now)
    cv = num(_state(views, IN_CHARGE))
    if live_ok and cv is not None and 0.0 <= cv <= 100.0:
        value, basis, gen = cv, BASIS_LIVE, g
    elif sys_status == "STALE":
        lg = _attrs(views, IN_STATUS).get("last_good")
        if isinstance(lg, Mapping):
            lg_gen = ts(lg.get("generated_at"))
            vals = lg.get("values")
            lv = num(vals.get("charge_target")) if isinstance(vals, Mapping) else None
            if lg_gen is not None and lv is not None and 0.0 <= lv <= 100.0 and lg_gen - now <= CLOCK_AHEAD_S \
                    and (now - lg_gen) <= INTENT_MAX_AGE_S:
                value, basis, gen = lv, BASIS_LAST_GOOD, lg_gen
    if basis == BASIS_LIVE and (now - gen) > INTENT_MAX_AGE_S:          # a live item can never outlive the intent's own bound
        value, basis, gen = None, None, None

    # ---- the status token (validity of HA-120) ------------------------------------------------------------------------------------
    if power_cut or value is not None:
        status = VALID
    elif sys_status == "STARTING":
        status = STARTING
    elif sys_status in COMPUTED:
        item = _text(ct.get("status"))
        if item == "BLOCKED" or (sys_status == "BLOCKED" and item != "OK"):
            status = BLOCKED
        elif item in ("NO_ADVICE", "INSUFFICIENT_DATA") or sys_status in ("NO_ADVICE", "INSUFFICIENT_DATA"):
            status = NO_ADVICE
        else:
            status = STALE        # computed but expired or unreadable: fail closed
    else:
        status = STALE            # PAUSED, SELF_TEST_FAILED, STALE past the intent bound, unknown, unavailable, any unknown token

    # ---- reserve and clamp --------------------------------------------------------------------------------------------------------
    rs = num(_state(views, IN_RESERVE))
    reserve = rs if (rs is not None and 0.0 <= rs <= 100.0) else None
    target, clamped, out_basis = None, False, basis
    if power_cut:
        target, out_basis = 100.0, BASIS_POWER_CUT
    elif value is not None:
        target = value
    if target is not None:
        if reserve is not None and target < reserve:
            target, clamped = reserve, True
        target = _round(min(100.0, max(0.0, target)), 1)

    adv = ct.get("advice") if isinstance(ct.get("advice"), Mapping) else {}
    binding = _text(adv.get("binding_constraint")) if basis == BASIS_LIVE else ""

    # ---- latest finish: the window end minus the aim buffer ---------------------------------------------------------------------
    we_cfg = ts(_state(views, IN_WINDOW_END))
    we_int = None
    w = adv.get("window") if basis == BASIS_LIVE else None
    if isinstance(w, (list, tuple)) and len(w) == 2:
        we_int = ts(w[1])
    window_end, w_basis = (we_cfg, "CONFIGURED_WINDOW") if we_cfg is not None else (we_int, "INTELLIGENCE_WINDOW")
    bf = num(_state(views, IN_AIM_BUFFER))
    bf = bf if (bf is not None and 0.0 <= bf <= AIM_BUFFER_MAX_MIN) else None
    finish = None if (window_end is None or bf is None) else int(window_end - bf * 60.0)

    # ---- Dump window and power (display only) ------------------------------------------------------------------------------------
    # unavailable only when Intelligence's status itself cannot be read (unknown is never "no window"); otherwise NONE or a window.
    # The energy-only Dump advice (sensor.ecco_intel_dump_to_grid) carries no window: it is not turned into one here, said not guessed.
    dump = {"available": readable(sys_status), "state": "NONE", "basis": "NO_EVENT", "energy_kwh": None, "power_w": None,
            "power_cap_w": None}
    ev_ok, _eg, _ev = _item_ok(views, IN_EVENT, now)
    eadv = _attrs(views, IN_EVENT).get("advice")
    eadv = eadv if isinstance(eadv, Mapping) else {}
    event = eadv.get("event") if isinstance(eadv.get("event"), Mapping) else {}
    es, ee = ts(event.get("start")), ts(event.get("end"))
    export_kwh = num(eadv.get("export_kwh"))
    if ev_ok and eadv.get("export_advised") is True and export_kwh is not None and export_kwh > 0.0 \
            and es is not None and ee is not None and ee > es and ee > now:
        proven = num(_state(views, IN_DUMP_PROVEN))
        cap = proven if (proven is not None and DUMP_POWER_DEFAULT_W <= proven <= DUMP_POWER_MAX_W) else float(DUMP_POWER_DEFAULT_W)
        hours = (ee - max(es, now)) / 3600.0
        kw = num(eadv.get("export_kw_avg"))
        want_w = (kw * 1000.0) if (kw is not None and kw > 0.0) else (export_kwh * 1000.0 / hours)
        power = min(cap, math.ceil(want_w / DUMP_POWER_STEP_W - 1e-9) * float(DUMP_POWER_STEP_W))
        power = max(float(DUMP_POWER_MIN_W), power)
        dump.update(state=f"{_iso_utc(es)};{_iso_utc(ee)};{int(power)}", basis="SAVING_SESSION", energy_kwh=export_kwh,
                    power_w=int(power), power_cap_w=int(cap))

    # ---- PV dampening factor ------------------------------------------------------------------------------------------------------
    pv_ok, _pg, _pv = _item_ok(views, IN_PV, now)
    padv = _attrs(views, IN_PV).get("advice")
    padv = padv if isinstance(padv, Mapping) else {}
    ratio = num(padv.get("ratio"))
    if pv_ok and ratio is not None and ratio >= 0.0:
        pv = {"available": True, "state": _round(min(1.0, max(0.0, ratio)), 2),
              "basis": "NO_DAMPENING_NEEDED" if ratio >= 1.0 else "FORECAST_CORRECTION_IN_USE",
              "ratio": _round(ratio, 3), "source": _text(padv.get("source")), "n_pairs": int(num(padv.get("n_pairs")) or 0),
              "label": _text(padv.get("label"))}
    else:
        pv = {"available": False, "state": None, "basis": "NO_CURRENT_FORECAST", "ratio": None, "source": "", "n_pairs": 0,
              "label": ""}

    return {
        "version": INTENT_VERSION, "status": status, "target": target, "basis": out_basis, "clamped": clamped,
        "reserve_used": "unknown" if reserve is None else int(_round(reserve, 0)),
        "gen": gen, "valid_until": None if gen is None else gen + INTENT_MAX_AGE_S,
        "intel_status": sys_status if sys_status else "unknown", "binding": binding, "override": ",".join(held),
        "finish": finish, "finish_basis": w_basis, "window_end": window_end, "aim_buffer_min": None if bf is None else int(bf),
        "dump": dump, "pv": pv,
    }


def _summary(v: Mapping) -> str:
    s = f"Intelligence suggests {v['target']:g} % tonight (reserve {v['reserve_used']}, {v['basis']})"
    if v["finish"] is not None:
        s += " by " + _iso_utc(v["finish"])[11:16] + " UTC"
    return s


def compute_entities(views: Mapping[str, Mapping], now: float) -> dict[str, dict]:
    """The five entities as {entity_id: {"state": value or None (unavailable), "attributes": {...} or None}}, derived from the core."""
    v = compute_core(views, now)
    out: dict[str, dict] = {}
    out[OUT["status"]] = {"state": v["status"], "attributes": {
        "basis": v["basis"] or "", "intel_status": v["intel_status"], "override": v["override"],
        "generated_at": None if v["gen"] is None else _iso_utc(v["gen"])}}
    tgt = v["target"]
    out[OUT["target"]] = {"state": tgt, "attributes": None if tgt is None else {
        "basis": v["basis"], "valid_until": v["valid_until"], "reserve_used": v["reserve_used"], "clamped": v["clamped"],
        "binding": v["binding"], "override": v["override"], "summary": _ascii(_summary(v))}}
    out[OUT["finish"]] = {"state": None if v["finish"] is None else _iso_utc(v["finish"]),
                          "attributes": None if v["finish"] is None else {
                              "window_end": _iso_utc(v["window_end"]), "aim_buffer_min": v["aim_buffer_min"],
                              "basis": v["finish_basis"], "intent_status": v["status"]}}
    d = v["dump"]
    dattrs = {"basis": d["basis"], "energy_kwh": d["energy_kwh"], "power_w": d["power_w"], "power_cap_w": d["power_cap_w"]}
    out[OUT["dump"]] = {"state": d["state"] if d["available"] else None, "attributes": dattrs if d["available"] else None}
    p = v["pv"]
    out[OUT["pv"]] = {"state": p["state"], "attributes": None if not p["available"] else {
        "basis": p["basis"], "ratio": p["ratio"], "source": p["source"], "n_pairs": p["n_pairs"], "label": p["label"]}}
    return out
