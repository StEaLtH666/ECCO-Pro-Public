"""suite_restart: RESTART AND RECOVERY on the real engine (lane H2, item 4).

The instance is restarted gracefully (SIGTERM through the offline-namespace tool: Home Assistant writes its restore state) and hard (SIGKILL of the pid the tool
recorded for THIS config: nothing is written) at chosen states, and what came back is compared with what was there:

  A  quiet graceful restart: every helper restored, no spurious alert, the time trust and the start gates close first and open only when trusted, the readiness returns
  B  latched alert (acknowledged), session open: graceful restart: the latch is kept (fail closed), an acknowledged alert does not ring again, the owner is told once
  C  hard kill with a latch set a moment ago (H2-RS-01, fixed 25 Dec 2026: the latch-persist automation writes the restore state a second after a latch changes): is it KEPT, and is a reset kept
  C2 hard kill with an OLD copy of a latch in the restore state while the dongle still holds its recovery latch: the 60 s resync turns the latch on again from the dongle's state, never clears one
  D  a recorder that is busy: hard kill during a burst of state writes; the database integrity, the unclean-shutdown handling, the history before the kill
  E  a Gentle lease open on the simulated dongle: graceful restart: supervision never reaches SUSPECT, no alert, the lease is untouched
  F  the owner's unattended allowance on: what the readiness reads after a restart and how long until it is back

The simulated dongle is a SEPARATE device and keeps running (its own state file); it is never restarted here. Evidence class of everything: SIMULATED.
Sections (--only): quiet, latched, hardkill, hardkill_derive, recorder, lease, unattended.
"""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from .alertlib import LATCHES, make_ctx, nightly_skip_told
from .lab import Lab, dz

