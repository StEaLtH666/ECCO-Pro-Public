#!/usr/bin/env python3
"""R1 D4a: the runtime that binds the pure cores (F4, URM, gate, CT trust, small records) into the object the firmware drives (T-005, T-006 at the runtime level).

Header firmware/include/ecco_r1_runtime.h, host harness registry/tests/r1_runtime_harness.cpp (a SIMULATED inverter and durable store driven exactly like the
firmware glue: tick once per second, then perform the operations r1_next_io() asks for and report the results).

  [1] the header compiles under three standards with -Werror and the harness builds;
  [2] every scenario of the harness passes: owner stop and hazard stop (F4 without clock, Home Assistant or CT; bits preserved; only 274..279 written; only words with a
      Grid bit), the dead-man (300 s edge, not armed without an obligation), the protection-data trust (AGING, STALE, FROZEN, IMPLAUSIBLE, telemetry offline: raises
      blocked at once, ONE decrease-only step-down, F4 30 s after the onset, never a raise, nothing written without an obligation), boot (open obligation, non-CLEAR
      record, defective record, unreadable store, unreadable small records), planned stop (no latch, baseline re-tick owed, overdue), the post-raise watch, the gate
      wrapper, the START check and the inhibits, the owner actions of recovery_execute, I/O faults (failed reads, writes, commits, results that never arrive),
      grid loss, the unexplained-change detector, readiness, the publication of every value and the dedup helpers;
      T-006: the nine A4 offline scenarios by name (S1 reboot with a 60 A lease and Grid ticked, S2 reboot with a stop in force, S3 unreadable store at boot, S4 the
      15 minute reboot loop with the host away, S5 no Wi-Fi, no clock and no CT after a reboot, S6 reboot during a 230 write, S7 reboots in a row, S8 a planned restart of
      90 s and one of 25 min, S9 the slot-end release while a Grid slot runs);
  [3] MUTATION: single-line mutants of the header are each killed (a failing scenario or a compile error).

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _r1_host as H  # noqa: E402

CHK = H.Checker()
check = CHK.check

MIN_PASS = 842  # the number of PASS lines the unmutated harness must print (a scenario silently dropped lowers it; round 3: +51 for the manual clock sync guard; round 4: +147 for the verification fixes; part F: +3 for ED-01, the refusal texts fit the editor's 120 characters)

MUTANTS = [
    ("profile v2: targets copied from the source words", "    p.reg268_273[i] = w[7 + i];\n    p.reg274_279[i] = w[13 + i];\n    p.reg250_255[i] = w[22 + i];\n  }\n  p.reg232 = w[19];", "    p.reg268_273[i] = w[13 + i];\n    p.reg274_279[i] = w[13 + i];\n    p.reg250_255[i] = w[22 + i];\n  }\n  p.reg232 = w[19];"),
    ("profile v2: the nonce is not stored", "  p.save_nonce = save_nonce;", "  p.save_nonce = 0;"),
    ("profile v2: the built record is not sealed", "  p.save_nonce = save_nonce;\n  return seal_profile_v2(p);", "  p.save_nonce = save_nonce;\n  return p;"),
    ("profile v2: register 230 is not checked at the Save", "  if (!normal_current_valid(w[28])) {", "  if (false) {"),
    ("profile v2: a target above 100 is storable", "    if (w[7 + i] > kSocMax) {", "    if (false) {"),
    ("profile v2: a source word of 2 is storable", "    if (w[13 + i] > 1) {", "    if (false) {"),
    ("profile v2: a power outside 500..8000 is storable", "    if (w[1 + i] < kTouPowerMinW || w[1 + i] > kTouPowerMaxW) {", "    if (false) {"),
    ("profile v2: the export limit is not checked at the Save", "  if (w[0] != 2) {", "  if (false) {"),
    ("profile v2: a record that is not VALID keeps its copy", "  c.p = (c.cls == PC_VALID) ? p : FallbackProfileV2{};", "  c.p = p;"),
    ("profile v2 live match: freshness ignored", "  if (c.cls != PC_VALID || !cache_fresh) return false;", "  if (c.cls != PC_VALID) return false;"),
    ("profile v2 live match: the context registers are not compared", "  return urm_e1_equal(c.p, live) && urm_ctx_equal(c.p, live);", "  return urm_e1_equal(c.p, live);"),
    ("profile v2 invalidate: the flag is not set", "  p.flags = (uint16_t) (p.flags | PROFILE_V2_FLAG_INVALIDATED);", "  p.flags = p.flags;"),
    ("profile v2 invalidate: the generation may fall", "  if (generation > p.generation) p.generation = generation;", "  p.generation = generation;"),
    ("profile v2: the words come back with 230 from register 245", "  w[28] = p.reg230;\n  w[29] = p.reg245;", "  w[28] = p.reg245;\n  w[29] = p.reg245;"),
    ("start: Free Power and Dump need the live match too", "  s.live_match = f.profile_live_match || !need_live_match;", "  s.live_match = f.profile_live_match;"),
    ("start: Gentle does not need the live match", "  s.live_match = f.profile_live_match || !need_live_match;", "  s.live_match = f.profile_live_match || true;"),
    ("reboot: the loss threshold is halved", "  if (elapsed_ms(f.now_ms, s.since_ms) < kRebootLossMs) return false;", "  if (elapsed_ms(f.now_ms, s.since_ms) < kRebootLossMs / 2) return false;"),
    ("reboot: no re-check", "  return elapsed_ms(f.now_ms, s.pending_ms) >= kRebootRecheckMs;", "  return true;"),
    ("reboot: a lease does not keep the device running", "  const bool quiescent = census_clear && f.bus_free && !r1_obligation_any(rt, f) && !urm_latch(rt.urm)", "  const bool quiescent = census_clear && f.bus_free && !urm_latch(rt.urm)"),
    ("reboot: a running F4 does not keep the device running", "!urm_latch(rt.urm) && !f4_pending(rt.urm.f4) && rt.inflight == IP_NONE;", "!urm_latch(rt.urm) && rt.inflight == IP_NONE;"),
    ("reboot: the census is ignored", "  const bool quiescent = census_clear && f.bus_free", "  const bool quiescent = f.bus_free"),
    ("reboot: the bus is ignored", "census_clear && f.bus_free && !r1_obligation_any", "census_clear && !r1_obligation_any"),
    ("reboot: an operation in flight is ignored", "!f4_pending(rt.urm.f4) && rt.inflight == IP_NONE;", "!f4_pending(rt.urm.f4);"),
    ("reboot: a client that comes back does not reset the loss", "  if (comms_ok) {\n    s = RebootState{};\n    return false;\n  }", "  if (comms_ok) {\n    return false;\n  }"),
    ("reboot: quiescence lost in the re-check does not restart it", "  if (!quiescent) {\n    s.pending = false;\n    return false;\n  }", "  if (!quiescent) {\n    return false;\n  }"),
    ("dead-man never armed", "  const bool armed = r1_obligation_any(rt, f);\n  if (dead_man_due(", "  const bool armed = false;\n  if (dead_man_due("),
    ("dead-man edge doubled", "rt.hb_last_ms, rt.boot_origin_ms, kSupervisionLostMs)) {\n    r1_trigger", "rt.hb_last_ms, rt.boot_origin_ms, 2 * kSupervisionLostMs)) {\n    r1_trigger"),
    ("telemetry offline is trusted", "  const bool untrusted = ct_untrusted(rt.ct_state) || !f.telemetry_online || !f.grid_known;", "  const bool untrusted = ct_untrusted(rt.ct_state);"),
    ("protection F4 request dropped", "  if (rt.prot_out.request_f4) r1_trigger(rt, f, F4R_PROTECTION_DATA_UNTRUSTED, RR_PROTECTION_DATA_UNTRUSTED);", ""),
    ("protection acts without an obligation", "rt.prot_out = protection_tick(rt.prot, charge_open, untrusted,", "rt.prot_out = protection_tick(rt.prot, true, untrusted,"),
    ('charge never open for the CT rule (no obligation counts)', '  const bool obligation_now = r1_obligation_for_urm(rt, f);', '  const bool obligation_now = false;'),
    ("step-down always at the floor", "      const bool low = v[0] <= f.protective_floor_a;", "      const bool low = true;"),
    ("step-down never at the floor", "      const bool low = v[0] <= f.protective_floor_a;", "      const bool low = false;"),
    ("step-down writes 185", "IO_WRITE, kRegCurrent, f.protective_floor_a, 1)", "IO_WRITE, kRegCurrent, kMaxCurrentA, 1)"),
    ("step-down writes without reading", "    if (rt.sd.phase == SD_WRITE) return r1_begin(", "    if (true) return r1_begin("),
    # (the two watch mutants below follow the F-05 / F-10 / WS-03 rewrite of the watch call: the breach and the floor are locals now; the mutation is the same)
    ("watch ignores the breach", "const uint8_t wa = watch_decide(rt.watch, now, breach_now, at_floor);", "const uint8_t wa = watch_decide(rt.watch, now, false, at_floor);"),
    ("watch never at the floor", "const uint8_t wa = watch_decide(rt.watch, now, breach_now, at_floor);", "const uint8_t wa = watch_decide(rt.watch, now, breach_now, false);"),
    ("breach ignores the latest sample", "return f.import_mean30_w > cap || f.import_latest_w > cap + kGateMarginW;", "return f.import_mean30_w > cap;"),
    ("planned record not created", "if (f4_reason_planned(r.reason) && rt.urm.stage == UST_IDLE) {", "if (false) {"),
    ("gate ignores the latch", "  g.latch_set = urm_latch(rt.urm);", "  g.latch_set = false;"),
    ('gate takes the CT as fresh', '  g.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06: the FW-070', '  g.ct_fresh = true;  // FW4-06: the FW-070'),
    ("gate holds not counted", "  } else if (o.decision == GD_HOLD || o.decision == GD_REFUSE) {\n    rt.c_gate_held = rt.c_gate_held + 1;", "  } else if (o.decision == GD_HOLD || o.decision == GD_REFUSE) {"),
    ("gate allows not counted", "    rt.c_gate_allowed = rt.c_gate_allowed + 1;", ""),
    ("Skip tonight ignored", "  s.skip_active = inhibit_active(rt.inhibit.skip_until,", "  s.skip_active = false && inhibit_active(rt.inhibit.skip_until,"),
    ("start refusal not counted", "    rt.c_start_inhibits = rt.c_start_inhibits + 1;\n    r1_event(rt, f.now_ms, \"START\"", "    r1_event(rt, f.now_ms, \"START\""),
    ("start ignores the latch", "  s.latch = urm_latch(rt.urm);\n  s.other_lease", "  s.latch = false;\n  s.other_lease"),
    ("an owed planned stop is no other lease", "  s.other_lease = other_lease || r1_planned_owed(rt);", "  s.other_lease = other_lease;"),
    ("ACCEPT without the arm", "    if (!f.arm_on) res = EX_NEEDS_ARM;\n    else if (!r1_confirm_equals(confirmation, \"ACCEPT\"", "    if (false) res = EX_NEEDS_ARM;\n    else if (!r1_confirm_equals(confirmation, \"ACCEPT\""),
    ("SET_MODE without the arm", "    else if (!f.arm_on) res = EX_NEEDS_ARM;\n    else if (!r1_confirm_equals_word", "    else if (false) res = EX_NEEDS_ARM;\n    else if (!r1_confirm_equals_word"),
    ("mode not committed", "      rt.settings_commit_owed = true;\n    }\n  } else {", "    }\n  } else {"),
    ("REACTIVATE phrase ignores the sequence", "r1_confirm_equals(confirmation, \"REACTIVATE\", rt.urm.rec.event_seq)", "r1_confirm_equals(confirmation, \"REACTIVATE\", 0)"),
    ("in-flight never times out", "if (elapsed_ms(f.now_ms, rt.inflight_ms) >= kInflightTimeoutMs) {", "if (false) {"),
    ("live map: 244", "  l.r244 = b[3];", "  l.r244 = b[2];"),
    ("live map: targets", "    l.target[i] = b[27 + i];", "    l.target[i] = b[26 + i];"),
    ("live map: sources", "    l.source[i] = b[33 + i];", "    l.source[i] = b[32 + i];"),
    ("live map: 230 from read A", "  l.r230 = a[0];", "  l.r230 = a[1];"),
    ("CT mean ignores the 30 s window", "    if (elapsed_ms(now_ms, rt.ring.ms[i]) <= 30000u) {", "    if (true) {"),
    ("own writes are counted as foreign", "    const bool own = rt.write_since_read || (", "    const bool own = false && ("),
    ("a foreign change is never counted", "    if (!own) {\n      urm_note_unexplained(rt.urm);", "    if (false) {\n      urm_note_unexplained(rt.urm);"),
    ("watch read without the enable", "  if (f.idle_watch_enabled && f.unexplained_enabled && f.bus_free && (watch_due", "  if (f.idle_watch_enabled && f.bus_free && (watch_due"),
    ("grid loss after 30 s", "elapsed_ms(now, rt.grid_loss_since_ms) >= kGridLossTriggerS * 1000u", "elapsed_ms(now, rt.grid_loss_since_ms) >= 30000u"),
    ("readiness skips the supervision check", "  if (!(rt.sup_tracking && elapsed_ms(f.now_ms, rt.sup_since_ms) >= kReadinessSupervisedS * 1000u)) fail(\"SUPERVISION_NOT_STABLE\");", ""),
    ("boot mode is FULL", "  rt.urm.mode = settings_mode_from(b.settings_load, b.settings);", "  rt.urm.mode = MODE_FULL;"),
    ("an unreadable inhibit reads as readable", "    rt.inhibit_readable = b.inhibit_load == RL_OK && inhibit_defect(b.inhibit) == SM_NONE;", "    rt.inhibit_readable = true;"),
    ("an unreadable planned record is ignored", "    rt.planned = planned_stop_make(0x3F, 0x3F, F4R_WINDOW_END, false, 0);", "    rt.planned = seal_planned(PlannedStopRecordV1{});"),
    ("small commits wait for an idle URM", "  if (f4_pending(rt.urm.f4) || (urm_active(rt.urm) && rt.urm.stage != UST_HOLD)) return", "  if (f4_pending(rt.urm.f4) || urm_active(rt.urm)) return"),
    ("hazard text not mapped", "  uint8_t f4r = F4R_HA_HAZARD;\n  uint8_t rr = RR_HA_HAZARD;", "  uint8_t f4r = F4R_OWNER_STOP;\n  uint8_t rr = RR_OWNER_STOP;"),
    # D4c: the END family and the legacy raise sites
    ("END KEEP: the lease ends before F4 is verified", "  if (rt.urm.f4.phase != F4P_IDLE || rt.urm.f4.state != F4_VERIFIED) return false;\n  rt.end_keep_pending = false;", "  rt.end_keep_pending = false;"),
    ("END KEEP: a request never lapses", "  if (elapsed_ms(f.now_ms, rt.end_keep_ms) > kEndKeepWindowMs) {", "  if (false) {"),
    ("END KEEP: the exemption is never granted", "  rt.end_keep_exempt = true;\n  rt.end_keep_exempt_ms = f.now_ms;", "  rt.end_keep_exempt_ms = f.now_ms;"),
    ("END KEEP: the exemption never expires", "  if (elapsed_ms(f.now_ms, rt.end_keep_exempt_ms) > kEndKeepWindowMs || f4_pending(rt.urm.f4)) {", "  if (false) {"),
    ("END KEEP: the exemption outlives the lease", "inline void r1_lease_cleared(R1Runtime &rt) { rt.end_keep_exempt = false; }", "inline void r1_lease_cleared(R1Runtime &rt) { (void) rt; }"),
    ("legacy raise: every path may pass the latch", "  const bool keep = restore_path && r1_end_keep_exempt_now(rt, f);", "  const bool keep = r1_end_keep_exempt_now(rt, f);"),
    ("legacy raise: a sized step is accepted", "(o.decision == GD_SIZED && o.allowed_a >= target_a);", "(o.decision == GD_SIZED);"),
    ("legacy raise: the grid is assumed off", "  g.grid_active = grid_active && !keep;", "  g.grid_active = false;"),
    ("legacy raise: the caller's no-charge-slot statement is ignored", "  g.grid_active = grid_active && !keep;", "  g.grid_active = !keep;"),
    ("restore gate: the slot powers are not asked", "  if (any) {\n    GateIn g;\n    g.kind = RK_RAISE_POWER;", "  if (false) {\n    GateIn g;\n    g.kind = RK_RAISE_POWER;"),
    ("restore gate: register 230 is not asked", "  if (grid_running_after && target_a > live_a) return r1_legacy_raise_230(rt, f, live_a, target_a, false, grid_running_after);", "  if (false) return r1_legacy_raise_230(rt, f, live_a, target_a, false, grid_running_after);"),
    ("restore gate: register 230 is asked even when no charge slot runs", "  if (grid_running_after && target_a > live_a) return", "  if (target_a > live_a) return"),
    ("restore gate: the power raise is asked even with no source set", "    if (sources_now && nw > (int32_t) overlay_power_w) {", "    if (nw > (int32_t) overlay_power_w) {"),
    ("restore gate: the recovery latch does not hold a restore", "  if (urm_latch(rt.urm) || f4_pending(rt.urm.f4)) {\n    GateIn probe;", "  if (false) {\n    GateIn probe;"),
    ("restore gate: a running F4 does not hold a restore", "  if (urm_latch(rt.urm) || f4_pending(rt.urm.f4)) {\n    GateIn probe;", "  if (urm_latch(rt.urm)) {\n    GateIn probe;"),
    ("restore gate: the latch hold is not counted or published", "    const GateOut o = r1_gate_core(rt, f, probe);", "    const GateOut o = GateOut{};"),
    ("restore gate: register 230 is asked as if no charge slot ran", "r1_legacy_raise_230(rt, f, live_a, target_a, false, grid_running_after);", "r1_legacy_raise_230(rt, f, live_a, target_a, false, false);"),
    ("restore gate: the power raise is asked as if no source were set", "    g.grid_active = sources_now;\n    g.bus_quiet = true;", "    g.grid_active = false;\n    g.bus_quiet = true;"),
    ("restore gate: the smallest slot raise is asked instead of the largest", "      if (!any || d > worst_d) {", "      if (!any || d < worst_d) {"),
    ("restore gate: a lowering of a slot power is a raise", "    if (sources_now && nw > (int32_t) overlay_power_w) {", "    if (sources_now && nw != (int32_t) overlay_power_w) {"),
    ("restore gate: a refused power raise is allowed", "    if (o.decision != GD_ALLOW) {\n      r.allowed = false;", "    if (false) {\n      r.allowed = false;"),
    ("slot model: no clock is not running", "  if (!clock_ok || minute_of_day >= 1440) return true;", "  if (!clock_ok || minute_of_day >= 1440) return false;"),
    ('slot model: an unreadable time is not running', '    if (r1_slot_start_min(times[i]) < 0) return true;\n  }\n  const uint8_t live = r1_slot_model_mask(', '    if (r1_slot_start_min(times[i]) < 0) return false;\n  }\n  const uint8_t live = r1_slot_model_mask('),
    ('slot model: a wrapping slot is missed', '    const int32_t since_start = ((t - s) % 86400 + 86400) % 86400;', '    const int32_t since_start = t >= s ? t - s : 86400;'),
    ('slot model: a slot without a charge source counts', '    if ((live & (1u << i)) != 0 && (flags[i] & 0x0003u) != 0) return true;', '    if ((live & (1u << i)) != 0) return true;'),
    ("slot model: only bit 0 is a charge source", "(flags[i] & 0x0003u) != 0) return true;", "(flags[i] & 0x0001u) != 0) return true;"),
    ('slot model: the last second of a running slot is lost', '    if (since_start < len) {', '    if (since_start + 1 < len) {'),
    ("legacy raise: a verified raise starts no watch", "  r1_note_raise(rt, now_ms);\n  rt.legacy_raises = rt.legacy_raises + 1;", "  rt.legacy_raises = rt.legacy_raises + 1;"),
    ("hand-over: ready without a durable record", "  return r1_record_durable(rt) ? HO_READY : HO_WAIT;", "  return HO_READY;"),
    ("hand-over: a record in flight counts as durable", "rt.urm.rec.state != RS_CLEAR && !rt.urm.commit_owed && !rt.urm.durable_lost", "rt.urm.rec.state != RS_CLEAR && !rt.urm.durable_lost"),
    ("hand-over: no latch is opened", "    r1_trigger(rt, f, F4R_OWNER_END_KEEP, RR_OWNER_END_KEEP);\n    return HO_WAIT;", "    return HO_WAIT;"),
    ("START safe current ignores the import trust", "  return rt.import_trusted ? safe_current_a(", "  return true ? safe_current_a("),
    # D4k: the V2 verdict (9.4), the poll-cache detector (9.2), the slot facts, the stop at target and the baseline re-tick (9.3)
    ("verdict: a candidate the V1 review refuses is not reported", "  if (!cand_saveable) {\n    t.add(\"NOT_ELIGIBLE\");", "  if (false) {\n    t.add(\"NOT_ELIGIBLE\");"),
    ("verdict: a refusal is reported as OK", "  t.add(\"REFUSED:\");\n  t.add(why);", "  t.add(\"OK\");"),
    ("verdict: no candidate still gives a verdict", "  if (!cand_valid) return;\n  TextOut t(out, cap);", "  TextOut t(out, cap);"),
    ("verdict: not appended while a profile is saved", "    v.add_uint(f.profile.generation);\n    if (f.cand_verdict[0] != '\\0') {", "    v.add_uint(f.profile.generation);\n    if (false) {"),
    ("verdict: not appended before the first Save", "    v.add(\"NONE\");\n    if (f.cand_verdict[0] != '\\0') {", "    v.add(\"NONE\");\n    if (false) {"),
    ("poll detector: a repeated poll counter is observed again", "  if (rt.obs_have && poll_seq == rt.obs_seq) return;\n", ""),
    ("poll detector: a cache that is not fresh is observed", "  if (!cache_fresh) return;\n  if (rt.obs_have", "  if (rt.obs_have"),
    ("slot facts: a slot due within 300 s is tickable", "      if (secs_to_start > kSlotDueSoonS) f.tickable_mask", "      if (secs_to_start > 0u) f.tickable_mask"),
    ("slot facts: the seconds of the minute are ignored", "(uint32_t) until_end_min * 60u - f.second_of_minute;\n        f.slot_end_epoch", "(uint32_t) until_end_min * 60u;\n        f.slot_end_epoch"),
    ("slot facts: the slot end epoch is not derived", "f.slot_end_epoch = f.epoch != 0 ? f.epoch + f.secs_to_slot_end : 0u;", "f.slot_end_epoch = 0u;"),
    ("slot facts: only bit 0 is a charge source", "if ((f.slot_source[i] & 0x0003u) != 0 && f.secs_to_slot_end == kSecsUnknown) {", "if ((f.slot_source[i] & 0x0001u) != 0 && f.secs_to_slot_end == kSecsUnknown) {"),
    ("slot facts: bit 1 makes a Grid slot", "if ((f.slot_source[i] & 0x0001u) != 0 && f.grid_slot_target < 0)", "if ((f.slot_source[i] & 0x0003u) != 0 && f.grid_slot_target < 0)"),
    ("slot facts: a wrapping slot is missed", "    else if (e < s) in = t >= s || t < e;\n    if (in) {", "    else if (e < s) in = false;\n    if (in) {"),
    ("slot facts: an unreadable slot time is accepted", "    if (start[i] < 0) return;", ""),
    ("slot facts: an untrusted table is used", "  if (!f.slot_table_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) return;", "  if (f.minute_of_day >= 1440 || f.second_of_minute > 59) return;"),
    ("slot facts: minute 1440 is accepted", "f.minute_of_day >= 1440 || f.second_of_minute > 59) return;\n  int start", "f.minute_of_day > 1440 || f.second_of_minute > 59) return;\n  int start"),
    ("stop at target: applies when the targets are equal", "(int) f.grid_slot_target > (int) f.plan_target;", "(int) f.grid_slot_target >= (int) f.plan_target;"),
    ("stop at target: no debounce", "  if (elapsed_ms(f.now_ms, rt.target_seen_ms) < kTargetStopDebounceS * 1000u) return false;\n", ""),
    ("stop at target: a dip below the target does not restart the debounce", "    rt.target_seen = false;\n    return false;\n  }\n  if (!rt.target_seen) {", "    return false;\n  }\n  if (!rt.target_seen) {"),
    ("stop at target: a stale SOC reading counts", "  if (!f.soc_ok || f.plan_target == 0 || f.soc < f.plan_target) {", "  if (f.plan_target == 0 || f.soc < f.plan_target) {"),
    ("stop at target: the latch does not hold it", "  if (urm_latch(rt.urm) || f4_pending(rt.urm.f4) || rt.urm.stage != UST_IDLE) return false;\n  if (!r1_planned_stop_applies(f))", "  if (!r1_planned_stop_applies(f))"),
    ("stop at target: asked again after it was asked", "  rt.target_stop_done = true;\n  r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\"", "  r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\""),
    ("stop at target: the end of the lease does not release the latch", "    rt.target_stop_done = false;\n    rt.target_seen = false;\n    return false;\n  }\n  if (rt.target_stop_done)", "    rt.target_seen = false;\n    return false;\n  }\n  if (rt.target_stop_done)"),
    ("planned stop: the slot end is not captured when asked", "  rt.planned_slot_end_epoch = f.slot_end_epoch;  // the slot that is running NOW", "  (void) rt.planned_slot_end_epoch;  // the slot that is running NOW"),
    ("baseline: not-before time ignored", "      if (!baseline_due(rt.planned, f.clock_trusted, f.epoch, elapsed_ms(f.now_ms, rt.planned_since_ms) / 1000u)) return none;\n", ""),
    ("baseline: a slot that cannot be re-ticked now still starts an attempt", "      if (r1_bt_candidates(rt, f) == 0) return none;\n", ""),
    ("baseline: the gate hold is ignored", "      if (o.decision != GD_ALLOW) {  // HOLD is a normal outcome", "      if (false) {  // HOLD is a normal outcome"),
    ("baseline: the gate asks about a neutral raise", "      g.kind = RK_RETICK_SOURCE;", "      g.kind = RK_RAISE_TARGET_FLOOR;"),
    ("baseline: the gate asks with no charger current", "      g.live_a = b.live_a;", "      g.live_a = 0;"),
    ("baseline: the other bits of the source word are dropped", "      b.written = (uint16_t) (b.src[b.slot] | 1u);", "      b.written = 1u;"),
    ("baseline: the confirming read comes at once", "      if (elapsed_ms(f.now_ms, b.write_ms) < kBtVerifyGapMs) return none;\n", ""),
    ("baseline: a word that did not read back is accepted", "      if (v[b.slot] != b.written) {", "      if (false) {"),
    ("baseline: the machine never gives up", "  if (b.fails >= kBtMaxFails) {\n    b.gave_up = true;", "  if (false) {\n    b.gave_up = true;"),
    ("baseline: no wait between failed attempts", "      if (b.have_fail && elapsed_ms(f.now_ms, b.fail_ms) < kBtRetryS * 1000u) return none;\n", ""),
    ("baseline: a re-tick starts no post-raise watch", "      r1_note_raise(rt, f.now_ms);  // a re-tick is a raise: the 10 minute post-raise watch runs\n", ""),
    ("baseline: a verified slot stays owed", "      r1_bt_set_owed(rt, (uint8_t) (rt.planned.owed_mask & ~(1u << b.slot)));\n", ""),
    ("baseline: a record the saved profile no longer backs stays owed", "(rt.planned.owed_mask & r1_profile_grid_mask(f)) == 0) {", "false) {"),
    ("baseline: a slot the owner re-ticked is written again", "      const uint8_t still = (uint8_t) (owed & grid & ~already);", "      const uint8_t still = (uint8_t) (owed & grid);"),
    ("baseline: an open lease, latch, F4 or episode does not hold it", "  if (f.obligation_open || urm_latch(rt.urm) || f4_pending(rt.urm.f4) || rt.urm.stage != UST_IDLE || rt.urm.durable_lost) return false;\n  if (!rt.import_trusted", "  if (rt.urm.durable_lost) return false;\n  if (!rt.import_trusted"),
    ("baseline: an implausible register 230 is accepted", "      if (b.live_a < kStepA || b.live_a > kMaxCurrentA) r1_bt_fail", "      if (false) r1_bt_fail"),
    ("baseline: the highest owed slot goes first", "      uint8_t k = 0;\n      while (k < kSlotCount && ((cand >> k) & 1u) == 0) k++;", "      uint8_t k = 1;\n      while (k < kSlotCount && ((cand >> k) & 1u) == 0) k++;"),
    # D4l: arm expiry (N4) and the Sync Inverter Clock refusal (N8)
    ("arm expiry: the window is doubled", "  return elapsed_ms(now_ms, w.since_ms) > kArmWindowMs;", "  return elapsed_ms(now_ms, w.since_ms) > 2 * kArmWindowMs;"),
    ("arm expiry: the expiry comes at once", "  return elapsed_ms(now_ms, w.since_ms) > kArmWindowMs;", "  return elapsed_ms(now_ms, w.since_ms) > 0;"),
    ("arm expiry: turning an arm off does not reset its watch", "  if (!state) {\n    w.on = false;\n    return false;\n  }\n  if (!w.on) {", "  if (!state) {\n    return false;\n  }\n  if (!w.on) {"),
    ("arm expiry: the window starts when the watch was started, not when the arm came on", "    w.on = true;\n    w.since_ms = now_ms;\n    return false;", "    w.on = true;\n    return false;"),
    ("sync: an owed planned stop or an open recovery record does not block", "inline bool r1_sync_blocked(const R1Runtime &rt, const R1Facts &f) { return r1_obligation_any(rt, f) || urm_latch(rt.urm); }", "inline bool r1_sync_blocked(const R1Runtime &rt, const R1Facts &f) { return f.obligation_open || urm_latch(rt.urm); }"),
    # D4n: the recovery ring (S-003): the last 8 episodes
    ("ring: an ended episode leaves no entry", "    rt.recovery_ring = ring_push(rt.recovery_ring, re);\n", ""),
    ("ring: no commit is owed after an episode", "    rt.urm.ring_ready = false;\n    rt.ring_commit_owed = true;", "    rt.urm.ring_ready = false;"),
    ("ring: the same episode is pushed again at every tick", "    rt.urm.ring_ready = false;\n    rt.ring_commit_owed = true;", "    rt.ring_commit_owed = true;"),
    ("ring: a successful commit does not clear the owed flag", "        else if (rt.small_inflight == SMALL_RING) rt.ring_commit_owed = false;\n", ""),
    ("ring: the boot ignores the stored ring", "  if (b.ring_load == RL_OK) rt.recovery_ring = decode_ring(b.ring);", "  (void) b.ring_load;"),
    ("ring: an unreadable stored ring is read as it is", "  if (b.ring_load == RL_OK) rt.recovery_ring = decode_ring(b.ring);", "  rt.recovery_ring = decode_ring(b.ring);"),
    ("ring: the slots F4 stopped are not recorded", "    re.f4_slots = rt.urm.ring.f4_slots;", "    re.f4_slots = 0;"),
    ("reading fresh: a never-taken reading is fresh", "inline bool r1_reading_fresh(uint32_t now_ms, uint32_t last_ms) { return last_ms != 0u && elapsed_ms(now_ms, last_ms) <= kReadingFreshMs; }", "inline bool r1_reading_fresh(uint32_t now_ms, uint32_t last_ms) { return elapsed_ms(now_ms, last_ms) <= kReadingFreshMs; }"),
    ("reading fresh: the window is 180 s", "constexpr uint32_t kReadingFreshMs = 90000;", "constexpr uint32_t kReadingFreshMs = 180000;"),
    ("sync: a lease does not block", "inline bool r1_sync_blocked(const R1Runtime &rt, const R1Facts &f) { return r1_obligation_any(rt, f) || urm_latch(rt.urm); }", "inline bool r1_sync_blocked(const R1Runtime &rt, const R1Facts &f) { (void) f; return r1_record_open(rt) || urm_latch(rt.urm); }"),
    # D4m: the LeaseRecordV2 sidecar (S-004): the latched ceiling survives a reboot
    ("lease sidecar: the wanted record forgets the ceiling", "  r.latched_ceiling_w = (in.ceiling_w >= kLeaseCeilingMinW && in.ceiling_w <= kLeaseCeilingMaxW) ? in.ceiling_w : 0u;", "  r.latched_ceiling_w = 0u;"),
    ("lease sidecar: an out-of-range ceiling is stored as it is", "  r.latched_ceiling_w = (in.ceiling_w >= kLeaseCeilingMinW && in.ceiling_w <= kLeaseCeilingMaxW) ? in.ceiling_w : 0u;", "  r.latched_ceiling_w = in.ceiling_w;"),
    ("lease sidecar: a closed lease wants an ACTIVE record", "  if (!in.open) return seal_lease(r);\n  r.state = LV2_ACTIVE;", "  r.state = LV2_ACTIVE;"),
    ("lease sidecar: the forced-decrease budget is not stored", "  r.forced_used = in.forced;", "  r.forced_used = 0;"),
    ("lease sidecar: the original current is not stored", "  r.original_a = in.original_a;", "  r.original_a = 0;"),
    ("lease sidecar: the planned-owed mask is not stored", "  r.planned_owed_mask = (uint8_t) (in.planned_owed & 0x3F);", "  r.planned_owed_mask = 0;"),
    ("lease sidecar: the adjusted mask is not stored", "  r.adjusted_mask = in.adjusted ? 1 : 0;", "  r.adjusted_mask = 0;"),
    ("lease sidecar: the change counter alone costs a flash write", "  a.changes_used = 0;\n  b.changes_used = 0;\n", ""),
    ("lease sidecar: an unloaded cache commits", "  if (!c.known || c.fails >= kLeaseMaxFails) return false;", "  if (c.fails >= kLeaseMaxFails) return false;"),
    ("lease sidecar: the failures never stop the attempts", "  if (!c.known || c.fails >= kLeaseMaxFails) return false;", "  if (!c.known) return false;"),
    ("lease sidecar: no wait between attempts", "  return !c.have_attempt || elapsed_ms(now_ms, c.attempt_ms) >= kLeaseCommitGapMs;", "  return true;"),
    ("lease sidecar: an unchanged record is committed again", "  if (encode_lease(a) == encode_lease(b)) return false;\n", ""),
    ("lease sidecar: a failed commit updates the stored record", "  if (ok) {\n    c.rec = want;\n    c.load = RL_OK;\n    c.fails = 0;\n  } else {\n    c.fails = (uint8_t) (c.fails + 1);\n  }", "  c.rec = want;\n  c.load = RL_OK;\n  c.fails = 0;"),
    ("lease sidecar: a verified commit does not reset the failures", "    c.load = RL_OK;\n    c.fails = 0;\n  } else {", "    c.load = RL_OK;\n  } else {"),
    ("lease sidecar: an unreadable stored record is read as it is", "  if (load == RL_OK) c.rec = decode_lease(b);", "  c.rec = decode_lease(b);"),
    ("profile stale: a newer V1 record is not stale", "  return c.cls == PC_VALID && v1_known && c.p.generation != v1_generation;", "  return c.cls == PC_VALID && v1_known && c.p.generation > v1_generation;"),
    ("profile stale: an older V1 record is not stale", "  return c.cls == PC_VALID && v1_known && c.p.generation != v1_generation;", "  return c.cls == PC_VALID && v1_known && c.p.generation < v1_generation;"),
    ("profile stale: an unreadable V1 record demotes the profile", "  return c.cls == PC_VALID && v1_known && c.p.generation != v1_generation;", "  return c.cls == PC_VALID && c.p.generation != v1_generation;"),
    ("profile stale: any record can be stale", "  return c.cls == PC_VALID && v1_known && c.p.generation != v1_generation;", "  return v1_known && c.p.generation != v1_generation;"),
    ("profile stale: the facts keep the VALID class", "  return (c.cls == PC_VALID && c.stale) ? (uint8_t) PC_INVALIDATED : c.cls;", "  return c.cls;"),
    ("profile stale: a stale record can match the live state", "  if (c.stale) return false;  // D7: a record that is not the owner's latest Save never matches\n", ""),
    ("profile stale: a V1-only profile is shown without a VALID V1 record", "  return c.cls == PC_NOT_CAPTURED && v1_valid;", "  return c.cls == PC_NOT_CAPTURED;"),
    ("profile stale: the display ignores the V1-only state", "  return (c.cls == PC_VALID && c.stale) || c.v1_only;", "  return c.cls == PC_VALID && c.stale;"),
    ("profile stale: the version text lacks the marker", '    if (f.profile_stale) v.add(";STALE");\n', ""),
    ("pub helpers: the pointer form of the text helper publishes every call", "template<typename T> inline void pub_text(T *ent, const char *v) {\n  pub_text(*ent, v);\n}", "template<typename T> inline void pub_text(T *ent, const char *v) {\n  ent->publish_state(std::string(v));\n}"),
    ("pub helpers: the pointer form of the bool helper publishes every call", "template<typename T> inline void pub_bool(T *ent, bool v) {\n  pub_bool(*ent, v);\n}", "template<typename T> inline void pub_bool(T *ent, bool v) {\n  ent->publish_state(v);\n}"),
    ("pub helpers: the pointer form of the number helper publishes every call", "template<typename T> inline void pub_num(T *ent, int32_t v) {\n  pub_num(*ent, v);\n}", "template<typename T> inline void pub_num(T *ent, int32_t v) {\n  ent->publish_state((float) v);\n}"),
    ("pub helpers: the pointer form of the number helper maps the unknown to a number", "template<typename T> inline void pub_num(T *ent, int32_t v) {\n  pub_num(*ent, v);\n}", "template<typename T> inline void pub_num(T *ent, int32_t v) {\n  pub_num(*ent, v == kUnknownNum ? 0 : v);\n}"),
    # ---- release-candidate review fixes (round 1): each mutant puts one fixed defect back (or removes one pinned term); a surviving mutant would mean the fix is untested
    ("F-01: the Free Power overlay's power is not added to the import", '  const int32_t add = imax32((int32_t) requested_w, charger_ac_w(amps));', '  const int32_t add = 0;'),
    ('F-01 (FW4-05): the slot power is not counted (only the AC draw of the current)', 'imax32((int32_t) requested_w, charger_ac_w(amps));', 'charger_ac_w(amps);'),
    ('F-01: the 500 W margin is dropped from the Free Power START', 'f.batt_discharge_w + add + kGateMarginW + allowance_w <=', 'f.batt_discharge_w + add + allowance_w <='),
    ('F-01: the latched ceiling is ignored by the Free Power START', 'allowance_w <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;', 'allowance_w <= effective_ceiling_w(0)) ? amps : (uint16_t) 0;'),
    ("F-01: untrusted import data does not refuse the Free Power START", "  if (!rt.import_trusted || amps_max == 0 || requested_w == 0) return 0;", "  if (amps_max == 0 || requested_w == 0) return 0;"),
    ("F-01: the Free Power START current is not clamped to 185 A", "  const uint16_t amps = amps_max > kMaxCurrentA ? (uint16_t) kMaxCurrentA : amps_max;", "  const uint16_t amps = amps_max;"),
    ('F-01: a boundary is exclusive', 'allowance_w <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;', 'allowance_w < effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;'),
    ("F-04: a failed small commit is asked again at once", "  const bool small_due = !rt.small_failed || elapsed_ms(f.now_ms, rt.small_fail_ms) >= kSmallRetryMs;", "  const bool small_due = true;"),
    ("F-04: a failed small commit is not remembered", "      rt.small_failed = !ok;  // F-04: a failure backs the small commits off for kSmallRetryMs", "      rt.small_failed = false;"),
    ("F-04: the step-down waits for the storage commits again", "  if (!urm_active(rt.urm) && rt.sd.wanted && !rt.sd.done && rt.sd.tries < kStepDownTries", "  if (!urm_active(rt.urm) && !rt.inhibit_commit_owed && rt.sd.wanted && !rt.sd.done && rt.sd.tries < kStepDownTries"),
    ("F-05: the watch does not act under the recovery latch (condition)", "  if (rt.import_trusted && watch_active(rt.watch, now)) {\n    const uint32_t breach_s", "  if (rt.import_trusted && !latched_now && watch_active(rt.watch, now)) {\n    const uint32_t breach_s"),
    ("F-05: under the latch a breach asks for a step-down nobody can write", "const bool at_floor = rt.sd.at_floor || latched_now || fp_lease ||", "const bool at_floor = rt.sd.at_floor || fp_lease ||"),
    ("F-10: spent step-down attempts do not escalate to F4", "rt.sd.at_floor || latched_now || fp_lease || step_down_spent ||", "rt.sd.at_floor || latched_now || fp_lease ||"),
    ("F-10: the step-down attempts count as spent at once", "  const bool step_down_spent = rt.sd.tries >= kStepDownTries && !rt.sd.done;", "  const bool step_down_spent = !rt.sd.done;"),
    ("WS-03: an ACTIVE Gentle lease does not govern register 230", "    const bool lease_governs = f.gentle_active && !f.gentle_locked && !latched_now;", "    const bool lease_governs = false;"),
    ("WS-03: a Gentle lease in a lockout still governs register 230", "    const bool lease_governs = f.gentle_active && !f.gentle_locked && !latched_now;", "    const bool lease_governs = f.gentle_active && !latched_now;"),
    ("WS-03 / F-10: a lasting breach never calls F4", "(breach_s >= kWatchYieldBreachS);", "(breach_s >= 1000000u);"),
    ("WS-03: the yield to the Gentle governor ends at once", "(breach_s >= kWatchYieldBreachS);", "(lease_governs);"),
    ("F-10: a lasting breach calls F4 only under a Gentle lease", "(breach_s >= kWatchYieldBreachS);", "(lease_governs && breach_s >= kWatchYieldBreachS);"),
    ("WS-03: a Free Power lease gets the step-down", "    const bool fp_lease = (f.feature_mask & kFeatureFreePower) != 0 && !latched_now;", "    const bool fp_lease = false;"),
    ("WS-03: a lease that does not own 230 gets the protective step-down", "  bool sd_want = rt.prot_out.step_down && r1_owns_230(f);", "  bool sd_want = rt.prot_out.step_down;"),
    ("WS-03: a lease behind a floored register 230 is not ended when the data returns", "  if (was_onset && !rt.prot.onset && rt.sd.done && r1_owns_230(f) && !urm_latch(rt.urm)) r1_trigger(", "  if (false && was_onset && !rt.prot.onset && rt.sd.done && r1_owns_230(f) && !urm_latch(rt.urm)) r1_trigger("),
    ("WS-03: the lease is ended when the data returns even without a step-down", "  if (was_onset && !rt.prot.onset && rt.sd.done && r1_owns_230(f) && !urm_latch(rt.urm)) r1_trigger(", "  if (was_onset && !rt.prot.onset && r1_owns_230(f) && !urm_latch(rt.urm)) r1_trigger("),
    ("F-11: a verified restore does not pay the owed planned stop", "  if (r1_planned_owed(rt) && !rt.planned_commit_owed && rt.urm.stage == UST_HOLD && !rt.urm.commit_owed &&", "  if (false && r1_planned_owed(rt) && !rt.planned_commit_owed && rt.urm.stage == UST_HOLD && !rt.urm.commit_owed &&"),
    ("F-11: any held episode pays the owed planned stop", "      (rt.urm.rec.result == RE_APPLIED_VERIFIED || rt.urm.rec.result == RE_ALREADY_AT_PROFILE)) {", "      true) {"),
    ("WS-01: the editor is never blocked", "  return urm_latch(rt.urm) || f4_pending(rt.urm.f4) || r1_planned_owed(rt) || r1_record_open(rt);", "  return false;"),
    ("WS-01: an owed planned stop does not block the editor", "  return urm_latch(rt.urm) || f4_pending(rt.urm.f4) || r1_planned_owed(rt) || r1_record_open(rt);", "  return urm_latch(rt.urm) || f4_pending(rt.urm.f4) || r1_record_open(rt);"),
    ("WS-01: a pending F4 does not block the editor", "  return urm_latch(rt.urm) || f4_pending(rt.urm.f4) || r1_planned_owed(rt) || r1_record_open(rt);", "  return urm_latch(rt.urm) || r1_planned_owed(rt) || r1_record_open(rt);"),
    ('F-08: an open lease does not block the profile Save', '  return r1_editor_blocked(rt, f) || f.obligation_open;\n}', '  return r1_editor_blocked(rt, f);\n}'),
    ("F-08: the profile Save ignores the editor's states", '  return r1_editor_blocked(rt, f) || f.obligation_open;\n}', '  return f.obligation_open;\n}'),
    ("F-06: a late terminal of an earlier request of the same class is taken", "  const bool last_of_class = pend == 1;", "  const bool last_of_class = true;"),
    ("F-06: the shape of the operation is not compared", "w.kind == kind && w.reg == reg && w.count == count;", "w.kind == kind;"),
    ("F-06: the register of a write is not compared", "w.kind == kind && w.reg == reg && w.count == count;", "w.kind == kind && w.count == count;"),
    ("F-06: a terminal after the pump stopped waiting is taken", "  const bool mine = w.await && !w.done && last_of_class", "  const bool mine = !w.done && last_of_class"),
    ("F-06: a second terminal is taken", "  const bool mine = w.await && !w.done && last_of_class", "  const bool mine = w.await && last_of_class"),
    ("F-06: a short reply is accepted", "      if (values == nullptr || dest == nullptr || n != (size_t) count || n > dest_cap) {", "      if (values == nullptr || dest == nullptr || n < (size_t) count || n > dest_cap) {"),
    ("F-06: a long reply is accepted", "      if (values == nullptr || dest == nullptr || n != (size_t) count || n > dest_cap) {", "      if (values == nullptr || dest == nullptr || n > (size_t) count || n > dest_cap) {"),
    ("F-06: the runtime accepts a read result of another length", "(v == nullptr || n != count)) ok = false;  // F-06: EXACTLY the registers asked for", "(v == nullptr || n < count)) ok = false;"),
    ("F-06: an outstanding request whose terminal never came blinds the binding for ever", "  if ((w.pend_rd > 0 || w.pend_wr > 0) && elapsed_ms(now_ms, w.pend_ms) > kWaitStaleMs) {", "  if (false) {"),
    ("F-06: the class counters are not kept apart", "  uint8_t &pend = kind == IO_READ ? w.pend_rd : w.pend_wr;\n  if (pend < 255)", "  uint8_t &pend = w.pend_rd;\n  if (pend < 255)"),
    ("F-13: the restore ignores a lost grid (the runtime does not tell the machine)", "  e.grid_lost = f.grid_known && !f.grid_connected;\n", ""),
    ("F-09: CT_NOT_FRESH is not a readiness condition", '  if (!rt.ct_fresh) fail("CT_NOT_FRESH");', ""),
    ("F-09: GRID_DISCONNECTED is not a readiness condition", '  if (!(f.grid_known && f.grid_connected)) fail("GRID_DISCONNECTED");', ""),
    ("F-09: PROFILE_GENERATION_CHANGED is not a readiness condition", '  else if (rt.urm.rec.profile_generation != f.profile.generation) fail("PROFILE_GENERATION_CHANGED");', ""),
    ("F-09: UNEXPLAINED_CHANGE is not a readiness condition", '  if (rt.urm.rec.unexplained_changes != rt.unexplained_at_episode) fail("UNEXPLAINED_CHANGE");', ""),
    ("F-09: CLOCK_NOT_TRUSTED is not a readiness condition", '  if (!f.clock_trusted) fail("CLOCK_NOT_TRUSTED");', ""),
    ("F-09: PROTECTION_UNTRUSTED is not a readiness condition", '  if (!rt.import_trusted) fail("PROTECTION_UNTRUSTED");', ""),
    ("F-09: OBLIGATION_OPEN is not a readiness condition", '  if (r1_obligation_for_urm(rt, f)) fail("OBLIGATION_OPEN");', ""),
    ("F-09: RESULT_NOT_VERIFIED is not a readiness condition", '    fail("RESULT_NOT_VERIFIED");', "    (void) 0;"),
    ("F-09: PROFILE_NOT_VALID is not a readiness condition", '  if (f.profile_class != PC_VALID) fail("PROFILE_NOT_VALID");\n  else if', '  if (false) fail("PROFILE_NOT_VALID");\n  else if'),
    ("F-09: the 30 s mean breach test is 500 W looser", "return f.import_mean30_w > cap || f.import_latest_w > cap + kGateMarginW;", "return f.import_mean30_w > cap + kGateMarginW || f.import_latest_w > cap + kGateMarginW;"),
    ("F-09: the latest-sample breach test has no margin", "return f.import_mean30_w > cap || f.import_latest_w > cap + kGateMarginW;", "return f.import_mean30_w > cap || f.import_latest_w > cap;"),
    ('F-09: a START takes the CT as trusted', '  s.ct_trusted = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06', '  s.ct_trusted = true;  // FW4-06'),
    ("F-01 inputs: the voltage is not checked", "  if (std::isnan(watts) || std::isnan(volts) || !(volts > 0.0f) || watts < 0.0f) return (uint16_t) kMaxCurrentA;", "  if (std::isnan(watts) || std::isnan(volts) || watts < 0.0f) return (uint16_t) kMaxCurrentA;"),
    ("F-01 inputs: the current is not clamped to 185 A", "  return a < 1 ? (uint16_t) 1 : a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;", "  return a < 1 ? (uint16_t) 1 : (uint16_t) a;"),
    ("F-01 inputs: the current is not at least 1 A", "  return a < 1 ? (uint16_t) 1 : a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;", "  return a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;"),
    ("F-01 inputs: the requested power is truncated", "(uint16_t) std::lround(watts); }\ninline uint16_t r1_fp_start_amps", "(uint16_t) watts; }\ninline uint16_t r1_fp_start_amps"),
    ("F-01 inputs: a negative power is accepted", "inline uint16_t r1_fp_start_w(float watts) { return (std::isnan(watts) || watts < 0.0f || watts > 65000.0f)", "inline uint16_t r1_fp_start_w(float watts) { return (std::isnan(watts) || watts > 65000.0f)"),
    # (the NaN guard of r1_fp_start_w has no mutant: without it std::lround(NaN) is undefined and reads 0 on the host compiler, so the mutant would be equivalent here; the guard is there for the ESP32-S3 build)
    ("WS-06: the gate's live value ignores the review", "inline uint16_t r1_gate_live_a(uint16_t reviewed_live, uint16_t overlay_a) { return (reviewed_live != 0 && reviewed_live < overlay_a) ? reviewed_live : overlay_a; }", "inline uint16_t r1_gate_live_a(uint16_t reviewed_live, uint16_t overlay_a) { (void) reviewed_live; return overlay_a; }"),
    ("WS-06: the gate's live value may be higher than the overlay", "(reviewed_live != 0 && reviewed_live < overlay_a) ? reviewed_live : overlay_a; }", "(reviewed_live != 0) ? reviewed_live : overlay_a; }"),
    ("F-09: the 30 s window of the unexplained-change detector is ignored", "(rt.have_write && elapsed_ms(f.now_ms, rt.last_write_ms) < kUnexplainedWindowS * 1000u)", "(rt.have_write)"),
    ('FW2 (a): the floor of a reduction is 100 W', 'constexpr uint16_t kFpReduceFloorW = 1000;', 'constexpr uint16_t kFpReduceFloorW = 100;'),
    ('FW2 (a): the floor of a reduction is 2000 W', 'constexpr uint16_t kFpReduceFloorW = 1000;', 'constexpr uint16_t kFpReduceFloorW = 2000;'),
    ('FW2 (a): a reduction goes in 500 W steps', 'constexpr uint16_t kFpReduceStepW = 100;', 'constexpr uint16_t kFpReduceStepW = 500;'),
    ('FW2 (a): a reduction goes in 1 W steps', 'constexpr uint16_t kFpReduceStepW = 100;', 'constexpr uint16_t kFpReduceStepW = 1;'),
    ('FW2 (a): a reduction grants the first candidate without testing it', '    if (r1_fp_start_safe_a(rt, f, (uint16_t) w, a, kFpReduceAllowanceW) != 0) {\n      p.watts = (uint16_t) w;', '    if (true) {\n      p.watts = (uint16_t) w;'),
    ('FW2 (a): the search skips every second candidate', 'w >= kFpReduceFloorW; w -= kFpReduceStepW) {', 'w >= kFpReduceFloorW; w -= 2 * kFpReduceStepW) {'),
    ('FW2 (a): a reduction is not reported as one', '      p.amps = a;\n      p.reduced = true;', '      p.amps = a;\n      p.reduced = false;'),
    ('FW2 (a): the plan hands the START check the requested current, not the reduced one', '      p.watts = (uint16_t) w;\n      p.amps = a;', '      p.watts = (uint16_t) w;\n      p.amps = a_req;'),
    ('FW2 (a): an accepted START grants nothing', '  rt.fp_granted_w = o.reason == kReasonNone ? p.watts : (uint16_t) 0;', '  rt.fp_granted_w = 0;'),
    ('FW2 (a): a refused START keeps the grant', '  rt.fp_granted_w = o.reason == kReasonNone ? p.watts : (uint16_t) 0;', '  rt.fp_granted_w = p.watts;'),
    ('FW2 (a): the requested power is not kept', '  rt.fp_requested_w = p.requested_w;\n  rt.fp_granted_w', '  rt.fp_granted_w'),
    ('FW2 (a): a reduction is not logged', '  if (o.reason == kReasonNone && p.reduced) {\n    char d[160];', '  if (false) {\n    char d[160];'),
    ('FW2 (a): a reduction is logged for a refused START', '  if (o.reason == kReasonNone && p.reduced) {\n    char d[160];', '  if (p.reduced) {\n    char d[160];'),
    ('FW2 (a): the reducing START check needs the live match', '  const StartOut o = r1_start_check(rt, f, false, p.amps, false, true);  // FW4-02', '  const StartOut o = r1_start_check(rt, f, false, p.amps, true, true);  // FW4-02'),
    ('FW2 (a): the reducing START check ignores the plan (any current)', '  const StartOut o = r1_start_check(rt, f, false, p.amps, false, true);  // FW4-02', '  const StartOut o = r1_start_check(rt, f, false, kMaxCurrentA, false, true);  // FW4-02'),
    ('FW2 (a): a request that fits is reduced anyway', '  if (r1_fp_start_safe_a(rt, f, p.requested_w, a_req) != 0) {  // it fits as asked: nothing is reduced', '  if (false) {  // it fits as asked: nothing is reduced'),
    ('FW2 (a): an unusable request is granted', '  p.requested_w = r1_fp_start_w(watts);\n  if (p.requested_w == 0) return p;', '  p.requested_w = r1_fp_start_w(watts);'),
    ('FW2 (c): the native charge is not counted', '  const int32_t native = r1_native_charge_w(f, reg230_a, battery_output_w, pv_w);', '  const int32_t native = 0;'),
    ('FW2 (c): the PV level is ignored', '  if (!(battery_output_w < -(float) kNativeChargeMinW) || !(pv_w < (float) kNativePvMaxW)) return 0;', '  if (!(battery_output_w < -(float) kNativeChargeMinW)) return 0;'),
    ('FW2 (c): the measured minimum charge is ignored', '  if (!(battery_output_w < -(float) kNativeChargeMinW) || !(pv_w < (float) kNativePvMaxW)) return 0;', '  if (!(pv_w < (float) kNativePvMaxW)) return 0;'),
    ('FW2 (c): the native charge is not bounded by the measurement', '  return imin32(charger_ac_w(reg230_a), measured);', '  return charger_ac_w(reg230_a);'),
    ('FW2 (c): the native charge is not bounded by the charger', '  return imin32(charger_ac_w(reg230_a), measured);', '  return measured;'),
    ('FW2 (c): the measurement is not divided by 0.95', '(double) (-battery_output_w) / 0.95)', '(double) (-battery_output_w) / 1.0)'),
    ('FW2 (c): the measurement is divided by 0.5', '(double) (-battery_output_w) / 0.95)', '(double) (-battery_output_w) / 0.5)'),
    ('FW2 (c): a charge counts with no Grid slot running', '  if (!f.slot_table_ok || f.grid_slot_target < 0) return 0;      // no Grid slot is known to run now (stale poll cache, untrusted clock, nothing running)', '  if (false) return 0;'),
    ('FW2 (c): a charge counts on an untrusted slot table', '  if (!f.slot_table_ok || f.grid_slot_target < 0) return 0;      // no Grid slot is known to run now (stale poll cache, untrusted clock, nothing running)', '  if (f.grid_slot_target < 0) return 0;'),
    ('FW2 (c): a charge counts on a table with no Grid slot', '  if (!f.slot_table_ok || f.grid_slot_target < 0) return 0;      // no Grid slot is known to run now (stale poll cache, untrusted clock, nothing running)', '  if (!f.slot_table_ok) return 0;'),
    ('FW2 (c): any register 230 counts', '  if (reg230_a < kStepA || reg230_a > kMaxCurrentA) return 0;\n  if (std::isnan(battery_output_w)', '  if (std::isnan(battery_output_w)'),
    ("FW2 (c): the START does not need the lease's minimum current", '  return i >= r1_start_floor_a(staged_min_a) ? i : (uint16_t) 0;', '  return i;'),
    ('FW2 (c): the START needs the full 185 A', '  return i >= r1_start_floor_a(staged_min_a) ? i : (uint16_t) 0;', '  return i >= kMaxCurrentA ? i : (uint16_t) 0;'),
    ('FW2 (c): the Gentle START does not need trusted import data', 'inline uint16_t r1_gentle_start_safe_a(const R1Runtime &rt, const R1Facts &f, uint16_t reg230_a, float battery_output_w, float pv_w, float staged_min_a) {\n  if (!rt.import_trusted) return 0;', 'inline uint16_t r1_gentle_start_safe_a(const R1Runtime &rt, const R1Facts &f, uint16_t reg230_a, float battery_output_w, float pv_w, float staged_min_a) {\n  (void) rt;'),
    ('FW2 (c): an unusable staged minimum is the hard floor', '  if (std::isnan(staged_a) || staged_a < 1.0f || staged_a > 65000.0f) return kStartFloorDefaultA;', '  if (std::isnan(staged_a) || staged_a < 1.0f || staged_a > 65000.0f) return kStartFloorHardA;'),
    ('FW2 (c): the staged minimum may fall below the hard floor', '  return a < (long) kStartFloorHardA ? kStartFloorHardA : a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;', '  return a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;'),
    ('FW2 (c): the staged minimum is not capped at 185 A', '  return a < (long) kStartFloorHardA ? kStartFloorHardA : a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;', '  return a < (long) kStartFloorHardA ? kStartFloorHardA : (uint16_t) a;'),
    ('FW2 (b): the live margin is not applied', '      live = (uint32_t) until_start_min * 60u - second_of_minute <= kSlotDueSoonS;', '      live = false;'),
    ('FW2 (b): the live margin is exclusive', '      live = (uint32_t) until_start_min * 60u - second_of_minute <= kSlotDueSoonS;', '      live = (uint32_t) until_start_min * 60u - second_of_minute < kSlotDueSoonS;'),
    ('FW2 (b): an untrusted slot table counts no slot as live', 'inline uint8_t r1_live_slot_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times) {\n  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;', 'inline uint8_t r1_live_slot_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times) {\n  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0;'),
    ('FW2 (b): a time that is not HHMM counts no slot as live', '    if (start[i] < 0) return 0x3F;\n  }\n  const int t = (int) minute_of_day;\n  uint8_t m = 0;', '    if (start[i] < 0) return 0;\n  }\n  const int t = (int) minute_of_day;\n  uint8_t m = 0;'),
    ('FW2 (b): the 244 guard ignores register 232', '  if (f.slot_table_ok && (f.reg232 & 1u) == 0) return false;\n  const uint8_t live', '  const uint8_t live'),
    ('FW2 (b): the 244 guard counts a live slot without a Grid source', '    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) return true;', '    if ((live & (1u << i)) != 0) return true;'),
    ('FW2 (b): the guard takes the live current as 185 A', '  p.live_a = (reg230_ok && f.reg230 >= kStepA && f.reg230 <= kMaxCurrentA) ? f.reg230 : (uint16_t) kMaxCurrentA;', '  p.live_a = kMaxCurrentA;'),
    ('FW2 (b): an unknown register 230 is 0 A', '  p.live_a = (reg230_ok && f.reg230 >= kStepA && f.reg230 <= kMaxCurrentA) ? f.reg230 : (uint16_t) kMaxCurrentA;', '  p.live_a = f.reg230;'),
    ('FW2 (b): a start is not seen when the global enable was off', '    if ((f.slot_source[i] & 1u) != 0 && (live_b & (1u << i)) != 0 && (f.reg232 & 1u) != 0) run_b = (uint8_t) (run_b | (1u << i));', '    if ((f.slot_source[i] & 1u) != 0 && (live_b & (1u << i)) != 0) run_b = (uint8_t) (run_b | (1u << i));'),
    ('FW2 (b): the global enable after the apply is ignored', '    if ((src_a[i] & 1u) != 0 && (live_a & (1u << i)) != 0 && c.grid_enable) run_a = (uint8_t) (run_a | (1u << i));', '    if ((src_a[i] & 1u) != 0 && (live_a & (1u << i)) != 0) run_a = (uint8_t) (run_a | (1u << i));'),
    ('FW2 (b): a slot that becomes live is not a start', '  if (fresh != 0) {  // a Grid slot that did not charge before', '  if (false) {  // a Grid slot that did not charge before'),
    ('FW2 (b): an unchanged target is a raise', '    if (tgt_a[i] > f.slot_target[i]) {', '    if (tgt_a[i] >= f.slot_target[i]) {'),
    ('FW2 (b): a lower target is a raise', '    if (tgt_a[i] > f.slot_target[i]) {', '    if (tgt_a[i] != f.slot_target[i]) {'),
    ('FW2 (b): the guard gates a start as a floor raise', '    g.kind = RK_RETICK_SOURCE;\n  } else if (p.kind == ED_TARGET) {', '    g.kind = RK_RAISE_TARGET_FLOOR;\n  } else if (p.kind == ED_TARGET) {'),
    ('FW2 (b): the guard gates a target raise as a floor raise', '    g.kind = RK_RAISE_TARGET_GRID;\n  } else {\n    g.kind = RK_RAISE_POWER;', '    g.kind = RK_RAISE_TARGET_FLOOR;\n  } else {\n    g.kind = RK_RAISE_POWER;'),
    ('FW2 (b): the guard gates a power raise with no old power', '    g.power_old_w = p.power_old_w;\n    g.power_new_w = p.power_new_w;', '    g.power_old_w = p.power_new_w;\n    g.power_new_w = p.power_new_w;'),
    ('FW2 (b): the guard gates a power raise with no new power', '    g.power_old_w = p.power_old_w;\n    g.power_new_w = p.power_new_w;', '    g.power_old_w = p.power_old_w;\n    g.power_new_w = p.power_old_w;'),
    ('FW2 (b): the guard assumes the grid is idle', '  g.live_a = p.live_a;\n  g.grid_active = true;\n  g.bus_quiet = true;\n  g.ownership_ok = true;\n  if (p.kind == ED_START) {', '  g.live_a = p.live_a;\n  g.grid_active = false;\n  g.bus_quiet = true;\n  g.ownership_ok = true;\n  if (p.kind == ED_START) {'),
    ('FW2 (b): the guard lets every raise through', '  const GateOut o = r1_gate_core(rt, f, g);\n  if (o.decision == GD_ALLOW) {\n    rt.editor_raise_pending = true;', '  const GateOut o = r1_gate_core(rt, f, g);\n  if (true) {\n    rt.editor_raise_pending = true;'),
    ('FW2 (b): the guard never lets a raise through', '  const GateOut o = r1_gate_core(rt, f, g);\n  if (o.decision == GD_ALLOW) {\n    rt.editor_raise_pending = true;', '  const GateOut o = r1_gate_core(rt, f, g);\n  if (false) {\n    rt.editor_raise_pending = true;'),
    ('FW2 (b): a refusal is not marked for the owner text', '  rt.editor_held = true;\n  rt.editor_prefix = prefix;', '  rt.editor_held = false;\n  rt.editor_prefix = prefix;'),
    ('FW2 (b): the refusal reason is lost', '  rt.editor_reason = (uint8_t) ((o.reason != kReasonNone ? o.reason : (uint8_t) R_RAISE_NO_HEADROOM) | (prefix ? 0x80u : 0u));', '  rt.editor_reason = kReasonNone;'),
    ('FW2 (b): the pending mark survives the next evaluation', '  rt.editor_raise_pending = false;\n  rt.editor_held = false;\n  rt.editor_prefix = false;\n  if (mode_bits >= 0', '  rt.editor_held = false;\n  rt.editor_prefix = false;\n  if (mode_bits >= 0'),
    ('FW2 (b): the held mark survives the next evaluation', '  rt.editor_raise_pending = false;\n  rt.editor_held = false;\n  rt.editor_prefix = false;\n  if (mode_bits >= 0', '  rt.editor_raise_pending = false;\n  rt.editor_prefix = false;\n  if (mode_bits >= 0'),
    ('FW2 (b): an allowed raise starts no watch', '  rt.editor_raise_pending = false;\n  r1_legacy_raise_done(rt, now_ms);', '  rt.editor_raise_pending = false;\n  (void) now_ms;'),
    ('FW2 (b): the commit does not clear the pending mark', '  rt.editor_raise_pending = false;\n  r1_legacy_raise_done(rt, now_ms);', '  r1_legacy_raise_done(rt, now_ms);'),
    ('FW2 (b): the commit starts a watch with nothing pending', '  if (!rt.editor_raise_pending) return;\n  rt.editor_raise_pending = false;', '  rt.editor_raise_pending = false;'),
    ('FW2 (b): the held mark is not handed over once', '  const bool h = rt.editor_held;\n  rt.editor_held = false;\n  return h;', '  const bool h = rt.editor_held;\n  return h;'),
    ('FW2 (b): a second out of range is accepted', 'inline uint8_t r1_live_slot_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times) {\n  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;', 'inline uint8_t r1_live_slot_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times) {\n  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 99) return 0x3F;'),
    ('FW2 (b): the 244 guard believes register 232 of an untrusted table', '  if (f.slot_table_ok && (f.reg232 & 1u) == 0) return false;\n  const uint8_t live', '  if ((f.reg232 & 1u) == 0) return false;\n  const uint8_t live'),
    ('FW2 (b): the owner text does not say nothing was written', ': "); nothing written. Use the guarded start");', ': "); Use the guarded start");'),   # ED-01: anchor follows the text of at most 119 characters
    ('FW2 (b): the owner text does not name the guarded start', 'Use the guarded start");\n}', '");\n}'),   # ED-01: anchor follows the text of at most 119 characters
    ('FW2 (b): the stale-reading text is the headroom text', '    case R_RAISE_CT_UNTRUSTED: t.add("import/battery not fresh"); break;', '    case R_RAISE_CT_UNTRUSTED: t.add("no import headroom"); break;'),
    # ED-01 (part F): the refusal texts fit the 120 characters the Home Assistant TOU editor keeps (the harness check "every refusal text ... at most 119 characters")
    ('ED-01: the whole-apply refusal text grows past the editor cut', 'prefix ? "REJECTED - a step of this apply raises grid charging on a running slot (" : "REJECTED - raises grid charging on a running slot ("', 'prefix ? "REJECTED - a step of this apply raises grid charging on a running slot (" : "REJECTED - this would start or raise grid charging on a running slot ("'),
    ('ED-01: the mode-change refusal text grows past the editor cut', 'REJECTED - would change the mode of a running slot (effect on charging unknown); nothing written. Use the guarded start', 'REJECTED - this would change the mode of a running slot (its effect on grid charging is not known); nothing written. Use the guarded start'),
    ('ED-01: the refused-step text takes the pointer back (and grows past the editor cut)', 't.add(prefix ? "); nothing written" : "); nothing written. Use the guarded start");', 't.add("); nothing written. Use the guarded Gentle or Free Power start");'),
    ('ED-01: the stale-reading reason is the long 534374d wording', '    case R_RAISE_CT_UNTRUSTED: t.add("import/battery not fresh"); break;', '    case R_RAISE_CT_UNTRUSTED: t.add("import/battery reading not fresh, wait for the next poll"); break;'),
    # ---- round 3 (FW3, decision D4, owner direction 6): the MANUAL Sync Inverter Clock guard (r1_sync_hold and its helpers)
    ('FW3 (a): the offset of the inverter clock has the wrong sign', 'const int32_t inv = (((sod + diff_s) % 86400) + 86400) % 86400;', 'const int32_t inv = (((sod - diff_s) % 86400) + 86400) % 86400;'),
    ('FW3 (d): the offset does not wrap below midnight', 'const int32_t inv = (((sod + diff_s) % 86400) + 86400) % 86400;', 'const int32_t inv = (sod + diff_s) % 86400;'),
    ('FW3 (d): the offset does not wrap past midnight', 'const int32_t inv = (((sod + diff_s) % 86400) + 86400) % 86400;', 'const int32_t inv = sod + diff_s < 0 ? sod + diff_s + 86400 : sod + diff_s;'),
    ("FW3 (a): the inverter's time is taken as the corrected time", 'const uint8_t before = r1_grid_live_mask_at(f, inv);', 'const uint8_t before = r1_grid_live_mask_at(f, sod);'),
    ('FW3 (a): the slots that stop are counted as slots that start', 'const uint8_t fresh = (uint8_t) (after & (uint8_t) ~before);', 'const uint8_t fresh = (uint8_t) (after ^ before);'),
    ('FW3 (a): a slot that is live before AND after counts as a start', 'const uint8_t fresh = (uint8_t) (after & (uint8_t) ~before);', 'const uint8_t fresh = after;'),
    ('FW3 (a): only slots that are live before count as a start', 'const uint8_t fresh = (uint8_t) (after & (uint8_t) ~before);', 'const uint8_t fresh = (uint8_t) (after & before);'),
    ('FW3 (b): a sync with no Grid slot live after it is judged like any other', '  if (after == 0) return p;  // no Grid slot is live at the corrected time: a sync can start nothing (it may stop one)\n', ''),
    ('FW3 (b): an inverter clock that was not read is trusted', '  if (!clock_ok || diff_s < -kSyncDiffMaxS || diff_s > kSyncDiffMaxS) {\n    p.reason = SH_CLOCK_UNKNOWN;', '  if (false) {\n    p.reason = SH_CLOCK_UNKNOWN;'),
    ('FW3 (c): the offset range is not checked by the decision', '  if (!clock_ok || diff_s < -kSyncDiffMaxS || diff_s > kSyncDiffMaxS) {', '  if (!clock_ok) {'),
    ('FW3 (c): +12 hours is not a valid offset in the decision', '  if (!clock_ok || diff_s < -kSyncDiffMaxS || diff_s > kSyncDiffMaxS) {', '  if (!clock_ok || diff_s < -kSyncDiffMaxS || diff_s >= kSyncDiffMaxS) {'),
    ('FW3 (c): the unknown clock names no slot', '    p.reason = SH_CLOCK_UNKNOWN;\n    p.slots = after;', '    p.reason = SH_CLOCK_UNKNOWN;\n    p.slots = 0;'),
    ('FW3 (c): the refused slots are not the fresh ones', '    p.reason = SH_WOULD_RUN;\n    p.slots = fresh;', '    p.reason = SH_WOULD_RUN;\n    p.slots = after;'),
    ('FW3 (c): the offset range is not checked by the reading', '  if (rt.inv_clock_diff_s < -kSyncDiffMaxS || rt.inv_clock_diff_s > kSyncDiffMaxS) return false;\n', ''),
    ('FW3 (c): the low end of the offset range is not checked by the reading', '  if (rt.inv_clock_diff_s < -kSyncDiffMaxS || rt.inv_clock_diff_s > kSyncDiffMaxS) return false;', '  if (rt.inv_clock_diff_s > kSyncDiffMaxS) return false;'),
    ('FW3 (c): the high end of the offset range is not checked by the reading', '  if (rt.inv_clock_diff_s < -kSyncDiffMaxS || rt.inv_clock_diff_s > kSyncDiffMaxS) return false;', '  if (rt.inv_clock_diff_s < -kSyncDiffMaxS) return false;'),
    ('FW3 (c): a reading that was never taken is fresh', '  if (!rt.inv_clock_have || rt.inv_clock_ms == 0u) return false;', '  if (rt.inv_clock_ms == 0u) return false;'),
    ('FW3 (c): a reading at uptime 0 is fresh', '  if (!rt.inv_clock_have || rt.inv_clock_ms == 0u) return false;', '  if (!rt.inv_clock_have) return false;'),
    ('FW3 (c): a reading never goes stale', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return true;'),
    ('FW3 (c): a reading taken after the last tick counts as stale', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return age >= 0 && age <= (int32_t) kReadingFreshMs;'),
    ('FW3 (c): a reading far ahead of now (a wrapped age) counts as fresh', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return age <= (int32_t) kReadingFreshMs;'),
    ('FW3 (c): the allowance for a reading ahead of the tick is 2.5 s', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return age >= -kSyncClockAheadMs / 2 && age <= (int32_t) kReadingFreshMs;'),
    ('FW3 (c): the allowance for a reading ahead of the tick is 10 s', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return age >= -2 * kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;'),
    ('FW3 (c): the age is not signed', '  const int32_t age = (int32_t) (now_ms - rt.inv_clock_ms);', '  const int32_t age = (int32_t) (now_ms - rt.inv_clock_ms) < 0 ? 0 : (int32_t) (now_ms - rt.inv_clock_ms);'),
    ('FW3 (c): the freshness window is exclusive', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return age >= -kSyncClockAheadMs && age < (int32_t) kReadingFreshMs;'),
    ('FW3 (c): the freshness window is 30 s', '  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;', '  return age >= -kSyncClockAheadMs && age <= 30000;'),
    ('FW3 (c): an invalid read does not withdraw the reading', 'inline void r1_note_inverter_clock_invalid(R1Runtime &rt) { rt.inv_clock_have = false; }', 'inline void r1_note_inverter_clock_invalid(R1Runtime &rt) { (void) rt; }'),
    ('FW3 (c): the time of the reading is not kept', '  rt.inv_clock_ms = now_ms;\n  rt.inv_clock_diff_s = diff_s;', '  rt.inv_clock_diff_s = diff_s;'),
    ('FW3 (c): the offset of the reading is not kept', '  rt.inv_clock_diff_s = diff_s;\n}\ninline void r1_note_inverter_clock_invalid', '}\ninline void r1_note_inverter_clock_invalid'),
    ('FW3 (c): a reading is not marked valid', '  rt.inv_clock_have = true;\n  rt.inv_clock_ms = now_ms;', '  rt.inv_clock_ms = now_ms;'),
    ('FW3 (e): an untrusted slot table is trusted', '  if (!f.slot_table_ok || !times_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;', '  if (!times_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;'),
    ('FW3 (e): slot times that are not an HHMM are trusted', '  if (!f.slot_table_ok || !times_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;', '  if (!f.slot_table_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;'),
    ('FW3 (e): a slot time that is not an HHMM is not found', '    if (r1_slot_start_min(f.slot_time[i]) < 0) times_ok = false;', '    if (false) times_ok = false;'),
    ('FW3 (e): minute 1440 is accepted', 'f.minute_of_day >= 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;', 'f.minute_of_day > 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;'),
    ('FW3 (e): second 60 is accepted', 'f.minute_of_day >= 1440 || f.second_of_minute > 59) {\n    p.reason = SH_TABLE_UNKNOWN;', 'f.minute_of_day >= 1440 || f.second_of_minute > 99) {\n    p.reason = SH_TABLE_UNKNOWN;'),
    ('FW3 (e): register 232 is ignored', '  if ((f.reg232 & 1u) == 0) return p;  // the global grid charge enable is off: nothing can charge from the grid, before or after\n', ''),
    ('FW3 (e): any bit of register 232 enables grid charging', '  if ((f.reg232 & 1u) == 0) return p;  // the global grid charge enable is off', '  if ((f.reg232 & 3u) == 0) return p;  // the global grid charge enable is off'),
    ('FW3 (e): a slot without a Grid source counts as a Grid slot', '    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) m = (uint8_t) (m | (1u << i));', '    if ((live & (1u << i)) != 0) m = (uint8_t) (m | (1u << i));'),
    ('FW3 (e): a Generator-only source counts as a Grid source', '    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) m = (uint8_t) (m | (1u << i));', '    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 3u) != 0) m = (uint8_t) (m | (1u << i));'),
    ('FW3 (e): a Grid + Generator source does not count as a Grid source', '    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) m = (uint8_t) (m | (1u << i));', '    if ((live & (1u << i)) != 0 && f.slot_source[i] == 1u) m = (uint8_t) (m | (1u << i));'),
    ('FW3 (e): the live mask is taken from the table of an untrusted state', '  const uint8_t live = r1_live_slot_mask(true, (uint16_t) (sod / 60), (uint8_t) (sod % 60), f.slot_time);\n  uint8_t m = 0;', '  const uint8_t live = r1_live_slot_mask(false, (uint16_t) (sod / 60), (uint8_t) (sod % 60), f.slot_time);\n  uint8_t m = 0;'),
    ('FW3 (a): the hours of the time of day are lost', '(uint16_t) (sod / 60)', '(uint16_t) ((sod / 60) % 60)'),
    ('FW3 (f): a refusal does not set the mark', '  rt.sync_held = true;\n  rt.sync_reason = p.reason;', '  rt.sync_held = false;\n  rt.sync_reason = p.reason;'),
    ('FW3 (f): a refusal does not keep its reason', '  rt.sync_reason = p.reason;\n  rt.sync_slots = p.slots;', '  rt.sync_reason = SH_NONE;\n  rt.sync_slots = p.slots;'),
    ('FW3 (f): a refusal does not keep its slots', '  rt.sync_slots = p.slots;\n  char d[120];', '  rt.sync_slots = 0;\n  char d[120];'),
    ('FW3 (f): the held mark survives the next evaluation', 'inline bool r1_sync_hold(R1Runtime &rt, const R1Facts &f) {\n  rt.sync_held = false;\n', 'inline bool r1_sync_hold(R1Runtime &rt, const R1Facts &f) {\n'),
    ('FW3 (f): the reason survives the next evaluation', '  rt.sync_held = false;\n  rt.sync_reason = SH_NONE;\n  rt.sync_slots = 0;\n  const SyncPlan p', '  rt.sync_held = false;\n  rt.sync_slots = 0;\n  const SyncPlan p'),
    ('FW3 (f): the slots survive the next evaluation', '  rt.sync_held = false;\n  rt.sync_reason = SH_NONE;\n  rt.sync_slots = 0;\n  const SyncPlan p', '  rt.sync_held = false;\n  rt.sync_reason = SH_NONE;\n  const SyncPlan p'),
    ('FW3 (f): the held mark is not handed over once', '  const bool h = rt.sync_held;\n  rt.sync_held = false;\n  return h;', '  const bool h = rt.sync_held;\n  return h;'),
    ('FW3 (f): an allowed sync reports a hold', '  if (p.reason == SH_NONE) return false;\n  rt.sync_held = true;', '  if (p.reason == SH_NONE) return true;\n  rt.sync_held = true;'),
    ('FW3 (f): a refused sync reports no hold', '  r1_event(rt, f.now_ms, "SYNC", p.reason == SH_WOULD_RUN ? "GRID_SLOT_WOULD_RUN" : p.reason == SH_CLOCK_UNKNOWN ? "INVERTER_CLOCK_UNKNOWN" : "SLOT_TABLE_UNKNOWN", "REFUSED", d);\n  return true;', '  r1_event(rt, f.now_ms, "SYNC", p.reason == SH_WOULD_RUN ? "GRID_SLOT_WOULD_RUN" : p.reason == SH_CLOCK_UNKNOWN ? "INVERTER_CLOCK_UNKNOWN" : "SLOT_TABLE_UNKNOWN", "REFUSED", d);\n  return false;'),
    ('FW3 (f): a refusal is not logged', '  r1_event(rt, f.now_ms, "SYNC", p.reason == SH_WOULD_RUN ? "GRID_SLOT_WOULD_RUN" : p.reason == SH_CLOCK_UNKNOWN ? "INVERTER_CLOCK_UNKNOWN" : "SLOT_TABLE_UNKNOWN", "REFUSED", d);', '  (void) d;'),
    ("FW3 (f): the event kind is the editor's", '  r1_event(rt, f.now_ms, "SYNC", p.reason', '  r1_event(rt, f.now_ms, "EDITOR", p.reason'),
    ('FW3 (f): the event does not say REFUSED', '"SLOT_TABLE_UNKNOWN", "REFUSED", d);', '"SLOT_TABLE_UNKNOWN", "ALLOWED", d);'),
    ("FW3 (f): the event reason of a would-run refusal is the table's", 'p.reason == SH_WOULD_RUN ? "GRID_SLOT_WOULD_RUN" : p.reason == SH_CLOCK_UNKNOWN', 'p.reason == SH_WOULD_RUN ? "SLOT_TABLE_UNKNOWN" : p.reason == SH_CLOCK_UNKNOWN'),
    ("FW3 (f): the event reason of a clock refusal is the table's", 'p.reason == SH_CLOCK_UNKNOWN ? "INVERTER_CLOCK_UNKNOWN" : "SLOT_TABLE_UNKNOWN"', 'p.reason == SH_CLOCK_UNKNOWN ? "SLOT_TABLE_UNKNOWN" : "SLOT_TABLE_UNKNOWN"'),
    ('FW3 (f): the event does not carry the offset', '    r1_add_int(t, rt.inv_clock_diff_s);\n    t.add(" s); nothing written");', '    t.add("0");\n    t.add(" s); nothing written");'),
    ('FW3 (f): the event does not name the slots', '    t.add("a manual clock sync that would make Grid slot ");\n    t.add(sl);', '    t.add("a manual clock sync that would make Grid slot ");\n    t.add("0");'),
    ('FW3 (f): the hold judges freshness at uptime 0', 'r1_sync_plan(f, r1_inverter_clock_fresh(rt, f.now_ms), rt.inv_clock_diff_s)', 'r1_sync_plan(f, r1_inverter_clock_fresh(rt, 0), rt.inv_clock_diff_s)'),
    ('FW3 (f): the hold ignores the age of the reading', 'r1_sync_plan(f, r1_inverter_clock_fresh(rt, f.now_ms), rt.inv_clock_diff_s)', 'r1_sync_plan(f, rt.inv_clock_have, rt.inv_clock_diff_s)'),
    ('FW3 (f): the hold passes the offset with the wrong sign', 'r1_sync_plan(f, r1_inverter_clock_fresh(rt, f.now_ms), rt.inv_clock_diff_s)', 'r1_sync_plan(f, r1_inverter_clock_fresh(rt, f.now_ms), -rt.inv_clock_diff_s)'),
    ('FW3 (g): the refusal text lacks the legacy prefix', '  t.add("Manual sync REFUSED - ");', '  t.add("Sync ");'),
    ('FW3 (g): the would-run text does not say nothing was written', ' run that is not running now; nothing written. Let it start by its own time, or use the guarded Gentle or Free Power start");', ' run that is not running now. Let it start by its own time, or use the guarded Gentle or Free Power start");'),
    ('FW3 (g): the would-run text does not name the guarded start', ' nothing written. Let it start by its own time, or use the guarded Gentle or Free Power start");', ' nothing written. Let it start by its own time");'),
    ('FW3 (g): the would-run text does not name the slots', '    t.add("the new time would make grid charge slot ");\n    t.add(sl);', '    t.add("the new time would make grid charge slot ");\n    t.add("0");'),
    ('FW3 (g): the clock text does not say to try again', 'so ECCO cannot tell whether the new time would start grid charging; nothing written; try again in a minute");\n  } else {', 'so ECCO cannot tell whether the new time would start grid charging; nothing written");\n  } else {'),
    ('FW3 (g): the schedule text does not say nothing was written', 'so ECCO cannot tell whether the new time would start grid charging; nothing written; try again in a minute");\n  }\n}', 'so ECCO cannot tell whether the new time would start grid charging; try again in a minute");\n  }\n}'),
    ('FW3 (g): the clock text is the schedule text', '    t.add("the inverter clock was not read in the last 90 s, so', '    t.add("the inverter\'s charge schedule was not read in the last 90 s, so'),
    ('FW3 (g): the text for an unknown reason is the clock text', '  } else if (reason == SH_CLOCK_UNKNOWN) {\n    t.add("the inverter clock', '  } else if (reason != SH_WOULD_RUN) {\n    t.add("the inverter clock'),

    # round 4 (FW4, independent verification of 15 Dec 2026): the mutants of FW4-01 .. FW4-13 (a 4th element names another header)
    ('FW4-01: an F4 run in HOLD never classifies again', 'if (m.f4.run_slots != 0 && (m.rec.result == RE_APPLIED_VERIFIED || m.rec.result == RE_ALREADY_AT_PROFILE) && urm_profile_valid(e)) {', 'if (false) {', 'ecco_urm.h'),
    ('FW4-01: an F4 run that cleared nothing classifies again', 'if (m.f4.run_slots != 0 && (m.rec.result == RE_APPLIED_VERIFIED', 'if ((m.rec.result == RE_APPLIED_VERIFIED', 'ecco_urm.h'),
    ('FW4-01: the classification is not counted', '          m.hold_reclass = m.hold_reclass + 1;\n', '', 'ecco_urm.h'),
    ('FW4-12: a finished run keeps the resume flag', '  m.resuming = false;  // FW4-12 (VA-spec F4): a resume decision belongs', '  (void) 0;  // FW4-12 (VA-spec F4): a resume decision belongs', 'ecco_urm.h'),
    ('FW4-12: an owner restore keeps the resume flag', '  m.resuming = false;  // FW4-12: an owner restore starts from', '  (void) 0;  // FW4-12: an owner restore starts from', 'ecco_urm.h'),
    ('FW4-02 (URM): the battery discharge is not counted by a restore step', '  if (raise_counts_discharge(g.kind)) {  // FW4-02: the battery that covers', '  if (false) {  // FW4-02: the battery that covers', 'ecco_urm.h'),
    ('FW4-02 (URM): a missing battery reading does not hold a restore step', '    if (!e.batt_ok) {\n      g.ct_fresh = false;\n    } else {\n      g.import_latest_w = g.import_latest_w + e.batt_discharge_w;', '    if (false) {\n      g.ct_fresh = false;\n    } else {\n      g.import_latest_w = g.import_latest_w + e.batt_discharge_w;', 'ecco_urm.h'),
    ('FW4-02: a re-tick of a source does not count the discharge', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR; }', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR; }', 'ecco_safe_release.h'),
    ('FW4-02: a target raise does not count the discharge', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR; }', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_FLOOR; }', 'ecco_safe_release.h'),
    ('FW4-02: a floor raise does not count the discharge', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR; }', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID; }', 'ecco_safe_release.h'),
    ('FW4-02: a power raise counts the discharge too', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR; }', 'constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR || kind == RK_RAISE_POWER; }', 'ecco_safe_release.h'),
    ('FW4-02: the gate does not add the discharge to the latest sample', '      g.import_latest_w = g.import_latest_w + f.batt_discharge_w;\n      g.import_mean30_w = g.import_mean30_w + f.batt_discharge_w;\n    }\n  }\n  const GateOut o', '      g.import_mean30_w = g.import_mean30_w + f.batt_discharge_w;\n    }\n  }\n  const GateOut o'),
    ('FW4-02: the gate does not add the discharge to the mean', '      g.import_latest_w = g.import_latest_w + f.batt_discharge_w;\n      g.import_mean30_w = g.import_mean30_w + f.batt_discharge_w;\n    }\n  }\n  const GateOut o', '      g.import_latest_w = g.import_latest_w + f.batt_discharge_w;\n    }\n  }\n  const GateOut o'),
    ('FW4-02: a missing battery reading does not hold a raise at the gate', '    if (!f.batt_ok) {                    // ... and a missing or stale reading holds the step (fail closed; lowering and stopping are never asked here)\n      g.ct_fresh = false;', '    if (!f.batt_ok) {                    // ... and a missing or stale reading holds the step (fail closed; lowering and stopping are never asked here)\n      (void) 0;'),
    ('FW4-02: the URM environment does not carry the discharge', '  e.batt_discharge_w = f.batt_discharge_w;\n  return e;', '  e.batt_discharge_w = 0;\n  return e;'),
    ('FW4-02: the URM environment takes the battery reading as known', '  e.batt_ok = f.batt_ok;                                                  // FW4-02', '  e.batt_ok = true;                                                  // FW4-02'),
    ('FW4-02: the Free Power START does not count the discharge', 'r1_import_est(f) + f.batt_discharge_w + add + kGateMarginW', 'r1_import_est(f) + add + kGateMarginW'),
    ('FW4-02: the Free Power sizing does not need a battery reading', '  if (!f.batt_ok) return 0;\n  const uint16_t amps = amps_max', '  const uint16_t amps = amps_max'),
    ('FW4-02: the Free Power START check does not need a battery reading', '  const StartOut o = r1_start_check(rt, f, false, p.amps, false, true);  // FW4-02', '  const StartOut o = r1_start_check(rt, f, false, p.amps, false, false);  // FW4-02'),
    ('FW4-02: a START that needs the battery takes a missing reading as trusted', '  if (need_batt && !f.batt_ok) s.ct_trusted = false;', '  if (need_batt && false && !f.batt_ok) s.ct_trusted = false;'),
    ('FW4-03: the guard judges only the final state', '  if (c.slot >= kSlotCount) return worst;\n  int32_t worst_d', '  return worst;\n  int32_t worst_d'),
    ('FW4-03: the register 232 step is not judged', '  consider();                       // the only write that can start a charge BEFORE the times', '  (void) 0;                         // the only write that can start a charge BEFORE the times'),
    ('FW4-03: the start-only state of slot 6 is not judged', '    consider();                     // slot 6 writes its own start (register 255) first', '    (void) 0;                       // slot 6 writes its own start (register 255) first'),
    ('FW4-03: the state before the source word is not judged', '  cur.soc = c.soc;                  // 4: the target\n  consider();', '  cur.soc = c.soc;                  // 4: the target'),
    ('FW4-03: a step wins a tie with the final state', '    if (q.kind != ED_NONE && (worst.kind == ED_NONE || d > worst_d)) {', '    if (q.kind != ED_NONE && (worst.kind == ED_NONE || d >= worst_d)) {'),
    ('FW4-03: a step is never the worst one', '    if (q.kind != ED_NONE && (worst.kind == ED_NONE || d > worst_d)) {', '    if (false) {'),
    ('FW4-03: a refused step is not marked', '  rt.editor_prefix = prefix;\n  rt.editor_reason', '  rt.editor_prefix = false;\n  rt.editor_reason'),
    ('FW4-03: the reason does not say it was a step', '(prefix ? 0x80u : 0u));', '0u);'),
    ('FW4-03: the owner text does not say it was a step', '  t.add(prefix ? "REJECTED - a step of this apply raises grid charging on a running slot (" : "REJECTED - raises grid charging on a running slot (");', '  t.add("REJECTED - raises grid charging on a running slot (");'),   # ED-01: anchor follows the shorter text
    # ED-01 (part F): the step text carries no pointer any more (the 119 characters have no room for it), so the FW4-03 mutant "the step text does not name the guarded start" has nothing to remove; its place is taken by
    # the mutant that matters for the text that is left: the step text does not say that nothing was written
    ('FW4-03: the step text does not say nothing was written', 't.add(prefix ? "); nothing written" : "); nothing written. Use the guarded start");', 't.add(prefix ? ")" : "); nothing written. Use the guarded start");'),
    ('FW4-04: a reduced session keeps no allowance', 'constexpr int32_t kFpReduceAllowanceW = 1000;', 'constexpr int32_t kFpReduceAllowanceW = 0;'),
    ('FW4-04: the reduction search ignores the allowance', '    if (r1_fp_start_safe_a(rt, f, (uint16_t) w, a, kFpReduceAllowanceW) != 0) {', '    if (r1_fp_start_safe_a(rt, f, (uint16_t) w, a, 0) != 0) {'),
    ('FW4-04: a request that fits as asked is held to the allowance too', '  if (r1_fp_start_safe_a(rt, f, p.requested_w, a_req) != 0) {  // it fits as asked: nothing is reduced', '  if (r1_fp_start_safe_a(rt, f, p.requested_w, a_req, kFpReduceAllowanceW) != 0) {  // it fits as asked: nothing is reduced'),
    ('FW4-05: the AC draw of the current is not counted (the slot power alone)', 'imax32((int32_t) requested_w, charger_ac_w(amps));', '(int32_t) requested_w;'),
    ('FW4-05: the smaller of the slot power and the AC draw is counted', 'imax32((int32_t) requested_w, charger_ac_w(amps));', 'imin32((int32_t) requested_w, charger_ac_w(amps));'),
    ('FW4-06: an active watch is no open charge for the CT rules', '  const bool charge_open = obligation_now || watch_open;', '  const bool charge_open = obligation_now || (watch_open && false);'),
    ('FW4-06: a blind watch runs out', '  } else if (!rt.watch_blind) {\n    watch_expire(rt.watch, now);', '  } else {\n    watch_expire(rt.watch, now);'),
    ('FW4-06: untrusted data does not mark the watch blind', '  if (rt.watch.active && !rt.import_trusted) rt.watch_blind = true;', '  if (false) rt.watch_blind = true;'),
    ('FW4-06: the watch is not restarted when the data is back', '    if (rt.watch.active) watch_on_raise(rt.watch, now);\n  }\n  if (rt.import_trusted && watch_active', '  }\n  if (rt.import_trusted && watch_active'),
    ('FW4-06: the blindness never ends', '  if (rt.import_trusted && rt.watch_blind) {\n    rt.watch_blind = false;', '  if (rt.import_trusted && rt.watch_blind) {\n    (void) 0;'),
    ('FW4-06: the gate does not apply the FROZEN rule', '  g.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06: the FW-070', '  g.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, false);  // FW4-06: the FW-070'),
    ('FW4-06: a START does not apply the FROZEN rule', '  s.ct_trusted = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06', '  s.ct_trusted = ct_fresh_for_raise(rt.ct, f.now_ms, false);  // FW4-06'),
    ('FW4-06: the URM does not apply the FROZEN rule', '  e.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06: FW-070 with the FROZEN rule for ANY raise of the recovery manager', '  e.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, false);  // FW4-06: FW-070 with the FROZEN rule for ANY raise of the recovery manager'),
    ('FW4-01: readiness needs no live match', '  const bool live_matches = f.profile_class == PC_VALID && f.profile_live_match && !(rt.match_wait && f.poll_seq < rt.match_wait_seq);', '  const bool live_matches = true;'),
    ('FW4-01: readiness has no poll barrier', 'f.profile_live_match && !(rt.match_wait && f.poll_seq < rt.match_wait_seq);', 'f.profile_live_match;'),
    ('FW4-01: the poll barrier is one poll', '    rt.match_wait_seq = f.poll_seq + 2u;', '    rt.match_wait_seq = f.poll_seq + 1u;'),
    ('FW4-01: the poll barrier is never set', '    rt.match_wait = true;\n    rt.match_wait_seq', '    rt.match_wait = false;\n    rt.match_wait_seq'),
    ('FW4-01: the poll barrier outlives the episode', '  if (rt.match_wait && rt.urm.stage == UST_IDLE) rt.match_wait = false;', '  (void) 0;'),
    ('FW4-07: a bus operation is not busy', 'inline bool r1_census_is_busy(const R1Runtime &rt) { return f4_pending(rt.urm.f4) || rt.inflight != IP_NONE; }', 'inline bool r1_census_is_busy(const R1Runtime &rt) { return f4_pending(rt.urm.f4); }'),
    ('FW4-07: an F4 run is not busy', 'inline bool r1_census_is_busy(const R1Runtime &rt) { return f4_pending(rt.urm.f4) || rt.inflight != IP_NONE; }', 'inline bool r1_census_is_busy(const R1Runtime &rt) { return rt.inflight != IP_NONE; }'),
    ('FW4-07: the recovery latch is not owed', '  return urm_latch(rt.urm) || r1_record_open(rt) || r1_planned_owed(rt) ||', '  return r1_planned_owed(rt) ||'),
    ('FW4-07: an owed planned stop is not owed', '  return urm_latch(rt.urm) || r1_record_open(rt) || r1_planned_owed(rt) ||', '  return urm_latch(rt.urm) || r1_record_open(rt) ||'),
    ('FW4-07: a record commit that is owed is not owed', '|| rt.urm.commit_owed || rt.planned_commit_owed || rt.inhibit_commit_owed || rt.settings_commit_owed || rt.ring_commit_owed ||\n         rt.end_keep_pending;', '|| rt.end_keep_pending;'),
    ('FW4-07: an END AND KEEP request waiting for F4 is not owed', '|| rt.settings_commit_owed || rt.ring_commit_owed ||\n         rt.end_keep_pending;', '|| rt.settings_commit_owed || rt.ring_commit_owed;'),
    ('FW4-07: the owed text of the latch is wrong', 'return "a recovery episode is open (the recovery latch is set)";', 'return "a planned stop still owes its baseline re-tick";'),
    ('FW4-08: a lost store with a lease still lets the Save through', 'rt.urm.rec.result == RE_DURABLE_LOST && !f.obligation_open && !r1_planned_owed(rt)', 'rt.urm.rec.result == RE_DURABLE_LOST && (f.obligation_open || true) && !r1_planned_owed(rt)'),
    ('FW4-08: a lost store with an owed stop still lets the Save through', 'rt.urm.rec.result == RE_DURABLE_LOST && !f.obligation_open && !r1_planned_owed(rt) && !f4_pending', 'rt.urm.rec.result == RE_DURABLE_LOST && !f.obligation_open && !f4_pending'),
    ('FW4-08: a lost store with an F4 run still lets the Save through', '&& !f4_pending(rt.urm.f4) && !rt.urm.f4_asked;', '&& !f4_pending(rt.urm.f4);'),
    ('FW4-08: a lost store never lets the Save through', '  if (r1_durable_lost_only(rt, f)) return false;\n', ''),
    ('FW4-10: a slot that ended within the margin is not live', '    if (until_start <= (int32_t) margin_s || since_end <= (int32_t) margin_s) m = (uint8_t) (m | (1u << i));', '    if (until_start <= (int32_t) margin_s || (since_end <= (int32_t) margin_s && false)) m = (uint8_t) (m | (1u << i));'),
    ('FW4-10: a slot due within the margin is not live', '    if (until_start <= (int32_t) margin_s || since_end <= (int32_t) margin_s) m = (uint8_t) (m | (1u << i));', '    if ((until_start <= (int32_t) margin_s && false) || since_end <= (int32_t) margin_s) m = (uint8_t) (m | (1u << i));'),
    ('FW4-10: the end margin is exclusive', 'since_end <= (int32_t) margin_s) m = (uint8_t) (m | (1u << i));', 'since_end < (int32_t) margin_s) m = (uint8_t) (m | (1u << i));'),
    ('FW4-10: a zero-length slot is live', '    if (e == s) continue;\n    if (any_covers != nullptr)', '    if (any_covers != nullptr)'),
    ('FW4-10: a table that covers nothing is believed', '  if (!any) return 0x3F;\n  if (inv_ok', '  if (inv_ok'),
    ('FW4-10: the inverter-clock view is ignored', '  if (inv_ok && inv_diff_s >= -kSlotViewDiffMaxS && inv_diff_s <= kSlotViewDiffMaxS) m = (uint8_t) (m |', '  if (false && inv_ok && inv_diff_s >= -kSlotViewDiffMaxS && inv_diff_s <= kSlotViewDiffMaxS) m = (uint8_t) (m |'),
    ('FW4-10: the inverter-clock view is used when it was not read', '  if (inv_ok && inv_diff_s >= -kSlotViewDiffMaxS && inv_diff_s <= kSlotViewDiffMaxS) m = (uint8_t) (m |', '  (void) inv_ok;\n  if (inv_diff_s >= -kSlotViewDiffMaxS && inv_diff_s <= kSlotViewDiffMaxS) m = (uint8_t) (m |'),
    ('FW4-10: an implausible inverter-clock offset is used', '  if (inv_ok && inv_diff_s >= -kSlotViewDiffMaxS && inv_diff_s <= kSlotViewDiffMaxS) m = (uint8_t) (m |', '  if (inv_ok) m = (uint8_t) (m |'),
    ('FW4-10: an untrusted table counts no slot as live (the shared model)', 'inline uint8_t r1_slot_model_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times, bool inv_ok = false, int32_t inv_diff_s = 0) {\n  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;', 'inline uint8_t r1_slot_model_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times, bool inv_ok = false, int32_t inv_diff_s = 0) {\n  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0;'),
    ('FW4-10: a slot that ended is tickable at once', '      if (e != s && secs_since_end <= (int32_t) kSlotDueSoonS) f.tickable_mask = (uint8_t) (f.tickable_mask & ~(1u << i));', '      (void) secs_since_end;'),
    ('FW4-10: a table that covers nothing gives slot facts', '  if (!any_runs) {  // FW4-10', '  if (false && !any_runs) {  // FW4-10'),
    ('FW4-10: the Grid charge guard of register 244 ignores the inverter-clock view', '  const uint8_t live = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, f.slot_time, f.inv_view_ok, f.inv_view_diff_s);\n  for (uint8_t i = 0; i < kSlotCount; i++) {\n    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) return true;', '  const uint8_t live = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, f.slot_time);\n  for (uint8_t i = 0; i < kSlotCount; i++) {\n    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) return true;'),
    ('FW4-10: the poll cache is believed after an ECCO write', 'inline bool r1_reg230_cache_ok(const R1Runtime &rt) { return !rt.cache_dirty; }', 'inline bool r1_reg230_cache_ok(const R1Runtime &rt) { (void) rt; return true; }'),
    ('FW4-10: one poll after a write is enough', '  if (rt.cache_dirty && f.poll_seq >= rt.dirty_poll_seq + 2u) rt.cache_dirty = false;', '  if (rt.cache_dirty && f.poll_seq >= rt.dirty_poll_seq + 1u) rt.cache_dirty = false;'),
    ('FW4-10: a reported ECCO write does not mark the cache', '  rt.cache_dirty = true;  // FW4-10: the poll cache no longer shows', '  (void) 0;  // FW4-10: the poll cache no longer shows'),
    ("FW4-10: the runtime's own write does not mark the cache", '    rt.cache_dirty = true;  // FW4-10\n', '    (void) 0;  // FW4-10\n'),
    ('FW4-10: the cache never becomes believed again', '  if (rt.cache_dirty && f.poll_seq >= rt.dirty_poll_seq + 2u) rt.cache_dirty = false;', '  (void) 0;'),
    ('FW4-11: a mode change on a live slot is allowed', '((uint16_t) mode_bits & 0x001Cu) != (f.slot_source[slot] & 0x001Cu)', '((uint16_t) mode_bits & 0x001Cu) == 0x00FFu'),
    ('FW4-11: a mode change on a slot that does not run is refused', '    if ((live_slots & (1u << slot)) != 0 && ((uint16_t) mode_bits', '    if ((live_slots | 0xFFu) != 0 && ((uint16_t) mode_bits'),
    ('FW4-11: a call without mode bits is checked', '  if (mode_bits >= 0 && slot < kSlotCount) {', '  if (slot < kSlotCount) {'),
    ('FW4-11: the mode refusal has no reason of its own', '      rt.editor_reason = kEditorModeChange;', '      rt.editor_reason = R_RAISE_NO_HEADROOM;'),
    ('FW4-11: the mode text does not say nothing was written', '(effect on charging unknown); nothing written. Use the guarded start', '(effect on charging unknown). Use the guarded start'),   # ED-01: anchor follows the shorter text
    ('FW4-13: the step-down of an unowned register is not remembered', '  if (ok && !r1_owns_230(f) && !rt.unowned_floor) {', '  if (false) {'),
    ('FW4-13: a leased register is marked as unowned', '  if (ok && !r1_owns_230(f) && !rt.unowned_floor) {', '  if (ok && !rt.unowned_floor) {'),
    ('FW4-13: the Save is not refused after an unowned step-down', '  if (rt.unowned_floor) return true;\n  if (r1_durable_lost_only', '  if (r1_durable_lost_only'),
    ('FW4-13: the floor is released at the floor itself', 'f.reg230 > f.protective_floor_a) {\n    rt.unowned_floor = false;', 'f.reg230 >= f.protective_floor_a) {\n    rt.unowned_floor = false;'),
    ('FW4-13: the floor is released on a cache that is not believed', '  if (rt.unowned_floor && f.slot_table_ok && r1_reg230_cache_ok(rt) && f.reg230', '  if (rt.unowned_floor && f.slot_table_ok && f.reg230'),
    ('FW4-13: the floor is never released', '    rt.unowned_floor = false;\n    r1_event(rt, now, "WATCH", "FLOOR_RELEASED"', '    r1_event(rt, now, "WATCH", "FLOOR_RELEASED"'),
]


def run_harness(exe: Path) -> tuple[int, list[str], list[str]]:
    r = H.run_cmd([str(exe)])
    out = r.stdout.decode("ascii", "replace").replace("\r\n", "\n").split("\n")
    passes = [x for x in out if x.startswith("PASS ")]
    fails = [x for x in out if x.startswith("FAIL ")]
    return r.returncode, passes, fails


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1_runtime_")
    try:
        print("[1] the header compiles")
        for std in ("c++14", "gnu++17", "c++20"):
            r = H.syntax_only(cxx, "ecco_r1_runtime.h", H.INCLUDE, std, tmp)
            check(f"ecco_r1_runtime.h compiles under {std} with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:600])
        exe = tmp / "r1_runtime_harness.exe"
        r = H.build(cxx, HERE / "r1_runtime_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:1200])
        if r.returncode != 0:
            CHK.finish("r1 runtime")

        print("[2] the scenarios")
        rc, passes, fails = run_harness(exe)
        for line in passes:
            print("  " + line)
        for line in fails:
            print("  " + line)
        check("every scenario passes (exit code 0, no FAIL line)", rc == 0 and not fails, "; ".join(fails[:3]))
        check(f"at least {MIN_PASS} checks ran (a dropped scenario would lower the count)", len(passes) >= MIN_PASS, f"only {len(passes)}")
        for n in range(1, 10):  # T-006: the nine offline scenarios of the reboot-policy design (A4 section 5), each by name
            check(f"T-006: scenario A4 S{n} ran and every check of it passed", any(x.startswith(f"PASS A4 S{n}:") for x in passes) and not any(x.startswith(f"FAIL A4 S{n}:") for x in fails))

        print("[3] mutation")
        survivors = []
        for i, (desc, old, new, *rest) in enumerate(MUTANTS):
            header = rest[0] if rest else "ecco_r1_runtime.h"
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, header, old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                H.cleanup(inc)
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "r1_runtime_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue  # killed by the compiler (a static_assert, a type error)
            try:
                mrc, mpass, mfails = run_harness(mexe)
                killed = mrc != 0 or bool(mfails) or len(mpass) < len(passes)
            except Exception:  # noqa: BLE001 - a crashed or hung mutant is killed
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(MUTANTS)} single-line mutants is killed by the compiler or by a failing scenario", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("the R1 runtime: the cores bound into one object, driven like the firmware glue over a simulated inverter, with fault injection")


if __name__ == "__main__":
    main()
