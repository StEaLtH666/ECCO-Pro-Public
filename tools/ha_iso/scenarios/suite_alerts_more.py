"""suite_alerts_more: the later sections of the alert suite (raise script, reset, escalation, drill, one-loop rule, runner webhook, dead-men, resync, long timers).

Split from suite_alerts.py only for size; selected with the same --only names. Evidence class of everything: SIMULATED.
"""
from __future__ import annotations

import json
import re
import time

from .alertlib import APPROVED, DECISION, EVENT_KEYS, LATCHES, make_ctx, push_class, text_problems
from .lab import Lab, dz
from .suite_alerts import ARM, BAT, CNT, F4R, F4S, FAULT, GEN_ACT, REQ, RST, SUP, ack  # noqa: F401


def _pushes_of(c, title_has, m, level=None):
    return c.pushes(m, level=level, title_has=title_has)


def _off_loop(c) -> None:
    c.lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})


def s_raise(c) -> None:
    """The raise script itself through the real script integration, valid and invalid calls (offline oracle: [4])."""
    lab, rec = c.lab, c.rec
    rec.section("2 the raise script: duplicate guard, REPEAT, CLEAR, invalid calls, families")
    c.clean()
    m = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test."})
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test."})
    time.sleep(1.0)
    rec.check("raise.dup", "a duplicate RAISE of a listed key is ignored (one event, one push)", len(c.events("ALR_TEST", since=m)) == 1 and len(c.pushes(m)) == 1, (len(c.events("ALR_TEST", since=m)), len(c.pushes(m))))
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test.", "event": "REPEAT"})
    time.sleep(0.8)
    rec.check("raise.repeat", "a REPEAT is never ignored (second event, second push)", len(c.events("ALR_TEST", since=m)) == 2 and len(c.pushes(m)) == 2, (len(c.events("ALR_TEST", since=m)), len(c.pushes(m))))
    rec.check("raise.keys", "the key list holds the key without ALR_", lab.state("input_text.ecco_alert_keys") == "TEST", lab.state("input_text.ecco_alert_keys"))
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test.", "event": "CLEAR"})
    time.sleep(0.8)
    rec.check("raise.clear", "a CLEAR removes the key, fires CLEAR, dismisses the notice and changes no latch", lab.state("input_text.ecco_alert_keys") == "" and len(c.events("ALR_TEST", "CLEAR", m)) == 1
              and c.notice("ALR_TEST") is None and all(v == "off" for v in c.latches().values()), (lab.state("input_text.ecco_alert_keys"), c.latches()))
    m = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test."})
    time.sleep(0.8)
    rec.check("raise.again", "after a CLEAR the same key raises again", len(c.events("ALR_TEST", "RAISE", m)) == 1, len(c.events("ALR_TEST", "RAISE", m)))
    bad = [{"key": "TEST", "level": "WARN"}, {"key": "ALR_A-B", "level": "WARN"}, {"key": "ALR_TEST", "level": "LOUD"}, {"key": "ALR_TEST", "level": "WARN", "event": "SHOUT"},
           {"key": "ALR_" + "A" * 40, "level": "WARN"}, {"level": "WARN"}, {"key": "ALR_OK"}, {"key": "ALR_A B", "level": "INFO"}, {}]
    for i, b in enumerate(bad):
        c.clean()
        m = c.mark()
        r = lab.run_script("ecco_alert_raise", b)
        time.sleep(0.8)
        ref = "ecco_alert_refused" in lab.persistent()
        rec.check(f"raise.invalid{i}", f"an invalid call {json.dumps(b)[:60]} raises nothing, says so in a persistent notice, sends no push", c.events(since=m) == [] and not c.pushes(m) and ref and c.latches()["hazard"] == "off", (len(c.events(since=m)), ref, r.error))
    c.clean()
    m = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "alr_lower", "level": "WARN", "text": "t"})
    time.sleep(0.8)
    rec.check("raise.lowerkey", "a lower-case key is upper-cased by the script and accepted", len(c.events("ALR_LOWER", "RAISE", m)) == 1, [(e["data"] or {}).get("key") for e in c.events(since=m)])
    c.clean()
    m = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "alarm", "text": "x" * 500 + "é"})
    time.sleep(1.0)
    ev = c.events("ALR_TEST", "RAISE", m)
    e0 = ev[0]["data"] if ev else {}
    rec.check("raise.text", "a lower-case level is accepted; a 500-character non-ASCII text is cut to 200 characters of ASCII", e0.get("level") == "ALARM" and len(e0.get("text", "")) == 200 and text_problems(e0.get("text", "")) == [], (e0.get("level"), len(e0.get("text", ""))))
    _off_loop(c)
    c.clean()
    m = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t", "producer": "bridge"})
    time.sleep(1.0)
    ev = c.events("ALR_TEST", "RAISE", m)
    rec.check("raise.producer", "the producer is upper-cased", bool(ev) and ev[0]["data"].get("producer") == "BRIDGE", [e["data"].get("producer") for e in ev])
    for key, fam in (("ALR_SUPERVISOR_LOST", "deadman"), ("ALR_BRIDGE_LOST", "deadman"), ("ALR_SUPERVISOR_ALARM", "supervisor"), ("ALR_RECOVERY_X", "recovery"), ("ALR_BASELINE_TICK_OVERDUE", "recovery"),
                     ("ALR_LEASE_OVERDUE", "recovery"), ("ALR_ANYTHING", "hazard"), ("ALR_F4_FIRED", "hazard")):
        c.clean()
        lab.run_script("ecco_alert_raise", {"key": key, "level": "CRITICAL", "text": "t"})
        time.sleep(0.8)
        rec.check(f"raise.family.{key}", f"latch family of {key} is {fam}", c.only_latch(fam), c.latches())
        _off_loop(c)
    # one broken channel never silences another: the phone target is removed (the placeholder never substituted, or a renamed phone)
    c.clean()
    lab.sim("notify_target", enabled=False)
    m = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "A test."})
    time.sleep(2.0)
    rec.check("raise.nophone", "with the phone service absent the event, the latch, the notice and the loop still happen (the failure stays inside the phone channel run)",
              len(c.events("ALR_TEST", "RAISE", m)) == 1 and c.latches()["hazard"] == "on" and c.notice("ALR_TEST") is not None and lab.state("script.ecco_alert_escalation") == "on",
              (c.latches(), lab.state("script.ecco_alert_escalation")))
    logs = [x for x in lab.log_findings() if "mobile_app" in x.get("msg", "").lower() or "notify" in x.get("msg", "").lower()]
    rec.note("with the phone target absent the Home Assistant log says: " + (logs[-1]["msg"][:200] if logs else "(nothing found)"))
    lab.sim("notify_target", enabled=True)
    _off_loop(c)


def s_reset(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("3 the owner's reset (offline oracle [5])")
    c.clean()
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "on")
    time.sleep(1.5)
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "off")
    time.sleep(1.5)
    rec.check("reset.latched", "an alert latched and its condition gone: still latched", c.latches()["recovery"] == "on" and lab.state("binary_sensor.ecco_alert_active") == "on", c.latches())
    lab.run_script("ecco_alert_reset", {})
    rec.check("reset.nostatement", "the reset without the owner's statement does nothing", c.latches()["recovery"] == "on", c.latches())
    lab.run_script("ecco_alert_reset", {"verified_at_display": False})
    rec.check("reset.false", "the reset with the statement false does nothing", c.latches()["recovery"] == "on", c.latches())
    for v in ("yes", "off", 0, "false", "no"):
        lab.run_script("ecco_alert_reset", {"verified_at_display": v})
    rec.check("reset.odd", "the statement given as off, 0, false or no is not a yes", c.latches()["recovery"] == "on" or lab.state("input_text.ecco_alert_keys") == "", (c.latches(), lab.state("input_text.ecco_alert_keys")))
    c.clean()
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "on")
    time.sleep(1.5)
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "off")
    time.sleep(1.5)
    lab.run_script("ecco_alert_reset", {"verified_at_display": True})
    time.sleep(1.0)
    rec.check("reset.clears", "the reset with the statement clears every alert latch, the key list and the notice", all(v == "off" for v in c.latches().values()) and lab.state("input_text.ecco_alert_keys") == ""
              and lab.state("binary_sensor.ecco_alert_active") == "off" and c.notice("ALR_LEASE_OVERDUE") is None, c.latches())
    for ent, val, undo, why in ((F4S, "UNCONFIRMED", "VERIFIED", "F4 not confirmed"), (FAULT, "on", "off", "an unresolved recovery fault"),
                                ("binary_sensor.ecco_gentle_alert_monitor_blind", "on", "off", "a dongle flag")):
        c.clean()
        lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
        lab.set_raw(ent, val)
        time.sleep(2.0)
        lab.run_script("ecco_alert_reset", {"verified_at_display": True})
        rec.check(f"reset.refused.{why[:8].replace(' ', '_')}", f"the reset is REFUSED while {why} holds (the hazard latch stays)", c.latches()["hazard"] == "on", c.latches())
        lab.set_raw(ent, undo)
        _off_loop(c)
    c.clean()
    lab.engine(house_w=11500)
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
    lab.wait_state("binary_sensor.ecco_alert_h1_import_high", "on", 25)
    lab.run_script("ecco_alert_reset", {"verified_at_display": True})
    rec.check("reset.refused.import", "the reset is REFUSED while the import is above 11 kW (the hazard latch stays)", c.latches()["hazard"] == "on", (c.latches(), lab.state("binary_sensor.ecco_alert_h1_import_high")))
    lab.engine(house_w=450)
    _off_loop(c)
    c.clean()
    lab.set_raw(REQ, "on")
    lab.set_raw(RST, "PROTECTED")
    time.sleep(2.0)
    n0 = len(lab.commands(500))
    lab.run_script("ecco_alert_reset", {"verified_at_display": True})
    time.sleep(1.0)
    rec.check("reset.dongle", "the reset clears only the alert latches: the recovery latch sensor stays on and it calls nothing on the dongle", lab.state("binary_sensor.ecco_recovery_latch") == "on" and lab.state(REQ) == "on" and len(lab.commands(500)) == n0,
              (lab.state("binary_sensor.ecco_recovery_latch"), n0, len(lab.commands(500)), [str(x)[:120] for x in lab.commands(500)[n0:]]))
    c.clean(session="on")
    lab.run_script("ecco_alert_raise", {"key": "ALR_SUPERVISOR_LOST", "level": "CRITICAL", "text": "t"})
    lab.call("timer", "cancel", {"entity_id": "timer.ecco_supervisor_deadman"})
    time.sleep(1.0)
    lab.run_script("ecco_alert_reset", {"verified_at_display": True})
    rec.check("reset.deadman.session", "the dead-man latch is cleared only when the session is off or the heartbeat is alive again (session on, timer idle: stays)", c.latches()["deadman"] == "on", c.latches())
    lab.set_helper("input_boolean.ecco_commissioning_session", "off")
    lab.run_script("ecco_alert_reset", {"verified_at_display": True})
    rec.check("reset.deadman.off", "session off: the dead-man latch clears", c.latches()["deadman"] == "off", c.latches())
    c.clean()


def s_esc(c) -> None:
    """Escalation timings with the drill label forced ON (HA-01), the acknowledgement, no repeat after it, a new alert after it (offline oracle [3] and [10] HA-01)."""
    lab, rec = c.lab, c.rec
    rec.section("4 escalation: 30 s repeat, +60 s and +180 s steps, decision text, acknowledgement, a real CRITICAL is never a drill")
    c.clean()
    lab.set_helper("input_boolean.ecco_alert_drill_mode", "on")       # left on by hand, a refused reset or a failed drill (HA-01)
    m = c.mark()
    lab.set_raw(F4S, "UNCONFIRMED")
    t0 = time.time()
    c.wait_event("ALR_F4_UNCONFIRMED", "RAISE", m, 10)
    time.sleep(max(0.0, 185.0 - (time.time() - t0)))
    ps = _pushes_of(c, "F4_UNCONFIRMED", m, "critical")
    ts = [p["t"] for p in ps]
    gaps = [round(b - a, 1) for a, b in zip(ts, ts[1:])]
    rec.check("esc.first", "the first critical push goes out at once, titled +0s, carrying the alert text", bool(ps) and ps[0]["title"] == "ECCO ALERT F4_UNCONFIRMED +0s" and ps[0]["message"].startswith("ECCO could NOT confirm"), ps[0]["title"] if ps else None)
    rec.check("esc.repeat", "it repeats every 30 s (M5: 30 s plus or minus 5 s): 7 pushes by +185 s", len(ps) == 7 and all(25 <= g <= 35 for g in gaps), (len(ps), gaps))
    secs = [p["title"].rsplit(" ", 1)[-1] for p in ps]
    rec.check("esc.titles", "the titles count the seconds since the raise (+0s, then about +30s, +60s)", len(secs) >= 3 and secs[0] == "+0s" and secs[1] in ("+29s", "+30s", "+31s") and secs[2] in ("+59s", "+60s", "+61s"), secs[:4])
    rec.check("esc.nodrill", "HA-01: with the drill label forced on, the real CRITICAL carries no [DRILL] and is not capped at 3 repeats", not any("DRILL" in p["title"] for p in ps) and len(ps) > 3
              and (c.events("ALR_F4_UNCONFIRMED", "RAISE", m)[0]["data"] or {}).get("drill") is False, [p["title"] for p in ps][:2])
    decision = [p for p in ps if DECISION in p["message"]]
    rec.check("esc.decision", "no decision text before +180 s; from +180 s the decision text (last-resort isolation, life safety first) is appended", len(decision) == 1 and ps[-1] is decision[0] and not any(DECISION in p["message"] for p in ps[:-1]), len(decision))
    rec.check("esc.decision.rules", "and it still gives no advice to END, Force, Accept, START or raise", all(text_problems(p["message"], 900) == [] for p in ps), [text_problems(p["message"], 900) for p in ps if text_problems(p["message"], 900)][:1])
    ev = c.events("ALR_F4_UNCONFIRMED", since=m)
    esc = [(e["data"]["event"], e["data"]["escalation"], e["data"]["age_s"]) for e in ev]
    rec.check("esc.events", "EV-001: ESCALATE events at +60 s and +180 s with escalation 1 and 2, REPEAT at the other passes", any(x[0] == "ESCALATE" and x[1] == 1 and 60 <= x[2] < 90 for x in esc) and any(x[0] == "ESCALATE" and x[1] == 2 and 180 <= x[2] < 210 for x in esc)
              and all(x[0] in ("RAISE", "REPEAT", "ESCALATE") for x in esc), esc)
    others = [x for x in lab.notify()[m[1]:] if x.get("title") and "F4_UNCONFIRMED" not in x["title"]]
    rec.check("esc.inert", "the second contact and the audible device are inert placeholders: no other push is sent", others == [], [x["title"] for x in others][:3])
    ntc = c.notice("ALR_F4_UNCONFIRMED")
    rec.check("esc.notice", "the persistent notice carries the latest escalation text (the decision text after +180 s)", bool(ntc) and DECISION[:30] in ntc.get("message", ""), (ntc or {}).get("message", "")[:80])
    n_before = len(_pushes_of(c, "F4_UNCONFIRMED", m, "critical"))
    m_ack = c.mark()
    m2_before = lab.state("input_number.ecco_drill_m2_s")
    ack(c)
    time.sleep(2.0)
    ae = c.events(etype="ecco_alert_ack", since=m_ack)
    rec.check("esc.ack", "the acknowledgement fires ecco_alert_ack with the alert id and the sender", len(ae) == 1 and ae[0]["data"].get("by") == "owner_phone" and len(str(ae[0]["data"].get("alert_id"))) == 12, [e["data"] for e in ae])
    rec.check("esc.ack.m2", "HA-01: acknowledging a real alert while the drill label is on writes no drill M2 and leaves the label alone", lab.state("input_number.ecco_drill_m2_s") == m2_before and lab.state("input_boolean.ecco_alert_drill_mode") == "on",
              (m2_before, lab.state("input_number.ecco_drill_m2_s"), lab.state("input_boolean.ecco_alert_drill_mode")))
    time.sleep(68.0)
    n_after = len(_pushes_of(c, "F4_UNCONFIRMED", m, "critical"))
    rec.check("esc.noresend", "after the acknowledgement no further critical push is sent (68 s observed, two intervals)", n_after <= n_before + 1, (n_before, n_after))
    rec.check("esc.latch", "the acknowledgement clears no latch: the alert stays latched and the notice stays", lab.state("binary_sensor.ecco_alert_active") == "on" and c.latches()["hazard"] == "on" and c.notice("ALR_F4_UNCONFIRMED") is not None, c.latches())
    m3 = c.mark()
    lab.set_raw(REQ, "on")
    lab.set_raw(F4R, "OWNER_STOP")
    lab.set_raw(F4S, "VERIFIED")
    c.wait_event("ALR_F4_FIRED", "RAISE", m3, 10)
    time.sleep(3.0)
    rec.check("esc.new", "a NEW alert after the acknowledgement starts the critical loop again at once", len(_pushes_of(c, "F4_FIRED", m3, "critical")) >= 1, [p["title"] for p in c.pushes(m3)][:3])
    _off_loop(c)
    c.clean()