NAME = "restart"
BUILD = {"clock": "2026-12-15T02:30:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["quiet", "latched", "hardkill", "hardkill_derive", "recorder", "lease", "unattended", "unattended_hard"]      # run on one instance; "smartdeye" needs its own build (SECTION_BUILD) and is run by the runner
HELPER_DOMAINS = ("input_boolean.", "input_number.", "input_text.", "input_datetime.", "input_select.", "timer.")
VOLATILE = ("timer.", "input_datetime.ecco_alert_raised_at", "input_datetime.ecco_start_inhibit_sync_last_ok")      # plus every capture of the Home Assistant start (*_ha_start: they hold the time of the start by design)
MISSED_TOLD_HELPERS = ("input_text.ecco_nightly_last_result", "input_text.ecco_nightly_last_attempt")      # written by the once-only missed-night notice (see diff_helpers)
NOISE_UNTIL = 150.0         # seconds to watch for spurious alerts after the instance reads RUNNING


def helpers(lab: Lab) -> dict[str, str]:
    return {k: v["state"] for k, v in lab.states().items() if k.startswith(HELPER_DOMAINS) and ".ecco_" in k}


def cond_keys(lab: Lab) -> dict[str, str]:
    """alert key -> the condition entity that raises it (read from the condition sensors' own attributes)"""
    out = {}
    for k, v in lab.states().items():
        a = v.get("attributes") or {}
        if k.startswith("binary_sensor.ecco_alert_") and a.get("key"):
            out[a["key"]] = k
    return out


def after_start(lab: Lab, rec, tag: str, watch_s: float = NOISE_UNTIL) -> dict:
    """Watch the instance after a start: the alert events, the trust sequence, the gate against the trust. Returns the facts."""
    tap = lab.start_tap(["ecco_alert", "ecco_alert_ack", "ecco_dongle_sim_notify"])
    t0 = time.time()
    seq, gate_open_untrusted, first_trusted = [], False, None
    while time.time() - t0 < watch_s:
        trust, gate = lab.state("sensor.ecco_time_trust"), lab.state("binary_sensor.ecco_charge_start_allowed")
        if trust != (seq[-1][1] if seq else None):
            seq.append((round(time.time() - t0), trust))
        if trust == "TRUSTED" and first_trusted is None:
            first_trusted = round(time.time() - t0)
        if gate == "on" and trust != "TRUSTED":
            gate_open_untrusted = True
        time.sleep(1.0)
    keys = cond_keys(lab)
    events = [(e["data"].get("key"), e["data"].get("event"), e["data"].get("level")) for e in tap.events if e["type"] == "ecco_alert"]
    spurious = []
    for key, ev, lvl in events:
        ent = keys.get(key)
        if ev in ("RAISE", "REPEAT", "ESCALATE") and ent and lab.state(ent) != "on":
            spurious.append((key, ev, lvl, lab.state(ent)))
    return {"events": events, "spurious": spurious, "trust_seq": seq, "first_trusted_s": first_trusted, "gate_open_while_untrusted": gate_open_untrusted,
            "pushes": [(p.get("title"), (p.get("data") or {}).get("priority")) for p in lab.notify()]}


def diff_helpers(before: dict, after: dict) -> list:
    d = []
    # The once-only missed-night notice (automation ecco_nightly_missed_told, the H2-NS-01 fix of 15 Dec) writes these two helpers when the restart falls inside the cheap window after the
    # due time: the owner is told once, quietly, why that night's start did not happen. They are exempt ONLY when the result after the restart is that notice's own text; in every other case
    # (a lost helper, or any other value) they are compared exactly like every other helper.
    missed_told = (nightly_skip_told(after.get("input_text.ecco_nightly_last_result") or "")      # SKIPPED MISSED, or (ramp25) SKIPPED INTERRUPTED: the same once-only notice automation writes both
                   and not nightly_skip_told(before.get("input_text.ecco_nightly_last_result") or "")      # a notice that was already there must come back as it was
                   and str(after.get("input_text.ecco_nightly_last_attempt") or "") not in ("", "unknown", "unavailable"))      # and the attempt time must really be set
    for k, v in before.items():
        if k.startswith(VOLATILE) or k.endswith(("_ha_start", "_ha_started", "_started_at")):
            continue
        if missed_told and k in MISSED_TOLD_HELPERS:
            continue
        if after.get(k) != v:
            d.append((k, v, after.get(k)))
    return d


def s_quiet(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("A a quiet graceful restart")
    c.clean()
    lab.set_helper("input_boolean.ecco_alert_drill_recorded", "off")
    time.sleep(1.0)
    before = helpers(lab)
    ready_before = (lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers"))
    r = lab.restart("graceful", down_s=8.0)
    rec.check("quiet.up", "the instance stops gracefully and starts again to RUNNING", bool((r.get("start") or {}).get("running")) and not (r.get("start") or {}).get("error"), {k: v for k, v in r.items() if k != "stop"})
    rec.note(f"graceful restart: stop {r.get('stopped_s')} s, total {r.get('total_s')} s, entities {(r.get('start') or {}).get('entities')}")
    facts = after_start(lab, rec, "quiet")
    after = helpers(lab)
    d = diff_helpers(before, after)
    rec.check("quiet.helpers", f"every ECCO helper ({len(before)}) comes back with the value it had (graceful stop writes the restore state; the captures of the start and the timers excepted, and the two nightly result helpers only when the once-only missed-night notice wrote them: the result then starts SKIPPED MISSED or SKIPPED INTERRUPTED)", not d, [x[0] for x in d][:12])
    rec.note("helpers that differ after the graceful restart: " + str(d)[:600])
    rec.note("the two nightly result helpers before / after the graceful restart (shows whether the SKIPPED MISSED exemption was used): " + str([(k, before.get(k), after.get(k)) for k in MISSED_TOLD_HELPERS])[:500])
    rec.check("quiet.spurious", "no alert is raised that is not true at the end of the watch (150 s after RUNNING)", not facts["spurious"], facts["spurious"])
    rec.check("quiet.trust", "the time trust is untrusted at first and reads TRUSTED within 90 s of RUNNING (the simulated clock texts come every 15 s)", facts["first_trusted_s"] is not None and facts["first_trusted_s"] <= 90, (facts["first_trusted_s"], facts["trust_seq"]))
    rec.check("quiet.gate", "the charge start gate never reads on while the time trust is not TRUSTED (fail closed through the restart)", not facts["gate_open_while_untrusted"], facts["trust_seq"])
    rec.check("quiet.readiness", "the Gentle readiness and its blockers read the same after the restart as before it (here NOT_READY because no session is open)", (lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers")) == ready_before, (ready_before, lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers")))
    rec.check("quiet.nosession", "with no session open no 'restarted during a session' push is sent", not any("restarted or reloaded" in (t or "") for t, _p in facts["pushes"]), facts["pushes"])
    rec.note("alert events after the restart: " + str(facts["events"]))
    fnd = [x for x in lab.log_findings() if x["cls"] in ("OURS", "UNCLASSIFIED")]
    rec.check("quiet.log", "the second boot's log holds no finding of ours that is not the known state-class warning", all("state class" in x["msg"] or "state_class" in x["msg"] for x in fnd), [x["msg"][:100] for x in fnd][:4])


def s_latched(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("B an acknowledged latched alert, a session open, graceful restart")
    c = make_ctx(lab, rec)
    c.clean(session="on")
    lab.set_raw("binary_sensor.ecco_gentle_alert_overdue", "on")
    time.sleep(2.0)
    lab.ha.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK", "device_id": "owner_phone"})
    time.sleep(2.0)
    before = {"latches": c.latches(), "keys": lab.state("input_text.ecco_alert_keys"), "acked": lab.state("input_datetime.ecco_alert_acked_at"), "raised": lab.state("input_datetime.ecco_alert_raised_at"), "active": lab.state("binary_sensor.ecco_alert_active")}
    r = lab.restart("graceful", down_s=8.0)
    rec.check("latched.up", "the instance restarts", bool((r.get("start") or {}).get("running")), r)
    facts = after_start(lab, rec, "latched", 100.0)
    c2 = make_ctx(lab, rec)
    now = {"latches": c2.latches(), "keys": lab.state("input_text.ecco_alert_keys"), "acked": lab.state("input_datetime.ecco_alert_acked_at"), "raised": lab.state("input_datetime.ecco_alert_raised_at"), "active": lab.state("binary_sensor.ecco_alert_active")}
    rec.check("latched.latch", "the alert latch is kept across the restart (fail closed): every latch that was on still reads on, and the active sensor reads on (a NEW dead-man latch may come on: the session is open and the runner is silent)", all(now["latches"][k] == "on" for k, v in before["latches"].items() if v == "on") and now["active"] == "on", (before["latches"], now["latches"]))
    rec.check("latched.acked", "the acknowledgement is kept (acked_at is the value it had); raised_at moves on only because the silent runner raised a NEW alert after the start", now["acked"] == before["acked"], (before["acked"], now["acked"], before["raised"], now["raised"]))
    crit = [p for p in lab.notify() if ((p.get("data") or {}).get("push") or {}).get("interruption-level") == "critical" and "LEASE_OVERDUE" in (p.get("title") or "")]
    rec.check("latched.noring", "an alert that was acknowledged before the restart does not ring again (no critical push of ITS title after the restart)", not crit, [p.get("title") for p in crit][:3])
    told = [p for p in lab.notify() if "restarted or reloaded" in (p.get("title") or "")]
    rec.check("latched.told", "the owner is told ONCE, 60 s after the start, that Home Assistant restarted during a session and that the runner timers were re-armed", len(told) == 1, [p.get("title") for p in told])
    rec.check("latched.timers", "the two runner dead-man timers were re-armed by the resync", lab.state("timer.ecco_supervisor_deadman") in ("active", "idle") and any(e[0] in ("SUPERVISOR_LOST", "BRIDGE_LOST") for e in facts["events"]) or lab.state("timer.ecco_supervisor_deadman") == "active", (lab.state("timer.ecco_supervisor_deadman"), facts["events"]))
    rec.check("latched.keys", "the flag-level condition is gone with the restart (the raw write is not restored), so the resync dismissed its notice and forgot its key; the latch stays for the owner's reset", c2.notice("ALR_LEASE_OVERDUE") is None and c2.latches()["recovery"] == "on", (c2.latches(), lab.state("input_text.ecco_alert_keys")))
    rec.note("OBSERVATION: after a restart a latched alert whose condition is gone is visible only as the latch helper and binary_sensor.ecco_alert_active (the persistent notice lives in memory and the resync forgets the key list): the owner is not told a second time; the ONLY thing that keeps it visible is the latch until the owner's reset")
    c2.clean()


def s_hardkill(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("C hard kill shortly after a latch was set (the restore state file is written at stop and every 15 minutes)")
    c = make_ctx(lab, rec)
    c.clean()
    rs = lab.cfg / ".storage" / "core.restore_state"
    lab.run_script("ecco_alert_raise", {"key": "ALR_GRID_RETICKED_WHILE_LATCHED", "level": "CRITICAL", "text": "A test of an EVENT alert (no condition sensor behind it)."})
    time.sleep(3.0)
    latches_before = c.latches()
    age_file = round(time.time() - rs.stat().st_mtime) if rs.exists() else -1
    r = lab.restart("kill9", down_s=8.0)
    rec.check("hard.up", "the instance starts after kill -9 (the namespace relay and pid files cleaned by the tool)", bool((r.get("start") or {}).get("running")), r)
    time.sleep(5.0)
    c2 = make_ctx(lab, rec)
    now = c2.latches()
    rec.note(f"the restore state file was {age_file} s old at the kill; the latch before: {latches_before}; after: {now}; alert_active {lab.state('binary_sensor.ecco_alert_active')}")
    lost = latches_before.get("hazard") == "on" and now.get("hazard") != "on"
    stale_on = sorted(k for k, v in now.items() if v == "on" and latches_before.get(k) != "on")
    rec.check("hard.latch", "MEASURED: an alert latch set a few seconds before a hard kill (power loss) is KEPT (the latch-persist automation had the restore state written a second after it was set)", not lost, (latches_before, now))
    rec.check("hard.reset_kept", "MEASURED: the latches the owner's reset left OFF (c.clean() runs the reset just before) are still OFF after the hard kill: no stale latch comes back", not stale_on, (stale_on, latches_before, now))
    if lost:
        rec.defect("H2-RS-01", "MINOR", "UNATTENDED", "After a hard kill of Home Assistant (power loss, kernel kill) the alert latches (input_boolean) come back as they were at the LAST restore-state write (at the last graceful stop or the 15-minute dump), not as they were: a latch raised after it is LOST (an EVENT alert with no condition sensor behind it, such as a Grid tick changed while latched, the runner or bridge lost, leaves no trace) and a latch the owner had already reset can come back ON (a stale alert). LEVEL alerts return through the 60 s resync; the dongle's own latch is unaffected. MAJOR only if the owner relies on the event alerts unattended.",
                   "restart suite section C; core.restore_state age at the kill")
    facts = after_start(lab, rec, "hardkill", 75.0)
    rec.check("hard.spurious", "no alert is raised after the hard kill that is not true at the end of the watch", not facts["spurious"], facts["spurious"])
    rec.check("hard.trust", "the time trust and the start gate behave as after a graceful start (untrusted first, gate closed until trusted)", facts["first_trusted_s"] is not None and not facts["gate_open_while_untrusted"], (facts["first_trusted_s"], facts["trust_seq"]))
    fnd = lab.log_findings()
    unclean = [x for x in fnd if "shut" in x["msg"].lower() and ("clean" in x["msg"].lower() or "properly" in x["msg"].lower())]
    rec.note("recorder after a hard kill: " + (unclean[0]["msg"][:200] if unclean else "no unclean-shutdown line found in the second boot's log"))
    c2.clean()


def _stored_state(lab: Lab, entity_id: str):
    """The state the instance's own restore-state file holds for one entity (what a hard kill leaves behind), or None."""
    rs = lab.cfg / ".storage" / "core.restore_state"
    for row in json.loads(rs.read_text(encoding="utf-8")).get("data", []):
        st = row.get("state") or {}
        if st.get("entity_id") == entity_id:
            return st.get("state")
    return None


def _put_stored_state(lab: Lab, entity_id: str, value: str) -> bool:
    """LAB ONLY: write one entry of THIS isolated instance's own restore-state file, to stand for an OLD copy (the copy of the last 15 minute dump) that a hard kill would leave behind."""
    rs = lab.cfg / ".storage" / "core.restore_state"
    data = json.loads(rs.read_text(encoding="utf-8"))
    hit = False
    for row in data.get("data", []):
        st = row.get("state") or {}
        if st.get("entity_id") == entity_id:
            st["state"] = value
            hit = True
    if hit:
        rs.write_text(json.dumps(data), encoding="utf-8")
    return hit


def s_hardkill_derive(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("C2 hard kill with an OLD copy of a latch in the restore state (H2-RS-01: the latch is turned on again from the dongle's state, never cleared)")
    c = make_ctx(lab, rec)
    c.clean()
    time.sleep(4.0)                      # the reset's own latch changes are written to the restore state a second later
    m = c.mark()
    lab.scenario("recovery_latched")     # the simulated dongle (a separate device, it keeps running) holds its recovery latch
    # what this build of the simulator makes of that latch: the plain recovery alarm (recovery family) or an F4 alarm (hazard family); the check follows the alarm that really rises
    families = {"ALR_RECOVERY_REQUIRED": ("recovery", "binary_sensor.ecco_alert_cond_recovery_required"), "ALR_F4_FIRED": ("hazard", "binary_sensor.ecco_alert_cond_f4_fired")}
    key, t0 = None, time.time()
    while key is None and time.time() - t0 < 25:
        key = next((k for k in families if c.events(k, "RAISE", m)), None)
        time.sleep(0.5)
    fam, cond = families.get(key, ("hazard", "binary_sensor.ecco_alert_cond_f4_fired"))
    latch = f"input_boolean.ecco_alert_{fam}_latched"
    rec.check("derive.raise", "the dongle holds its recovery latch: an alarm that its own state backs is raised (RECOVERY_REQUIRED or F4_FIRED) and the latch of its family is on", key is not None and c.latches()[fam] == "on", (key, c.latches()))
    rec.note(f"derive: the alarm that rose is {key} (latch family {fam}); its condition sensor is {cond}")
    lab.ha.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK", "device_id": "owner_phone"})
    time.sleep(5.0)                      # the acknowledgement settles and the restore state is written a second after the latch change
    stored = _stored_state(lab, latch)
    rec.check("derive.stored", "the restore state file already holds that latch ON a few seconds after it was set (the latch-persist automation, not the 15 minute dump)", stored == "on", stored)
    ok_save, err_save = lab.try_call("homeassistant", "save_persistent_states")          # puts the acknowledgement and the listed key into the stored copy as well (the lab's own call)
    rec.check("derive.service", "the real Home Assistant has the service homeassistant.save_persistent_states (the lab calls it once itself so that the acknowledgement is in the stored copy too)", ok_save, err_save)
    flipped = _put_stored_state(lab, latch, "off")
    rec.check("derive.stale", "the lab put an OLD copy into the restore state: that latch reads OFF there (what a kill before the write would leave), the alarm is acknowledged and its key is listed",
              flipped and _stored_state(lab, latch) == "off" and bool(key) and key[4:] in c.keys(), (flipped, c.keys()))
    lab.clear_logs()
    r = lab.restart("kill9", down_s=8.0)
    rec.check("derive.up", "the instance starts after kill -9", bool((r.get("start") or {}).get("running")), r)
    facts = after_start(lab, rec, "derive", 85.0)
    c2 = make_ctx(lab, rec)
    now = c2.latches()
    rec.check("derive.truth", "precondition: after the restart the simulated dongle (a separate device that keeps running) still holds its recovery latch, so the condition sensor of that alarm reads on",
              lab.state(cond) == "on", (lab.state(cond), lab.state(dz("binary_sensor", "ecco_recovery_required"))))
    rec.check("derive.latch", "after the 60 s resync that latch is ON again, turned on from the dongle's own state although the restore state said OFF", now[fam] == "on", (now, facts["events"][:6]))
    crit = [p for p in lab.notify() if ((p.get("data") or {}).get("push") or {}).get("interruption-level") == "critical" and (key or "?")[4:] in (p.get("title") or "")]
    rec.note("derive.noring (OBSERVATION, not a check: a start edge of a condition sensor that stays on across the restart may ring the alarm again before the resync, which is the fail-safe direction): critical pushes of that alarm after the kill: %s" % [p.get("title") for p in crit][:4])
    rec.check("derive.spurious", "no alert is raised after the kill that is not true at the end of the watch", not facts["spurious"], facts["spurious"])
    lab.scenario("normal_night")
    c2.clean()
    time.sleep(4.0)
    # never cleared by a start: an OLD copy that says ON while the owner had reset it and the dongle reports nothing
    flipped = _put_stored_state(lab, "input_boolean.ecco_alert_hazard_latched", "on")
    rec.check("derive.stale_on", "the lab put an OLD copy into the restore state: the hazard latch reads ON there although the owner reset it and the dongle holds nothing", flipped, flipped)
    r = lab.restart("kill9", down_s=8.0)
    rec.check("derive.up2", "the instance starts after kill -9", bool((r.get("start") or {}).get("running")), r)
    after_start(lab, rec, "derive2", 75.0)
    c3 = make_ctx(lab, rec)
    rec.check("derive.noclear", "the start never clears a latch: the hazard latch the old copy said ON stays ON until the owner's reset (fail closed; the only way it can come back after a reset is a kill inside the second before the write)", c3.latches()["hazard"] == "on", c3.latches())
    c3.clean()
    # an owner permission the owner switched OFF a few seconds before the kill stays OFF (the unattended allowance coming back ON is the dangerous direction)
    perm = "input_boolean.ecco_gentle_unattended_allowed"
    lab.set_helper(perm, "on")
    time.sleep(4.0)
    lab.set_helper(perm, "off")
    time.sleep(4.0)
    rec.check("perm.stored", "the restore state file already holds the unattended allowance OFF four seconds after the owner switched it off (the persist automation, not the 15 minute dump)", _stored_state(lab, perm) == "off", _stored_state(lab, perm))
    r = lab.restart("kill9", down_s=8.0)
    rec.check("perm.up", "the instance starts after kill -9", bool((r.get("start") or {}).get("running")), r)
    time.sleep(10.0)
    rec.check("perm.off", "the unattended allowance the owner had switched OFF is still OFF after the hard kill (it cannot come back ON from an old copy)", lab.state(perm) == "off", lab.state(perm))
    make_ctx(lab, rec).clean()


def s_recorder(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("D a recorder that is busy when the instance is killed")
    c = make_ctx(lab, rec)
    c.clean()
    from threading import Event, Thread

    stop = Event()
    n = [0]

    def burst():
        while not stop.is_set():
            try:
                lab.ha.set_state("sensor.h2_burst", str(n[0]), {"unit_of_measurement": "W"})
                n[0] += 1
            except Exception:  # noqa: BLE001
                return

    th = Thread(target=burst, daemon=True)
    th.start()
    time.sleep(12.0)
    n_before = n[0]
    db = lab.cfg / "home-assistant_v2.db"
    r = lab.restart("kill9", down_s=8.0)
    stop.set()
    th.join(3)
    rec.check("rec.up", "the instance starts after a hard kill during a burst of state writes", bool((r.get("start") or {}).get("running")), r)
    time.sleep(10.0)
    ok = None
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
        ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        rows = con.execute("select count(*) from states").fetchone()[0]
        con.close()
    except Exception as e:  # noqa: BLE001
        ok, rows = repr(e)[:100], -1
    rec.check("rec.integrity", "the database passes SQLite's integrity check after the kill", ok == "ok", ok)
    st = lab.ha.state("sensor.h2_burst")
    hist = lab.ha.ws({"type": "history/history_during_period", "start_time": "2026-12-14T00:00:00+00:00", "entity_ids": ["sensor.ecco_alert_active"], "minimal_response": True, "no_attributes": True})
    rec.check("rec.history", "the recorder keeps writing after the unclean shutdown and the history is readable", hist.get("success") is True, str(hist)[:120])
    fnd = lab.log_findings()
    rec.note("states in the database after the kill: %s; burst writes made: %s; recorder log lines: %s" % (rows, n_before, [x["msg"][:120] for x in fnd if "recorder" in x["logger"].lower() or "sqlite" in x["msg"].lower()][:3]))
    c2 = make_ctx(lab, rec)
    c2.clean()


def s_lease(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("E a Gentle lease open on the simulated dongle, graceful restart: supervision continuity")
    c = make_ctx(lab, rec)
    c.clean()
    lab.scenario("gentle_lease_120")
    time.sleep(8.0)
    s0 = lab.sim("state")
    sus0 = lab.state(dz("sensor", "ecco_supervision_suspect_events"))
    rec.check("lease.open", "the simulated lease is open and supervised", s0.get("lease") is not None and s0.get("supervision") is not None, (s0.get("supervision"), bool(s0.get("lease"))))
    r = lab.restart("graceful", down_s=8.0)
    rec.check("lease.up", "the instance restarts", bool((r.get("start") or {}).get("running")), r)
    facts = after_start(lab, rec, "lease", 100.0)
    s1 = lab.sim("state")
    sus1 = lab.state(dz("sensor", "ecco_supervision_suspect_events"))
    rec.check("lease.untouched", "the simulated lease is untouched by the Home Assistant restart (the dongle is a separate device)", bool(s1.get("lease")) and s1.get("reg230") == s0.get("reg230"), (s0.get("reg230"), s1.get("reg230")))
    rec.check("lease.nosuspect", "supervision never reached SUSPECT during the restart (the heartbeat automation answers again before 90 s)", sus1 == sus0 and lab.state(dz("sensor", "ecco_supervision_state")) in ("SUPERVISED",), (sus0, sus1, lab.state(dz("sensor", "ecco_supervision_state"))))
    rec.check("lease.noalert", "no alert is raised by the restart while the lease is open (no spurious dead-man pre-alert, no dongle-unavailable alert)", not any(e[0] in ("DEADMAN_PRE", "DONGLE_UNAVAILABLE") for e in facts["events"]), facts["events"])
    gap = lab.state(dz("sensor", "ecco_supervision_longest_gap"))
    rec.note(f"longest supervision gap reported by the simulated dongle after the restart: {gap}")
    c2 = make_ctx(lab, rec)
    lab.scenario("normal_night")
    c2.clean()


def s_unattended(c) -> None:
    lab, rec = c.lab, c.rec
    rec.section("F the owner's unattended allowance on: readiness after a restart")
    c = make_ctx(lab, rec)
    c.clean()
    from ecco_iso import profiles

    res = profiles.apply(lab.ha, "permissive_unattended", wait_s=240)
    rec.note(f"permissive_unattended profile: {res}")
    if res.get("reached") != "UNATTENDED_READY":
        rec.check("unatt.ready", "the unattended profile reaches UNATTENDED_READY before the restart", False, res)
        return
    lab.set_helper("input_boolean.ecco_gentle_unattended_allowed", "on")
    time.sleep(2.0)
    r = lab.restart("graceful", down_s=8.0)
    t0 = time.time()
    lab.start_tap(["ecco_alert"])
    seen = []
    ready_at = None
    while time.time() - t0 < 240:
        w = lab.state("sensor.ecco_readiness_gentle")
        if not seen or seen[-1][1] != w:
            seen.append((round(time.time() - t0), w))
        if w == "UNATTENDED_READY" and ready_at is None:
            ready_at = round(time.time() - t0)
            break
        time.sleep(2.0)
    rec.check("unatt.back", "MEASURED: the unattended readiness is back after a restart", ready_at is not None, (seen, lab.state("sensor.ecco_readiness_gentle_blockers")))
    rec.note(f"unattended readiness after a graceful restart: sequence {seen}; blockers now {lab.state('sensor.ecco_readiness_gentle_blockers')}")
    rec.note("UNPROVEN: the 24 hour SmartDeye silence that restarts on every Home Assistant restart needs entities of the esphome platform with a SmartDeye marker; this harness has none (stage 2 holds at once here). Next round: a stub that registers such entities.")
    lab.set_helper("input_boolean.ecco_gentle_unattended_allowed", "off")


def s_unattended_hard(c) -> None:
    """H2-INFO-3 (round 2): the unattended readiness after a KILL -9 (power loss): the restored state of the permits is as old as the last restore-state write, and the legacy-writers
    stage waits 10 minutes after a restart. MEASURED here: how long the readiness takes to come back, and what it reads while it does not."""
    lab, rec = c.lab, c.rec
    rec.section("H the owner's unattended allowance on: readiness after a KILL -9 (power loss) - H2-INFO-3")
    c = make_ctx(lab, rec)
    c.clean()
    from ecco_iso import profiles

    res = profiles.apply(lab.ha, "permissive_unattended", wait_s=240)
    rec.note(f"permissive_unattended profile: {res}")
    if res.get("reached") != "UNATTENDED_READY":
        rec.check("unatt_hard.ready", "the unattended profile reaches UNATTENDED_READY before the kill", False, res)
        return
    lab.set_helper("input_boolean.ecco_gentle_unattended_allowed", "on")
    time.sleep(2.0)
    rs = lab.cfg / ".storage" / "core.restore_state"
    age = round(time.time() - rs.stat().st_mtime) if rs.exists() else -1
    r = lab.restart("kill9", down_s=8.0)
    t0 = time.time()
    rec.check("unatt_hard.up", "the instance starts after kill -9", bool((r.get("start") or {}).get("running")), r)
    lab.start_tap(["ecco_alert"])
    seen = []
    ready_at = None
    last_blockers = ""
    while time.time() - t0 < 780:
        w = lab.state("sensor.ecco_readiness_gentle")
        b = lab.state("sensor.ecco_readiness_gentle_blockers") or ""
        if not seen or seen[-1][1] != w or seen[-1][2] != b:
            seen.append((round(time.time() - t0), w, b[:80]))
        if w == "UNATTENDED_READY" and ready_at is None:
            ready_at = round(time.time() - t0)
            break
        time.sleep(3.0)
    rec.note(f"the restore state file was {age} s old at the kill; unattended readiness after kill -9: sequence {seen}; unattended allowance now {lab.state('input_boolean.ecco_gentle_unattended_allowed')}")
    rec.check("unatt_hard.back", "MEASURED: the unattended readiness is back within 13 minutes of a kill -9 (the legacy-writers stage waits 10 minutes after a restart)", ready_at is not None, (seen[-4:], ready_at))
    rec.note(f"H2-INFO-3 answer: UNATTENDED_READY returned {ready_at} s after the kill -9 start (the restart is counted from the start of the instance); the sequence above lists every change of the readiness word and its blockers")
    lab.set_helper("input_boolean.ecco_gentle_unattended_allowed", "off")


def run(lab: Lab, rec, only: list[str] | None = None) -> None:
    c = make_ctx(lab, rec)
    for name in (only or SECTIONS):
        fn = globals().get("s_" + name)
        if fn is None:
            rec.note(f"section {name} is not built yet")
            continue
        fn(c)


SECTION_BUILD = {"smartdeye": ["--custom-kit", "C:/ECCO/workstreams/v1-iso-h/tools/ha_iso/kits/smartdeye", "--extra-yaml", "C:/ECCO/workstreams/v1-iso-h/tools/ha_iso/kits/smartdeye/extra.yaml"]}


def s_smartdeye(c, *a) -> None:
    """The legacy inventory's 24 hour silence rule across a restart (T-013 / the brief: verify). Needs the stub kit (SECTION_BUILD)."""
    lab, rec = c.lab, c.rec
    rec.section("G the SmartDeye silence rule: entities of the esphome platform that are unavailable, and what a restart does to their silence")
    ents = [r["entity_id"] for r in lab.ha.entity_registry() if r.get("platform") == "esphome" and "smartdeye" in r["entity_id"]]
    rec.check("sd.registry", "the stub put three SmartDeye-marked entities with the registry platform esphome into the entity registry", len(ents) == 3, ents)
    sts = lab.states()
    un = [e for e in ents if (sts.get(e) or {}).get("state") == "unavailable"]
    rec.check("sd.unavailable", "Home Assistant itself reads each of them as unavailable (a registry entry that no integration serves): like the unplugged logger on the real system", len(un) == 3, [(e, (sts.get(e) or {}).get("state")) for e in ents])
    def model() -> dict:
        m = lab.attr("sensor.ecco_legacy_inventory_model", "model")
        return m if isinstance(m, dict) else {}

    lab.wait_for(lambda: model().get("esphome_entities") == 3, 60)
    a1 = model()
    rec.check("sd.model", "the legacy inventory model counts the three esphome entities and all three as silent", a1.get("esphome_entities") == 3 and a1.get("esphome_silent") == 3, {k: a1.get(k) for k in ("esphome_entities", "esphome_silent", "esphome_newest")})
    newest1 = a1.get("esphome_newest")
    silent_before = lab.state("binary_sensor.ecco_legacy_smartdeye_silent_24h")
    t_before = lab.utcnow().timestamp()
    rec.note(f"before the restart: newest silent stamp {newest1} (now {round(t_before)}), silent_24h {silent_before}, stage 2 input of the readiness {lab.state('sensor.ecco_readiness_legacy_stage')}")
    time.sleep(240.0)
    r = lab.restart("graceful", down_s=8.0)
    rec.check("sd.up", "the instance restarts", bool((r.get("start") or {}).get("running")), r)
    lab.wait_for(lambda: model().get("esphome_entities") == 3, 90)
    a2 = model()
    newest2 = a2.get("esphome_newest")
    rec.check("sd.reset", "MEASURED: after a restart the newest change, update or report stamp of the silent SmartDeye entities is the START of the new process, not the time they went silent: the 24 hours of silence start again (stamp moved forward by at least the 240 s the instance ran)",
              newest1 is not None and newest2 is not None and newest2 - newest1 >= 200, (newest1, newest2))
    rec.note(f"after the restart: newest {newest2} (shift {None if newest1 is None or newest2 is None else round(newest2 - newest1)} s), silent_24h {lab.state('binary_sensor.ecco_legacy_smartdeye_silent_24h')}, stage readiness {lab.state('sensor.ecco_readiness_legacy_stage')}, blockers {lab.state('sensor.ecco_readiness_gentle_blockers')}")
    rec.check("sd.not24", "the 24-hour silence input reads off right after the restart (a device that has been silent for weeks needs 24 hours of silence again)", lab.state("binary_sensor.ecco_legacy_smartdeye_silent_24h") != "on", lab.state("binary_sensor.ecco_legacy_smartdeye_silent_24h"))
