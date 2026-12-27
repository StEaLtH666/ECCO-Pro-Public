"""suite_alerts: ALERT CLASSIFICATION AND DELIVERY on the real engine (lane H2, item 3).

Every alert condition of the integrated alert package is driven through the simulated dongle's entities (or a flag-level lever where the dongle entity has
side effects), and what Home Assistant really did is read back: the ecco_alert event (key, level, event, text, producer, drill, source), the latch family,
the notify capture (channel, priority, payload class, ACK action, wording), the persistent notice, the near misses that must raise nothing, the CLEAR that
dismisses the notice but leaves the latch. Then the raise script itself (valid and invalid calls), the owner's reset, the escalation timings, the drill, the
one-loop rule, the runner webhook and dead-man, the start-up resync and the 10-minute and 5-minute timers.

ORACLE: the offline suite home-assistant/tests/test_ecco_alert_path.py (its section numbers are quoted) and the approved wording tables of alertlib.APPROVED.
Evidence class of every result: SIMULATED. Sections can be selected with  --only cat,cat2,raise,reset,esc,drill,keeps,webhook,deadman,resync,long,import,outcome,d10,fpdl,dlost (fpdl and dlost, 26 Dec 2026: the two lease-lost alarms through one shared body, about 9 minutes each; outcome, 25 Dec 2026, HF-4-R2: the session-outcome restore-owed sensor on the real core, about 14 minutes).
"""
from __future__ import annotations

import time
from datetime import timedelta

from .alertlib import APPROVED, DECISION, EVENT_KEYS, LATCHES, make_ctx, push_class, text_problems
from .lab import SLUG, Lab, dz

