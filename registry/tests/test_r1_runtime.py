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

MIN_PASS = 421  # the number of PASS lines the unmutated harness must print (a scenario silently dropped lowers it)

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
    ("charge never open for the CT rule", "  const bool charge_open = r1_obligation_for_urm(rt, f);", "  const bool charge_open = false;"),
    ("step-down always at the floor", "      const bool low = v[0] <= f.protective_floor_a;", "      const bool low = true;"),
    ("step-down never at the floor", "      const bool low = v[0] <= f.protective_floor_a;", "      const bool low = false;"),
    ("step-down writes 185", "IO_WRITE, kRegCurrent, f.protective_floor_a, 1)", "IO_WRITE, kRegCurrent, kMaxCurrentA, 1)"),
    ("step-down writes without reading", "    if (rt.sd.phase == SD_WRITE) return r1_begin(", "    if (true) return r1_begin("),
    ("watch ignores the breach", "const uint8_t wa = watch_decide(rt.watch, now, r1_breach(f), rt.sd.at_floor);", "const uint8_t wa = watch_decide(rt.watch, now, false, rt.sd.at_floor);"),
    ("watch never at the floor", "const uint8_t wa = watch_decide(rt.watch, now, r1_breach(f), rt.sd.at_floor);", "const uint8_t wa = watch_decide(rt.watch, now, r1_breach(f), false);"),
    ("breach ignores the latest sample", "return f.import_mean30_w > cap || f.import_latest_w > cap + kGateMarginW;", "return f.import_mean30_w > cap;"),
    ("planned record not created", "if (f4_reason_planned(r.reason) && rt.urm.stage == UST_IDLE) {", "if (false) {"),
    ("gate ignores the latch", "  g.latch_set = urm_latch(rt.urm);", "  g.latch_set = false;"),
    ("gate takes the CT as fresh", "  g.ct_fresh = rt.ct_fresh;", "  g.ct_fresh = true;"),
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
    ("slot model: an unreadable time is not running", "    if (hh > 23 || mm > 59) return true;", "    if (hh > 23 || mm > 59) return false;"),
    ("slot model: a wrapping slot is missed", "    else if (e < s) in = t >= s || t < e;\n    if (in && (flags[i]", "    else if (e < s) in = false;\n    if (in && (flags[i]"),
    ("slot model: a slot without a charge source counts", "    if (in && (flags[i] & 0x0003u) != 0) return true;", "    if (in) return true;"),
    ("slot model: only bit 0 is a charge source", "(flags[i] & 0x0003u) != 0) return true;", "(flags[i] & 0x0001u) != 0) return true;"),
    ("slot model: the slot end is inclusive", "    if (e > s) in = t >= s && t < e;\n    else if (e < s) in = t >= s || t < e;\n    if (in && (flags[i]", "    if (e > s) in = t >= s && t <= e;\n    else if (e < s) in = t >= s || t < e;\n    if (in && (flags[i]"),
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
        for i, (desc, old, new) in enumerate(MUTANTS):
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, "ecco_r1_runtime.h", old, new):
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
