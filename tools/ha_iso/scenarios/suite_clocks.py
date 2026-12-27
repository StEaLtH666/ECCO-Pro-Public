"""suite_clocks: AUTOMATIONS UNDER FIXED CLOCKS on the real engine (lane H2, item 2; T-013 items 2 to 4 and 8 of FIXES_ha.md).

Each section starts its OWN instance at a chosen simulated clock (run_hass.py --clock shifts the clock with time_machine and lets it tick at the real rate), so the minute ticks, the
night window at 00:30, the window edge and the 07:00 end of a Skip tonight really happen on the real engine:

  night    the instance starts 4.5 minutes before the 00:30 slot opens: the time trust is first seen, the nightly start fires AT the window start, waits (or not) for the readiness,
           calls the guarded Gentle start, the simulated dongle opens its lease, the first plan hand-over follows (oracle: test_ecco_gentle_night_integrated.py [1], [2], [3])
  missed   the instance starts 10 s before the window opens: the due time falls before Home Assistant's first trusted time, so it is a MISSED run and nothing starts (the R9 rule)
  ticks    the heartbeat every 30 s, the 5-minute patterns on the 5-minute marks, the per-minute re-render of a now() template
  trust    the simulated dongle's clock goes untrusted and comes back: the trust sensors, the schedule permit, the start gate, with their delays
  skip     a Skip tonight that ends at 07:00 local: the export hold flips to clear at 07:00 (the 05:00 to 07:00 region)

Evidence: SIMULATED. T-013 facts (the re-render order at the minute tick, whether the 5-minute readiness wait is ever used, the default of a never-written input_datetime) are MEASURED
from automation traces, and named as such. Sections (--only): night, missed, ticks, trust, skip.
"""
from __future__ import annotations

import time

import json

from .alertlib import make_ctx, nightly_text_final, push_class
from .lab import Lab, dz