NAME = "alerts"
BUILD = {"clock": "2026-12-15T02:10:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["cat", "cat2", "raise", "reset", "esc", "drill", "keeps", "webhook", "deadman", "resync", "long", "import", "outcome", "d10", "fpdl"]

REQ, F4S, F4R = dz("binary_sensor", "ecco_recovery_required"), dz("sensor", "ecco_f4_state"), dz("sensor", "ecco_f4_last_reason")
RST, RRS, RHB = dz("sensor", "ecco_recovery_state"), dz("sensor", "ecco_recovery_reason"), dz("sensor", "ecco_recovery_held_back")
FAULT, SUP, ARM = dz("binary_sensor", "ecco_recovery_unresolved_fault"), dz("sensor", "ecco_supervision_state"), dz("binary_sensor", "ecco_deadman_armed")
TRUST, LINK, BT = dz("binary_sensor", "ecco_import_data_trusted"), dz("binary_sensor", "ecco_inverter_link_ok"), dz("binary_sensor", "ecco_baseline_tick_overdue")
CNT = dz("sensor", "ecco_counter_unexplained_changes")
BAT = dz("sensor", "ecco_battery_output_power")
GEN_ACT = dz("binary_sensor", "gentle_charge_active")
DGA, DGO, DGS = dz("binary_sensor", "dump_to_grid_active"), dz("binary_sensor", "dump_to_grid_operation_in_progress"), dz("binary_sensor", "dump_to_grid_snapshot_valid")
DGE, TEL = dz("sensor", "dump_to_grid_ends_at"), dz("binary_sensor", "telemetry_online")


def _raw(*pairs):
    def f(lab: Lab):
        for e, v in pairs:
            lab.set_raw(e, v)
    return f


def _dump_late(minutes):
    """A Dump to Grid lease that reads on, `minutes` after the planned end the dongle publishes (a local time; the engine's own clock is read, so the zone is the engine's)."""
    def f(lab: Lab):
        lab.set_raw(DGO, "off")
        lab.set_raw(DGS, "off")
        lab.set_raw(DGE, lab.tpl("{{ (now() - timedelta(minutes=%d)).strftime('%%Y-%%m-%%d %%H:%%M:%%S') }}" % minutes))
        lab.set_raw(DGA, "on")
    return f


def _eng(**flags):
    def f(lab: Lab):
        lab.engine(**flags)
    return f


# key, drive, near misses, clear, wait (s) for the raise, text variables, a pre-set (values that feed the text, written first)
CASES = [
    dict(id="f4_fired", key="ALR_F4_FIRED", pre=_raw((F4R, "NONE")), drive=_raw((REQ, "on"), (F4R, "SUPERVISION_LOST"), (F4S, "PENDING")), vars={"reason": "SUPERVISION_LOST"},
         misses=[_raw((REQ, "on"), (F4R, "TARGET_REACHED"), (F4S, "PENDING")), _raw((REQ, "on"), (F4R, "WINDOW_END"), (F4S, "VERIFIED")), _raw((REQ, "on"), (F4S, "PENDING")),
                 _raw((REQ, "on"), (F4R, "OWNER_STOP")), _raw((F4R, "OWNER_STOP"), (F4S, "VERIFIED")), _raw((REQ, "unavailable"), (F4R, "OWNER_STOP"), (F4S, "VERIFIED"))],
         clear=_raw((F4S, "NONE"))),
    dict(id="f4_unconfirmed", key="ALR_F4_UNCONFIRMED", drive=_raw((F4S, "UNCONFIRMED")), misses=[_raw((F4S, "VERIFIED")), _raw((F4S, "unavailable"))], clear=_raw((F4S, "VERIFIED"))),
    dict(id="recovery_protecting", key="ALR_RECOVERY_REQUIRED", pre=_raw((RRS, "SUPERVISION_LOST")), drive=_raw((RST, "PROTECTING"), (REQ, "on")), vars={"reason": "SUPERVISION_LOST"},
         misses=[_raw((RST, "PROTECTING")), _raw((REQ, "on")), _raw((REQ, "on"), (RST, "RESTORING")), _raw((REQ, "on"), (RST, "RECOVERED"))], clear=_raw((REQ, "off"), (RST, "NONE"))),
    dict(id="recovery_protected", key="ALR_RECOVERY_REQUIRED", pre=_raw((RRS, "SUPERVISION_LOST")), drive=_raw((REQ, "on"), (RST, "PROTECTED")), vars={"reason": "SUPERVISION_LOST"}),
    dict(id="protective_hold", key="ALR_RECOVERY_PROTECTIVE_HOLD", pre=_raw((RHB, "r230:NO_HEADROOM;s1src:CT_UNTRUSTED")), drive=_raw((FAULT, "on")),
         vars={"held_back": "r230:NO_HEADROOM;s1src:CT_UNTRUSTED"}, misses=[_raw((FAULT, "unavailable"))], clear=_raw((FAULT, "off"))),
    dict(id="recovered", key="ALR_RECOVERY_RECOVERED", drive=_raw((RST, "RECOVERED")), misses=[_raw((RST, "PROTECTED"))], clear=_raw((RST, "NONE"))),
    dict(id="deadman_pre", key="ALR_DEADMAN_PRE", drive=_raw((ARM, "on"), (SUP, "SUSPECT")),
         misses=[_raw((SUP, "SUSPECT")), _raw((ARM, "on")), _raw((ARM, "on"), (SUP, "LOST")), _raw((ARM, "on"), (SUP, "STARTUP"))], clear=_raw((SUP, "SUPERVISED"))),
    dict(id="lease_overdue", key="ALR_LEASE_OVERDUE", drive=_raw(("binary_sensor.ecco_gentle_alert_overdue", "on")), misses=[_raw(("binary_sensor.ecco_gentle_alert_overdue", "unavailable"))],
         clear=_raw(("binary_sensor.ecco_gentle_alert_overdue", "off")), note="flag-level lever: the template flag is written; its own derivation is checked by the Gentle suites"),
    dict(id="protection_data", key="ALR_PROTECTION_DATA_UNTRUSTED", drive=_raw((ARM, "on"), (TRUST, "off")),
         misses=[_raw((TRUST, "off")), _raw((ARM, "on")), _raw((ARM, "on"), (TRUST, "unavailable"))], clear=_raw((TRUST, "on"))),
    dict(id="inverter_link", key="ALR_INVERTER_LINK_LOST", drive=_raw((ARM, "on"), (LINK, "off")), misses=[_raw((LINK, "off")), _raw((ARM, "on"), (LINK, "unavailable"))], clear=_raw((LINK, "on"))),
    dict(id="baseline_overdue", key="ALR_BASELINE_TICK_OVERDUE", drive=_raw((BT, "on")), clear=_raw((BT, "off"))),
    dict(id="flags_operator", key="ALR_DONGLE_FLAGS", drive=_raw((dz("binary_sensor", "gentle_charge_operator_needed"), "on")), clear=_raw((dz("binary_sensor", "gentle_charge_operator_needed"), "off"))),
    dict(id="flags_stop_needs_owner", key="ALR_DONGLE_FLAGS", drive=_raw((dz("binary_sensor", "gentle_charge_stop_needs_owner"), "on")), clear=_raw((dz("binary_sensor", "gentle_charge_stop_needs_owner"), "off"))),
    dict(id="flags_import_ceiling", key="ALR_DONGLE_FLAGS", drive=_raw((dz("binary_sensor", "gentle_charge_import_above_ceiling"), "on")), clear=_raw((dz("binary_sensor", "gentle_charge_import_above_ceiling"), "off"))),
    dict(id="flags_monitor_blind", key="ALR_DONGLE_FLAGS", drive=_raw((dz("binary_sensor", "gentle_charge_monitor_blind"), "on")), clear=_raw((dz("binary_sensor", "gentle_charge_monitor_blind"), "off"))),
    dict(id="import_high", key="ALR_IMPORT_HIGH", drive=_eng(house_w=11200), wait=25, clear=_eng(house_w=450), clear_wait=25,
         misses=[], note="the 10 s delay is real: the near misses (a 5 s spike, 10.7 kW for any time) have their own section (import)"),
    # the second WARN, below the 11 kW WARN (20 Dec 2026): two minutes above 10.5 kW; the wait covers the 2 minute delay, the clear the 30 s delay_off
    dict(id="import_elevated", key="ALR_IMPORT_ELEVATED", drive=_eng(house_w=10700), wait=150, clear=_eng(house_w=450), clear_wait=60,
         misses=[], note="the two minute delay is real: the near misses (100 s, a dip, the owner's night peaks) have their own section (import)"),
    # D10 (25 Dec 2026, review round 4): BUILT, NOT YET RUN on the engine (no isolated run was allowed in that lane). The lever is a raw write of the three Dump flags and the end time.
    dict(id="dump_not_ended", key="ALR_DUMP_NOT_ENDED", drive=_dump_late(16), wait=90, misses=[_dump_late(10), _raw((DGE, "Inactive"), (DGA, "on")), _raw((DGE, "unknown"), (DGA, "on"))],
         clear=_raw((DGA, "off")), clear_wait=60, note="D10: more than 15 minutes after the planned end; the near misses are 10 minutes late and an end time that is not a time"),
    dict(id="gentle_stopped", key="ALR_GENTLE_STOPPED", drive=_raw((dz("sensor", "ecco_gentle_stop_state"), "SUSPENDED"), (GEN_ACT, "on")),
         misses=[_raw((dz("sensor", "ecco_gentle_stop_state"), "SUSPENDED"))], clear=_raw((dz("sensor", "ecco_gentle_stop_state"), "NONE"))),
]


def _check_text(rec, cid, key, got_text, vars_):
    lvl, tmpl, fam, kind = APPROVED[key]
    want = tmpl.format(**vars_) if vars_ else tmpl
    if kind == "CONTRACT":
        rec.check(f"{cid}.text", f"{key}: the delivered text is the approved wording", got_text == want, got_text, want)
    else:
        rec.check(f"{cid}.text", f"{key}: ADDED text delivered as stored; wording rules hold", not text_problems(got_text) and got_text == want, got_text, want)
    rec.check(f"{cid}.rules", f"{key}: plain ASCII, at most 200 characters, no END / Force / Accept / START / raise advice", text_problems(got_text) == [], text_problems(got_text))


def run_case(c, cs: dict) -> None:
    lab, rec = c.lab, c.rec
    key, cid = cs["key"], "cat." + cs["id"]
    lvl, _tmpl, fam, _kind = APPROVED[key]
    short = key[4:]
    c.clean()
    if cs.get("pre"):
        cs["pre"](lab)
        time.sleep(0.5)
    m = c.mark()
    cs["drive"](lab)
    got = c.wait_event(key, "RAISE", m, cs.get("wait", 12))
    if not rec.check(f"{cid}.raise", f"{key}: raised once at level {lvl}", len(got) == 1 and (got[0]["data"] or {}).get("level") == lvl, [(g["data"] or {}).get("level") for g in got], lvl):
        c.lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
        return
    e = got[0]["data"]
    time.sleep(1.5)
    rec.check(f"{cid}.event", f"{key}: the ecco_alert event carries exactly the schema keys, a 12 hex id, producer HA_ECCO, no drill, run_id null",
              set(e) == EVENT_KEYS and len(str(e["alert_id"])) == 12 and e["drill"] is False and e["run_id"] is None and e["producer"] == "HA_ECCO" and e["escalation"] == 0, sorted(e))
    _check_text(rec, cid, key, e["text"], cs.get("vars"))
    rec.check(f"{cid}.latch", f"{key}: latch family {fam or 'none (below ALARM)'}", c.only_latch(fam), c.latches())
    pushes = c.pushes(m)
    crit = [p for p in pushes if push_class(p) == "critical"]
    if lvl in ("ALARM", "CRITICAL"):
        p = crit[0] if crit else {}
        d = p.get("data") or {}
        rec.check(f"{cid}.push", f"{key}: a CRITICAL push (alarm stream, high priority, no expiry, critical sound, an ACK action) carrying the alert text",
                  bool(crit) and p.get("message") == e["text"] and d.get("tag") == "ecco_alert" and d.get("ttl") == 0 and d.get("priority") == "high" and d.get("channel") == "alarm_stream"
                  and d.get("push", {}).get("interruption-level") == "critical" and d.get("push", {}).get("sound", {}).get("critical") == 1
                  and (d.get("actions") or [{}])[0].get("action") == "ECCO_ACK" and str(p.get("title", "")).startswith(f"ECCO ALERT {short} +"), p)
        rec.check(f"{cid}.notice", f"{key}: a persistent notice with the alert text", bool(c.notice(key)) and (c.notice(key) or {}).get("message", "").startswith(e["text"][:40]), c.notice(key))
        rec.check(f"{cid}.active", f"{key}: binary_sensor.ecco_alert_active reads on", lab.state("binary_sensor.ecco_alert_active") == "on", lab.state("binary_sensor.ecco_alert_active"))
    elif lvl == "WARN":
        p = pushes[0] if pushes else {}
        d = p.get("data") or {}
        rec.check(f"{cid}.push", f"{key}: ONE high-priority push (time-sensitive, not critical), tag ecco_alert_info, titled ECCO {short}, no alarm stream",
                  len(pushes) == 1 and not crit and push_class(p) == "high" and d.get("priority") == "high" and d.get("tag") == "ecco_alert_info" and "channel" not in d and p.get("title") == f"ECCO {short}"
                  and p.get("message") == e["text"], [(push_class(x), x.get("title")) for x in pushes])
        rec.check(f"{cid}.notice", f"{key}: a persistent notice that stays until the cause is gone", c.notice(key) is not None, c.notice(key))
    else:
        p = pushes[0] if pushes else {}
        rec.check(f"{cid}.push", f"{key}: ONE quiet push (no push block, no priority), no persistent notice", len(pushes) == 1 and push_class(p) == "info" and "priority" not in (p.get("data") or {})
                  and c.notice(key) is None and p.get("message") == e["text"], [(push_class(x), x.get("title")) for x in pushes])
    rec.check(f"{cid}.listed", f"{key}: the key (without ALR_) is listed in input_text.ecco_alert_keys", short in c.keys(), c.keys())
    # the clear ends the notice, keeps the latch
    if cs.get("clear"):
        m3 = c.mark()
        cs["clear"](lab)
        cl = c.wait_event(key, "CLEAR", m3, cs.get("clear_wait", 12))
        time.sleep(0.8)
        rec.check(f"{cid}.clear", f"{key}: a CLEAR event, the notice dismissed and the key forgotten when the condition ends; the latch stays",
                  len(cl) == 1 and c.notice(key) is None and short not in c.keys() and (fam is None or c.latches()[fam] == "on"), [(c.notice(key) is None, c.keys(), c.latches())])
    # a near miss raises nothing
    for i, miss in enumerate(cs.get("misses") or []):
        c.clean()
        if cs.get("pre"):
            cs["pre"](lab)
        m2 = c.mark()
        miss(lab)
        time.sleep(cs.get("miss_wait", 3.0))
        rec.check(f"{cid}.miss{i + 1}", f"{key}: near miss {i + 1} raises nothing", c.events(key, since=m2) == [], [(x["data"] or {}).get("event") for x in c.events(key, since=m2)])
        lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})


def s_cat(c) -> None:
    c.rec.section("1 every condition: classification, delivery, near misses, clear")
    c.rec.note("levers: the dongle's own entities by raw state write (ecco_dongle_sim never produces e.g. F4 UNCONFIRMED by itself); flag level for the lease-overdue template; the engine's house power for the import alert")
    import os

    want = [x for x in os.environ.get("ECCO_CASES", "").split(",") if x]
    for cs in CASES:
        if want and cs["id"] not in want:
            continue
        try:
            run_case(c, cs)
        except Exception as e:  # noqa: BLE001
            c.rec.check(f"cat.{cs['id']}.error", f"{cs['key']}: the case ran to its end", False, repr(e)[:200], "no exception")


def ack(c, device: str = "owner_phone") -> None:
    c.lab.ha.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK", "device_id": device})


def run(lab: Lab, rec, only: list[str] | None = None) -> None:
    from . import suite_alerts_more as more

    c = make_ctx(lab, rec)
    chosen = only or SECTIONS
    for name in chosen:
        fn = globals().get("s_" + name) or getattr(more, "s_" + name, None)
        if fn is None:
            rec.note(f"section {name} is not built yet")
            continue
        fn(c)