def s_drill(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("5 the drill: DRILL label, 3 repeats, M1 and M2, the pass record, the path readiness (offline oracle [6], HA-01, HA-02)")
    PASSED, PATH, DREC = "input_datetime.ecco_alert_drill_passed_at", "binary_sensor.ecco_alert_path_ready", "input_boolean.ecco_alert_drill_recorded"
    c.clean()
    lab.set_helper(DREC, "off")
    lab.set_helper(PASSED, "2026-12-15 00:00:00")
    time.sleep(1.0)
    rec.check("drill.never", "never drilled: the path is not ready (whatever the date-and-time default reads)", lab.state(PATH) == "off" and lab.state(DREC) == "off", (lab.state(PATH), lab.state(DREC)))
    m = c.mark()
    lab.turn_on_script("ecco_alert_drill_inject")
    c.wait_event("ALR_DRILL", "DRILL", m, 10)
    time.sleep(1.0)
    ev = c.events("ALR_DRILL", since=m)
    ps = c.pushes(m, "critical")
    rec.check("drill.chain", "the drill raises ALR_DRILL through the real chain: DRILL event, drill flag, producer DRILL, [DRILL] title, a critical push", bool(ev) and ev[0]["data"]["event"] == "DRILL" and ev[0]["data"]["drill"] is True and ev[0]["data"]["producer"] == "DRILL"
              and bool(ps) and ps[0]["title"].startswith("[DRILL] "), [(e["data"]["event"], e["data"]["drill"]) for e in ev][:2])
    rec.check("drill.m1", "M1 (inject to raised) is written and is small", float(lab.state("input_number.ecco_drill_m1_s") or 99) <= 2.0, lab.state("input_number.ecco_drill_m1_s"))
    lab.run_script("ecco_alert_drill_pass")
    time.sleep(0.8)
    rec.check("drill.nopass", "pass without an acknowledgement is NOT recorded", lab.state(DREC) == "off" and "NOT PASSED" in (lab.persistent().get("ecco_alert_drill_result") or {}).get("title", ""), lab.state(DREC))
    time.sleep(95.0)
    ps = c.pushes(m, "critical")
    rec.check("drill.repeats", "a drill repeats only 3 times (+0, +30, +60 s) and every title carries [DRILL]", len(ps) == 3 and all(p["title"].startswith("[DRILL] ") for p in ps), [p["title"] for p in ps])
    ack(c)
    time.sleep(1.5)
    m2 = float(lab.state("input_number.ecco_drill_m2_s") or 0)
    rec.check("drill.m2", "M2 (raised to acknowledged) is written from the clock (about 95 s here)", 90 <= m2 <= 105, m2)
    rec.check("drill.label.off", "HA-01: the acknowledgement of the drill alert ends the drill label", lab.state("input_boolean.ecco_alert_drill_mode") == "off", lab.state("input_boolean.ecco_alert_drill_mode"))
    lab.run_script("ecco_alert_drill_pass")
    rec.check("drill.slow", "pass is refused when M2 is outside 20 s", lab.state(DREC) == "off", lab.state(DREC))
    c.clean()
    lab.set_helper(DREC, "off")
    lab.turn_on_script("ecco_alert_drill_inject")
    time.sleep(12.0)
    ack(c)
    time.sleep(1.5)
    m2 = float(lab.state("input_number.ecco_drill_m2_s") or 0)
    rec.check("drill.m2.fast", "M2 of a drill acknowledged after 12 s reads 10 to 14 s", 10 <= m2 <= 14, m2)
    lab.run_script("ecco_alert_drill_pass")
    time.sleep(0.8)
    now_local = lab.tpl("{{ now().strftime('%Y-%m-%d %H:%M:%S') }}")
    rec.check("drill.pass", "pass inside M1 30 s and M2 20 s records the time (never exactly 00:00:00) and the marker", lab.state(DREC) == "on" and lab.state(PASSED)[:15] == now_local[:15] and not lab.state(PASSED).endswith(" 00:00:00")
              and "PASS" in (lab.persistent().get("ecco_alert_drill_result") or {}).get("title", ""), (lab.state(DREC), lab.state(PASSED), now_local))
    rec.check("drill.notready.latched", "the path is NOT ready while the drill alert is still latched", lab.state(PATH) == "off", lab.state(PATH))
    lab.run_script("ecco_alert_reset", {"verified_at_display": True})
    time.sleep(1.5)
    rec.check("drill.ready", "after the owner's reset the path is ready (drill within 30 days, nothing latched)", lab.state(PATH) == "on", lab.state(PATH))
    day29 = lab.tpl("{{ (now() - timedelta(days=29)).strftime('%Y-%m-%d %H:%M:%S') }}")
    day31 = lab.tpl("{{ (now() - timedelta(days=31)).strftime('%Y-%m-%d %H:%M:%S') }}")
    fut = lab.tpl("{{ (now() + timedelta(days=3)).strftime('%Y-%m-%d %H:%M:%S') }}")
    lab.set_helper(PASSED, day29)
    time.sleep(1.2)
    rec.check("drill.day29", "still ready on day 29", lab.state(PATH) == "on", lab.state(PATH))
    m = c.mark()
    lab.set_helper(PASSED, day31)
    c.wait_event("ALR_DRILL_STALE", "RAISE", m, 10)
    rec.check("drill.day31", "not ready after 30 days, and the stale-drill reminder (INFO) is raised", lab.state(PATH) == "off" and len(c.events("ALR_DRILL_STALE", "RAISE", m)) == 1 and c.events("ALR_DRILL_STALE", "RAISE", m)[0]["data"]["level"] == "INFO", lab.state(PATH))
    lab.set_helper(PASSED, fut)
    time.sleep(1.2)
    rec.check("drill.future", "a drill time in the future (a clock error) never counts as a pass", lab.state(PATH) == "off", lab.state(PATH))
    c.clean()
    lab.set_helper(DREC, "off")
    lab.run_script("ecco_alert_drill_pass")
    rec.check("drill.nodrill", "pass with no drill under way does not record", lab.state(DREC) == "off", lab.state(DREC))
    c.clean()


def s_keeps(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("6 one loop, the highest level (HA-11)")
    c.clean()
    m = c.mark()
    lab.set_raw(F4S, "UNCONFIRMED")
    time.sleep(40.0)
    lab.set_raw(dz("binary_sensor", "telemetry_online"), "off")      # only the telemetry flag (the engine flag also makes the import data untrusted: a second CRITICAL that takes the loop)
    time.sleep(75.0)
    n_before = len(c.pushes(m, "critical"))
    dg = c.events("ALR_DONGLE_UNAVAILABLE", "RAISE", m)
    rec.check("keeps.milder", "a milder ALARM (dongle unavailable) is raised while the CRITICAL (F4 not confirmed) is being repeated", len(dg) == 1 and dg[0]["data"]["level"] == "ALARM" and c.latches()["hazard"] == "on", [e["data"]["level"] for e in dg])
    time.sleep(125.0)
    late = c.pushes(m, "critical")[n_before:]
    rec.check("keeps.loop", "the loop keeps repeating the CRITICAL instruction (untick Grid on every slot) every 30 s: the milder alert did not replace it", len(late) >= 4 and all("F4_UNCONFIRMED" in p["title"] and "untick Grid" in p["message"] for p in late), [p["title"] for p in late][:3])
    high = [p for p in c.pushes(m) if (p.get("data") or {}).get("channel") != "alarm_stream" and "DONGLE_UNAVAILABLE" in (p.get("title") or "")]
    rec.check("keeps.single", "the milder alert got its own single high-priority push and its persistent notice", len(high) == 1 and c.notice("ALR_DONGLE_UNAVAILABLE") is not None, len(high))
    lab.set_raw(dz("binary_sensor", "telemetry_online"), "on")
    lab.set_raw(F4S, "VERIFIED")
    time.sleep(2.0)
    m2 = c.mark()
    lab.run_script("ecco_alert_raise", {"key": "ALR_TEST_NEXT", "level": "ALARM", "text": "Next alert."})
    time.sleep(35.0)
    rec.check("keeps.next", "once the higher alert has ended the next ALARM takes the loop over as before", any("TEST_NEXT" in p["title"] for p in c.pushes(m2, "critical")), [p["title"] for p in c.pushes(m2, "critical")][-2:])
    c.clean()
    lab.turn_on_script("ecco_alert_drill_inject")
    time.sleep(35.0)
    m = c.mark()
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "on")
    time.sleep(65.0)
    late = c.pushes(m, "critical")
    rec.check("keeps.drill", "a real ALARM is not held back by a listed drill alert: its own loop starts, no [DRILL] label", len(late) >= 2 and all("LEASE_OVERDUE" in p["title"] and not p["title"].startswith("[DRILL]") for p in late), [p["title"] for p in late])
    c.clean()


def _runner_bodies(lab: Lab):
    """The exact bodies the runner pack P0.4.1 emitter produces (gc_runner.report, imported read-only from the pack folder)."""
    import sys

    pack = "/mnt/c/ECCO/offline/evidence/gentle-commissioning-p0-20261211/p04/work"
    if pack not in sys.path:
        sys.path.insert(0, pack)
    from gc_runner import report as R

    class Cap:
        def __init__(self):
            self.bodies = []

        def post_webhook(self, wid, body):
            self.bodies.append(body)

    class Clk:
        def now(self):
            return lab.utcnow().timestamp()

    return R, Cap, Clk


def _webhook_id(lab: Lab) -> str:
    for ln in (lab.cfg / "secrets.yaml").read_text().splitlines():
        if ln.startswith("ecco_alert_webhook_id"):
            return ln.split(":", 1)[1].strip()
    raise RuntimeError("no test webhook id in the instance's secrets.yaml")


def _emitter(lab, R, Cap, Clk, rid):
    cap = Cap()
    rep = R.Reporter(cap, "x", Clk(), min_interval_s=0.0, run_id=rid)
    em = R.HeartbeatEmitter(lambda: {"source_health": "OK", "source_age_s": 3, "hazards_live": 0, "interval_s": 10.0, "session_active": True, "pinned": True, "evidence_head": "01234567", "supervisor_health": "OK"},
                            rep, seal_root="ab" * 32, run_id=rid)
    return cap, rep, em


def s_webhook(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("7 the runner webhook: the exact bodies of the runner emitter, then the negative bodies (offline oracle [7])")
    wid = _webhook_id(lab)
    R, Cap, Clk = _runner_bodies(lab)
    tap = lab.tap
    SD, BD, HBINFO = "timer.ecco_supervisor_deadman", "timer.ecco_bridge_deadman", "input_text.ecco_supervisor_heartbeat_info"

    def timer_events(since=0):
        # only a START or RESTART of a dead-man timer is something a body can cause; the timer running out is the dead-man doing its job
        return [e for e in tap.events[since:] if e["type"] in ("timer.started", "timer.restarted") and (e["data"] or {}).get("entity_id") in (SD, BD)]

    def post(body) -> int:
        return lab.ha.webhook(wid, body)

    c.clean(session="on")
    time.sleep(2.0)
    rec.check("wh.session", "the session turns both dead-man timers on (60 s first-heartbeat grace)", lab.state(SD) == "active" and lab.state(BD) == "active", (lab.state(SD), lab.state(BD)))
    rid = "aaaaaaaaaaaa"
    cap, rep, em = _emitter(lab, R, Cap, Clk, rid)
    now = lab.utcnow().timestamp()
    em.beat("RUNNING", False, now)
    em.beat("RUNNING", False, now + 1)
    b1, b2 = cap.bodies[0], cap.bodies[1]
    i0 = len(tap.events)
    st = post(b1)
    time.sleep(1.5)
    te = timer_events(i0)
    rec.check("wh.accept", "the emitter's first heartbeat is accepted: HTTP 200 and the compact line (derived from the record) stored", st == 200 and lab.state(HBINFO).startswith(f"hb1|r={rid}|n=1|st=RUNNING|c=0|s=K|a=3|v={b1['version']}|k=abababab|p=1|t="), (st, lab.state(HBINFO)))
    rec.check("wh.timers", "the heartbeat restarts the supervisor timer (25 s) and the bridge timer (30 s)", lab.attr(SD, "duration") == "0:00:25" and lab.attr(BD, "duration") == "0:00:30" and len(te) >= 2, (lab.attr(SD, "duration"), lab.attr(BD, "duration"), len(te)))
    info1 = lab.state(HBINFO)
    rec.check("wh.compact", "the stored compact line fits contract 7.6 (pattern, at most 200 characters)", bool(re.match(r"^hb1\|r=[0-9a-f]{12}\|n=[0-9]+\|st=[A-Z_]{1,20}\|c=[10U]\|s=[KLSBE]\|a=[0-9]{0,6}\|v=[A-Za-z0-9.]{1,12}\|k=[0-9a-f]{8}\|p=[01]\|t=[0-9]{10}$", info1)) and len(info1) <= 200, info1)
    stamp = lab.state("input_datetime.ecco_supervisor_heartbeat")
    now_local = lab.tpl("{{ now().strftime('%Y-%m-%d %H:%M') }}")
    rec.check("wh.stamp", "the receive times are stamped with Home Assistant's own clock", stamp.startswith(now_local[:13]) and lab.state("input_datetime.ecco_bridge_heartbeat").startswith(now_local[:13]), (stamp, now_local))
    i1 = len(tap.events)
    post(b1)
    time.sleep(1.0)
    rec.check("wh.replay", "a replay (same run, same seq) is ignored: no timer event", timer_events(i1) == [], len(timer_events(i1)))
    i2 = len(tap.events)
    post(dict(b1, seq=0))
    time.sleep(1.0)
    rec.check("wh.older", "an older sequence is ignored", timer_events(i2) == [], len(timer_events(i2)))
    i3 = len(tap.events)
    post(b2)
    time.sleep(1.2)
    rec.check("wh.advance", "an advancing heartbeat is accepted (seq 2)", len(timer_events(i3)) >= 2 and lab.state(HBINFO).split("|")[2] == "n=2", lab.state(HBINFO))
    i4 = len(tap.events)
    post(dict(b2, run_id="bbbbbbbbbbbb", seq=1, t_wall=b2["t_wall"] - 3600))
    time.sleep(1.0)
    rec.check("wh.oldrun", "a heartbeat of a NEW run stamped an hour ago (a replay of an old run) is rejected", timer_events(i4) == [] and lab.state(HBINFO).split("|")[1] == f"r={rid}", lab.state(HBINFO))
    m = c.mark()
    post(dict(b2, run_id="bbbbbbbbbbbb", seq=1, t_wall=lab.utcnow().timestamp()))
    time.sleep(1.5)
    rec.check("wh.newrun", "a heartbeat of a new run stamped now is accepted and is news (one quiet push 'new runner run')", lab.state(HBINFO).split("|")[1] == "r=bbbbbbbbbbbb" and any((p.get("title") or "").startswith("ECCO: new runner run") for p in c.pushes(m)), lab.state(HBINFO))
    post(dict(b2, run_id="bbbbbbbbbbbb", seq=2, state="DONE", t_wall=lab.utcnow().timestamp()))
    time.sleep(1.2)
    rec.check("wh.done", "a record whose state is DONE starts the 120 s rest timer", lab.attr(SD, "duration") == "0:02:00", lab.attr(SD, "duration"))
    opt = dict(b2, run_id="bbbbbbbbbbbb", seq=3, source_age_s=4, hazards_live=0, session_active=True, evidence_head="01234567", seal_root=None, charge_state="UNKNOWN", source_health="LATE", t_wall=lab.utcnow().timestamp())
    post(opt)
    time.sleep(1.2)
    rec.check("wh.optional", "every optional key is accepted, a null seal root reads 00000000 and UNKNOWN charge reads U", "|k=00000000|" in lab.state(HBINFO) and "|c=U|" in lab.state(HBINFO) and "|s=L|" in lab.state(HBINFO) and "|a=4|" in lab.state(HBINFO), lab.state(HBINFO))
    good = dict(b2, run_id="bbbbbbbbbbbb", seq=20, t_wall=lab.utcnow().timestamp())
    line = "hb1|r=bbbbbbbbbbbb|n=20|st=RUNNING|c=0|s=K|a=3|v=%s|k=abababab|p=1|t=0" % good["version"]
    BAD = {"the old runner envelope (type, hb, line)": {"type": "ecco_hb", "hb": good, "line": line},
           "the A3 bridge envelope (v, kind, bseq, bnonce)": {"v": 1, "kind": "hb", "run": "bbbbbbbbbbbb", "seq": 20, "state": "RUN", "charge": 0, "snap_age": 1, "root": "abcd1234", "bseq": 5, "bnonce": "n1"},
           "an empty body": {}, "a body with the compact line added (unknown key)": dict(good, line=line), "an unknown extra key": dict(good, extra=1), "a wrong schema version": dict(good, schema="ecco_hb/2"),
           "a seq as text": dict(good, seq="20"), "a fractional seq": dict(good, seq=20.5), "a negative seq": dict(good, seq=-1), "a boolean seq": dict(good, seq=True), "a run id in upper case": dict(good, run_id="BBBBBBBBBBBB"),
           "a short run id": dict(good, run_id="bbbbbbbbbbb"), "a lower-case state": dict(good, state="running"), "a state of 21 characters": dict(good, state="A" * 21), "an unknown charge_state": dict(good, charge_state="on"),
           "an unknown source_health": dict(good, source_health="FINE"), "an unknown supervisor_health": dict(good, supervisor_health="X"), "interval 0": dict(good, interval_s=0), "interval as text": dict(good, interval_s="10"),
           "a 13 character version": dict(good, version="V" * 13), "a version with a dash": dict(good, version="WP3-P04"), "a short seal root": dict(good, seal_root="ab" * 31), "pinned as text": dict(good, pinned="yes"),
           "t_wall as text": dict(good, t_wall="now"), "an unknown producer": dict(good, producer="HUMAN"), "a negative source age": dict(good, source_age_s=-1), "hazards_live as text": dict(good, hazards_live="0"),
           "a short evidence head": dict(good, evidence_head="0123456"), "a JSON array": [good], "a bare string": "ecco_hb/1"}
    for k in ("schema", "run_id", "seq", "t_wall", "producer", "state", "charge_state", "source_health", "supervisor_health", "interval_s", "version", "seal_root", "pinned"):
        BAD[f"a body without {k}"] = {kk: v for kk, v in good.items() if kk != k}
    leaks = []
    for name, body in BAD.items():
        i5, info0 = len(tap.events), lab.state(HBINFO)
        post(body)
        time.sleep(0.6)
        if not (timer_events(i5) == [] and lab.state(HBINFO) == info0 and not [e for e in tap.events[i5:] if e["type"] == "ecco_alert" and (e["data"] or {}).get("key") not in ("ALR_SUPERVISOR_LOST", "ALR_BRIDGE_LOST")]):
            leaks.append(name)
    rec.check("wh.bad.hb", f"{len(BAD)} bodies that are not the contract's heartbeat (wrong envelope, unknown key, wrong type, pattern or range, a missing required key) change nothing at all", leaks == [], leaks)
    raw_leaks = []
    for name, raw in (("not JSON", b"not json"), ("an empty body", b""), ("a JSON null", b"null"), ("a deeply nested array", b"[" * 200 + b"]" * 200)):
        i6 = len(tap.events)
        try:
            lab.ha.webhook(wid, None, raw=raw)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
        if timer_events(i6):
            raw_leaks.append(name)
    rec.check("wh.bad.raw", "bodies that are not JSON objects (text, empty, null, deeply nested) change nothing", raw_leaks == [], raw_leaks)
    rep.alarm("R230_185_WHILE_GRID_CHARGING", "CRITICAL", "RAISE", lab.utcnow().timestamp(), 0, 0)
    abody = cap.bodies[-1]
    m = c.mark()
    post(abody)
    got = c.wait_event("ALR_SUPERVISOR_ALARM", "RAISE", m, 8)
    rec.check("wh.alarm", "a relayed CRITICAL alarm of the runner raises ALR_SUPERVISOR_ALARM at its level with the runner's text; latch family supervisor; producer SUPERVISOR",
              len(got) == 1 and got[0]["data"]["level"] == "CRITICAL" and got[0]["data"]["producer"] == "SUPERVISOR" and got[0]["data"]["text"] == abody["text"] and c.latches()["supervisor"] == "on", [g["data"] for g in got][:1])
    rec.check("wh.alarm.text", "the relayed key and level are shown in input_text.ecco_alert_supervisor_text", lab.state("input_text.ecco_alert_supervisor_text").startswith("R230_185_WHILE_GRID_CHARGING CRITICAL: "), lab.state("input_text.ecco_alert_supervisor_text"))
    _off_loop(c)
    c.clean(session="on")
    for name, over in (("an INFO", dict(level="INFO")), ("a WARN", dict(level="WARN")), ("a CLEAR", dict(event="CLEAR")), ("a REPEAT", dict(event="REPEAT")), ("a drill", dict(drill=True)), ("a DRILL event", dict(event="DRILL", drill=True))):
        body = dict(abody, **over)
        i7, m7 = len(tap.events), c.mark()
        post(body)
        time.sleep(1.0)
        te = [e for e in timer_events(i7) if e["data"]["entity_id"] == SD]
        be = [e for e in timer_events(i7) if e["data"]["entity_id"] == BD]
        rec.check(f"wh.alarm.life.{name.replace(' ', '_')}", f"{name} alarm record is a sign of life of the bridge only: nothing is raised, the supervisor timer is not restarted, the bridge timer is", c.events("ALR_SUPERVISOR_ALARM", since=m7) == [] and te == [] and len(be) >= 1, (len(te), len(be)))
    BADA = {"an unknown key": dict(abody, x=1), "no schema": {k: v for k, v in abody.items() if k != "schema"}, "a wrong schema": dict(abody, schema="ecco_alert/2"),
            "the old relay shape": {"type": "ecco_alert", "producer": "SUPERVISOR", "key": "ABORT", "level": "CRITICAL", "event": "RAISE", "t": 1.0, "text": "x"}, "a bad alert id": dict(abody, alert_id="xyz"),
            "text of 201 characters": dict(abody, text="x" * 201), "non-ASCII text": dict(abody, text="café"), "escalation 3": dict(abody, escalation=3), "an unknown producer": dict(abody, producer="HUMAN"),
            "a missing drill flag": {k: v for k, v in abody.items() if k != "drill"}, "a bad level": dict(abody, level="LOUD"), "an empty key": dict(abody, key=""), "a negative age": dict(abody, age_s=-1)}
    bl = []
    for name, body in BADA.items():
        i8, m8 = len(tap.events), c.mark()
        post(body)
        time.sleep(0.6)
        if timer_events(i8) or c.events("ALR_SUPERVISOR_ALARM", since=m8):
            bl.append(name)
    rec.check("wh.bad.alarm", f"{len(BADA)} bodies that are not the contract's alarm record change nothing (not even the bridge timer)", bl == [], bl)
    import urllib.request

    i9 = len(tap.events)
    outcome = {}
    for meth in ("PUT", "DELETE", "PATCH"):
        try:
            urllib.request.urlopen(urllib.request.Request(f"{lab.ha.base}/api/webhook/{wid}", data=json.dumps(dict(good, seq=99)).encode(), method=meth, headers={"Content-Type": "application/json"}), timeout=5)
            outcome[meth] = 200
        except Exception as e:  # noqa: BLE001
            outcome[meth] = getattr(e, "code", str(e)[:40])
    time.sleep(0.8)
    rec.check("wh.methods", "a PUT, DELETE or PATCH of a valid heartbeat changes nothing (POST only)", timer_events(i9) == [], (len(timer_events(i9)), outcome))
    rec.note(f"non-POST methods answered {outcome}")
    c.clean()


def s_deadman(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("8 the runner dead-man and the bridge dead-man (offline oracle [7])")
    wid = _webhook_id(lab)
    R, Cap, Clk = _runner_bodies(lab)
    rid = "cccccccccccc"
    cap, rep, em = _emitter(lab, R, Cap, Clk, rid)

    def beat():
        em.beat("RUNNING", False, lab.utcnow().timestamp())
        lab.ha.webhook(wid, cap.bodies[-1])

    def keepalive(seconds):
        for _ in range(int(seconds // 5)):
            time.sleep(5.0)
            rep.alarm("KEEPALIVE", "INFO", "REPEAT", lab.utcnow().timestamp(), 0, 0)
            lab.ha.webhook(wid, cap.bodies[-1])

    lab.set_helper("input_boolean.ecco_commissioning_session", "off")
    rec.note("the runner dead-man automation is mode single with a 90 s tail: each sub-test waits until it is idle (the real engine drops a trigger while a run is busy: see the re-fire check)")
    lab.wait_idle("ecco_alert_deadman_supervisor_fire", 110)
    c.clean(session="on")
    m = c.mark()
    beat()
    keepalive(35)
    got = c.events("ALR_SUPERVISOR_LOST", "RAISE", m)
    rec.check("dm.warn", "a silent runner with a live bridge: the 25 s dead-man fires WARN when nothing is charging (no latch), with the approved text", len(got) == 1 and got[0]["data"]["level"] == "WARN" and c.latches()["deadman"] == "off" and got[0]["data"]["text"] == APPROVED["ALR_SUPERVISOR_LOST"][1],
              [g["data"]["level"] for g in got])
    rec.check("dm.m1", "the drill's M1 is written from the silence", float(lab.state("input_number.ecco_drill_m1_s") or 0) > 0, lab.state("input_number.ecco_drill_m1_s"))
    beat()
    time.sleep(1.5)
    n_clear = len(c.events("ALR_SUPERVISOR_LOST", "CLEAR", m))
    rec.check("dm.clear", "a heartbeat after the dead-man fired ends that alert (CLEAR once)", n_clear == 1, n_clear)
    beat()
    time.sleep(1.2)
    rec.check("dm.clear.once", "and the next heartbeat does not CLEAR again", len(c.events("ALR_SUPERVISOR_LOST", "CLEAR", m)) == n_clear, len(c.events("ALR_SUPERVISOR_LOST", "CLEAR", m)))
    # the runner reports again and goes silent AGAIN 30 s later: the dead-man must alert again (the fire automation is mode single and still holds its 90 s tail from the first fire)
    m2 = c.mark()
    keepalive(85)             # round 2 (MEASURED): the supervisor timer runs about 60 s after a heartbeat, so the second expiry comes 65 to 75 s after the heartbeat that ended the first alert, inside the first run's 90 s tail; the 35 s of round 1 could not see it
    again = c.events("ALR_SUPERVISOR_LOST", "RAISE", m2)
    rec.note("dm.refire: every ALR_SUPERVISOR_LOST event since the first fire (event, level, wall time of the tap): " + json.dumps([(e["data"].get("event"), e["data"].get("level"), (e.get("fired") or "")[11:19]) for e in c.events("ALR_SUPERVISOR_LOST", since=m)]) + f"; the second window started at tap index {m2}")
    rec.check("dm.refire", "the runner reports again, then is silent AGAIN for 25 s while the bridge lives (inside the first run's 90 s tail): the dead-man alerts a second time", len(again) == 1, [e["data"]["level"] for e in again])
    if not again:
        rec.defect("H2-DM-01", "MINOR", "UNATTENDED", "ecco_alert_deadman_supervisor_fire is mode single and its run lasts 90 s (a delay when nothing is charging): a second expiry of the supervisor timer inside those 90 s is dropped silently (max_exceeded silent). A runner that reports once and goes silent again within 90 s of a first alert raises NO second WARN. With a lease open the first run's tail still raises the CRITICAL at +90 s from the FIRST fire (not from the second silence).",
                   "alerts suite section deadman, check dm.refire (MEASURED: no second ALR_SUPERVISOR_LOST event)")
    lab.wait_idle("ecco_alert_deadman_supervisor_fire", 110)
    m3 = c.mark()
    beat()
    keepalive(60)
    st = c.events("ALR_SUPERVISOR_LOST", "RAISE", m3)
    rec.check("dm.stays", "once the first run is over, a new silence of 25 s raises a WARN again and it stays a WARN while nothing charges (no CRITICAL appears in 60 s)", len(st) == 1 and st[0]["data"]["level"] == "WARN" and not [e for e in c.events("ALR_SUPERVISOR_LOST", since=m3) if e["data"]["level"] == "CRITICAL"], [(e["data"]["event"], e["data"]["level"]) for e in c.events("ALR_SUPERVISOR_LOST", since=m3)])
    lab.set_helper("input_boolean.ecco_commissioning_session", "off")      # an EDGE is needed: the session arm starts the timers only when the switch turns on
    lab.wait_idle("ecco_alert_deadman_supervisor_fire", 110)
    c.clean(session="on")
    lab.set_raw(GEN_ACT, "on")
    m = c.mark()
    rec.note(f"dm.critical start: clock {lab.utcnow().strftime('%H:%M:%S')}, supervisor timer {lab.state('timer.ecco_supervisor_deadman')} finishes {lab.attr('timer.ecco_supervisor_deadman', 'finishes_at')}, session {lab.state('input_boolean.ecco_commissioning_session')}, GEN {lab.state(GEN_ACT)}, fire automation current {lab.attr(lab.automation('ecco_alert_deadman_supervisor_fire'), 'current')}")
    keepalive(65)
    rec.note(f"dm.critical end: clock {lab.utcnow().strftime('%H:%M:%S')}, timer {lab.state('timer.ecco_supervisor_deadman')}, events {[(e['fired'][11:19], e['data']['key'], e['data']['event']) for e in c.events(since=m)]}, tap events {len(c.tap.events)} of which timers {[(e['type'], e['fired'][11:19]) for e in c.tap.events[m[0]:] if str(e['type']).startswith('timer.')][:6]}")
    got = c.events("ALR_SUPERVISOR_LOST", "RAISE", m)
    rec.check("dm.critical", "the runner silent while a lease is active is CRITICAL at once (dead-man latch, critical push)", len(got) == 1 and got[0]["data"]["level"] == "CRITICAL" and c.latches()["deadman"] == "on" and bool(c.pushes(m, "critical")),
              ([(e["data"]["key"], e["data"]["event"], e["data"]["level"]) for e in c.events(since=m)], lab.state(GEN_ACT), lab.state("input_text.ecco_alert_keys")))
    tr = lab.ha.ws({"type": "trace/list", "domain": "automation", "item_id": "ecco_alert_deadman_supervisor_fire"}).get("result") or []
    rec.note("dead-man automation runs now stored: " + "; ".join(f"{r['timestamp']['start'][11:19]} {r['script_execution']}" for r in tr))
    _off_loop(c)
    lab.set_helper("input_boolean.ecco_commissioning_session", "off")
    lab.wait_idle("ecco_alert_deadman_supervisor_fire", 110)
    c.clean(session="on")
    m = c.mark()
    time.sleep(64.0)
    sl, bl = c.events("ALR_SUPERVISOR_LOST", "RAISE", m), c.events("ALR_BRIDGE_LOST", "RAISE", m)
    rec.check("dm.rnx1", "RN-X1: both timers expire together after the 60 s grace: the supervisor WARN AND the bridge CRITICAL are both raised (no duplicate-guard swallow)",
              [e["data"]["level"] for e in sl] == ["WARN"] and [e["data"]["level"] for e in bl] == ["CRITICAL"], ([e["data"]["level"] for e in sl], [e["data"]["level"] for e in bl]))
    rec.check("dm.rnx1.loop", "RN-X1: the CRITICAL has its latch, critical push and escalation loop", c.latches()["deadman"] == "on" and lab.state("binary_sensor.ecco_alert_active") == "on" and any("BRIDGE_LOST" in (p.get("title") or "") for p in c.pushes(m, "critical")), c.latches())
    rec.check("dm.bridge.text", "the bridge-lost text is the approved one", bool(bl) and bl[0]["data"]["text"] == APPROVED["ALR_BRIDGE_LOST"][1], [e["data"]["text"] for e in bl][:1])
    m2 = c.mark()
    em.run_id = "dddddddddddd"
    beat()
    time.sleep(1.5)
    rec.check("dm.recover", "a heartbeat ends both lost alerts; the dead-man latch stays for the owner's reset", len(c.events("ALR_BRIDGE_LOST", "CLEAR", m2)) == 1 and len(c.events("ALR_SUPERVISOR_LOST", "CLEAR", m2)) == 1 and c.latches()["deadman"] == "on",
              (len(c.events("ALR_BRIDGE_LOST", "CLEAR", m2)), len(c.events("ALR_SUPERVISOR_LOST", "CLEAR", m2)), c.latches()))
    _off_loop(c)
    lab.wait_idle("ecco_alert_deadman_supervisor_fire", 110)
    c.clean(session="on")
    lab.set_helper("input_boolean.ecco_commissioning_session", "off")
    m = c.mark()
    time.sleep(70.0)
    rec.check("dm.closed", "a session closed before the grace ends: the timers are cancelled and nothing fires", c.events("ALR_SUPERVISOR_LOST", since=m) == [] and c.events("ALR_BRIDGE_LOST", since=m) == [] and lab.state("timer.ecco_supervisor_deadman") == "idle", lab.state("timer.ecco_supervisor_deadman"))
    lab.ha.fire_event("timer.finished", {"entity_id": "timer.ecco_supervisor_deadman"})
    lab.ha.fire_event("timer.finished", {"entity_id": "timer.ecco_bridge_deadman"})
    time.sleep(1.5)
    rec.check("dm.closed.fire", "a dead-man firing with the session off raises nothing", c.events("ALR_SUPERVISOR_LOST", since=m) == [] and c.events("ALR_BRIDGE_LOST", since=m) == [], "")
    c.clean()


def s_resync(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("9 resync 60 s after an automation reload (offline oracle [8] and HA-12); the reload is real")
    c.clean()
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "on")
    time.sleep(2.0)
    ack(c)
    time.sleep(40.0)
    m = c.mark()
    n_push = len([p for p in c.pushes(0, "critical") if "LEASE_OVERDUE" in (p.get("title") or "")])
    lab.call("automation", "reload")
    time.sleep(54.0)
    rec.check("resync.wait", "nothing is re-listed before 60 s after the reload", len(c.events("ALR_LEASE_OVERDUE", since=m)) == 0, len(c.events("ALR_LEASE_OVERDUE", since=m)))
    # the session is opened only now: its own 60 s grace would otherwise run out BEFORE the resync, raise a newer alert and (correctly: HA-12) make the acknowledgement older than the latest raise
    lab.set_helper("input_boolean.ecco_commissioning_session", "on")
    time.sleep(14.0)
    got = c.events("ALR_LEASE_OVERDUE", since=m)
    n_push2 = len([p for p in c.pushes(0, "critical") if "LEASE_OVERDUE" in (p.get("title") or "")])
    rec.check("resync.relist", "after 60 s a still-true alert is listed again and its notice is back", len(got) >= 1 and c.notice("ALR_LEASE_OVERDUE") is not None and "LEASE_OVERDUE" in c.keys(), (len(got), c.keys()))
    rec.check("resync.ha12", "HA-12: it had been ACKNOWLEDGED before the reload, so it does not ring again (no new critical push)", n_push2 == n_push, (n_push, n_push2))
    rec.check("resync.timers", "the runner timers are re-armed with the 60 s grace and the owner is told (session on)", lab.state("timer.ecco_supervisor_deadman") == "active" and any("restarted or reloaded" in (p.get("title") or "") for p in c.pushes(m)),
              (lab.state("timer.ecco_supervisor_deadman"), [p.get("title") for p in c.pushes(m)][:3]))
    c.clean()
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "on")
    time.sleep(2.0)
    m = c.mark()
    lab.call("automation", "reload")
    time.sleep(72.0)
    late = [p for p in c.pushes(m, "critical") if "LEASE_OVERDUE" in (p.get("title") or "")]
    rec.check("resync.unacked", "HA-12: an alert that was NOT acknowledged before the reload rings again (new critical pushes and the loop)", len(late) >= 2, len(late))
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "off")
    time.sleep(2.0)
    c.clean()


def s_long(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("10 the long timers: unattended readiness lost after 10 minutes, the dead-man pre-alert repeats every 5 minutes (offline oracle HA-08)")
    c.clean()
    m = c.mark()
    lab.set_helper("input_boolean.ecco_gentle_unattended_allowed", "on")
    lab.set_raw(ARM, "on")
    lab.set_raw(SUP, "SUSPECT")
    t0 = time.time()
    time.sleep(8.0)
    rec.check("long.pre.raise", "the dead-man pre-alert (WARN) is raised once at once", len(c.events("ALR_DEADMAN_PRE", "RAISE", m)) == 1, len(c.events("ALR_DEADMAN_PRE", "RAISE", m)))
    time.sleep(max(0.0, 540.0 - (time.time() - t0)))
    rec.check("long.ready.early", "not ready for 9 minutes (a flicker or a restart in progress) is not yet a notice", c.events("ALR_READINESS_LOST", since=m) == [], len(c.events("ALR_READINESS_LOST", since=m)))
    time.sleep(max(0.0, 615.0 - (time.time() - t0)))
    got = c.events("ALR_READINESS_LOST", "RAISE", m)
    # ramp25 round 3 (DEF-R3-RL): once the tonight sensor of the gentle-ha package is installed the warning is quiet while it reads READY or IDLE and while the Gentle charge flag is on. This case holds the supervision
    # at SUSPECT, which the tonight sensor lists as a blocker (it reads NOT_READY or ASKED, never READY or IDLE) with the lease flag off, so the warning must still be raised; the readings are recorded for a later reader.
    rec.note(f"readiness lost case: sensor.ecco_gentle_tonight reads {lab.state('sensor.ecco_gentle_tonight')!r} (absent or unknown before the package is installed), the Gentle charge flag reads {lab.state(dz('binary_sensor', 'gentle_charge_active'))!r}")
    rec.check("long.ready.raise", "not ready for 10 minutes while unattended Gentle is allowed raises ONE WARN (a high-priority push, a persistent notice, wording rules hold)", len(got) == 1 and got[0]["data"]["level"] == "WARN"
              and text_problems(got[0]["data"]["text"]) == [] and c.notice("ALR_READINESS_LOST") is not None, [g["data"] for g in got][:1])
    rep = c.events("ALR_DEADMAN_PRE", "REPEAT", m)
    rec.check("long.pre.repeat", "the pre-alert repeats on the 5-minute clock (two or three repeats within 10.3 minutes), each a WARN", len(rep) in (2, 3) and all(r["data"]["level"] == "WARN" for r in rep), [round(r["rx"] - t0) for r in rep])
    gaps = [round(b["rx"] - a["rx"]) for a, b in zip(rep, rep[1:])]
    rec.check("long.pre.gap", "and the repeats are 300 s apart", bool(gaps) and all(295 <= g <= 305 for g in gaps), gaps)
    rec.check("long.nolatch", "no latch and no critical push for the WARN alerts", c.latches() == {f: "off" for f in LATCHES} and not c.pushes(m, "critical"), c.latches())
    lab.set_raw(SUP, "SUPERVISED")
    time.sleep(3.0)
    lab.set_helper("input_boolean.ecco_gentle_unattended_allowed", "off")
    time.sleep(35.0)
    rec.check("long.clear", "when the causes end both WARN alerts clear and their notices are dismissed", len(c.events("ALR_READINESS_LOST", "CLEAR", m)) == 1 and len(c.events("ALR_DEADMAN_PRE", "CLEAR", m)) == 1 and c.notice("ALR_READINESS_LOST") is None, "")
    c.clean()


def s_cat2(c) -> None:
    """The conditions the catalogue section does not drive: the 60 s dongle-unavailable alarm, the charging net, the inventory expiry, and the two event alerts (counter rises)."""
    lab, rec = c.lab, c.rec
    rec.section("1b the dongle-unavailable alarm, the charging net, the inventory notice, the event alerts")
    from .alertlib import APPROVED
    # ALR_DONGLE_UNAVAILABLE: 59 s is not yet an alert, 60 s is; a 30 s blip never alerts; back clears after the 10 s delay_off
    c.clean()
    m = c.mark()
    lab.engine(telemetry_online=False)
    time.sleep(50.0)
    rec.check("cat2.dongle.early", "dongle unavailable: 50 s is not yet an alert", c.events("ALR_DONGLE_UNAVAILABLE", since=m) == [], len(c.events("ALR_DONGLE_UNAVAILABLE", since=m)))
    got = c.wait_event("ALR_DONGLE_UNAVAILABLE", "RAISE", m, 30)
    e = got[0]["data"] if got else {}
    rec.check("cat2.dongle.raise", "dongle unavailable: 60 s raises ALARM (hazard latch, critical push, the approved text)", len(got) == 1 and e.get("level") == "ALARM" and e.get("text") == APPROVED["ALR_DONGLE_UNAVAILABLE"][1] and c.latches()["hazard"] == "on" and bool(c.pushes(m, "critical")), e.get("level"))
    lab.engine(telemetry_online=True)
    cl = c.wait_event("ALR_DONGLE_UNAVAILABLE", "CLEAR", m, 30)
    rec.check("cat2.dongle.clear", "telemetry back clears it (CLEAR event after the 10 s delay)", len(cl) == 1, len(cl))
    _off_loop(c)
    c.clean()
    m = c.mark()
    lab.engine(telemetry_online=False)
    time.sleep(30.0)
    lab.engine(telemetry_online=True)
    time.sleep(75.0)
    rec.check("cat2.dongle.blip", "dongle unavailable: a 30 s blip (a Home Assistant restart, a Wi-Fi drop) never alerts", c.events("ALR_DONGLE_UNAVAILABLE", since=m) == [], len(c.events("ALR_DONGLE_UNAVAILABLE", since=m)))
    c.clean()
    m = c.mark()
    lab.set_raw(SUP, "unavailable")
    got = c.wait_event("ALR_DONGLE_UNAVAILABLE", "RAISE", m, 75)
    rec.check("cat2.dongle.sup", "the supervision state unavailable also counts after 60 s", len(got) == 1, len(got))
    lab.set_raw(SUP, "SUPERVISED")
    _off_loop(c)
    # the charging net: gated on the session, night only (PV below 100 W), 300 W
    c.clean(session="off")
    lab.scenario("native_charge_185")
    m = c.mark()
    time.sleep(25.0)
    rec.check("cat2.net.off", "charging net: outside a commissioning session the inverter's own night charge raises nothing", c.events("ALR_CHARGE_NO_LEASE", since=m) == [], len(c.events("ALR_CHARGE_NO_LEASE", since=m)))
    lab.set_helper("input_boolean.ecco_commissioning_session", "on")
    got = c.wait_event("ALR_CHARGE_NO_LEASE", "RAISE", m, 40)
    e = got[0]["data"] if got else {}
    rec.check("cat2.net.on", "with a session open the native charge at night with no ECCO lease raises ALARM with the approved text (hazard latch)", len(got) == 1 and e.get("level") == "ALARM" and e.get("text") == APPROVED["ALR_CHARGE_NO_LEASE"][1] and c.latches()["hazard"] == "on", e.get("level"))
    lab.engine(pv_w=3000)
    cl = c.wait_event("ALR_CHARGE_NO_LEASE", "CLEAR", m, 40)
    rec.check("cat2.net.pv", "solar charging by day (PV 3 kW) is never a fault: the alert clears when PV covers it", len(cl) == 1, len(cl))
    _off_loop(c)
    c.clean()
    # the inventory notice
    rec_line = lambda d: f"inv1|d={d}|e=0|w=0|u=0/0|a=0/0|h=0|c=1"  # noqa: E731
    today = lab.tpl("{{ now().strftime('%Y%m%d') }}")
    for days, want in ((22, False), (23, True), (29, True), (31, True)):
        c.clean()
        lab.set_helper("input_text.ecco_legacy_inventory_record", rec_line(today))      # back to a fresh record first: the condition must go off so that the next age is an edge
        time.sleep(3.0)
        d = lab.tpl("{{ (now() - timedelta(days=%d)).strftime('%%Y%%m%%d') }}" % days)
        m = c.mark()
        lab.set_helper("input_text.ecco_legacy_inventory_record", rec_line(d))
        time.sleep(4.0)
        got = c.events("ALR_INVENTORY_EXPIRING", "RAISE", m)
        txt = got[0]["data"]["text"] if got else ""
        good = (len(got) == 1 and got[0]["data"]["level"] == "WARN" and text_problems(txt) == [] and c.notice("ALR_INVENTORY_EXPIRING") is not None and
                (("expired" in txt) if days > 30 else (f"{days} days" in txt and "expires at 30 days" in txt))) if want else got == []
        rec.check(f"cat2.inventory.{days}", f"inventory record {days} days old: " + ("a WARN notice that says what to do" if want else "no notice"), good, txt[:120] if got else len(got))
    lab.set_helper("input_text.ecco_legacy_inventory_record", rec_line(today))
    # the event alerts: a counter that rises
    c.clean()
    lab.set_raw(CNT, "0")
    time.sleep(1.0)
    lab.set_raw(REQ, "on")
    lab.set_raw(RST, "PROTECTED")
    m = c.mark()
    lab.set_raw(CNT, "1")
    got = c.wait_event("ALR_GRID_RETICKED_WHILE_LATCHED", "RAISE", m, 10)
    e = got[0]["data"] if got else {}
    rec.check("cat2.reticked", "a change while ECCO is latched raises CRITICAL ALR_GRID_RETICKED_WHILE_LATCHED with the approved text (hazard latch) and no ALR_UNEXPLAINED_CHANGE", len(got) == 1 and e.get("level") == "CRITICAL" and e.get("text") == APPROVED["ALR_GRID_RETICKED_WHILE_LATCHED"][1]
              and c.events("ALR_UNEXPLAINED_CHANGE", since=m) == [] and c.latches()["hazard"] == "on", (e.get("level"), e.get("event")))
    _off_loop(c)
    c.clean()
    lab.set_raw(CNT, "0")
    lab.set_raw(REQ, "unknown")
    time.sleep(1.0)
    m = c.mark()
    lab.set_raw(CNT, "1")
    got = c.wait_event("ALR_GRID_RETICKED_WHILE_LATCHED", "RAISE", m, 10)
    rec.check("cat2.reticked.unknown", "an UNREADABLE dongle latch counts as latched for that alert (fail closed)", len(got) == 1 and c.events("ALR_UNEXPLAINED_CHANGE", since=m) == [], len(got))
    _off_loop(c)
    c.clean()
    lab.set_raw(CNT, "0")
    lab.set_raw(REQ, "off")
    time.sleep(1.0)
    m = c.mark()
    lab.set_raw(CNT, "1")
    got = c.wait_event("ALR_UNEXPLAINED_CHANGE", "RAISE", m, 10)
    e = got[0]["data"] if got else {}
    rec.check("cat2.unexplained", "a change while the latch is off raises WARN ALR_UNEXPLAINED_CHANGE once with the approved text; no latch, no reticked alert", len(got) == 1 and e.get("level") == "WARN" and e.get("text") == APPROVED["ALR_UNEXPLAINED_CHANGE"][1]
              and c.latches()["hazard"] == "off" and c.events("ALR_GRID_RETICKED_WHILE_LATCHED", since=m) == [], (e.get("level"), e.get("event")))
    m = c.mark()
    lab.set_raw(CNT, "unavailable")
    lab.set_raw(CNT, "1")
    lab.set_raw(CNT, "0")
    time.sleep(2.0)
    rec.check("cat2.counter.noise", "the counter returning from unavailable, or falling, is not a change", c.events("ALR_UNEXPLAINED_CHANGE", since=m) == [] and c.events("ALR_GRID_RETICKED_WHILE_LATCHED", since=m) == [], len(c.events(since=m)))
    c.clean()


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
# 12 the import rule of 20 Dec 2026 (owner decision), level changed on 21 Dec 2026 (owner decision): WARN above 11 kW for 10 s (ALR_IMPORT_HIGH; an ALARM before 21 Dec), WARN above 10.5 kW for two minutes (ALR_IMPORT_ELEVATED)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
IMP_GRID = "sensor.ecco_grid_power"
IMP_H1 = "binary_sensor.ecco_alert_h1_import_high"
IMP_H1B = "binary_sensor.ecco_alert_h1b_import_elevated"
IMP_KEYS = ("ALR_IMPORT_ELEVATED", "ALR_IMPORT_HIGH")
IMP_CLAMP = "ecco_grid_power_ct_clamp"
PEAKS = (10697, 10660, 10651, 10672, 10521)        # the measured peaks of the owner's night of 20 Dec 2026 (W); the gaps between them read 9.8 kW


def _imp_quiet(c, m) -> bool:
    """Nothing at all since the mark: no event of any key, no push, no key listed, no latch, both import sensors off."""
    lab = c.lab
    return (c.events(since=m) == [] and not c.pushes(m) and c.keys() == [] and c.only_latch(None) and lab.state(IMP_H1) == "off" and lab.state(IMP_H1B) in ("off", "unknown")
            and lab.state("binary_sensor.ecco_alert_active") == "off")      # a delayed template sensor reads unknown (not on) until its first change settles, for the first minute after a start


def s_import(c) -> None:
    """The alert thresholds of 20 Dec 2026 on the real engine. Scenario ids for ECCO_CASES: ab, c, d, e, f, g, h1, h2, h3 (offline oracle: test_ecco_alert_path.py, the import block)."""
    import os

    from .suite_alerts import _check_text

    lab, rec = c.lab, c.rec
    only = {x for x in os.environ.get("ECCO_CASES", "").split(",") if x}

    def want(i: str) -> bool:
        return not only or i in only

    rec.section("12 the import rule: WARN above 11 kW for 10 s, WARN above 10.5 kW for two minutes (owner decisions 20 and 21 Dec 2026)")
    rec.note("lever: the simulated house load (engine house_w); sensor.ecco_grid_power follows it (the check below reads it back). Time is real: the 2 minute delay, the 5 minute repeat and the 60 s clear are waited for, not shortened.")

    # ---- (a) and (b): 10.6 kW for 100 s, then on to 140 s and the whole life of the WARN
    if want("ab"):
        c.clean()
        m = c.mark()
        t_set = time.time()
        lab.engine(house_w=10600)
        time.sleep(3.0)
        g = float(lab.state(IMP_GRID) or 0)
        rec.check("import.a.reads", "the simulated house load of 10.6 kW reads as about 10.6 kW on sensor.ecco_grid_power", 10500 < g < 10700, g)
        time.sleep(max(0.0, 100.0 - (time.time() - t_set)))
        rec.check("import.a.quiet", "(a) 10.6 kW for 100 s: no alert, no notification, the key list is empty, neither import sensor reads on", _imp_quiet(c, m), (c.events(since=m)[:1], len(c.pushes(m)), c.keys(), lab.state(IMP_H1B)))
        got = c.wait_event("ALR_IMPORT_ELEVATED", "RAISE", m, 80)
        t_raise = got[0]["rx"] - t_set if got else None
        rec.check("import.b.raise", "(b) 10.6 kW held: ONE WARN ALR_IMPORT_ELEVATED is raised, about two minutes (115 to 135 s) after the import crossed the line", len(got) == 1 and (got[0]["data"] or {}).get("level") == "WARN" and t_raise is not None and 115 <= t_raise <= 135,
                  (len(got), t_raise))
        if len(got) != 1:
            c.clean()
            lab.engine(house_w=450)
        else:
            e = got[0]["data"]
            time.sleep(1.5)
            rec.check("import.b.event", "the ecco_alert event carries exactly the schema keys, a 12 hex id, producer HA_ECCO, no drill, source the WARN sensor", set(e) == EVENT_KEYS and len(str(e["alert_id"])) == 12 and e["drill"] is False and e["producer"] == "HA_ECCO" and e["source"] == IMP_H1B, sorted(e))
            _check_text(rec, "import.b", "ALR_IMPORT_ELEVATED", e["text"], None)
            ps = c.pushes(m)
            p = ps[0] if ps else {}
            d = p.get("data") or {}
            rec.check("import.b.push", "ONE high-priority push (time-sensitive, tag ecco_alert_info, titled ECCO IMPORT_ELEVATED), no alarm stream, no critical push, no ACK action, the alert text as message",
                      len(ps) == 1 and push_class(p) == "high" and d.get("priority") == "high" and d.get("tag") == "ecco_alert_info" and "channel" not in d and "actions" not in d and p.get("title") == "ECCO IMPORT_ELEVATED" and p.get("message") == e["text"],
                      [(push_class(x), x.get("title")) for x in ps])
            rec.check("import.b.nolatch", "no latch (the WARN never latches), the alert-active summary stays off, the escalation loop is not running, the 11 kW sensor is off, a persistent notice stands and the key is listed",
                      c.only_latch(None) and lab.state("binary_sensor.ecco_alert_active") == "off" and lab.state("script.ecco_alert_escalation") == "off" and lab.state(IMP_H1) == "off" and c.notice("ALR_IMPORT_ELEVATED") is not None
                      and c.keys() == ["IMPORT_ELEVATED"] and c.events("ALR_IMPORT_HIGH", since=m) == [], (c.latches(), c.keys()))
            m2 = c.mark()
            r1 = c.wait_event("ALR_IMPORT_ELEVATED", "REPEAT", m2, 330)
            m3 = c.mark()
            r2 = c.wait_event("ALR_IMPORT_ELEVATED", "REPEAT", m3, 330)
            gap = (r2[0]["rx"] - r1[0]["rx"]) if (r1 and r2) else None
            ps2 = c.pushes(m)
            rec.check("import.b.repeat", "the WARN repeats at every 5 minute mark while it holds: two REPEAT events 285 to 315 s apart, one high push each, never critical", bool(r1) and bool(r2) and gap is not None and 285 <= gap <= 315 and len(ps2) == 3
                      and not [x for x in ps2 if push_class(x) == "critical"], (bool(r1), bool(r2), gap, len(ps2)))
            t_drop = time.time()
            lab.engine(house_w=9800)
            cl = c.wait_event("ALR_IMPORT_ELEVATED", "CLEAR", m3, 120)
            t_clear = cl[0]["rx"] - t_drop if cl else None
            time.sleep(1.0)
            rec.check("import.b.clear", "the import back at 9.8 kW: the WARN is cleared 25 to 45 s later (the 30 s clear delay), its notice dismissed and the key forgotten; no latch was ever set",
                      len(cl) == 1 and t_clear is not None and 25 <= t_clear <= 45 and c.notice("ALR_IMPORT_ELEVATED") is None and c.keys() == [] and c.only_latch(None), (len(cl), t_clear, c.keys()))
            rec.note("repeat-stops-after-clear is not waited for here (another 5 minutes); it is covered by the offline simulator suite (import elevated: and it stops repeating once it has cleared)")
            lab.engine(house_w=450)
            c.clean()

    # ---- (c) 11.2 kW for 12 s: ONE WARN (owner decision 21 Dec 2026: the 11 kW rule is a warning; it was an ALARM with a latch and a 30 s repeat before)
    if want("c"):
        c.clean()
        m = c.mark()
        lab.engine(house_w=11200)
        got = c.wait_event("ALR_IMPORT_HIGH", "RAISE", m, 25)
        time.sleep(2.0)
        lab.engine(house_w=450)
        e = got[0]["data"] if got else {}
        ps = c.pushes(m)
        p = ps[0] if ps else {}
        d = p.get("data") or {}
        rec.check("import.c.raise", "(c) 11.2 kW: ONE WARN ALR_IMPORT_HIGH (level WARN, not ALARM) with the approved 11 kW text, ONE high-priority push (time-sensitive, tag ecco_alert_info, titled ECCO IMPORT_HIGH, no alarm stream, no critical push, no ACK action), "
                  "a persistent notice, NO latch, and NO ALR_IMPORT_ELEVATED",
                  len(got) == 1 and e.get("level") == "WARN" and e.get("text") == APPROVED["ALR_IMPORT_HIGH"][1] and c.only_latch(None) and not c.pushes(m, level="critical")
                  and len(ps) == 1 and push_class(p) == "high" and d.get("priority") == "high" and d.get("tag") == "ecco_alert_info" and "channel" not in d and "actions" not in d and p.get("title") == "ECCO IMPORT_HIGH" and p.get("message") == e.get("text")
                  and c.notice("ALR_IMPORT_HIGH") is not None and c.events("ALR_IMPORT_ELEVATED", since=m) == [], (len(got), e.get("level"), c.latches(), [(push_class(x), x.get("title")) for x in ps]))
        t0 = time.time()
        time.sleep(max(0.0, 65.0 - (time.time() - t0)))
        cl = c.events("ALR_IMPORT_HIGH", "CLEAR", m)
        rec.check("import.c.norepeat", "no repeat and no escalation: in the next 65 s (the import fell back after 2 s and the sensor cleared 10 s later) no critical push, no REPEAT event, ONE push in all, the escalation script is off, no latch was ever set; "
                  "the CLEAR event is level WARN, the notice is dismissed and the key forgotten",
                  not c.pushes(m, level="critical") and c.events("ALR_IMPORT_HIGH", "REPEAT", m) == [] and len(c.pushes(m)) == 1 and lab.state("script.ecco_alert_escalation") == "off" and c.only_latch(None)
                  and len(cl) == 1 and (cl[0]["data"] or {}).get("level") == "WARN" and c.notice("ALR_IMPORT_HIGH") is None and "IMPORT_HIGH" not in c.keys(),
                  (len(c.pushes(m)), [(x["data"] or {}).get("event") for x in c.events("ALR_IMPORT_HIGH", since=m)], c.latches(), c.keys()))
        _off_loop(c)      # defensive: stops the escalation loop of an ALARM if the rule were ever wrong, so that the next scenarios start quiet
        c.clean()

    # ---- (d) 11.2 kW for 5 s: nothing
    if want("d"):
        c.clean()
        m = c.mark()
        lab.engine(house_w=11200)
        time.sleep(5.0)
        lab.engine(house_w=450)
        time.sleep(30.0)
        rec.check("import.d.quiet", "(d) 11.2 kW for 5 s: nothing at all (a spike shorter than the 10 s delay)", _imp_quiet(c, m), (c.events(since=m)[:1], len(c.pushes(m))))
        c.clean()

    # ---- (e) the owner's real night: 30 s peaks of 10.5 to 10.7 kW with gaps at 9.8 kW
    if want("e"):
        c.clean()
        m = c.mark()
        seen_h1b = []
        for pk in PEAKS:
            lab.engine(house_w=pk)
            time.sleep(30.0)
            seen_h1b.append((lab.state(IMP_H1B), lab.state(IMP_H1), round(float(lab.state(IMP_GRID) or 0))))
            lab.engine(house_w=9800)
            time.sleep(20.0)
        rec.check("import.e.quiet", "(e) the owner's night (peaks of 10697, 10660, 10651, 10672 and 10521 W for 30 s each, gaps at 9.8 kW): nothing at all, both import sensors read off at the end of every peak",
                  _imp_quiet(c, m) and all(x[0] == "off" and x[1] == "off" for x in seen_h1b), (c.events(since=m)[:1], len(c.pushes(m)), seen_h1b))
        c.clean()

    # ---- (f) grid power unavailable: nothing
    if want("f"):
        c.clean()
        m = c.mark()
        lab.condition([IMP_CLAMP], "unavailable")
        lab.engine(house_w=11500)
        time.sleep(3.0)
        st = lab.state(IMP_GRID)
        time.sleep(147.0)
        rec.check("import.f.quiet", "(f) the CT reading unavailable (so sensor.ecco_grid_power is unavailable) while the simulated house load is 11.5 kW, for 150 s: nothing at all, as before (it reads 0 W)", st in ("unavailable", "unknown") and _imp_quiet(c, m), (st, c.events(since=m)[:1], len(c.pushes(m))))
        lab.condition([IMP_CLAMP], "ok")
        lab.engine(house_w=450)
        c.clean()

    # ---- (g) the reset: refused while the 11 kW sensor is on (the latch in this scenario is the other alert's: the 11 kW rule sets none), allowed while only the 10.5 kW WARN is on
    if want("g"):
        c.clean()
        lab.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
        lab.engine(house_w=11500)
        ok_on = lab.wait_state(IMP_H1, "on", 25)
        lab.run_script("ecco_alert_reset", {"verified_at_display": True})
        time.sleep(1.0)
        rec.check("import.g.refused", "(g) the reset is REFUSED while the 11 kW import sensor is on (the other alert's hazard latch stays; the gate is unchanged by the WARN decision of 21 Dec 2026)", ok_on and c.latches()["hazard"] == "on", (ok_on, c.latches()))
        _off_loop(c)
        lab.engine(house_w=10700)
        ok_off = lab.wait_state(IMP_H1, "off", 30)
        ok_warn = lab.wait_state(IMP_H1B, "on", 160)
        lab.run_script("ecco_alert_reset", {"verified_at_display": True})
        time.sleep(1.5)
        rec.check("import.g.allowed", "while only the 10.5 kW WARN is on (10.7 kW, the 11 kW sensor off) the reset is ALLOWED: the latch is cleared and the key list emptied; the WARN does not block it",
                  ok_off and ok_warn and c.only_latch(None) and lab.state("binary_sensor.ecco_alert_active") == "off" and lab.state(IMP_H1B) == "on" and "IMPORT_ELEVATED" not in c.keys(), (ok_off, ok_warn, c.latches(), c.keys()))
        lab.engine(house_w=450)
        # Let the 10.5 kW sensor read off (its 30 s clear delay) before the next case: h1 needs its own off-to-on edge, else the dip is too short and its first RAISE never comes (carry-over, as case h1 ends below).
        lab.wait_state(IMP_H1B, "off", 60)
        c.clean()

    # ---- (h1) an automation reload with the WARN open: the resync lists it again like the other keys
    if want("h1"):
        c.clean()
        m = c.mark()
        lab.engine(house_w=10700)
        got = c.wait_event("ALR_IMPORT_ELEVATED", "RAISE", m, 160)
        m2 = c.mark()
        n_push = len(c.pushes(m))
        lab.call("automation", "reload")
        time.sleep(75.0)
        ev2 = c.events("ALR_IMPORT_ELEVATED", since=m2)
        rec.check("import.h1.resync", "(h) an automation reload with the WARN open: 60 s later the resync lists it again (an event, the key listed, its notice back), no latch, nothing critical, and the WARN sensor still reads on",
                  len(got) == 1 and len(ev2) >= 1 and "IMPORT_ELEVATED" in c.keys() and c.notice("ALR_IMPORT_ELEVATED") is not None and c.only_latch(None) and not c.pushes(m, level="critical") and lab.state(IMP_H1B) == "on",
                  (len(got), [(x["data"] or {}).get("event") for x in ev2], c.keys(), c.latches()))
        rec.note(f"pushes for the WARN: {n_push} before the reload, {len(c.pushes(m))} after it (the resync is quiet for a key whose last alarm was acknowledged, as for every key)")
        lab.engine(house_w=450)
        lab.wait_state(IMP_H1B, "off", 60)
        c.clean()

    # ---- (h2) a graceful restart of Home Assistant with the WARN open and the import still high
    if want("h2"):
        c.clean()
        m = c.mark()
        lab.engine(house_w=10700)
        got0 = c.wait_event("ALR_IMPORT_ELEVATED", "RAISE", m, 160)
        r = lab.restart("graceful", down_s=8.0)
        rec.check("import.h2.up", "(h) Home Assistant restarts gracefully with the WARN open and the simulated house load still at 10.7 kW", bool((r.get("start") or {}).get("running")) and len(got0) == 1, r)
        lab.wait_for(lambda: lab.state("binary_sensor.ecco_alert_path_ready") is not None, 60)
        c2 = make_ctx(lab, rec)
        m = c2.mark()
        time.sleep(80.0)
        ev2 = c2.events("ALR_IMPORT_ELEVATED", since=m)
        rec.check("import.h2.after", "after the restart the open WARN is listed again by the 60 s start-up resync (an event, the key listed, its notice back), the sensor reads on again, no latch, nothing critical, no alarm",
                  len(ev2) >= 1 and "IMPORT_ELEVATED" in c2.keys() and c2.notice("ALR_IMPORT_ELEVATED") is not None and lab.state(IMP_H1B) == "on" and c2.only_latch(None) and not c2.pushes(m, level="critical")
                  and c2.events("ALR_IMPORT_HIGH", since=m) == [], ([((x["data"] or {}).get("event")) for x in ev2], c2.keys(), c2.latches(), lab.state(IMP_H1B), lab.state(IMP_GRID)))
        lab.engine(house_w=9800)
        lab.wait_state(IMP_H1B, "off", 60)
        c2.clean()

    # ---- (h3) a graceful restart with the WARN just cleared (its 30 s clear delay still running at the restart): the restored sensor must not list a WARN that is gone
    if want("h3"):
        c.clean()
        lab.engine(house_w=10700)
        lab.wait_state(IMP_H1B, "on", 160)
        lab.engine(house_w=450)
        time.sleep(3.0)
        r = lab.restart("graceful", down_s=8.0)
        rec.check("import.h3.up", "(h) Home Assistant restarts gracefully while the WARN is open but the import is already back at 0.45 kW (the sensor's clear delay is still running)", bool((r.get("start") or {}).get("running")), r)
        lab.wait_for(lambda: lab.state("binary_sensor.ecco_alert_path_ready") is not None, 60)
        c3 = make_ctx(lab, rec)
        m = c3.mark()
        time.sleep(100.0)
        ev3 = [x for x in c3.events(since=m) if (x["data"] or {}).get("key") == "ALR_IMPORT_ELEVATED"]
        rec.check("import.h3.gone", "the sensor restored as on turns off by itself 30 s after the start, so the 60 s resync finds nothing to list: no alert push, no key, no latch, the sensor reads off",
                  lab.state(IMP_H1B) == "off" and "IMPORT_ELEVATED" not in c3.keys() and c3.only_latch(None) and not [p for p in c3.pushes(m) if "IMPORT_ELEVATED" in str(p.get("title"))],
                  (lab.state(IMP_H1B), c3.keys(), [((x["data"] or {}).get("event")) for x in ev3]))
        c3.clean()


def s_outcome(c) -> None:
    """HF-4-R2 (25 Dec 2026) on the REAL engine: the restore-owed sensor of the session outcome package reads its OWN published state. A refused Start ("REJECTED - Free Power already
    active", which the dongle leaves over a stuck restore status and, in a lockout, never rewrites) must keep a notice that already stands, and must never start one. The offline model is
    recalled behaviour; this section is the first run of that package on a real core (the self-reading template, its 10 minute delay_on and its 30 s delay_off). Free Power only (the Dump
    sensor is the same text with the Dump words); takes about 17 minutes of real time because the owed notice needs 10 minutes of a stuck status."""
    lab, rec = c.lab, c.rec
    rec.section("outcome the restore-owed sensor reads its own state: a refused Start keeps a standing notice and never starts one (HF-4-R2)")
    key = "ALR_FREE_POWER_RESTORE_OWED"
    owed = "binary_sensor.ecco_session_outcome_free_power_restore_owed"
    st, sn = dz("sensor", "free_power_status"), dz("binary_sensor", "free_power_snapshot_valid")
    stuck = "OPERATOR DECISION REQUIRED - automatic recovery is blocked; Review Live State before retrying"
    already = "REJECTED - Free Power already active"
    put_back = "RESTORED OK - original inverter settings verified"

    def hold(pairs, secs, until=None, every=10.0) -> bool:
        """Write the raw states again every `every` s (an identical value is no state change) for `secs` s, or until `until()` holds; True if it held."""
        t0 = time.time()
        while True:
            for e, v in pairs:
                lab.set_raw(e, v)
            if until is not None and until():
                return True
            if time.time() - t0 >= secs:
                return bool(until()) if until is not None else False
            time.sleep(every)

    c.clean()
    # MEASURED 25 Dec 2026 (run defectso): a template sensor with a delay reads unknown, not off, until its first delayed render on the real core; the offline model reads off at once. Never on is the point.
    rec.check("outcome.exists", "the restore-owed sensor of Free Power exists on the real engine and does not read on (a delayed template sensor may read unknown until its first render)", lab.state(owed) in ("off", "unknown"), lab.state(owed))
    m = c.mark()
    hold([(sn, "on"), (st, already)], 80.0)
    rec.check("outcome.never", "the refusal text alone with a held snapshot starts nothing: after 80 s the sensor reads off and no event of the key exists", lab.state(owed) == "off" and not c.events(key, since=m), (lab.state(owed), len(c.events(key, since=m))))
    got_on = hold([(sn, "on"), (st, stuck)], 700.0, until=lambda: lab.state(owed) == "on")
    got = c.wait_event(key, "RAISE", m, 20)
    rec.check("outcome.raise", "a stuck restore status with the snapshot held turns the sensor on after 10 minutes and raises ONE WARN", got_on and len(got) == 1 and (got[0]["data"] or {}).get("level") == "WARN", (lab.state(owed), len(got)))
    hold([(sn, "on"), (st, already)], 100.0)
    rec.check("outcome.kept", "a Start pressed while the lease is active (the status REJECTED - Free Power already active) keeps the standing notice: the sensor still reads on after 100 s, no CLEAR, not raised twice",
              lab.state(owed) == "on" and not c.events(key, "CLEAR", m) and len(c.events(key, "RAISE", m)) == 1 and c.notice(key) is not None, (lab.state(owed), len(c.events(key, "CLEAR", m)), len(c.events(key, "RAISE", m))))
    # DEF-R2 and DEF-R3 (review round 4; BUILT, NOT YET RUN on the engine): another refusal text and a dropped link keep a notice that stands (the firmware does not rewrite the status after a refused press)
    hold([(sn, "on"), (st, "REJECTED - another inverter write is active")], 80.0)
    rec.check("outcome.kept2", "another refusal text (REJECTED - another inverter write is active) keeps the standing notice too: still on after 80 s, no CLEAR, not raised twice",
              lab.state(owed) == "on" and not c.events(key, "CLEAR", m) and len(c.events(key, "RAISE", m)) == 1, (lab.state(owed), len(c.events(key, "CLEAR", m)), len(c.events(key, "RAISE", m))))
    lab.set_raw(sn, "unavailable")
    lab.set_raw(st, "unavailable")
    time.sleep(60.0)                         # longer than the sensor's 30 s delay_off
    rec.check("outcome.drop", "the snapshot flag and the status unavailable for 60 s (a dropped link) keep the standing notice: the sensor still reads on, no CLEAR, not raised twice",
              lab.state(owed) == "on" and not c.events(key, "CLEAR", m) and len(c.events(key, "RAISE", m)) == 1 and c.notice(key) is not None, (lab.state(owed), len(c.events(key, "CLEAR", m)), len(c.events(key, "RAISE", m))))
    hold([(sn, "on"), (st, already)], 60.0)
    rec.check("outcome.back", "the link is back with the refusal text and the snapshot held: the notice still stands (no CLEAR, one RAISE)",
              lab.state(owed) == "on" and not c.events(key, "CLEAR", m) and len(c.events(key, "RAISE", m)) == 1, (lab.state(owed), len(c.events(key, "CLEAR", m)), len(c.events(key, "RAISE", m))))
    lab.set_raw(sn, "off")
    lab.set_raw(st, put_back)
    cl = c.wait_event(key, "CLEAR", m, 90)
    rec.check("outcome.clear", "when the snapshot is gone and the restore is done the sensor reads off and the notice is cleared (CLEAR once)", len(cl) == 1 and lab.state(owed) == "off" and c.notice(key) is None, (len(cl), lab.state(owed)))
    lab.set_raw(st, "Inactive")
    c.clean()


def s_d10(c) -> None:
    """D10 (25 Dec 2026) on the REAL engine, review round 4: ALR_DUMP_DONGLE_LOST. BUILT, NOT YET RUN on the engine (no isolated run was allowed in the lane that wrote it): the first run may need its levers
    adjusted (a raw write on a simulator-backed entity stands only until the simulator writes it again, so every write is repeated every 10 s). The Dump flags read on, then ONLY the telemetry flag goes
    unavailable (the telemetry_gone trigger): nothing for 4 minutes, ONE ALARM after 5 (the agreed text, the hazard latch, a critical push, a notice), a CLEAR when the dongle is back with the latch left for the owner.
    The other two D10 alarms: ALR_DUMP_NOT_ENDED is the case dump_not_ended of section cat (about 2 minutes); ALR_NIGHT_CHARGE_OFF needs the engine clock to be past noon (the lab clock is 02:10) and a 10 minute delay,
    so it stays covered by the offline model only. About 7 minutes of real time."""
    lab, rec = c.lab, c.rec
    rec.section("d10 the dongle lost while Dump to Grid reads on: ONE alarm after 5 minutes, cleared when it is back (ALR_DUMP_DONGLE_LOST)")
    key = "ALR_DUMP_DONGLE_LOST"
    dga, dgo, dgs = dz("binary_sensor", "dump_to_grid_active"), dz("binary_sensor", "dump_to_grid_operation_in_progress"), dz("binary_sensor", "dump_to_grid_snapshot_valid")
    tel = dz("binary_sensor", "telemetry_online")
    lvl, want, fam, _kind = APPROVED[key]

    def hold(pairs, secs, until=None, every=10.0) -> bool:
        t0 = time.time()
        while True:
            for e, v in pairs:
                lab.set_raw(e, v)
            if until is not None and until():
                return True
            if time.time() - t0 >= secs:
                return bool(until()) if until is not None else False
            time.sleep(every)

    c.clean()
    up = [(tel, "on"), (dga, "on"), (dgo, "off"), (dgs, "off")]
    hold(up, 12.0, every=4.0)
    m = c.mark()
    lost = [(tel, "unavailable"), (dga, "on"), (dgo, "off"), (dgs, "off")]
    hold(lost, 235.0)
    rec.check("d10.early", f"{key}: nothing from this alarm before 5 minutes (telemetry unavailable alone, a Dump flag still reads on)", c.events(key, since=m) == [], [(x["data"] or {}).get("event") for x in c.events(key, since=m)])
    hold(lost, 120.0, until=lambda: bool(c.events(key, "RAISE", m)))
    got = c.events(key, "RAISE", m)
    e = (got[0]["data"] or {}) if got else {}
    rec.check("d10.raise", f"{key}: ONE ALARM after 5 minutes with the agreed text", len(got) == 1 and e.get("level") == lvl and e.get("text") == want, (len(got), e.get("level"), e.get("text")))
    time.sleep(1.5)
    rec.check("d10.latch", f"{key}: the {fam} latch is on, a critical push names the alarm and a persistent notice stands", c.latches().get(fam) == "on" and bool(c.pushes(m, level="critical", title_has="DUMP_DONGLE_LOST")) and c.notice(key) is not None,
              (c.latches(), len(c.pushes(m, level="critical", title_has="DUMP_DONGLE_LOST")), c.notice(key) is not None))
    m2 = c.mark()
    hold(up, 40.0, until=lambda: bool(c.events(key, "CLEAR", m2)))
    cl = c.events(key, "CLEAR", m2)
    rec.check("d10.clear", f"{key}: when the dongle is back it is CLEARED (event, notice dismissed) and the latch stays for the owner's reset", len(cl) == 1 and c.notice(key) is None and c.latches().get(fam) == "on", (len(cl), c.latches()))
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    for e2 in (dga, dgo, dgs):
        lab.set_raw(e2, "off")
    c.clean()


def _lost_alarm(c, tag: str, key: str, other_key: str, flags: tuple[str, str, str], what: str) -> None:
    """The shared body of the two lease-lost alarms (26 Dec 2026, lab95): the dongle's three lease flags read on, then ONLY the telemetry flag goes unavailable (the telemetry_gone trigger).
    A flap of 60 s alarms nothing (the 5 minute wait ends early when the dongle is back); a loss of 5 minutes raises ONE ALARM with the agreed text, the hazard latch, a critical push and a notice;
    the other lease's alarm never fires; when the dongle is back the alarm is CLEARED and the latch stays for the owner. About 8 minutes of real time. Every raw write is repeated every 10 s
    because a raw write on a simulator-backed entity stands only until the simulator writes it again."""
    lab, rec = c.lab, c.rec
    act, opr, snap = flags
    tel = dz("binary_sensor", "telemetry_online")
    lvl, want, fam, _kind = APPROVED[key]

    def hold(pairs, secs, until=None, every=10.0) -> bool:
        t0 = time.time()
        while True:
            for e, v in pairs:
                lab.set_raw(e, v)
            if until is not None and until():
                return True
            if time.time() - t0 >= secs:
                return bool(until()) if until is not None else False
            time.sleep(every)

    c.clean()
    up = [(tel, "on"), (act, "on"), (opr, "off"), (snap, "off")]
    lost = [(tel, "unavailable"), (act, "on"), (opr, "off"), (snap, "off")]
    hold(up, 12.0, every=4.0)
    m0 = c.mark()
    hold(lost, 55.0, every=5.0)          # a flap: lost for about a minute, then back
    hold(up, 15.0, every=5.0)
    time.sleep(8.0)
    rec.check(f"{tag}.flap", f"{key}: a flap of about 60 s (the dongle back before 5 minutes) raises nothing", c.events(key, since=m0) == [], [(x["data"] or {}).get("event") for x in c.events(key, since=m0)])
    c.clean()
    hold(up, 12.0, every=4.0)
    m = c.mark()
    hold(lost, 235.0)
    rec.check(f"{tag}.early", f"{key}: nothing from this alarm before 5 minutes ({what}: telemetry unavailable alone, a lease flag still reads on)", c.events(key, since=m) == [], [(x["data"] or {}).get("event") for x in c.events(key, since=m)])
    hold(lost, 120.0, until=lambda: bool(c.events(key, "RAISE", m)))
    got = c.events(key, "RAISE", m)
    e = (got[0]["data"] or {}) if got else {}
    rec.check(f"{tag}.raise", f"{key}: ONE ALARM after 5 minutes with the agreed (final) text", len(got) == 1 and e.get("level") == lvl and e.get("text") == want, (len(got), e.get("level"), e.get("text")))
    rec.check(f"{tag}.words", f"{key}: the delivered text is plain ASCII, at most 200 characters, no advice words", text_problems(e.get("text") or "") == [], text_problems(e.get("text") or ""))
    time.sleep(1.5)
    crit = c.pushes(m, level="critical", title_has=key[4:])
    rec.note(f"{tag}: pushes whose title names {key[4:]}: {[(push_class(x), str(x.get('title'))[:40]) for x in c.pushes(m, title_has=key[4:])]}; escalation loop {lab.state('script.ecco_alert_escalation')}; "
             f"the generic dongle alarm ALR_DONGLE_UNAVAILABLE events: {[(x['data'] or {}).get('event') for x in c.events('ALR_DONGLE_UNAVAILABLE', since=m)]}; keys {c.keys()}")
    rec.check(f"{tag}.latch", f"{key}: the {fam} latch is on, a critical push names the alarm with the same text and a persistent notice stands",
              c.latches().get(fam) == "on" and bool(crit) and crit[0].get("message") == e.get("text") and c.notice(key) is not None, (c.latches(), len(crit), c.notice(key) is not None))
    rec.check(f"{tag}.other", f"{other_key} did NOT fire for this loss (each lease has its own alarm)", c.events(other_key, since=m) == [], [(x["data"] or {}).get("event") for x in c.events(other_key, since=m)])
    m2 = c.mark()
    hold(up, 40.0, until=lambda: bool(c.events(key, "CLEAR", m2)))
    cl = c.events(key, "CLEAR", m2)
    rec.check(f"{tag}.clear", f"{key}: when the dongle is back it is CLEARED (event, notice dismissed) and the latch stays for the owner's reset", len(cl) == 1 and c.notice(key) is None and c.latches().get(fam) == "on", (len(cl), c.latches()))
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    for e2 in flags:
        lab.set_raw(e2, "off")
    lab.set_raw(tel, "on")
    c.clean()


def s_fpdl(c) -> None:
    """ALR_FREE_POWER_DONGLE_LOST (26 Dec 2026, round 3) on the REAL engine, first run (lab95): the three Free Power lease flags read on, then the telemetry flag goes unavailable. The Dump alarm must not fire for it."""
    c.rec.section("fpdl the dongle lost while Free Power reads on: ONE alarm after 5 minutes, cleared when it is back (ALR_FREE_POWER_DONGLE_LOST)")
    _lost_alarm(c, "fpdl", "ALR_FREE_POWER_DONGLE_LOST", "ALR_DUMP_DONGLE_LOST",
                (dz("binary_sensor", "free_power_active"), dz("binary_sensor", "free_power_operation_in_progress"), dz("binary_sensor", "free_power_snapshot_valid")), "a Free Power flag still reads on")


def s_dlost(c) -> None:
    """ALR_DUMP_DONGLE_LOST again through the shared body (flap, early, raise with the final text, the Free Power alarm silent, clear); s_d10 is the original section and stays."""
    c.rec.section("dlost the dongle lost while Dump to Grid reads on, with the flap and the other-alarm checks (ALR_DUMP_DONGLE_LOST)")
    _lost_alarm(c, "dlost", "ALR_DUMP_DONGLE_LOST", "ALR_FREE_POWER_DONGLE_LOST",
                (dz("binary_sensor", "dump_to_grid_active"), dz("binary_sensor", "dump_to_grid_operation_in_progress"), dz("binary_sensor", "dump_to_grid_snapshot_valid")), "a Dump flag still reads on")


# ---- 26 Dec 2026 (lab95): the readiness-lost rule on the REAL engine for a supervised Free Power or Dump to Grid lease ---------------------------------------------------------------------------
# The rule is the state template of the binary sensor ECCO Alert Cond Readiness Lost in ecco_alerts.yaml (pull request 95: the quiet clause of a supervised lease). The real sensor has a 10 minute delay_on, so most cases render the
# EXACT state template of the package that the instance loaded (read from <config>/packages/ecco_alerts.yaml, rendered by the real template engine against the real entity states): True means the sensor would turn on (and raise after
# 10 minutes), False means it stays quiet. Two cases per day are followed end to end on the real sensor (11 minutes): the quiet 3 kW Free Power day and one warning. The lease is started the way the owner starts it: the arm switch, the
# staged power and duration, and the start button of the simulated dongle (its port of the firmware start, flags, register 230 = power / live battery voltage, six slots Grid). The levers of the cases are named in the case table.
RL_NAME = "ECCO Alert Cond Readiness Lost"
RL = "binary_sensor.ecco_alert_cond_readiness_lost"


def _eng_clock(lab: Lab) -> str:
    return lab.tpl("{{ now().strftime('%Y-%m-%d %H:%M:%S') }}")


def _rl_rule(lab: Lab) -> str:
    import yaml

    class _L(yaml.SafeLoader):
        pass

    _L.add_multi_constructor("!", lambda loader, suffix, node: None)
    data = yaml.load((lab.cfg / "packages" / "ecco_alerts.yaml").read_text(encoding="utf-8"), Loader=_L)
    for blk in data.get("template") or []:
        for b in blk.get("binary_sensor") or []:
            if b.get("name") == RL_NAME:
                return str(b["state"])
    raise RuntimeError("the readiness lost sensor is not in the loaded ecco_alerts.yaml")


def _rl_probe(lab: Lab, rule: str) -> dict:
    """What the real templates say right now: the verdict of the loaded rule, the tonight record, the plan inputs, register 230, the headroom and the text the sensor would send."""
    tn = lab.obj("sensor.ecco_gentle_tonight") or {}
    return {"verdict": lab.tpl(rule), "tonight": tn.get("state"), "blockers": str((tn.get("attributes") or {}).get("blockers", "")),
            "plan": (lab.state("sensor.ecco_gentle_plan_inputs") or "")[:40], "r230": lab.state(dz("sensor", "ecco_grid_charge_current")), "headroom": lab.state("sensor.ecco_readiness_start_headroom"),
            "readiness": lab.state("sensor.ecco_readiness_gentle"), "text": str(lab.attr(RL, "text") or "")}


def _lease_start(lab: Lab, kind: str, watts: int, minutes: int = 120) -> tuple[bool, str]:
    """Start a Free Power or Dump to Grid lease on the simulated dongle through its own entities (arm switch, staged numbers, start button). Returns (flag on, the status text)."""
    if kind == "free_power":
        lab.call("number", "set_value", {"entity_id": dz("number", "free_power_max_charge_power"), "value": watts})
        lab.call("number", "set_value", {"entity_id": dz("number", "free_power_duration"), "value": minutes})
        lab.call("switch", "turn_on", {"entity_id": dz("switch", "free_power_write_enable")})
        lab.call("button", "press", {"entity_id": dz("button", "start_free_power_charge_now")})
        flag, status = dz("binary_sensor", "free_power_active"), dz("sensor", "free_power_status")
    else:
        lab.engine(soc=85)      # the simulated Dump ends by itself when the battery is at or below its stop SOC (first run 27 Dec: the lease had ended within 25 s)
        lab.call("number", "set_value", {"entity_id": dz("number", "dump_to_grid_export_power"), "value": watts})
        lab.call("number", "set_value", {"entity_id": dz("number", "dump_to_grid_duration"), "value": minutes})
        lab.call("number", "set_value", {"entity_id": dz("number", "dump_to_grid_stop_soc"), "value": 30})
        lab.call("switch", "turn_on", {"entity_id": dz("switch", "dump_to_grid_write_enable")})
        lab.call("button", "press", {"entity_id": dz("button", "start_dump_to_grid_now")})
        flag, status = dz("binary_sensor", "dump_to_grid_active"), dz("sensor", "dump_to_grid_status")
    ok = lab.wait_state(flag, "on", 90.0)
    return ok, str(lab.state(status))


def _lease_end(lab: Lab, kind: str) -> bool:
    flag = dz("binary_sensor", "free_power_active" if kind == "free_power" else "dump_to_grid_active")
    lab.call("button", "press", {"entity_id": dz("button", "end_free_power_restore_now" if kind == "free_power" else "end_dump_to_grid_restore_now")})
    ok = lab.wait_state(flag, "off", 120.0)
    time.sleep(3.0)
    return ok


def _rl_prepare(c) -> None:
    """A normal supervised house day of the lab: the owner's profile for an unattended night (helpers only: the automation on, the legacy inventory record fresh, the import ceiling, the drill recorded just now, the unattended
    allowance on), the recovery mode FULL through the owner's own script (the Recovery panel button), and NO commissioning session. The first run of this lane (rl_mid, 27 Dec 02:34 UTC) showed what a bare lab day lists
    beside the lease's own words: LEGACY_NOT_RETIRED and RESTORE_MODE_NOT_FULL (the rule rightly warned about both)."""
    from ecco_iso import profiles

    lab = c.lab
    c.clean()
    now_local = lab.tpl("{{ now().strftime('%Y-%m-%d %H:%M:%S') }}")
    today = lab.tpl("{{ now().strftime('%Y%m%d') }}")
    for dom, svc, data in profiles.steps("permissive_unattended", now_local, today):
        lab.call(dom, svc, data)
    lab.set_helper("input_boolean.ecco_commissioning_session", "off")
    r = lab.run_script("ecco_recovery_set_mode", {"mode": "FULL"})
    got = lab.wait_state(dz("sensor", "ecco_recovery_mode"), "FULL", 40.0)
    c.rec.note(f"prepare: recovery mode script ok {r.ok} {r.error[:80]}; the dongle reads {lab.state(dz('sensor', 'ecco_recovery_mode'))}; readiness {lab.state('sensor.ecco_readiness_gentle')} blockers {lab.state('sensor.ecco_readiness_gentle_blockers')}")
    time.sleep(8.0)


class _Lever:
    """One lever of a case: apply() puts the input in the state the case names, restore() puts it back exactly (a raw write is restored with the attributes it had; a condition with 'ok'; a helper with its value)."""

    def __init__(self, lab: Lab):
        self.lab, self.undo = lab, []

    def raw(self, eid: str, value: str) -> None:
        o = self.lab.obj(eid) or {"state": "unknown", "attributes": {}}
        self.undo.append(("raw", eid, o["state"], o.get("attributes") or {}))
        self.lab.set_raw(eid, value, o.get("attributes") or {})

    def cond(self, key: str, cond: str = "unavailable") -> None:
        self.undo.append(("cond", key))
        self.lab.condition([key], cond)

    def helper(self, eid: str, value) -> None:
        old = self.lab.state(eid)
        self.undo.append(("helper", eid, old))
        self.lab.set_helper(eid, value)

    def helper_raw(self, eid: str, value: str) -> None:
        o = self.lab.obj(eid) or {"state": "unknown", "attributes": {}}
        self.undo.append(("helper", eid, o["state"]))
        self.lab.set_raw(eid, value, o.get("attributes") or {})

    def restore(self) -> None:
        for u in reversed(self.undo):
            if u[0] == "raw":
                self.lab.set_raw(u[1], u[2], u[3])
            elif u[0] == "cond":
                self.lab.condition([u[1]], "ok")
            elif u[0] == "helper":
                try:
                    self.lab.set_helper(u[1], float(u[2]) if u[1].startswith("input_number.") else u[2])
                except Exception:   # noqa: BLE001
                    self.lab.set_raw(u[1], str(u[2]))
        self.undo = []


def _rl_cases(lab: Lab, kind: str, watts: int):
    """The input faults of OPEN_D_95.md D-13 and the neighbours: (id, lever function, expect_warn, the word the message must name or '' , note). Levers are conditions of the simulated dongle (unavailable) or raw state writes."""
    FP, DG = dz("binary_sensor", "free_power_active"), dz("binary_sensor", "dump_to_grid_active")
    g = lambda k: dz("binary_sensor", k)       # noqa: E731
    cases = []
    if kind == "free_power":
        cases += [
            ("both_leases_on", lambda L: L.raw(DG, "on"), True, "", "P95R2-4: Free Power AND Dump flags on is never a supervised day"),
            ("dump_flag_unreadable", lambda L: L.cond("dump_to_grid_active"), True, "", "P95R2-3: the other lease flag cannot be read"),
        ]
    cases += [
        ("gentle_active_unreadable", lambda L: L.cond("gentle_charge_active"), True, "", "P95R2-3"),
        ("gentle_operation_unreadable", lambda L: L.cond("gentle_charge_operation_in_progress"), True, "", "P95R2-3"),
        ("operator_needed_unreadable", lambda L: L.cond("gentle_charge_operator_needed"), True, "", "P95T-6"),
        ("snapshot_unreadable", lambda L: L.cond("gentle_charge_snapshot_valid"), True, "", "P95T-6"),
        ("gentle_snapshot_owed_on", lambda L: L.raw(g("gentle_charge_snapshot_valid"), "on"), True, "", "a Gentle restore still owed"),
        ("automation_switch_off", lambda L: L.helper("input_boolean.ecco_gentle_automation_enabled", "off"), True, "AUTOMATION_DISABLED", "a real lapse stays loud"),
        ("drill_record_lost", lambda L: L.helper("input_boolean.ecco_alert_drill_recorded", "off"), True, "ALERT_DRILL_STALE", "a real lapse stays loud"),
    ]
    if kind == "free_power":
        cases += [("request_unreadable", lambda L: L.helper_raw("input_number.ecco_gentle_request_manual", "unavailable"), False, "", "P95R2B-1: the request current is NOT tested (Auto mode after a restart)")]
    else:
        cases += [("request_unreadable_dump", lambda L: L.helper_raw("input_number.ecco_gentle_request_manual", "unavailable"), True, "PLAN_INVALID",
                   "a Dump never gets PLAN_INVALID allowed, and the plan inputs test the request BEFORE the window: with the request unreadable (Auto mode after a restart) a supervised Dump can warn once")]
    if kind == "free_power":
        cases += [
            ("r230_unreadable", lambda L: L.cond("ecco_grid_charge_current"), True, "PLAN_INVALID", "P95R2-2"),
            ("r210_unreadable", lambda L: L.cond("ecco_battery_max_charge"), True, "PLAN_INVALID", "P95R2-2"),
            ("r210_0", lambda L: L.raw(dz("sensor", "ecco_battery_max_charge"), "0"), True, "PLAN_INVALID", "P95R2B-2: readable but impossible"),
            ("r210_59", lambda L: L.raw(dz("sensor", "ecco_battery_max_charge"), "59"), True, "PLAN_INVALID", "P95R2B-2: edge below the plan's own range"),
            ("r210_60", lambda L: L.raw(dz("sensor", "ecco_battery_max_charge"), "60"), False, "", "P95R2B-2: the lowest value the plan code accepts stays quiet"),
            ("r210_400", lambda L: L.raw(dz("sensor", "ecco_battery_max_charge"), "400"), False, "", "P95R2B-2: the highest value the plan code accepts stays quiet"),
            ("r210_401", lambda L: L.raw(dz("sensor", "ecco_battery_max_charge"), "401"), True, "PLAN_INVALID", "P95R2B-2: edge above the plan's own range"),
            ("ceiling_2000", lambda L: L.helper_raw("input_number.ecco_gentle_import_ceiling", "2000"), True, "PLAN_INVALID", "P95R2B-2: the import ceiling reads but is impossible"),
            ("ceiling_2999", lambda L: L.helper_raw("input_number.ecco_gentle_import_ceiling", "2999"), True, "PLAN_INVALID", "P95R2B-2 edge"),
            ("ceiling_3000", lambda L: L.helper_raw("input_number.ecco_gentle_import_ceiling", "3000"), False, "", "P95R2B-2 edge: stays quiet"),
            ("ceiling_11000", lambda L: L.helper_raw("input_number.ecco_gentle_import_ceiling", "11000"), False, "", "P95R2B-2 edge: stays quiet"),
            ("ceiling_11001", lambda L: L.helper_raw("input_number.ecco_gentle_import_ceiling", "11001"), True, "PLAN_INVALID", "P95R2B-2 edge"),
            ("ceiling_unreadable", lambda L: L.helper_raw("input_number.ecco_gentle_import_ceiling", "unavailable"), True, "", "P95R2-2: also NO_HEADROOM reads unavailable"),
            ("staged_max_unreadable", lambda L: L.cond("gentle_charge_maximum_current"), True, "PLAN_INVALID", "P95R2B-1"),
            ("staged_min_unreadable", lambda L: L.cond("gentle_charge_minimum_current"), True, "PLAN_INVALID", "P95R2B-1"),
            ("aim_buffer_unreadable", lambda L: L.helper_raw("input_number.ecco_gentle_aim_buffer", "unavailable"), True, "PLAN_INVALID", "P95R2B-1"),
            ("import_estimate_unreadable", lambda L: L.cond("ecco_gate_import_estimate_w"), True, "NO_HEADROOM", "P95R2-2: the headroom is unavailable"),
            ("floor_unreadable", lambda L: L.helper_raw("input_number.ecco_gentle_floor", "unavailable"), True, "", "P95R2-2"),
            ("floor_7_known_limit", lambda L: L.helper_raw("input_number.ecco_gentle_floor", "7"), False, "", "P95R2-5 KNOWN LIMIT: while register 230 is not a normal setting the plan stops at ORIGINAL_INVALID, so a bad floor is told only after the run"),
            ("request_123_known_limit", lambda L: L.helper_raw("input_number.ecco_gentle_request_manual", "123"), False, "", "P95R2-5 KNOWN LIMIT (the request is not tested)"),
        ]
    else:
        cases += [
            ("r230_157_during_dump", lambda L: L.raw(dz("sensor", "ecco_grid_charge_current"), "157"), True, "PLAN_INVALID", "a Dump never gets PLAN_INVALID allowed: register 230 not a multiple of 5 A while a Dump runs"),
            ("free_power_flag_on_during_dump", lambda L: L.raw(FP, "on"), True, "", "both leases on"),
        ]
    return cases


def _rl_day(c, tag: str, kind: str, watts: int, rule: str, e2e_quiet: bool, e2e_warn: str | None, variants: bool = True) -> None:
    lab, rec = c.lab, c.rec
    key = "ALR_READINESS_LOST"
    m = c.mark()
    ok, status = _lease_start(lab, kind, watts)
    rec.check(f"{tag}.start", f"{kind} lease at {watts} W started on the simulated dongle (flag on)", ok, status[:120], "ACTIVE")
    for _i in range(5):         # diagnostics of a lease that may end by itself (27 Dec: the simulated Dump was RESTORED within 25 s): the simulator's own state and the end reason, every 5 s
        st_ = lab.sim("state")
        rec.note(f"{tag} +{_i * 5} s: simulator soc {st_.get('soc')}, free_power {st_.get('free_power')}, dump {st_.get('dump')}, house_w {st_.get('house_w')}, end reason {lab.state(dz('sensor', 'dump_to_grid_last_end_reason'))!r}, "
                 f"dump status {str(lab.state(dz('sensor', 'dump_to_grid_status')))[:60]!r}, stop SOC {lab.state(dz('number', 'dump_to_grid_stop_soc'))}")
        time.sleep(5.0)
    p = _rl_probe(lab, rule)
    flag_now = dz("binary_sensor", "free_power_active" if kind == "free_power" else "dump_to_grid_active")
    rec.note(f"{tag} the lease after the settle time: flag {lab.state(flag_now)}, status {str(lab.state(dz('sensor', 'free_power_status' if kind == 'free_power' else 'dump_to_grid_status')))[:90]!r}")
    rec.check(f"{tag}.still_on", f"{tag}: the {kind} lease is still on after the settle time (a lease that ended by itself would make every later case meaningless)", lab.state(flag_now) == "on", lab.state(flag_now))
    rec.note(f"{tag} the real templates during the lease: tonight {p['tonight']} lists [{p['blockers']}]; plan inputs {p['plan']!r}; register 230 {p['r230']} A; start headroom {p['headroom']}; readiness {p['readiness']}; the loaded rule says {p['verdict']}")
    rec.check(f"{tag}.tonight", f"{tag}: the real tonight record reads NOT_READY during the lease (the quiet rule needs exactly that)", p["tonight"] == "NOT_READY", (p["tonight"], p["blockers"]))
    rec.check(f"{tag}.quiet", f"{tag}: the loaded rule is QUIET for a supervised {kind} day of {watts} W (the sensor would stay off)", p["verdict"] == "False", (p["verdict"], p["blockers"], p["plan"]))
    if variants:
        for cid, lever, warn, word, note in _rl_cases(lab, kind, watts):
            L = _Lever(lab)
            try:
                lever(L)
                time.sleep(3.0)
                q = _rl_probe(lab, rule)
                good = (q["verdict"] == "True") == warn and (not word or word in q["text"] or word in q["blockers"])
                rec.check(f"{tag}.v.{cid}", f"{tag}: {cid} ({note}): the rule {'WARNS' if warn else 'stays QUIET'}" + (f" and the message names {word}" if word and warn else ""), good,
                          (q["verdict"], q["tonight"], q["blockers"], q["plan"], q["text"][:100]), ("True" if warn else "False"))
            finally:
                L.restore()
                time.sleep(3.0)
        back = _rl_probe(lab, rule)
        rec.check(f"{tag}.restored", f"{tag}: after every lever was put back the rule is quiet again", back["verdict"] == "False", (back["verdict"], back["tonight"], back["blockers"], back["plan"]))
    if e2e_quiet:
        t0 = time.time()
        seen_on = False
        while time.time() - t0 < 660.0:
            if lab.state(RL) == "on":
                seen_on = True
                break
            time.sleep(15.0)
        rec.check(f"{tag}.e2e_quiet", f"{tag}: END TO END on the real sensor: 11 minutes of the supervised {kind} day, the sensor never turns on and no ALR_READINESS_LOST event exists", not seen_on and not c.events(key, since=m),
                  (lab.state(RL), [(x["data"] or {}).get("event") for x in c.events(key, since=m)]))
    if e2e_warn:
        cid = e2e_warn
        L = _Lever(lab)
        lever = next(x for x in _rl_cases(lab, kind, watts) if x[0] == cid)[1]
        m2 = c.mark()
        lever(L)
        t0 = time.time()
        got = []
        while time.time() - t0 < 690.0 and not got:
            time.sleep(10.0)
            got = c.events(key, "RAISE", m2)
        e = (got[0]["data"] or {}) if got else {}
        dt = (got[0]["rx"] - t0) if got else -1.0
        rec.check(f"{tag}.e2e_warn", f"{tag}: END TO END: with {cid} the real sensor raises ONE WARN ALR_READINESS_LOST about 10 minutes in (delay_on 10 minutes), the text names PLAN_INVALID",
                  len(got) == 1 and e.get("level") == "WARN" and "PLAN_INVALID" in str(e.get("text")) and 540.0 <= dt <= 690.0, (len(got), e.get("level"), str(e.get("text"))[:120], round(dt)))
        rec.check(f"{tag}.e2e_warn_text", f"{tag}: the raised text is plain ASCII, at most 200 characters", text_problems(str(e.get("text") or "")) == [], text_problems(str(e.get("text") or "")))
        L.restore()
        cl = c.wait_event(key, "CLEAR", m2, 90.0)
        rec.check(f"{tag}.e2e_clear", f"{tag}: when the input is back the warning is CLEARED once and no second RAISE came", len(cl) == 1 and len(c.events(key, "RAISE", m2)) == 1, (len(cl), len(c.events(key, "RAISE", m2))))
    _lease_end(lab, kind)


def _rl_begin(c) -> str:
    lab, rec = c.lab, c.rec
    rule = _rl_rule(lab)
    rec.note(f"the loaded state template of {RL_NAME} has {len(rule)} characters; engine clock {_eng_clock(lab)}")
    _rl_prepare(c)
    b = _rl_probe(lab, rule)
    rec.note(f"baseline before any lease: tonight {b['tonight']}, readiness {b['readiness']}, plan inputs {b['plan']!r}, the rule says {b['verdict']}")
    rec.check("rl.base", "before any lease the loaded rule is quiet (unattended allowed, nothing wrong)", b["verdict"] == "False", (b["verdict"], b["tonight"], b["readiness"], b["blockers"]))
    return rule


def _rl_533(c, rule: str) -> None:
    """P95R2-6 on the real engine: an 8 kW Free Power run at a battery voltage of 53.3 V (the firmware divides by the LIVE voltage: 8000 / 53.3 = 150 A, a valid step of 5) with a Gentle request of 185 A. The plan inputs then go on to
    the request and read BAD;REQUEST_OUT_OF_RANGE, so the rule gives ONE extra, documented warning that names PLAN_INVALID (noisy, not unsafe, not possible at 3 kW). This pins it, it does not hide it."""
    lab, rec = c.lab, c.rec
    _rl_prepare(c)
    lab.drive(ecco_battery_voltage=53.3)
    lab.set_helper("input_number.ecco_gentle_request_manual", 185)
    time.sleep(3.0)
    ok, status = _lease_start(lab, "free_power", 8000)
    time.sleep(25.0)
    p = _rl_probe(lab, rule)
    rec.note(f"rl.fp8v: battery {lab.state(dz('sensor', 'ecco_battery_voltage'))} V, register 230 {p['r230']} A, plan inputs {p['plan']!r}, tonight {p['tonight']} lists [{p['blockers']}], the rule says {p['verdict']}; status {status[:80]}")
    rec.check("rl.fp8v.start", "an 8 kW Free Power lease starts at 53.3 V (flag on)", ok, status[:120], "ACTIVE")
    rec.check("rl.fp8v.warns", "53.3 V, 8 kW, request 185 A: register 230 is a valid step (150 A), the plan reads REQUEST_OUT_OF_RANGE and the rule gives the documented extra warning (names PLAN_INVALID)",
              p["verdict"] == "True" and "PLAN_INVALID" in p["text"] and p["r230"] in ("150", "150.0") and "REQUEST_OUT_OF_RANGE" in p["plan"], (p["verdict"], p["r230"], p["plan"], p["text"][:100]))
    _lease_end(lab, "free_power")


def s_rl_a(c) -> None:
    """Part A (about 30 minutes): supervised Free Power at 3 kW: the loaded rule is quiet, every input fault of D-13 and its neighbours (immediate verdicts), the real sensor stays off for 11 minutes (end to end), and then one input fault end to end
    (the staged minimum current unreadable: ONE WARN about 10 minutes in, CLEAR when it is back)."""
    c.rec.section("rl_a the readiness-lost rule on the real engine: supervised Free Power 3 kW, the input faults, quiet end to end, one warning end to end (pull request 95, D-13)")
    rule = _rl_begin(c)
    _rl_day(c, "rl.fp3", "free_power", 3000, rule, e2e_quiet=True, e2e_warn="staged_min_unreadable")


def s_rl_b(c) -> None:
    """Part B (about 9 minutes, immediate verdicts): a Dump (quiet; its own plan fault and a second lease flag warn), Free Power at 8 kW (quiet) and the 53.3 V 8 kW day (the documented extra warning)."""
    c.rec.section("rl_b the readiness-lost rule on the real engine: a Dump, Free Power 8 kW, the 53.3 V 8 kW day")
    rule = _rl_begin(c)
    _rl_day(c, "rl.dump", "dump_to_grid", 3000, rule, e2e_quiet=False, e2e_warn=None)
    _rl_prepare(c)
    _rl_day(c, "rl.fp8", "free_power", 8000, rule, e2e_quiet=False, e2e_warn=None, variants=False)
    _rl_533(c, rule)


def s_rl(c) -> None:
    """Both parts on one instance (about 40 minutes: split into rl_a and rl_b for a job slot)."""
    s_rl_a(c)
    s_rl_b(c)


def s_rl_short(c) -> None:
    """The same rule at a clock without the end-to-end parts and without the variants: Free Power at 8 kW then at 3 kW (quiet verdicts and the real lists), about 4 minutes."""
    lab, rec = c.lab, c.rec
    rec.section("rl_short the readiness-lost rule: supervised Free Power at 8 kW and 3 kW, the verdict and the real lists only")
    rule = _rl_rule(lab)
    rec.note(f"engine clock {_eng_clock(lab)}")
    _rl_prepare(c)
    _rl_day(c, "rl.fp8m", "free_power", 8000, rule, e2e_quiet=False, e2e_warn=None, variants=False)
    _rl_prepare(c)
    _rl_day(c, "rl.fp3m", "free_power", 3000, rule, e2e_quiet=False, e2e_warn=None, variants=False)
