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

MIN_PASS = 641  # the number of PASS lines the unmutated harness must print (a scenario silently dropped lowers it)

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
    # (the two watch mutants below follow the F-05 / F-10 / WS-03 rewrite of the watch call: the breach and the floor are locals now; the mutation is the same)
    ("watch ignores the breach", "const uint8_t wa = watch_decide(rt.watch, now, breach_now, at_floor);", "const uint8_t wa = watch_decide(rt.watch, now, false, at_floor);"),
    ("watch never at the floor", "const uint8_t wa = watch_decide(rt.watch, now, breach_now, at_floor);", "const uint8_t wa = watch_decide(rt.watch, now, breach_now, false);"),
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
    # ---- release-candidate review fixes (round 1): each mutant puts one fixed defect back (or removes one pinned term); a surviving mutant would mean the fix is untested
    ("F-01: the Free Power overlay's power is not added to the import", "  const int32_t add = imin32((int32_t) requested_w, charger_ac_w(amps));", "  const int32_t add = 0;"),
    ("F-01: the slot power does not bound the overlay", "imin32((int32_t) requested_w, charger_ac_w(amps));", "charger_ac_w(amps);"),
    ("F-01: the 500 W margin is dropped from the Free Power START", "  return (r1_import_est(f) + add + kGateMarginW <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;", "  return (r1_import_est(f) + add <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;"),
    ("F-01: the latched ceiling is ignored by the Free Power START", "kGateMarginW <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;", "kGateMarginW <= effective_ceiling_w(0)) ? amps : (uint16_t) 0;"),
    ("F-01: untrusted import data does not refuse the Free Power START", "  if (!rt.import_trusted || amps_max == 0 || requested_w == 0) return 0;", "  if (amps_max == 0 || requested_w == 0) return 0;"),
    ("F-01: the Free Power START current is not clamped to 185 A", "  const uint16_t amps = amps_max > kMaxCurrentA ? (uint16_t) kMaxCurrentA : amps_max;", "  const uint16_t amps = amps_max;"),
    ("F-01: a boundary is exclusive", "kGateMarginW <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;", "kGateMarginW < effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;"),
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
    ("F-08: an open lease does not block the profile Save", "inline bool r1_save_blocked(const R1Runtime &rt, const R1Facts &f) { return r1_editor_blocked(rt, f) || f.obligation_open; }", "inline bool r1_save_blocked(const R1Runtime &rt, const R1Facts &f) { return r1_editor_blocked(rt, f); }"),
    ("F-08: the profile Save ignores the editor's states", "inline bool r1_save_blocked(const R1Runtime &rt, const R1Facts &f) { return r1_editor_blocked(rt, f) || f.obligation_open; }", "inline bool r1_save_blocked(const R1Runtime &rt, const R1Facts &f) { return f.obligation_open; }"),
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
    ("F-09: a START takes the CT as trusted", "  s.ct_trusted = rt.ct_fresh;", "  s.ct_trusted = true;"),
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
    ('FW2 (a): a reduction grants the first candidate without testing it', '    if (r1_fp_start_safe_a(rt, f, (uint16_t) w, a) != 0) {\n      p.watts = (uint16_t) w;', '    if (true) {\n      p.watts = (uint16_t) w;'),
    ('FW2 (a): the search skips every second candidate', 'w >= kFpReduceFloorW; w -= kFpReduceStepW) {', 'w >= kFpReduceFloorW; w -= 2 * kFpReduceStepW) {'),
    ('FW2 (a): a reduction is not reported as one', '      p.amps = a;\n      p.reduced = true;', '      p.amps = a;\n      p.reduced = false;'),
    ('FW2 (a): the plan hands the START check the requested current, not the reduced one', '      p.watts = (uint16_t) w;\n      p.amps = a;', '      p.watts = (uint16_t) w;\n      p.amps = a_req;'),
    ('FW2 (a): an accepted START grants nothing', '  rt.fp_granted_w = o.reason == kReasonNone ? p.watts : (uint16_t) 0;', '  rt.fp_granted_w = 0;'),
    ('FW2 (a): a refused START keeps the grant', '  rt.fp_granted_w = o.reason == kReasonNone ? p.watts : (uint16_t) 0;', '  rt.fp_granted_w = p.watts;'),
    ('FW2 (a): the requested power is not kept', '  rt.fp_requested_w = p.requested_w;\n  rt.fp_granted_w', '  rt.fp_granted_w'),
    ('FW2 (a): a reduction is not logged', '  if (o.reason == kReasonNone && p.reduced) {\n    char d[120];', '  if (false) {\n    char d[120];'),
    ('FW2 (a): a reduction is logged for a refused START', '  if (o.reason == kReasonNone && p.reduced) {\n    char d[120];', '  if (p.reduced) {\n    char d[120];'),
    ('FW2 (a): the reducing START check needs the live match', '  const StartOut o = r1_start_check(rt, f, false, p.amps, false);\n  rt.fp_requested_w', '  const StartOut o = r1_start_check(rt, f, false, p.amps, true);\n  rt.fp_requested_w'),
    ('FW2 (a): the reducing START check ignores the plan (any current)', '  const StartOut o = r1_start_check(rt, f, false, p.amps, false);\n  rt.fp_requested_w', '  const StartOut o = r1_start_check(rt, f, false, kMaxCurrentA, false);\n  rt.fp_requested_w'),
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
    ('FW2 (b): an untrusted slot table counts no slot as live', '  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;', '  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0;'),
    ('FW2 (b): a time that is not HHMM counts no slot as live', '    if (start[i] < 0) return 0x3F;\n  }\n  const int t = (int) minute_of_day;\n  uint8_t m = 0;', '    if (start[i] < 0) return 0;\n  }\n  const int t = (int) minute_of_day;\n  uint8_t m = 0;'),
    ('FW2 (b): the 244 guard ignores register 232', '  if (f.slot_table_ok && (f.reg232 & 1u) == 0) return false;\n  const uint8_t live', '  const uint8_t live'),
    ('FW2 (b): the 244 guard counts a live slot without a Grid source', '    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) return true;', '    if ((live & (1u << i)) != 0) return true;'),
    ('FW2 (b): the guard takes the live current as 185 A', '  p.live_a = (f.reg230 >= kStepA && f.reg230 <= kMaxCurrentA) ? f.reg230 : (uint16_t) kMaxCurrentA;', '  p.live_a = kMaxCurrentA;'),
    ('FW2 (b): an unknown register 230 is 0 A', '  p.live_a = (f.reg230 >= kStepA && f.reg230 <= kMaxCurrentA) ? f.reg230 : (uint16_t) kMaxCurrentA;', '  p.live_a = f.reg230;'),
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
    ('FW2 (b): a refusal is not marked for the owner text', '  rt.editor_held = true;\n  rt.editor_reason', '  rt.editor_held = false;\n  rt.editor_reason'),
    ('FW2 (b): the refusal reason is lost', '  rt.editor_reason = o.reason != kReasonNone ? o.reason : (uint8_t) R_RAISE_NO_HEADROOM;', '  rt.editor_reason = kReasonNone;'),
    ('FW2 (b): the pending mark survives the next evaluation', '  rt.editor_raise_pending = false;\n  rt.editor_held = false;\n  EditorChange c;', '  rt.editor_held = false;\n  EditorChange c;'),
    ('FW2 (b): the held mark survives the next evaluation', '  rt.editor_raise_pending = false;\n  rt.editor_held = false;\n  EditorChange c;', '  rt.editor_raise_pending = false;\n  EditorChange c;'),
    ('FW2 (b): an allowed raise starts no watch', '  rt.editor_raise_pending = false;\n  r1_legacy_raise_done(rt, now_ms);', '  rt.editor_raise_pending = false;\n  (void) now_ms;'),
    ('FW2 (b): the commit does not clear the pending mark', '  rt.editor_raise_pending = false;\n  r1_legacy_raise_done(rt, now_ms);', '  r1_legacy_raise_done(rt, now_ms);'),
    ('FW2 (b): the commit starts a watch with nothing pending', '  if (!rt.editor_raise_pending) return;\n  rt.editor_raise_pending = false;', '  rt.editor_raise_pending = false;'),
    ('FW2 (b): the held mark is not handed over once', '  const bool h = rt.editor_held;\n  rt.editor_held = false;\n  return h;', '  const bool h = rt.editor_held;\n  return h;'),
    ('FW2 (b): a second out of range is accepted', 'if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;', 'if (!table_ok || minute_of_day >= 1440 || second_of_minute > 99) return 0x3F;'),
    ('FW2 (b): the 244 guard believes register 232 of an untrusted table', '  if (f.slot_table_ok && (f.reg232 & 1u) == 0) return false;\n  const uint8_t live', '  if ((f.reg232 & 1u) == 0) return false;\n  const uint8_t live'),
    ('FW2 (b): the owner text does not say nothing was written', '); nothing written. Edit it when it is not running, or use the guarded Gentle or Free Power start', '); Edit it when it is not running, or use the guarded Gentle or Free Power start'),
    ('FW2 (b): the owner text does not name the guarded start', 'or use the guarded Gentle or Free Power start");\n}', '");\n}'),
    ('FW2 (b): the stale-reading text is the headroom text', '    case R_RAISE_CT_UNTRUSTED: t.add("the import reading is not fresh"); break;', '    case R_RAISE_CT_UNTRUSTED: t.add("no import headroom"); break;'),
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