NAME = "clocks"
BUILD = {"clock": "2026-12-15T02:30:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["ticks", "trust", "night", "missed", "skip"]
MISSED_TOLD_POLL_S = 720      # the missed-night notice is due 660 s after the due time (ecco_nightly_missed_told in ecco_gentle_nightly.yaml): 00:41:00 for the 00:30 window; the sections that wait for it poll this long (job limit 2400 s)
SECTION_CLOCKS = {"ticks": "2026-12-15T02:30:00+00:00", "trust": "2026-12-15T13:30:00+00:00", "night": "2026-12-15T00:25:30+00:00", "missed": "2026-12-15T00:29:50+00:00", "skip": "2026-12-15T06:40:20+00:00"}


def _trace(lab: Lab, auto_id: str, n: int = 1) -> list[dict]:
    r = lab.ha.ws({"type": "trace/list", "domain": "automation", "item_id": auto_id})
    runs = (r.get("result") or [])[-n:]
    out = []
    for run in runs:
        t = lab.ha.ws({"type": "trace/get", "domain": "automation", "item_id": auto_id, "run_id": run["run_id"]})
        out.append(t.get("result") or {})
    return out


def _steps(tr: dict) -> dict:
    return (tr.get("trace") or {})


def s_night(lab: Lab, rec) -> None:
    rec.section("1 the nightly Gentle start at the 00:30 slot boundary (the oracle is test_ecco_gentle_night_integrated.py [1] to [3])")
    c = make_ctx(lab, rec)
    now0 = lab.utcnow()
    rec.note(f"instance clock at the start of the section: {now0.isoformat()}; readiness {lab.state('sensor.ecco_readiness_gentle')}; window {lab.state('sensor.ecco_gentle_window_start')} to {lab.state('sensor.ecco_gentle_window_end')}; target {lab.state('sensor.ecco_gentle_effective_target_soc')}")
    lab.scenario("normal_night")
    lab.set_helper("input_boolean.ecco_commissioning_session", "on")
    lab.set_helper("input_boolean.ecco_gentle_automation_enabled", "on")
    t_open = None
    m_pre = c.mark()          # BEFORE the window: the nightly start and its INFO come within a second of 00:30:00, either side of a mark taken at 00:30:00
    for _ in range(600):
        if lab.utcnow().strftime("%H:%M:%S") >= "00:30:00":
            break
        time.sleep(1.0)
    m = c.mark()
    rd0 = (lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers"))
    time.sleep(4.0)
    rec.note(f"readiness read at the first second of the window {rd0}; four seconds later {(lab.state('sensor.ecco_readiness_gentle'), lab.state('sensor.ecco_readiness_gentle_blockers'))} (the template chain re-renders within about a second of the minute)")
    rec.check("night.ready", "ATTENDED_READY four seconds into the window (the session on)", lab.state("sensor.ecco_readiness_gentle") == "ATTENDED_READY" or lab.state(dz("binary_sensor", "gentle_charge_active")) == "on", (lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers")))
    got = lab.wait_for(lambda: lab.state(dz("binary_sensor", "gentle_charge_active")) == "on", 330)
    t_on = lab.utcnow()
    rec.check("night.start", "the nightly start fires at the window start and the simulated dongle opens its lease (within the 5-minute readiness wait plus the guarded start)", got, (lab.state("input_text.ecco_nightly_last_result"), lab.state("input_text.ecco_gentle_last_result")))
    rec.note(f"lease active at {t_on.strftime('%H:%M:%S')} (the window opened at 00:30:00); nightly result: {lab.state('input_text.ecco_nightly_last_result')}; guarded start result: {lab.state('input_text.ecco_gentle_last_result')}")
    s = lab.sim("state")
    rec.check("night.lease", "the simulated lease holds the original current and a target (the plan of the live TOU table)", bool(s.get("lease")), s.get("lease"))
    tr = _trace(lab, "ecco_gentle_nightly_start", 1)
    if tr:
        t0 = tr[0]
        steps = _steps(t0)
        wait_steps = {k: v for k, v in steps.items() if "wait" in k.lower() or any("wait" in str(x).lower() for x in (v[0].get("result") or {}).keys())} if steps else {}
        rec.note("MEASURED (T-013 item 3): trace of ecco_gentle_nightly_start: timestamp " + str(t0.get("timestamp"))[:80] + "; steps " + ", ".join(list(steps)[:14]))
        waits = []
        for k, v in steps.items():
            for st in v:
                r = (st.get("result") or {})
                if "wait" in r:
                    waits.append((k, r["wait"]))
        rec.note("MEASURED: wait steps of the run: " + str(waits)[:300])
        rec.check("night.trace", "the nightly automation ran once for the window (one trace)", len(tr) == 1, len(tr))
    else:
        rec.check("night.trace", "the nightly automation left a trace", False, "no trace")
    time.sleep(10.0)
    crit = [p for p in lab.notify() if ((p.get("data") or {}).get("push") or {}).get("interruption-level") == "critical" and not any(k in (p.get("title") or "") for k in ("BRIDGE_LOST", "SUPERVISOR_LOST"))]
    told = c.events("ALR_GENTLE_NIGHT", since=m_pre)
    rec.check("night.told", "an ATTENDED night (the session on) is started AND the owner is told once, quietly (one INFO ALR_GENTLE_NIGHT that says the night was started as an ATTENDED night and to switch the session off when leaving: RN-15); no critical push (the silent runner's own dead-man alerts of the open session excepted)",
              not crit and len(told) == 1 and told[0]["data"]["level"] == "INFO" and "ATTENDED" in told[0]["data"]["text"], ([p.get("title") for p in crit][:2], [(e["data"]["event"], e["data"]["level"], e["data"]["text"][:140]) for e in told]))
    cmds = [x for x in lab.commands(300) if str(x.get("kind", "")).startswith("service:gentle_charge_set_plan")]
    rec.note(f"plan hand-overs seen by the simulated dongle so far: {len(cmds)}")
    # the 00:35 hand-over
    for _ in range(420):
        if lab.utcnow().strftime("%H:%M:%S") >= "00:35:20":
            break
        time.sleep(1.0)
    cmds2 = [x for x in lab.commands(400) if str(x.get("kind", "")).startswith("service:gentle_charge_set_plan")]
    rec.check("night.handover", "the plan is handed to the dongle on the 5-minute marks while the lease is open (at least two hand-overs by 00:35:20)", len(cmds2) >= 2, len(cmds2))
    st = lab.sim("state")
    rec.check("night.supervised", "supervision stayed SUPERVISED through the night start", st.get("supervision") is not None and lab.state(dz("sensor", "ecco_supervision_state")) == "SUPERVISED", lab.state(dz("sensor", "ecco_supervision_state")))
    lab.scenario("normal_night")


def s_missed(lab: Lab, rec) -> None:
    rec.section("2 the window opens before Home Assistant's first trusted time: a MISSED run is never started (R9)")
    c = make_ctx(lab, rec)
    m = c.mark()
    t0 = time.time()
    while time.time() - t0 < MISSED_TOLD_POLL_S:      # the owner is told 660 s after the due time (00:41:00 for the 00:30 window; ecco_nightly_missed_told), so the poll must outlast that
        if nightly_text_final(lab.state("input_text.ecco_nightly_last_result")) or lab.state(dz("binary_sensor", "gentle_charge_active")) == "on":      # a REQUESTING or WAITING text is not yet the outcome
            break
        time.sleep(2.0)
    waited_s = round(time.time() - t0)
    time.sleep(10.0)
    res = lab.state("input_text.ecco_nightly_last_result") or ""
    eid = lab.automation("ecco_gentle_nightly_start")
    tr = lab.ha.ws({"type": "trace/list", "domain": "automation", "item_id": "ecco_gentle_nightly_start"}).get("result") or []
    rec.note(f"MEASURED: the HA start was captured as {lab.state('input_datetime.ecco_nightly_ha_start')} (clock now {lab.utcnow().strftime('%H:%M:%S')}); the nightly automation last_triggered {lab.attr(eid, 'last_triggered') if eid else None}; its traces: " + "; ".join(f"{r['timestamp']['start'][11:19]} {r['script_execution']} {r.get('last_step')}" for r in tr)
             + f"; last attempt {lab.state('input_text.ecco_nightly_last_attempt')}; window {lab.state('sensor.ecco_gentle_window_start')}; readiness {lab.state('sensor.ecco_readiness_gentle')} {lab.state('sensor.ecco_readiness_gentle_blockers')}; notices {[k for k in lab.persistent() if 'nightly' in k]}")
    rec.check("missed.nostart", "nothing was started: the simulated dongle holds no lease", lab.state(dz("binary_sensor", "gentle_charge_active")) != "on" and not lab.sim("state").get("lease"), res[:120])
    rec.check("missed.reason", "the owner is told that tonight's start was MISSED and why, by 00:41 (660 s after the 00:30 due time, the designed time; the result text names it; the header: every outcome that is not a normal start is told)", "MISSED" in res.upper(), res[:200])
    if "MISSED" not in res.upper() and waited_s >= MISSED_TOLD_POLL_S:      # only when the owner is STILL not told after the whole wait (the designed telling is at 00:41, 660 s after the due time)
        rec.defect("H2-NS-01", "MINOR", "COMMISSION", f"When Home Assistant starts a few seconds before the Gentle window opens and the due time therefore falls before its first trusted time (the R9 rule), nothing is started (correct) but the owner is NOT told by 00:41 (the designed time, 660 s after the due time) nor within the whole {waited_s} s wait of this section: input_text.ecco_nightly_last_result stays empty and no notice or INFO alert tells the owner that tonight's start was skipped as missed (the header says every outcome that is not a normal start is told). The owner sees the charge simply not happen.", "clocks suite section missed (MEASURED: the nightly automation left no trace, see the notes of the section)")
    rec.note("nightly result: " + res[:240])
    # The nightly start's own R9 path tells at the due time, seconds after this instance starts and BEFORE this section's event tap exists, so the witness is the simulated dongle's
    # notify log (every push since the instance started, as in the edge sections). The later automation (ecco_nightly_missed_told, 660 s after the due time) must find the attempt
    # recorded and tell nothing more, so the wait runs past that time before the pushes are counted.
    from datetime import datetime, timedelta, timezone
    ws = lab.state("sensor.ecco_gentle_window_start") or ""
    try:
        due = datetime.fromisoformat(ws).astimezone(timezone.utc).replace(tzinfo=None) + timedelta(minutes=float(lab.state("input_number.ecco_gentle_start_offset_min") or 0))
    except Exception:  # noqa: BLE001
        due = None
    past = bool(due is not None and lab.wait_for(lambda: lab.utcnow().replace(tzinfo=None) >= due + timedelta(seconds=700), 780))      # an unreadable window start or a wait that timed out fails the check below, it is never skipped
    told = [p for p in lab.notify() if "GENTLE_NIGHT" in str(p.get("title") or "")]      # the raise script drops the ALR_ prefix: the push title is "ECCO GENTLE_NIGHT" ("ECCO ALERT GENTLE_NIGHT" for an alarm), whatever the text
    seen = [(push_class(p), str(p.get("title"))[:40], str(p.get("message"))[:70]) for p in told]
    rec.note(f"pushes titled GENTLE_NIGHT: {len(told)} {seen}; wait past the 660 s mark {'done' if past else 'NOT done (window start unreadable or the wait timed out)'}; sim clock {lab.utcnow().strftime('%H:%M:%S')}")
    rec.check("missed.told", "the owner is told once, quietly: exactly ONE push titled ECCO GENTLE_NIGHT (none at all, or two, fails), a quiet INFO one (no push block, no priority; a WARN, ALARM or critical push fails) that names reason MISSED, and still only one after the 660 s mark",
              past and len(told) == 1 and push_class(told[0]) == "info" and "priority" not in (told[0].get("data") or {}) and "MISSED" in str(told[0].get("message") or "").upper(), (past, seen))


def s_ticks(lab: Lab, rec) -> None:
    rec.section("3 the ticks: heartbeat every 30 s, the 5-minute marks, the per-minute re-render")
    hb0 = int(float(lab.state(dz("sensor", "ecco_supervision_valid_heartbeat_count")) or 0))
    t0 = time.time()
    samples = []
    while time.time() - t0 < 305:
        samples.append((round(time.time() - t0), int(float(lab.state(dz("sensor", "ecco_supervision_valid_heartbeat_count")) or 0))))
        time.sleep(5.0)
    hb1 = samples[-1][1]
    n = hb1 - hb0
    rec.check("ticks.heartbeat", "valid supervision heartbeats arrive every 30 s: 9 to 11 in 305 s", 9 <= n <= 11, (n, samples[:3]))
    rec.check("ticks.state", "supervision stays SUPERVISED throughout", lab.state(dz("sensor", "ecco_supervision_state")) == "SUPERVISED", lab.state(dz("sensor", "ecco_supervision_state")))
    from datetime import datetime as _dt

    offs = {}
    for aid, mod in (("ecco_alert_warn_repeat", 300), ("ecco_supervision_heartbeat", 30)):          # automations whose ONLY trigger is a time pattern
        eid = lab.automation(aid)
        lt = lab.attr(eid, "last_triggered") if eid else None
        sec = _dt.fromisoformat(lt.replace("Z", "+00:00")) if lt else None
        recent = sec is not None and (lab.utcnow() - sec).total_seconds() < mod + 30
        off = (sec.minute * 60 + sec.second + sec.microsecond / 1e6) % mod if sec else None
        offs[aid] = None if off is None else round(off if off < mod / 2 else off - mod, 2)
        rec.check(f"ticks.pattern.{aid}", f"{aid} (a time pattern, every {mod} s) last ran within the last {mod + 30} s and within 12 s of its mark", recent and off is not None and (off <= 12 or mod - off <= 12), (eid, lt, offs[aid]))
    rec.note(f"MEASURED offset of the pattern triggers from their marks, in seconds (positive = late): {offs}")
    # the minute re-render: a template that reads now() changes its attribute once a minute
    a = lab.attr("sensor.ecco_start_inhibit_sync_age", "refreshed_at") or lab.state("sensor.ecco_start_inhibit_sync_age")
    time.sleep(62.0)
    b = lab.attr("sensor.ecco_start_inhibit_sync_age", "refreshed_at") or lab.state("sensor.ecco_start_inhibit_sync_age")
    rec.check("ticks.minute", "a template that reads the clock re-renders at the minute (the value changes within 62 s)", a != b, (a, b))


def s_trust(lab: Lab, rec) -> None:
    rec.section("4 the time trust: the simulated dongle's clock goes untrusted and returns (delays 60 s and more)")
    c = make_ctx(lab, rec)
    c.clean()
    lab.scenario("normal_night")
    lab.wait_for(lambda: lab.state("sensor.ecco_time_trust") == "TRUSTED", 120)
    rec.check("trust.start", "TRUSTED with the simulated clock texts flowing", lab.state("sensor.ecco_time_trust") == "TRUSTED", lab.state("sensor.ecco_time_trust"))
    t0 = time.time()
    lab.sim("load_scenario", name="clock_untrusted")
    seq = []
    for _ in range(60):
        v = (lab.state("sensor.ecco_time_trust"), lab.state("binary_sensor.ecco_time_trusted_for_ha_schedules"), lab.state("binary_sensor.ecco_charge_start_allowed"))
        if not seq or seq[-1][1] != v:
            seq.append((round(time.time() - t0), v))
        time.sleep(3.0)
    final = seq[-1][1]
    rec.check("trust.lost", "with the dongle clock untrusted the trust is not TRUSTED and the schedule permit and the charge start gate are off (fail closed)", final[0] != "TRUSTED" and final[1] != "on" and final[2] != "on", seq[-4:])
    rec.note("MEASURED sequence (seconds after the scenario load; trust, schedule permit, charge gate): " + str(seq))
    t1 = time.time()
    lab.scenario("normal_night")
    seq2 = []
    for _ in range(100):
        v = (lab.state("sensor.ecco_time_trust"), lab.state("binary_sensor.ecco_time_trusted_for_ha_schedules"))
        if not seq2 or seq2[-1][1] != v:
            seq2.append((round(time.time() - t1), v))
        if v[0] == "TRUSTED" and v[1] == "on":
            break
        time.sleep(3.0)
    back = seq2[-1][1] == ("TRUSTED", "on")
    rec.check("trust.back", "the trust returns to TRUSTED and the schedule permit to on within 5 minutes of the clock texts returning", back, seq2[-4:])
    rec.note("MEASURED return sequence: " + str(seq2) + (" (the permit waits its own delay)" if back else ""))

    # quiet hours: the packages have none; an ALARM or CRITICAL is pushed by day exactly as by night
    c.clean()
    m = c.mark()
    from .suite_alerts import F4S

    lab.set_raw(F4S, "UNCONFIRMED")
    got = c.wait_event("ALR_F4_UNCONFIRMED", "RAISE", m, 10)
    time.sleep(2.0)
    hh = lab.utcnow().hour
    rec.check("trust.noquiet", "QUIET HOURS DO NOT EXIST: a CRITICAL alert at %02d:xx is pushed through the critical channel at once, as at night (no time-of-day suppression anywhere in the alert path)" % hh,
              len(got) == 1 and bool(c.pushes(m, "critical")) and hh == 13, (hh, len(got), len(c.pushes(m, "critical"))))
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    c.clean()


def s_skip(lab: Lab, rec) -> None:
    rec.section("5 Skip tonight until 07:00 local: the export hold ends at 07:00 (the 05:00 to 07:00 region)")
    c = make_ctx(lab, rec)
    lab.scenario("normal_night")
    lab.set_helper("input_boolean.ecco_plan_overrides_enabled", "on")
    rev = lab.state("input_number.ecco_plan_revision")
    r = lab.run_script("ecco_plan_override_start", {"kind": "skip_tonight", "expected_revision": int(float(rev or 0))})
    time.sleep(2.0)
    res = lab.state("input_text.ecco_plan_last_result") or ""
    rec.note(f"clock {lab.utcnow().strftime('%H:%M:%S')}; Skip tonight start: ok={r.ok} err={r.error[:100]} result={res[:200]}; hold {lab.state('sensor.ecco_plan_export_hold')}")
    rec.check("skip.start", "Skip tonight starts (the end time 07:00 is 15 minutes or more away) and the export hold reads held", lab.state("sensor.ecco_plan_export_hold") == "held", (res[:200], lab.state("sensor.ecco_plan_export_hold")))
    flip = None
    for _ in range(1200):
        if lab.state("sensor.ecco_plan_export_hold") != "held":
            flip = lab.utcnow()
            break
        time.sleep(1.0)
    rec.check("skip.flip", "the export hold flips to clear at 07:00 local (within 70 s of 07:00:00; the template re-renders at the minute)", flip is not None and "07:00:00" <= flip.strftime("%H:%M:%S") <= "07:01:10", flip.strftime("%H:%M:%S") if flip else None)
    rec.note("MEASURED: the hold ended at " + (flip.strftime("%H:%M:%S.%f")[:12] if flip else "never"))


def run(lab: Lab, rec, only: list[str] | None = None) -> None:
    for name in (only or SECTIONS):
        fn = globals().get("s_" + name)
        if fn is None:
            rec.note(f"section {name} is not built yet")
            continue
        fn(lab, rec)


SECTION_CLOCKS.update({"edge_a": "2026-12-15T00:29:05+00:00", "edge_b": "2026-12-15T00:29:35+00:00", "edge_c": "2026-12-15T00:29:50+00:00", "edge_late": "2026-12-15T00:30:25+00:00"})
SECTIONS.extend(["edge_a", "edge_b", "edge_c", "edge_late"])
SECTION_SEEDS = {"fresh": ""}          # a section that starts WITHOUT the permissive seed: the first boot of a new installation
SECTION_CLOCKS["fresh"] = "2026-12-15T02:30:00+00:00"
SECTIONS.append("fresh")


def s_fresh(lab: Lab, rec) -> None:
    rec.section("6 the first boot of a NEW installation (no seed): helper defaults, the first-run seeds, and nothing spurious (T-013 item 2)")
    c = make_ctx(lab, rec)
    lab.start_tap(["ecco_alert", "ecco_dongle_sim_notify"])
    time.sleep(150.0)
    today = lab.tpl("{{ now().strftime('%Y-%m-%d') }}")
    vals = {h: lab.state(f"input_datetime.{h}") for h in ("ecco_alert_raised_at", "ecco_alert_acked_at", "ecco_alert_drill_passed_at", "ecco_supervisor_heartbeat", "ecco_bridge_heartbeat")}
    rec.check("fresh.datetime", "T-013 item 2 MEASURED: a never-written date-and-time helper reads TODAY at 00:00:00 on a new installation (the model's default 'today', not 1970)", all(v == f"{today} 00:00:00" for v in vals.values()), vals)
    rec.check("fresh.pathready", "the alert path is NOT ready on a new installation (no drill recorded), whatever the date helper reads", lab.state("binary_sensor.ecco_alert_path_ready") == "off" and lab.state("input_boolean.ecco_alert_drill_recorded") == "off", lab.state("binary_sensor.ecco_alert_path_ready"))
    stale = [p for p in lab.notify() if (p.get("title") or "") == "ECCO DRILL_STALE"]
    rec.check("fresh.drillstale", "the drill-stale condition reads on", lab.state("binary_sensor.ecco_alert_cond_drill_stale") == "on", lab.state("binary_sensor.ecco_alert_cond_drill_stale"))
    rec.note(f"MEASURED: the quiet INFO reminder 'the alert drill has not been run' was sent {len(stale)} time(s) since the first start (the alert automation fires on a change to on; on a new installation the condition is on from its first state, so there is no edge)")
    crit = [p for p in lab.notify() if ((p.get("data") or {}).get("push") or {}).get("interruption-level") == "critical"]
    rec.check("fresh.quiet", "no critical push and no alarm in the first minutes of a new installation (only the INFO reminder)", not crit and lab.state("binary_sensor.ecco_alert_active") == "off", [p.get("title") for p in crit][:3])
    rec.check("fresh.session", "the commissioning session and the owner's unattended allowance are off", lab.state("input_boolean.ecco_commissioning_session") == "off" and lab.state("input_boolean.ecco_gentle_unattended_allowed") == "off", "")
    ceiling = lab.state("input_number.ecco_grid_import_ceiling_w")
    rec.check("fresh.gates", "the readiness is NOT_READY and the export start gate is closed on a new installation (the owner's switches are off)", lab.state("binary_sensor.ecco_export_start_allowed") != "on" and lab.state("sensor.ecco_readiness_gentle") == "NOT_READY",
              (lab.state("binary_sensor.ecco_export_start_allowed"), lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers")))
    rec.note(f"MEASURED: on a new installation binary_sensor.ecco_charge_start_allowed reads {lab.state('binary_sensor.ecco_charge_start_allowed')} while the Gentle readiness is NOT_READY, and the owner's grid import ceiling helper reads {ceiling} (0 switches the Home Assistant headroom test OFF by design: set it to the 11 kW ceiling at install)")
    rec.note("readiness on a new installation: %s, blockers %s" % (lab.state("sensor.ecco_readiness_gentle"), lab.state("sensor.ecco_readiness_gentle_blockers")))
    seeded = {k: lab.state(k) for k in ("input_boolean.ecco_defaults_initialized", "input_boolean.ecco_plan_defaults_seeded", "input_boolean.ecco_plan_overrides_enabled", "input_number.ecco_minimum_reserve_soc", "input_number.ecco_plan_policy_min_expiry",
                                        "input_number.ecco_plan_policy_hold_default", "input_number.ecco_plan_policy_hold_cap", "input_number.ecco_plan_policy_skip_cap", "input_number.ecco_plan_policy_cut_default", "input_number.ecco_plan_policy_cut_cap",
                                        "input_number.ecco_plan_policy_cut_reserve", "input_datetime.ecco_plan_policy_skip_until")}
    rec.note("first-run seeds read: " + json.dumps(seeded))
    rec.check("fresh.seed.flag", "the first-run flag reads on once the seed has run", seeded["input_boolean.ecco_defaults_initialized"] == "on", seeded["input_boolean.ecco_defaults_initialized"])
    rec.check("fresh.seed.plan", "the plan package seeds the owner's accepted limits (15 min minimum, Hold 240 default and 1440 cap, Skip cap 1440, power cut 1440 default, 4320 cap, reserve 80, Skip tonight ends 07:00) and leaves the override switch OFF",
              [float(seeded[k] or -1) for k in ("input_number.ecco_plan_policy_min_expiry", "input_number.ecco_plan_policy_hold_default", "input_number.ecco_plan_policy_hold_cap", "input_number.ecco_plan_policy_skip_cap", "input_number.ecco_plan_policy_cut_default", "input_number.ecco_plan_policy_cut_cap", "input_number.ecco_plan_policy_cut_reserve")] == [15, 240, 1440, 1440, 1440, 4320, 80]
              and seeded["input_datetime.ecco_plan_policy_skip_until"] == "07:00:00" and seeded["input_boolean.ecco_plan_overrides_enabled"] == "off", seeded)
    rec.check("fresh.seed.reserve", "the owner's reserve is seeded to the documented starting value (40) and the reserve script then refuses nothing for being 'pending'", float(seeded["input_number.ecco_minimum_reserve_soc"] or -1) == 40.0, seeded["input_number.ecco_minimum_reserve_soc"])


def _edge(lab: Lab, rec, tag: str) -> None:
    rec.section(f"7 the start of Home Assistant close to the window opening ({tag}): the outcome is a start or a TOLD skip, never silence")
    c = make_ctx(lab, rec)
    m = c.mark()
    t0 = time.time()
    while time.time() - t0 < MISSED_TOLD_POLL_S:      # a skipped night is told 660 s after the due time (00:41:00 for the 00:30 window; ecco_nightly_missed_told), so the poll must outlast that
        if nightly_text_final(lab.state("input_text.ecco_nightly_last_result")) or lab.state(dz("binary_sensor", "gentle_charge_active")) == "on":      # a REQUESTING or WAITING text is not yet the outcome
            break
        time.sleep(2.0)
    waited_s = round(time.time() - t0)
    time.sleep(8.0)
    res = lab.state("input_text.ecco_nightly_last_result") or ""
    res = "" if res in ("unknown", "unavailable") else res
    told = nightly_text_final(res)      # an interim text (REQUESTING, WAITING) left standing after the whole wait is NOT the owner being told why not
    started = lab.state(dz("binary_sensor", "gentle_charge_active")) == "on"
    eid = lab.automation("ecco_gentle_nightly_start")
    tr = lab.ha.ws({"type": "trace/list", "domain": "automation", "item_id": "ecco_gentle_nightly_start"}).get("result") or []
    rec.note(f"{tag}: HA start captured {lab.state('input_datetime.ecco_nightly_ha_start')}, clock now {lab.utcnow().strftime('%H:%M:%S')}, started {started}, nightly result {res[:150]!r}, traces " + "; ".join(f"{r['timestamp']['start'][11:19]} {r['script_execution']} {r.get('last_step')}" for r in tr) + f"; readiness {lab.state('sensor.ecco_readiness_gentle')}")
    rec.check(f"{tag}.outcome", "the outcome is a START or a result text that tells the owner why not, by 00:41 (the designed time, 660 s after the 00:30 due time) and so within this section's wait (an empty result, or an interim REQUESTING or WAITING text that never became a result, with nothing started after the whole wait is silence)", started or told, (started, res[:100], waited_s))
    if not (started or told) and waited_s >= MISSED_TOLD_POLL_S:      # only when the owner is STILL not told after the whole wait (the designed telling is at 00:41, 660 s after the due time)
        rec.defect("H2-NS-01", "MINOR", "COMMISSION", f"When Home Assistant is NOT RUNNING at the minute the Gentle window opens (down, or still starting: this instance needs about 15 s from start to RUNNING) the nightly automation does not run at all (no trace) and, because the R9 rule never starts a missed night after a restart, it never runs for that night and nothing is started (the R9 rule, correct) but the owner is NOT told by 00:41 (the designed time, 660 s after the 00:30 due time; ecco_nightly_missed_told) nor within the whole {waited_s} s wait of this section: input_text.ecco_nightly_last_result stays empty and no notice or INFO alert says that tonight's Gentle start was skipped (the header: every outcome that is not a normal start is told). The inverter's own cheap-rate charge is not affected. Detected at the start clock " + tag + "; starts 55 s and 25 s earlier give a normal start.", f"clocks suite section {tag} (MEASURED: no trace of the nightly automation, HA start captured after the due time)")
    if "missed" in tag.lower() or "late" in tag.lower():
        rec.check(f"{tag}.missed", "a start after the window opened is a MISSED run: nothing started, and the owner is told", (not started) and "MISSED" in res.upper(), (started, res[:100]))


def s_edge_a(lab, rec):
    _edge(lab, rec, "edge_a")


def s_edge_b(lab, rec):
    _edge(lab, rec, "edge_b")


def s_edge_c(lab, rec):
    _edge(lab, rec, "edge_c")


def s_edge_late(lab, rec):
    _edge(lab, rec, "edge_late")


# ---- round 2 (lane H2): scheduled Free Power and Dump to Grid starts at a clock time through their time triggers and the R9 capture -----------------------------------------------
SECTION_CLOCKS.update({"sched_fp": "2026-12-15T09:54:30+00:00", "sched_dump": "2026-12-15T09:54:30+00:00", "sched_missed": "2026-12-15T09:54:30+00:00"})
SECTIONS.extend(["sched_fp", "sched_dump", "sched_missed"])
SCHED = {
    "fp": dict(prefix="ecco_free_power", active=("binary_sensor", "free_power_active"), press="start_free_power_charge_now", extra={"input_number.ecco_free_power_schedule_power": 3000},
               label="Free Power", ok_prefix=r"STARTED OK - 3000W for 20 min"),
    "dump": dict(prefix="ecco_dump_to_grid", active=("binary_sensor", "dump_to_grid_active"), press="start_dump_to_grid_now", extra={"input_number.ecco_dump_to_grid_schedule_power": 3000, "input_number.ecco_dump_to_grid_schedule_stop_soc": 30},
                 label="Dump to Grid", ok_prefix=r"STARTED OK - 3000W for 20 min, Stop SOC (3\d|[4-9]\d)%",   # the staged Stop SOC 30 is raised to the effective reserve (40 on this seed)
                 dongle={"dump_to_grid_max_grid_export": 8000}),   # dongle settings seeded before the arming (the simulated factory value is 0 = not configured); see _sched_arm
}


def _sched_arm(lab: Lab, rec, kind: str, minutes_ahead: int = 3) -> tuple[str, "object"]:
    """Wait for the time trust and the R9 capture, then arm a schedule for the whole minute `minutes_ahead` ahead; returns (the label, the due instant)."""
    from datetime import timedelta

    k = SCHED[kind]
    pre = k["prefix"]
    lab.scenario("normal_day")
    lab.set_helper("input_boolean.ecco_commissioning_session", "on")
    ok = lab.wait_for(lambda: lab.state("binary_sensor.ecco_time_trusted_for_ha_schedules") == "on", 300)
    time.sleep(8.0)
    cap = lab.state(f"input_datetime.{pre}_ha_start")
    rec.note(f"{k['label']}: time trusted {ok}; captured Home Assistant start {cap!r}; instance clock {lab.utcnow().strftime('%H:%M:%S')}")
    due = lab.utcnow().replace(second=0, microsecond=0) + timedelta(minutes=minutes_ahead)
    label = due.strftime("%Y-%m-%d %H:%M:%S")
    lab.set_helper(f"input_datetime.{pre}_schedule_start", label)
    lab.set_helper(f"input_number.{pre}_schedule_duration", 20)
    for eid, v in k["extra"].items():
        lab.set_helper(eid, v)
    # The dongle's own settings the schedule gate reads (after the scenario load, which resets them to the factory values, and before the arming, which the gate judges 3 s later). For the Dump
    # that is the maximum grid export: the gate's power cap is the lowest of the proven level, the headroom below the power ceiling and the headroom below this export limit (23 Dec 2026), and a
    # factory 0 (= not configured) reads POWER_CAP_UNREADABLE and disarms, as the real firmware refuses a Dump START at 0. With 8000 W the cap is the proven 3000 W level.
    for key, v in (k.get("dongle") or {}).items():
        lab.drive(**{key: v})
        seen = lab.wait_for(lambda key=key, v=v: float(lab.state(dz("number", key)) or -1) == float(v), 15)
        rec.note(f"{k['label']}: dongle setting {key} seeded to {v} ({'read back' if seen else 'NOT read back'}: {lab.state(dz('number', key))}); gate {lab.state('sensor.ecco_schedule_gate_dump')}, cap {lab.state('sensor.ecco_schedule_dump_power_cap')} W")
    lab.clear_logs()
    lab.set_helper(f"input_boolean.{pre}_schedule_armed", "on")
    time.sleep(4.0)
    return label, due


def _sched_on_time(lab: Lab, rec, kind: str, tag: str) -> None:
    k = SCHED[kind]
    pre = k["prefix"]
    act = dz(*k["active"])
    rec.section(f"{'8' if kind == 'fp' else '9'} a scheduled {k['label']} start at a clock time: arm, the time trigger, the guarded start, the result (oracle: the package header, R9)")
    make_ctx(lab, rec)
    label, due = _sched_arm(lab, rec, kind)
    armed = lab.state(f"input_boolean.{pre}_schedule_armed")
    res_arm = lab.state(f"input_text.{pre}_schedule_last_result") or ""
    rec.check(f"{tag}.armed", f"the schedule for {label} is accepted and stays armed ({res_arm[:70]!r})", armed == "on" and not res_arm.startswith("REJECTED"), (armed, res_arm[:90]))
    before = lab.state(act)
    for _ in range(400):
        if lab.utcnow() >= due:
            break
        time.sleep(1.0)
    t_due = lab.utcnow()
    started = lab.wait_for(lambda: lab.state(act) == "on", 150)
    t_on = lab.utcnow()
    res = lab.state(f"input_text.{pre}_schedule_last_result") or ""
    presses = [e for e in lab.commands(400) if e.get("kind") == "press" and (e.get("data") or {}).get("key") == k["press"]]
    rec.note(f"{k['label']}: due {label}, trigger seen at {t_due.strftime('%H:%M:%S')}, active at {t_on.strftime('%H:%M:%S')}, result {res[:110]!r}, presses {len(presses)}, armed now {lab.state(f'input_boolean.{pre}_schedule_armed')}")
    rec.check(f"{tag}.started", f"{k['label']} starts after the due time (before: {before}) on the simulated dongle", started and before != "on", (before, lab.state(act)))
    rec.check(f"{tag}.once", "the START button was pressed exactly once", len(presses) == 1, len(presses))
    time.sleep(6.0)
    res = lab.state(f"input_text.{pre}_schedule_last_result") or ""
    import re as _re

    rec.check(f"{tag}.result", f"the result reads STARTED OK with the staged values ({k['ok_prefix']!r})", _re.match(k["ok_prefix"], res) is not None, res[:120])
    lat = (t_on - due).total_seconds()
    rec.check(f"{tag}.latency", "the start followed the due time within 90 s of the clock (the retry loop is bounded and the gate may wait for a quiet bus)", 0 <= lat <= 90, round(lat, 1))
    lab.try_call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_free_power_restore_now" if kind == "fp" else "button.ecco_clock_dongle_end_dump_to_grid_restore_now"})
    time.sleep(8.0)
    lab.set_helper(f"input_boolean.{pre}_schedule_armed", "off")
    if kind == "dump":
        _sched_dump_no_cap(lab, rec, tag)


def _sched_dump_no_cap(lab: Lab, rec, tag: str) -> None:
    """The negative of the Dump cap: with the dongle's maximum grid export back at its factory 0 (= not configured) a Dump schedule is disarmed by the gate and never pressed."""
    from datetime import timedelta

    pre = SCHED["dump"]["prefix"]
    mx = dz("number", "dump_to_grid_max_grid_export")
    lab.drive(dump_to_grid_max_grid_export=0)
    lab.wait_for(lambda: float(lab.state(mx) or -1) == 0, 15)
    due = lab.utcnow().replace(second=0, microsecond=0) + timedelta(minutes=3)      # the same distance as the positive run, so the same TOU slots are touched
    lab.set_helper(f"input_datetime.{pre}_schedule_start", due.strftime("%Y-%m-%d %H:%M:%S"))
    lab.set_helper(f"input_number.{pre}_schedule_duration", 20)
    lab.clear_logs()
    lab.set_helper(f"input_boolean.{pre}_schedule_armed", "on")
    t_arm = time.time()
    off_in_time = lab.wait_for(lambda: lab.state(f"input_boolean.{pre}_schedule_armed") == "off", 150)      # the gate judges an arming 3 s later; a 30 s debounce and a check every minute may follow: how long it took is recorded
    off_s = round(time.time() - t_arm) if off_in_time else "not within 150"
    rec.note(f"{tag}: with the maximum grid export at 0 the Dump schedule read off after {off_s} s counted from the arming")
    lab.wait_for(lambda: lab.utcnow() >= due + timedelta(seconds=15), 260)      # past the due time, so that "never pressed" is not true only because the time had not come
    res = lab.state(f"input_text.{pre}_schedule_last_result") or ""      # read after that wait: the gate disarms at its own pace (3 s after arming, a 30 s debounce, a check every minute), so a read 8 s after arming can still see the arming text
    armed = lab.state(f"input_boolean.{pre}_schedule_armed")
    presses = [e for e in lab.commands(400) if e.get("kind") == "press" and (e.get("data") or {}).get("key") == SCHED["dump"]["press"]]
    rec.check(f"{tag}.nocap", "with the dongle's maximum grid export at 0 (not configured) an armed Dump schedule is disarmed with the 'cannot be read or is too low' text and the START button is never pressed (the real firmware refuses a Dump START at 0 as well)",
              armed == "off" and "cannot be read or is too low" in res and not presses, (armed, res[:140], len(presses), lab.state("sensor.ecco_schedule_gate_dump"), lab.state("sensor.ecco_schedule_dump_power_cap"), f"off after {off_s} s"))
    lab.set_helper(f"input_boolean.{pre}_schedule_armed", "off")
    lab.drive(dump_to_grid_max_grid_export=8000)


def s_sched_fp(lab: Lab, rec) -> None:
    _sched_on_time(lab, rec, "fp", "schedfp")


def s_sched_dump(lab: Lab, rec) -> None:
    _sched_on_time(lab, rec, "dump", "scheddump")


def s_sched_missed(lab: Lab, rec) -> None:
    rec.section("10 a scheduled Free Power start whose time falls while Home Assistant is DOWN: never started after the restart (R9), told, disarmed")
    make_ctx(lab, rec)
    label, due = _sched_arm(lab, rec, "fp", minutes_ahead=3)
    pre = SCHED["fp"]["prefix"]
    rec.check("schedmiss.armed", "the schedule is armed before the restart", lab.state(f"input_boolean.{pre}_schedule_armed") == "on", label)
    r = lab.restart("graceful", down_s=float(max(60, int((due - lab.utcnow()).total_seconds()) + 75)))      # Home Assistant is down across the due time; the simulated clock continues
    rec.note(f"restart: {json.dumps({k: v for k, v in r.items() if k in ('mode', 'stopped_s', 'total_s', 'clock')})}; instance clock after {lab.utcnow().strftime('%H:%M:%S')}, due {label}")
    lab.start_tap(["ecco_alert"])
    t0 = time.time()
    res = ""
    while time.time() - t0 < 420:
        res = lab.state(f"input_text.{pre}_schedule_last_result") or ""
        if res.startswith(("MISSED", "STARTED", "FAILED", "BLOCKED", "CANCELLED")):
            break
        time.sleep(3.0)
    time.sleep(5.0)
    res = lab.state(f"input_text.{pre}_schedule_last_result") or ""
    presses = [e for e in lab.commands(400) if e.get("kind") == "press" and (e.get("data") or {}).get("key") == SCHED["fp"]["press"]]
    rec.note(f"after the restart: result {res[:120]!r}, armed {lab.state(f'input_boolean.{pre}_schedule_armed')}, Free Power active {lab.state(dz('binary_sensor', 'free_power_active'))}, presses {len(presses)}")
    rec.check("schedmiss.nostart", "nothing is started after the restart (no press, Free Power not active)", not presses and lab.state(dz("binary_sensor", "free_power_active")) != "on", (len(presses), lab.state(dz("binary_sensor", "free_power_active"))))
    rec.check("schedmiss.told", "the owner is told: the result reads MISSED and the schedule is disarmed", res.startswith("MISSED") and lab.state(f"input_boolean.{pre}_schedule_armed") == "off", (res[:100], lab.state(f"input_boolean.{pre}_schedule_armed")))


# ---- round 2 (lane H2): the two clock change nights (Europe/London), the nightly window and the schedule arm -------------------------------------------------------------------------
# dst_autumn is DEFINED but NOT in the default list: under a shifted clock (time_machine) Home Assistant reads a NAIVE local text as UTC whatever the process zone is, so in British Summer Time
# (the whole autumn night before 01:00 UTC) the time trust reads UNTRUSTED with a skew of exactly 3600 s and every guard fails closed (MEASURED 15 Dec 2026; the SAME zone without a shifted
# clock, Europe/Paris on a real clock, reads TRUSTED with skew 0). The section would test the harness, not the packages. Run it only on a build where that is fixed.
SECTION_CLOCKS.update({"dst_spring": "2027-03-28T00:25:30+00:00"})
SECTION_CLOCKS_NOT_RUNNABLE = {"dst_autumn": "2027-10-30T23:25:30+00:00"}
SECTION_FLAGS = {"dst_spring": ["--tz", "Europe/London"], "dst_autumn": ["--tz", "Europe/London"]}      # extra build flags of a section (the runner passes them to `build`)
SECTIONS.extend(["dst_spring"])


def _dst(lab: Lab, rec, tag: str, skipped_label: str, what: str) -> None:
    rec.section(f"{'11' if tag == 'dst_spring' else '12'} the clock change night ({what}, Europe/London): the nightly start tells the owner it was not requested; a schedule at a skipped or repeated local time is refused")
    c = make_ctx(lab, rec)
    lab.scenario("normal_night")
    lab.set_helper("input_boolean.ecco_commissioning_session", "on")
    lab.set_helper("input_boolean.ecco_gentle_automation_enabled", "on")
    rec.note(f"{tag}: instance local time {lab.tpl('{{ now().strftime(\"%Y-%m-%d %H:%M:%S %Z\") }}')}; window core {lab.state('sensor.ecco_nightly_window_core')}")
    m0 = c.mark()
    for _ in range(900):
        if lab.tpl("{{ now().strftime('%H:%M:%S') }}") >= "00:30:05":
            break
        time.sleep(1.0)
    t_w = time.time()
    while time.time() - t_w < 400 and not nightly_text_final(lab.state("input_text.ecco_nightly_last_result")):    # the nightly automation waits up to 5 minutes for a readiness that a clock change window may never reach (a REQUESTING or WAITING text is not yet the outcome)
        time.sleep(3.0)
    time.sleep(6.0)
    rec.note(f"{tag}: the nightly result appeared {round(time.time() - t_w)} s after 00:30:05; readiness {lab.state('sensor.ecco_readiness_gentle')} blockers {lab.state('sensor.ecco_readiness_gentle_blockers')}")
    core = (lab.state("sensor.ecco_nightly_window_core") or "").split(";")
    res = lab.state("input_text.ecco_nightly_last_result") or ""
    started = lab.state(dz("binary_sensor", "gentle_charge_active")) == "on"
    rec.note(f"{tag}: window core {';'.join(core)}; nightly result {res[:160]!r}; lease active {started}; clock change field {core[6] if len(core) > 6 else '?'}")
    rec.check(f"{tag}.flag", "the nightly window rule flags the clock change inside the charging window (field 7 of the window core is not 0)", len(core) == 7 and core[6] != "0", core)
    rec.check(f"{tag}.told", "tonight's Gentle charge is NOT requested and the owner is told (result SKIPPED CLOCK_CHANGE)", res.startswith("SKIPPED CLOCK_CHANGE") and not started, (res[:120], started))
    info = [p for p in lab.notify() if "ALR_GENTLE_NIGHT" in json.dumps(p) or "Gentle charge was not requested" in json.dumps(p)]
    rec.check(f"{tag}.info", "one quiet INFO push says so (reason CLOCK_CHANGE)", len(info) >= 1 and all(((p.get("data") or {}).get("push") or {}).get("interruption-level") != "critical" for p in info), len(info))
    # the schedule arm refuses a start time that is skipped (spring) or repeated (autumn) in the local zone
    lab.set_helper("input_datetime.ecco_free_power_schedule_start", skipped_label)
    lab.set_helper("input_number.ecco_free_power_schedule_duration", 20)
    lab.set_helper("input_number.ecco_free_power_schedule_power", 3000)
    lab.set_helper("input_boolean.ecco_free_power_schedule_armed", "on")
    time.sleep(6.0)
    r2 = lab.state("input_text.ecco_free_power_schedule_last_result") or ""
    rec.check(f"{tag}.arm", f"arming Free Power at {skipped_label} ({what}) is refused with the clock change text and the schedule is disarmed", r2.startswith("REJECTED - the start time is a skipped, repeated or unreadable local time (clock change)") and lab.state("input_boolean.ecco_free_power_schedule_armed") == "off", (r2[:120], lab.state("input_boolean.ecco_free_power_schedule_armed")))


def s_dst_spring(lab: Lab, rec) -> None:
    _dst(lab, rec, "dst_spring", "2027-03-28 01:30:00", "01:30 does not exist: the clocks go forward at 01:00 GMT")


def s_dst_autumn(lab: Lab, rec) -> None:
    _dst(lab, rec, "dst_autumn", "2027-10-31 01:30:00", "01:30 happens twice: the clocks go back at 02:00 BST")


# ---- 26 Dec 2026 (lab95, pull request 95): the alarm that needs the engine clock past noon, and the readiness-lost rule on the real core at an evening and a midday clock ------------------------------------
# nightoff  starts at 11:52 so that the instance is up a few minutes before noon: the baseline-tick-overdue flag is raised BEFORE noon (nothing may happen), the sensor turns on at 12:00 (the minute re-render of now()),
#           and ONE ALARM ALR_NIGHT_CHARGE_OFF follows after the 10 minute delay_on (about 12:10), with the final text, the hazard latch and a critical push; a CLEAR when the flag goes off. About 20 minutes.
# rl_a, rl_b  an evening clock (16:30): the Free Power and Dump leases of the readiness-lost rule (see suite_alerts_more.s_rl_a and s_rl_b, about 17 and 22 minutes each)
# rl_mid    a midday clock (11:00, the house slot 05:30 to 12:00 is the running slot): Free Power at 8 kW and at 3 kW, the verdict and the real lists only (about 5 minutes)
SECTION_CLOCKS.update({"nightoff": "2026-12-15T11:52:00+00:00", "rl_a": "2026-12-15T16:30:00+00:00", "rl_b": "2026-12-15T16:30:00+00:00", "rl_mid": "2026-12-15T11:00:00+00:00"})
SECTIONS.extend(["nightoff", "rl_a", "rl_b", "rl_mid"])


def s_nightoff(lab: Lab, rec) -> None:
    from .alertlib import APPROVED, LATCHES, text_problems
    from .suite_alerts_more import _eng_clock

    rec.section("13 ALR_NIGHT_CHARGE_OFF: the baseline-tick-overdue flag still on from noon raises ONE ALARM after 10 minutes (final wording, hazard latch, critical push), cleared when it ends")
    c = make_ctx(lab, rec)
    key, BT, SENS = "ALR_NIGHT_CHARGE_OFF", dz("binary_sensor", "ecco_baseline_tick_overdue"), "binary_sensor.ecco_alert_cond_night_charge_off"
    lvl, want, fam, _kind = APPROVED[key]
    c.clean()
    clock0 = _eng_clock(lab)
    hour0 = int(lab.tpl("{{ now().hour }}"))
    rec.note(f"the engine clock when the case starts: {clock0} (hour {hour0})")
    m = c.mark()
    lab.set_raw(BT, "on")
    t_flag = time.time()
    base = c.wait_event("ALR_BASELINE_TICK_OVERDUE", "RAISE", m, 20.0)      # the earlier ALARM of the same flag rings at once and starts its own escalation loop: stop that loop so that the pushes below are this alarm's own
    rec.check("nightoff.baseline", "ALR_BASELINE_TICK_OVERDUE (the earlier alarm of the same flag) is raised at once, as before (it is not changed)", len(base) == 1, len(base))
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    before_noon_ok = None
    if hour0 < 12:
        # the flag is on before noon: the sensor and the alarm must stay off until the hour is 12
        bad = []
        while int(lab.tpl("{{ now().hour }}")) < 12 and time.time() - t_flag < 520:
            lab.set_raw(BT, "on")
            if lab.state(SENS) == "on" or c.events(key, since=m):
                bad.append(_eng_clock(lab))
            time.sleep(5.0)
        before_noon_ok = not bad
        rec.check("nightoff.before_noon", f"{key}: the flag on BEFORE noon raises nothing and the sensor stays off (until the engine hour is 12)", before_noon_ok, bad[:3])
    else:
        rec.note("the engine clock was already past noon when the case began: the before-noon check is not made (start the section earlier)")
    t12 = time.time()
    got = []
    while time.time() - t12 < 780.0 and not got:
        lab.set_raw(BT, "on")
        time.sleep(10.0)
        got = c.events(key, "RAISE", m)
        if got:
            break
    e = (got[0]["data"] or {}) if got else {}
    dt = (got[0]["rx"] - t12) if got else -1.0
    rec.note(f"{key} raised at engine clock {_eng_clock(lab)}; {round(dt)} s after the engine hour became 12 (or after the case began when it began past noon)")
    rec.check("nightoff.raise", f"{key}: ONE ALARM with the agreed (final) text, about 10 minutes after the sensor turned on", len(got) == 1 and e.get("level") == lvl and e.get("text") == want and dt >= 480.0,
              (len(got), e.get("level"), e.get("text"), round(dt)))
    rec.check("nightoff.words", f"{key}: plain ASCII, at most 200 characters, no advice words", text_problems(str(e.get("text") or "")) == [], text_problems(str(e.get("text") or "")))
    time.sleep(2.0)
    crit = c.pushes(m, level="critical", title_has="NIGHT_CHARGE_OFF")
    rec.check("nightoff.push", f"{key}: a critical push carries the same text, the hazard latch is on and a persistent notice stands", bool(crit) and crit[0].get("message") == e.get("text") and c.latches().get(fam) == "on" and c.notice(key) is not None,
              (len(crit), c.latches(), c.notice(key) is not None))
    rec.note("latches while both baseline alarms stand: " + str(c.latches()))
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    m2 = c.mark()
    lab.set_raw(BT, "off")
    cl = c.wait_event(key, "CLEAR", m2, 120.0)
    time.sleep(1.0)
    rec.check("nightoff.clear", f"{key}: when the flag ends it is CLEARED once (event, notice dismissed) and the latch stays for the owner's reset", len(cl) == 1 and c.notice(key) is None and c.latches().get(fam) == "on", (len(cl), c.latches()))
    lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
    c.clean()


def s_rl_a(lab: Lab, rec) -> None:
    from .suite_alerts_more import s_rl_a as body

    body(make_ctx(lab, rec))


def s_rl_b(lab: Lab, rec) -> None:
    from .suite_alerts_more import s_rl_b as body

    body(make_ctx(lab, rec))


def s_rl_mid(lab: Lab, rec) -> None:
    from .suite_alerts_more import s_rl_short as body

    body(make_ctx(lab, rec))
