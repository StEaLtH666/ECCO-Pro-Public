# ECCO R1 firmware wiring: status and how to extend it

Scope: the dongle firmware release R1 (integration contract `ecco-r1/1.0`, `registry/ecco_entity_contract.json`). Everything here is offline: NOTHING is flashed, installed or armed, and
nothing here is for flashing without the owner's separate authorisation. Evidence classes: CODE-DERIVED unless stated.

## Layers

| Layer | Files | What it is |
|---|---|---|
| Pure cores | `firmware/include/ecco_f4.h`, `ecco_safe_release.h`, `ecco_urm_records.h`, `ecco_urm_plan.h`, `ecco_urm.h`, `ecco_r1_small.h`, `ecco_r1_contract.h` | The decisions: F4 (stop grid charging), the gate T_cur, CT trust, the Universal Recovery Manager, the records. No ESPHome, no I/O, no clock. Each has a Python model and a host test. |
| Runtime | `firmware/include/ecco_r1_runtime.h` | Binds the cores into ONE object (`ecco_r1::r1_rt()`), asks for one operation at a time (`r1_next_io`), takes the result (`r1_io_result`), publishes every value (`r1_publish`), and offers the legacy writers the gate (`r1_legacy_raise_230`), the stop hand-over (`r1_stop_handover`) and the END AND KEEP request (`r1_end_keep_stopped`, `r1_end_keep_due`). Tested over a simulated inverter by `registry/tests/r1_runtime_harness.cpp` and `test_r1_runtime.py` (scenarios, fault injection, mutants). |
| Firmware glue | `firmware/ecco_clock_dongle_stage3_4_free_power.yaml` (chain entry `r1fw1`, `registry/tests/_r1fw1_scope.py`) | The 1 s interval gathers the facts and publishes; the pump script `r1_pump` performs ONE bus or storage operation per run; the Gentle scripts call the runtime at their raise sites. Pinned by `test_r1_firmware_wiring.py` and the write-surface pins. |

## Wired in step D4a

- The URM boot (the four stored records, with the load STATUS: an unreadable store is never read as absent), the dead-man (300 s, only while an obligation is open), the protection-data trust
  (a stale, implausible or frozen CT, an offline telemetry link or an unknown grid state blocks raises at once; one decrease-only step of register 230; F4 30 s after the onset),
  the post-raise watch, grid loss (60 s), the planned stop record, the start inhibits (SV-003) and the unexplained-change detector (disabled until every legacy writer reports its writes).
- F4: the button `STOP GRID CHARGING` and the API action `stop_grid_charging`; one single-word clear per ticked slot, two verifying reads at least 2 s apart; no clock, lease, arm or Home Assistant.
- `recovery_execute` (RESTORE_PROFILE, REACTIVATE, ACCEPT, SET_MODE) with typed phrases and the arm switch `ECCO Recovery Arm` (60 s, one use). PROTECT_ONLY is the first-release mode.
- 55 template entities of the contract, published from `R1Pub` only when changed.

## Wired in step D4c (Gentle only)

- FW-006 `END GENTLE LEASE - RESTORE WHEN SAFE` (the renamed END): HELD while a source Gentle stopped is still stopped; otherwise the owner's END (cause 70). FW-007 `END AND KEEP GRID STOPPED`:
  F4 first (reason OWNER_END_KEEP, the recovery latch is set), then the 1 s interval ends the lease once F4 is VERIFIED (`r1_end_keep_due`); register 230 goes back to the original as a neutral gated step
  that may pass the latch for 10 minutes after the verified F4 (never while F4 runs).
- No re-tick (L1, D02, D03, D09, D10, D22): `gentle_charge_stop_source` takes no restore, undo or resume (its re-tick write is dead by construction); the restore, the tick's orphan action, Force and
  Accept call `r1_stop_handover` instead: it opens the recovery record (the same F4 run, a no-op on a source that is already off), and once that record is durable clears the lease engine's own stop
  record WITHOUT writing the inverter. The profile's Grid slots are re-ticked later by the gated restore (the owner's Restore fallback profile).
- The raises of register 230 pass T_cur (D01, D04, D08): the restore (also Force) is ALL OR NOTHING (it verifies the exact original); a refusal is a HOLD, asked again every 15 s, not a comms failure.
  The plan write of `gentle_charge_apply` passes the gate too (a refusal cancels the write; the request is asked again). Verified writes are reported (`r1_note_write`, `r1_note_raise`: the 10 minute watch).
- START inhibits: `gentle_charge_start` calls `r1_start_check` after the legacy decision (latch, other lease, Skip tonight, Hold battery, Prepare for a power cut, no valid or matching profile,
  supervision, CT, no headroom): the Start-button bypass is closed and Skip tonight is firmware-enforced for the Gentle START.
- Terminate in place (R2): a live Gentle lease goes to HOLDING under the latch (no plan input, no raise, the protective step-down continues); nothing is written, END, Force and Accept are never called.
- An owed stopped source counts as an open obligation for the recovery manager (boot, dead-man, protection response).

## Wired in step D4j (the Profile V2 sidecar)

- The V1 Review and Save flow (arm, review, `SAVE <review id>`, two-pass read, V1 transaction) is UNCHANGED and is still the only way an owner saves a profile; no V1 fallback script names `ecco_r1` (the
  legacy fallback harnesses transpile and compile their lambdas and cannot model it).
- The script `r1_profile_v2_sync` (the 1 s interval runs it) is the sidecar: a V1 Save or Invalidate that commits during THIS boot raises the V1 generation; the sidecar then stores the V2 record
  (`ecco_fallback_profile_v2`, 112 bytes) built from the 31 words the owner reviewed, or invalidates the V2 record when the V1 profile was invalidated. The first look of a boot only records the V1
  generation: an older V1 record is NEVER converted (it stays PROFILE_STALE until the owner saves). A Save the V2 domain cannot hold (register 230 outside 120..185 A in steps of 5, a power outside
  500..8000 W, a target above 100, a source word above 1, register 244 not 2) stores nothing new, invalidates the previous V2 profile and says why in the event line (`PROFILE`, `V2_NOT_STORED`).
- The boot (`r1_boot`) loads the V2 record with its load status into `ecco_r1::r1_profile_cache()`; the 1 s interval gives the runtime the class and the profile (`f.profile_class`, `f.profile`) and the live
  compare (FW-044: valid poll cache, at most 90 s old, not being polled, every E1 and CTX register equal). Until a profile is saved the class is NOT_CAPTURED: the URM only protects and every START refuses with PROFILE_NOT_VALID.
- CONTRACT CHANGE REQUEST (clarification): the contract's "only fallback_profile_save and fallback_profile_invalidate write the profile" is read as "the V2 record is written only as the consequence of
  those two owner actions" (the sidecar commits it right after the V1 commit of the same boot); registers 210 and 211 (information only) are stored as 0.

## Wired in step D4h, part 1 (Free Power and Dump)

- START inhibits (OP-11, FW-081, FW-096): `start_free_power_override` and `start_dump_to_grid_override` compute the firmware inhibit in a lambda that runs BEFORE the legacy admission (only for an armed START; the
  Dump one is the tail of its zero-I/O first lambda): `r1_start_check(..., need_live_match = false)` (a Free Power or Dump START needs a VALID saved profile but not the live match). The legacy admission stays ONE
  pure && conjunction and ends with the pure term `id(r1_start_refusal) == 0`; a refusal is acknowledged (FW-080) and the refusal text names the inhibit. A verified Free Power activation calls
  `r1_legacy_raise_done` (an ECCO write; the 10 minute post-raise watch). A Dump activation is not a raise.
- Terminate in place (R2) for Free Power and Dump: the pump's IO_TERMINATE lambda commits the durable marker CLEAR first (the same record the legacy clear paths commit), then clears the RAM flags, turns the START arm
  off and publishes `ENDED IN PLACE ...`. It writes nothing to the inverter and calls no END, Force, Accept or restore. A Free Power or Dump transaction on the bus is not interrupted and a failed durable clear is not
  reported: the lambda declines and the runtime asks again after its 8 s result timeout. An untrusted marker (`*_recovery_metadata_corrupt`) is left to the owner's recovery path.
- The safe-release gate at the RESTORE raise paths (architecture 6.3 D15, D17; D08 for the Free Power Force Restore): `r1_legacy_restore_gate` (runtime header; harness scenario `s_restore_gate`, 15 mutants) asks the gate
  BEFORE the first write, because the legacy restore is all or nothing (its classifier and final verify know no partial state): the Free Power restore wrapper (`restore_free_power_snapshot`, after its backoff and
  lockout tests), the Free Power Force Restore (one more refusal rung after the evidence and phrase checks) and the Dump restore (`restore_dump_to_grid_snapshot`: its first lambda computes the hold, its admission ends
  with the pure term `id(r1_dump_hold) == 0`). A restore that raises nothing is not gated and nothing is counted. A raise is register 230 back to the saved original (Free Power; asked with the grid-slot model:
  `r1_grid_slot_running` from the slot table and the clock, fail closed) and any saved slot power above the lease's overlay power (the largest of the six is asked). A refusal HOLDS the attempt: no write, no comms failure,
  no lockout, the status names the hold, the next attempt asks again. The recovery latch and a stale CT refuse every raise. Round 6 (FW6-03) exception: a Dump end whose raise is held ONLY because the battery reading is
  not known (`LegacyRaise.battery_unknown_only`) restores register 244 first and contains the slot powers at the floor (never a raise); the attempt is a PARTIAL one (status `RESTORE DEFERRED - register 244 is restored ...`, or, when the owner's original register 244 is 0 (Allow Export), `RESTORE DEFERRED - register 244 is back at the original Allow Export setting ...` (FW8-02), the snapshot, the marker and the retries stay).
  Every other refusal still holds the whole attempt. Known limit (CODE-DERIVED, owner-visible): a HELD Free Power restore keeps the whole overlay
  (including the restrictive part) until there is headroom; a finer split needs a classifier state for "restored except register 230", which the legacy machine does not have (it would read it as NEITHER and lock out).
- The reboot policy (D4h part 3; contract 4.5, architecture A4 O4-O8): the `api:` and `wifi:` blocks carry `reboot_timeout: 0s` (ESPHome's own 15 minute timers are OFF; the safe-mode timeout is untouched) and the last action of
  the 1 s R1 tick is the quiescent reboot supervisor: `ecco_r1::r1_reboot_due(rt, facts, api client connected, census clear)` is true only after 900 s without an API client AND quiescence (no lease, obligation, owed planned stop or recovery
  record, no latch, no F4, no operation in flight, the bus free, `ecco_safety_census` clear) that still holds after a 5 s re-check; the action is the existing internal restart primitive (the boot path re-opens everything from
  the durable markers). Any open obligation keeps the device running; a client that returns resets everything. Harness scenario `s_reboot_policy` (13 checks, 9 mutants), wiring pins [12] with the real condition lambda.
- Pins changed deliberately (continued): the FROZEN suite test_supervision_heartbeat_observe_only.py pinned the ABSENCE of an api / wifi `reboot_timeout` (PR A changed no reboot behaviour); it now pins `0s` (second frozen edit of chain
  entry r1fw1); the fallback capture harness (registry/tests/_fbb_harness.py) drops the R1 CT hook statement from the lambdas it transpiles (it does not model the ecco_r1 runtime).
- Pins changed deliberately: the pump now consults the Free Power and Dump transaction flags (write-surface blind-spot map), the registered obligation flags of `universal_recovery` (ecco_core/authority.py), the
  Dump-v1 count of clearing sites of `dump_snapshot_valid` (five, the fifth pinned to `r1_pump`), the fbc_raw_* allowlist of the FROZEN suite test_failback_shadow_evaluator.py (the R1 tick reads four poll-cache words;
  declared as a frozen edit of chain entry r1fw1), and the Manual TOU ownership suite reads the firmware as of rrb1.

## Wired in step D4k (detector, slot facts, stop at target, baseline re-tick, V2 verdict, N9)

- The unexplained-change counter (FW-095) reads the POLL CACHE the dongle already keeps (`manual_cfg_reg*_raw`, `fbc_raw_230/243/248`), not the bus: the runtime's own idle watch (`idle_watch_enabled`) stays OFF,
  so nothing needs to coordinate with the other writers for it. The 1 s interval reports every ECCO writer from its ownership flag (the six legacy flags, for as long as one is set), then
  `r1_observe_poll` compares each NEW poll (`cfg_block_b_seq` rose, cache valid and at most 90 s old) with the previous one: a difference with no ECCO write since the previous poll and none in the preceding 30 s is counted
  (and in an open recovery episode fails the verify with UNEXPLAINED_CHANGE). It never causes a write. Over-reporting writers (a flag set by a read-only capture) hides a foreign change for that window; a writer that
  finishes between two ticks is reported by its own `r1_note_write` (Gentle, the URM, F4, the baseline re-tick) or is missed (the detector then counts a change that was ECCO's own: it errs towards counting).
- The slot facts (`r1_slot_facts_apply`): from the same cache and the local time the interval derives `tickable_mask` (slots that do not run and do not start within 300 s), `secs_to_slot_end`, `slot_end_epoch` and
  `grid_slot_target`. An untrusted clock, a stale or incomplete cache or an unreadable slot time gives nothing (fail closed). These were never wired before: without them the URM's FULL mode and the owner's RESTORE_PROFILE
  could not re-tick a Grid source (tickable_mask stayed 0).
- STOP AT TARGET (OP-09, `r1_target_stop_tick`): while a Gentle lease is ACTIVE and the battery has met the plan target for 20 s, F4 is asked ONCE for this lease with the PLANNED reason TARGET_REACHED (no latch, no
  episode) when the plan target is below the target of the running Grid slot (else the lease ends normally and the slot reaches its own target). The legacy Gentle scripts are NOT edited: the lease ends through its own
  gated end, and the safe-release gate refuses the register 230 raise while F4 runs (asked again every 15 s). Since fw25 (D7) that gated end WAITS for the stop: the lease tick notes the target (`r1_target_stop_mark`) and asks `r1_target_stop_wait`, which holds the lease's target-reached end until F4 is VERIFIED, for at most 60 s of one continuous stay at the target (the clock restarts when the reading leaves the target) and at most 16 lease ticks (4 minutes) at the target in all per lease; a wait that runs out unverified writes one NOT_VERIFIED event (the 1 s pass or the lease tick, whichever sees the 60 s of the stay first; the lease tick also when the plan target changed after the stop was asked or a fresh slot table says that the stop no longer applies), is over for the lease, and the lease ends as before (no write, no gate is touched). The stop owes the baseline re-tick: `not_before` = the end of the slot that was running when the stop was asked + 300 s.
  The WINDOW_END planned reason exists but no automatic path asks it: at the window end the lease ends normally (architecture D04) and the native slot goes on (owner decision needed if cutting the charge at the window end is wanted).
- The BASELINE RE-TICK (OP-10, SC-4, `r1_bt_next`): after the not-before time, on a trusted clock, with no lease, no latch, no F4, no recovery episode, the profile VALID, the CT trusted and the bus free, the runtime reads
  register 230 (230x3 shape), reads the source words (274x6), asks the gate (`RK_RETICK_SOURCE`, the charger resumes at the live current: worst case), writes ONE source word with bit 0 set (the other bits are kept) through
  the pump's existing literal write and confirms it by a SEPARATE read at least 2 s later; then the post-raise watch runs (a re-tick is a raise). A hold (no headroom) is asked again after 60 s and is not a failure; a failed
  attempt is retried every 60 s and after five in a row the machine gives up (the overdue alert FW-084 and the owner's RESTORE_PROFILE remain). An owed slot the owner re-ticked meanwhile, or the saved profile no longer ticks,
  is retired without a write. Emergency stops are never re-ticked here.
- The V2 verdict on the review candidate (owner amendment b): the interval gives the runtime the candidate of the V1 Review and Save flow; the verdict (`OK`, `NOT_ELIGIBLE`, `REFUSED:<why>`) is appended to the profile version text
  (FW-047) as `;cand=<verdict>`, so the owner reads it BEFORE typing SAVE. Decision: publish only; the V1 gate that clears `cand_saveable` is not touched (the V1 scripts stay byte-identical); a Save the V2 domain cannot hold still stores nothing
  new and invalidates the previous V2 profile (D4j).
- N9: the slot-conflict window of the Dump START ends 5 minutes later (`k <= dur + 5`): the inverter's clock may run ahead. The refusal text is the existing overlap text (the reason R_DUMP_START_CLOCK_MARGIN is not published).

## Wired in step D4l (arms, the import governor, the Sync button) and D4m (the lease record V2)

- N4: the TOU editor arm, the Free Power and Dump START arms and the three legacy recovery arms (Free Power, Gentle, Dump) expire 60 s after they were turned on (`r1_arm_expired`, one watch per arm in the 1 s interval,
  `turn_off()` only; the arm switches and the recovery scripts are untouched). The Gentle START arm, the Dump limits arm and the restart arm keep their own expiry, the profile SAVE arm its V1 window. All of them are one-shot.
  The executor suite's pinned "the precedent recovery arms have no window" scenario was changed deliberately to "only the runtime's 60 s watch touches them".
- N3, N6 (C8 "protection never pauses"): the runtime's import governor (the post-raise watch) is kept alive (`r1_note_raise` every second) while a Free Power lease is open and while a Gentle lease sits in a lockout (operator decision or
  unreadable lease record: the legacy tick returns before its own protective answer). A breach steps register 230 down to the protective floor and, at the floor, asks F4 (at most twice); only raises are blocked there.
- N8: the manual Sync Inverter Clock button is refused (and says so in the last correction result) during a lease, an open obligation (an owed planned stop or a recovery record too) and while the recovery latch is set (`r1_sync_blocked`).
- D4m, S-004, N1, L2: the Gentle lease engine reset its latched import ceiling to 11,000 W at every boot (RAM only). The sidecar script `r1_lease_sync` keeps a 32-byte LeaseRecordV2 (tag `ecco_gentle_lease_v2`, codec in
  `ecco_r1_small.h`, model in `registry/r1_small_model.py`) NEXT TO the lease engine's own 16-byte record (not replaced): the latched ceiling, the forced-decrease budget used, the staged floor and maximum, the lease bound, the epochs and the
  adjusted and planned-owed masks. Once per second the wanted record is built from the lease engine's globals and committed, read back, when it differs (not for the change counter alone; one attempt per 10 s; six failures in a row stop the
  attempts of this boot). `r1_boot` loads it WITH its load status and, for an open Gentle lease with the SAME original current and an undamaged ACTIVE record, puts the ceiling back (never above the live import cap of the supply limit setting: 11,000 W at the factory 63 A), and the boot episode records it.
  Free Power and Dump keep their own records; their extras (S-004 says they gain the ceiling, bound and adjusted mask) are not stored.

## Wired in step D4n (the recovery ring, S-003)

- When an episode ends (the owner's REACTIVATE or ACCEPT, or the self-clear when nothing was written) the URM leaves an entry (`urm.ring_ready`); the runtime puts it in front of the ring of the last 8 episodes
  (`RecoveryRingV2`, 8 entries of 16 bytes {event_seq, epoch, reason, result, state, f4_slots, held_back_low, a 16-bit check}, codec in `ecco_r1_small.h`, model in `registry/r1_small_model.py`, tag `ecco_recovery_ring_v2`) and
  commits it as the fourth small record (the pump's commit branch, `SMALL_RING`); `r1_boot` loads it WITH its load status (an unreadable ring is an empty one: it is only history). A damaged entry reads as empty and hides no other.
  There is no published entity for the ring (the contract lists none): it feeds the recovery view of the Geek dashboard (WP7) through the record view S-007 and survives a cleared and repeated failure.

## Wired in round 7 (D7: the STALE rule of the Profile V2 record) and tested (T-006)

- D7 (contract 8.1, FW-040: the generation rises strictly across V1 and V2; a V2 record carries the generation of the V1 Save it was built from): the sidecar `r1_profile_v2_sync` already reads the stored V1 record every second. It now
  also marks the V2 cache STALE (`r1_profile_stale`) when the V2 record is VALID and its generation differs from the V1 record's (a Save whose sidecar commit never happened, or a V1 Save by an older firmware after a rollback to
  `66421633` or `d1c9a3e1`): the facts then carry class INVALIDATED (`r1_profile_class`), so no START, no restore and no live match use it, and ONE event line says so ("V2_STALE"). A V1 record that cannot be read gives nothing to compare.
  The cache keeps the record; the next owner Save replaces the whole cache with the fresh record (never stale). `r1_profile_v1_only` (no V2 record while the V1 record is VALID) is the contract's "a V1 record is reported PROFILE_STALE until
  the owner saves V2" in words: it is displayed through the version text (FW-047 shows `NONE;STALE`, display only); the V1 sensor FW-040 itself is not changed (the V1 scripts stay byte-identical). No new global, no new durable record.
- T-006: `registry/tests/r1_runtime_harness.cpp` runs the nine offline scenarios of the reboot-policy design (A4 section 5) by name at the runtime level ("A4 S1" .. "A4 S9"; a reboot loses the RAM runtime and keeps the durable
  recovery record, the inverter registers and the lease engine's own obligation). `test_r1_runtime.py` pins that each scenario ran and passed. The URM-level fault injection (reboot in every stage, HA loss, N96 loss, foreign write, NVS lost)
  stays in `test_urm_core.py`.

## NOT wired yet (the honest list)

1. (done in D4j, see above.)
2. (done in D4h part 1, see above: terminate-in-place and the START inhibits for Free Power and Dump.)
3. (done in D4h part 2, see above: the gate at the Free Power and Dump restore raise paths and the Free Power Force Restore.) Still ungated: the Dump Force Restore Original (it runs the Dump restore, so it IS gated through that wrapper), the display tick (D12, an owner action) and SmartDeye (D20, retired).
4. `r1_op_in_progress` in the other writers' bus checks (and in `OWNERSHIP_FLAGS` of the analyser): NOT built (decision of round 6: the detector reads the poll cache and needs no bus coordination; the Modbus client serialises frames and F4 never waits; a legacy writer that starts while an R1 operation is in flight can still see a changed register in its own read-back, which its own failure handling covers). Adding the term to the 19 admission conjunctions is a robustness step for the RC review.
5. (the reboot policy and the planned stop at the target are done, see above.) The planned stop at the WINDOW END is not asked by any automatic path (see D4k).
6. The registrations `universal_recovery` and `f4_stop` in `ecco_core/authority.py` exist (one entry); T-008 (the ESP32-S3 compile) is run by the coordinator if this PC cannot.
7. (S-003 is done, see D4n.) The profile witness record (S-001 witness tag `ecco_failback_provision_v2`) is the only declared-in-the-contract tag no code uses (CCR-19: the V1 witness and the D7 generation rule cover its purpose; nothing reads or writes it).
9. The readiness facts `records_readable` and `lease_marker_witness` of FW-033 (URM ready) are never set by the glue and read true (CCR-18): URM ready reflects the profile VALID, the live match, the store not lost and a known mode only.
8. S-004 for Free Power and Dump (the latched ceiling, bound and adjusted mask in their own records) is not built; only the Gentle lease is covered.

## Release-candidate review fixes of the firmware lane (round 1; chain entry `fixfw1`, `registry/tests/_fixfw1_scope.py`)

What changed after the independent review of d61ffb4 (review ids in brackets; every change has a test that failed on d61ffb4):

- **The TOU editor and the register 244 harness refuse under the R1 state** [WS-01, contract FW-021]. `ecco_r1::r1_editor_blocked(rt, f)` is a conjunct of the six `apply_manual_slotN` conditions and of `apply_reg244_settings` and
  `restore_reg244_snapshot`: the recovery latch (an open episode, an unreadable store, the RAM latch), an F4 run that is pending or UNCONFIRMED, an owed planned stop and an open recovery record refuse. A VERIFIED planned F4 owes the
  baseline re-tick, which the owed stop covers; a VERIFIED emergency F4 sits behind the latch. The leases are refused by the legacy terms of each script. The TOU editor stays an owner configuration path and is NOT under T_cur
  (the review's WS-02: an owner decision; only the refusals above were added). The register 244 obligation is not retired by R2 terminate (review F-16: a later round): with the latch set its restore is refused until the owner's ACCEPT.
- **The Free Power START is sized to its overlay** [F-01, WS-04]. `r1_fp_start_safe_a(rt, f, requested_w, amps_max)` refuses unless est + min(requested W, AC(amps)) + 500 W fits under min(latched ceiling, the live import cap: 11,000 W at the factory 63 A); the inputs are
  `r1_fp_start_w` and `r1_fp_start_amps` (the legacy START's own current: requested W / battery V, at most 185 A, 185 A when the voltage is unusable). The Gentle and Dump STARTs keep the generic check.
- **The recovery record is durable before R2 and before any R3 write** [F-02]. `ecco_urm.h`: `UST_TERMINATE`, `UST_R3_BEGIN` and `UST_R3_WRITE` wait while `commit_owed`; the R3 bound also ends a held write.
- **A Grid bit that is back after F4 verified is stopped again** [WS-05]. `urm_refire_f4`: a fresh read of an emergency episode at the lowering or the final step that shows a Grid bit re-runs F4 (at most `kF4RefireMax` = 3 per episode).
- **The import governor is served before storage commits; a failing small commit backs off 15 s** [F-04].
- **The post-raise watch acts under the latch** [F-05]: F4 re-runs (coalescing) on a breach; it escalates to F4 when the step-down attempts are spent [F-10]. [WS-03] Under an ACTIVE Gentle lease R1 writes nothing to register 230 (the
  lease's own governor owns it); a breach that lasts 90 s calls F4. Under a Free Power lease a breach calls F4 at once (the lease ends restrictive-first; no floored 230 behind its restore). The protective step-down of the
  protection response is written only under a lease that owns register 230 (Gentle, Free Power), and when the data returns before the grace ran out that lease is ended with F4 (never a floored 230 behind a lease engine).
- **Replies are bound to the operation that waits for them** [F-06]: `R1IoWait` (shape, order of the requests of a class, exact register count); the pump waits 7000 ms.
- **A profile Save is refused under a lease, an owed stop, an open record or the latch** [F-08, RN-03]: the Profile V2 sidecar makes a reviewed candidate not saveable (the V1 Save gate then refuses it).
- **DURABLE_LOST clears on the owner's verified re-save** [F-14]; **a verified restore pays an owed planned stop** [F-11]; **the Force restore gate takes the lower of the overlay and the reviewed register 230** [WS-06].
- OPEN ITEM (WS-05 / WS-V1): no legacy writer names `r1_op_in_progress` in its admission; the recovery manager re-runs F4 instead. Pinned by `test_r1_firmware_wiring.py` (`OPEN_ITEMS`).

## Release-candidate fixes of the firmware lane (round 2; chain entry `fixfw2`, `registry/tests/_fixfw2_scope.py`)

Owner directions of 14 Dec 2026 (the review ids in brackets; every change has a test that fails on a0a55b7). Two sentences of the round 1 section above are SUPERSEDED by this one: the TOU editor is no longer outside T_cur for a change
that starts or raises grid charging on a running slot (WS-02), and R2 terminate now retires an open register 244 obligation (F-16).

- **The Free Power START runs at the largest power that fits the import headroom** [owner direction 5]. `ecco_r1::r1_fp_start_check(rt, f, watts, volts)` (the Free Power START calls it instead of the F-01 sizing): the plan
  `r1_fp_start_plan` grants the requested power when `est + min(P, AC(amps)) + 500 W <= min(latched ceiling, the live import cap: 11,000 W at the factory 63 A)`; otherwise the largest whole 100 W below the request that fits, not below the 1,000 W floor
  (`kFpReduceFloorW`; a usefulness limit, not a safety limit), else the START is refused with R_START_NO_HEADROOM. The same trusted and fresh import data as F-01; the ceiling is never raised, the margin never lowered.
  The grant stays in the runtime (`rt.fp_granted_w`, `rt.fp_requested_w`); the START lambda's commit uses the lower of the request and the grant for the six slot powers, register 230 and the intended values of the durable
  snapshot, so the restore and the gates see the reduced lease as the lease. `free_power_status` reads "... REDUCED to <P>W (requested <W>W) for import headroom ..." (the prefixes the dashboards classify by are kept) and the event
  line carries `FREE_POWER_REDUCED`. The texts of a START that is not reduced are unchanged.
- **The TOU editor is guarded like a guarded start** [WS-02, owner direction 6]. `r1_editor_hold(rt, f, slot, start, end, power, soc, src_grid, grid_enable)` is the LAST conjunct of the six `apply_manual_slotN` admissions
  (evaluated once per press): it compares the staged values with the live table of the poll cache (`R1Facts.slot_power`, `reg232`, `reg230` join the slot facts of the 1 s tick) and, for a Grid charge slot that runs now or starts
  within 5 minutes (`r1_live_slot_mask`; every slot when the table or the clock is not trusted) that did not charge before (RK_RETICK_SOURCE), whose target rises (RK_RAISE_TARGET_GRID) or whose power rises (RK_RAISE_POWER), asks the
  safe-release gate. Allowed: the apply goes on and `r1_editor_commit` (the first statement of the apply) starts the 10 minute post-raise watch. Refused: nothing is written and `r1_editor_hold_text` tells the owner why and (except for a refused STEP of the write order) to use
  the guarded start; every text is at most 119 characters because the Home Assistant TOU editor copies only the first 120 (ED-01, part F). A lowering, a Grid-off edit and an edit of a slot that does not run are free. The WS-01 refusal has its own owner text. `apply_reg244_settings` is refused while `r1_grid_charge_live`.
  The inverter's own display and the inverter's own schedule at a slot start are the residual paths (the manual clock sync, which moves the schedule, was a third one until round 3, below).
- **The Gentle START counts the native charge that already runs** [HA-05, the firmware half]. `r1_gentle_start_safe_a(rt, f, reg230, battery_output_w, pv_w, staged_min_a)`: the same arithmetic and the same acceptance rule as
  the Home Assistant readiness (a running Grid slot, a measured charge above 300 W, PV below 100 W, at most measured / 0.95, the largest fitting current must reach the lease's minimum current).
- **R2 terminate-in-place retires an open register 244 proof transaction** [F-16]: the marker is committed CLEAR first, then `reg244_snapshot_valid` and `reg244_last_applied_valid` follow; it declines while the proof is on the bus.
- **The plan hand-over is refused under the latch** [WS-10, FW-021] (`rc=R_F4_LATCHED`); **the contract text of FW-006 and SV-003 and four comments are corrected** [WS-09, WS-11] (CONTRACT_TEXT_PATCH_fw2.md).

## Wired in round 3 (FW3): the MANUAL clock sync is closed as a route to grid charging

Coordinator decision D4 of 15 Dec 2026 (owner direction 6: ECCO must not offer an unguarded route around its charging protection). The Sync Inverter Clock button writes the NTP time into the inverter's clock (registers 22..24);
the inverter decides which TOU slot runs from ITS clock, so a sync could make a Grid charge slot run that was not running (a clock hours out; the RTC stalls are a known inverter characteristic) with none of the tests of a guarded start.
FW2 found it and recorded it; this closes it for the MANUAL route.

- **The guard** (`ecco_r1::r1_sync_hold(rt, f)`, helpers `r1_sync_plan`, `r1_grid_live_mask_at`, `r1_inverter_clock_fresh`, `r1_sync_take_hold`, `r1_sync_hold_text`): the same slot model as the TOU editor guard (`r1_live_slot_mask`: a slot runs from
  its start to the start of the next, slot 6 wraps to slot 1, a zero-length slot covers nothing, and a slot that starts within `kSlotDueSoonS` = 300 s counts as live), Grid bit 0 of the source word, register 232 bit 0. With the time of day
  the clock will have AFTER the sync (the NTP time) and the time of day it has NOW (the NTP time plus the offset of the last read of the inverter clock), a sync is REFUSED when a Grid charge slot is live after it and was not live before it.
  A sync that changes no Grid slot state, or that only stops a running Grid slot, stays allowed. No constant is added to the gate or changed; nothing is gated on import headroom: the manual sync is REFUSED, not admitted.
- **Fail closed**: an untrusted slot table (a stale poll cache, no trusted clock, a slot time that is not an HHMM, a minute or second out of range) refuses (`SH_TABLE_UNKNOWN`); when a Grid slot would be live after the sync and the inverter clock was
  not read within `kReadingFreshMs` (90 s), or its offset is not a clock reading (beyond 12 hours), the sync is refused too (`SH_CLOCK_UNKNOWN`). When no Grid slot is live after the sync, or register 232 bit 0 is off, nothing can start and
  the sync is allowed whatever the inverter clock reads. The leases, an owed stop and the latch keep their own refusal (`r1_sync_blocked`, N8), asked first.
- **Where it is asked**: the LAST term of the button's admission (once per press), and the dispatch condition of the 1 s tick for a queued RETRY of a MANUAL correction (`correction_is_manual`): a retry that the guard now refuses is
  cancelled with the owner text. The AUTOMATIC corrector is not changed (it corrects towards true time, the same class as the inverter's own schedule; a recorded residual path) and never asks the guard.
- **The inverter clock reading**: the RTC read lambda reports every valid read to the runtime (`r1_note_inverter_clock(rt, millis(), difference, offset)`, difference = inverter minus NTP time of day, seconds, offset = the dongle's UTC offset of that moment: round 7, FW7-04: a DST step drops the view for the rest of the 90 s) and withdraws the previous one at the start of
  each read (`r1_note_inverter_clock_invalid`): no new global, the record lives in the runtime (`inv_clock_have`, `inv_clock_ms`, `inv_clock_diff_s`, `inv_clock_off_s`).
- **What the owner sees**: `Last Correction Result` (the existing text, prefix "Manual sync REFUSED - ") says why, that nothing was written and what to do; ONE event line (`k=SYNC;r=GRID_SLOT_WOULD_RUN|INVERTER_CLOCK_UNKNOWN|SLOT_TABLE_UNKNOWN;x=REFUSED`,
  with the offset and the slots in the detail) is in `ECCO Last Event`; no lock is taken, no failure counted, no cooldown armed. No new reason code (the contract's table is unchanged), entity, global, script, interval or Modbus operation.
- **HA-ISO-12** (the refusal text of a TOU apply under the latch) was already closed by round 2 (the six slot scripts and the register 244 apply carry their own owner text); round 3 pins it (`test_fixfw3_behaviour.py` [6]).

## Wired in round 4 (FW4): the independent verification of the firmware and recovery fixes (15 Dec 2026)

Four independent reviewers examined the round 2 and round 3 firmware on 419a49e and reproduced defects with host probes; round 4 reproduces each claim first (a test of the lane that fails on 534374d) and then fixes it.
Constants are untouched: the 11,000 W ceiling, the 500 W margin, the 1,000 W Free Power floor, the 300 s margins, the 90 s and 20 s freshness bounds.

- **FW4-01 a later F4 in HOLD no longer leaves a verified result standing** (`ecco_urm.h` `urm_step`, UST_P_F4): an F4 run in a terminal HOLD (a reboot, a breach caught by the post-raise watch, a second owner stop) that CLEARED a Grid bit sends the machine to ONE fresh
  classifying read (the R4 classification of a protect-only episode), so APPLIED_VERIFIED or ALREADY_AT_PROFILE becomes PROTECTED_ONLY_BLOCKED_RAISE (or what the live words say) and RESTORE_PROFILE stays the way back. A run that cleared nothing changes nothing.
  The readiness (`r1_readiness_text`) now needs the live match against the saved profile (the poll cache) whatever the verdict of the record says, and after such an F4 run the match is believed only from the second poll that completed after it (`R1Facts.poll_seq`).
- **FW4-02 the battery discharge is counted by every step that starts or resumes charging** (`raise_counts_discharge` in `ecco_safe_release.h`: a re-tick of a source, a target raise of a Grid slot, a raise of a discharge floor): the gate adds the fresh measured battery discharge
  (`R1Facts.batt_discharge_w`, register 190 output power above zero, at most 20 s old) to the estimate; a missing, NaN or stale reading HOLDS the step (`R_RAISE_CT_UNTRUSTED`; a START says `R_START_CT_UNTRUSTED`). The Free Power START counts it too. Stopping and lowering are never asked.
  The URM's own gate takes both from `UrmEnv.batt_ok` and `batt_discharge_w` (the facts through `r1_env`). The Gentle START is unchanged (decision D8: it writes nothing; the lease only lowers register 230).
- **FW4-03 the editor guard judges every state of the write order** (`r1_editor_plan_chain`): register 232, then the times (slots 1..5 start and end in one write; slot 6 its start 255, then its end 250), the power, the target, the source word last. The worst state is gated; an allowed raise starts the 10 minute
  watch BEFORE the first write (`r1_editor_commit` is the first action of the apply). Bit 7 of `rt.editor_reason` says that a STEP was refused (the owner text then says "a step of this apply"). The YAML order is pinned by `test_fixfw4_behaviour.py` [3].
- **FW4-04 / FW4-05 Free Power sizing**: the overlay adds the LARGER of the slot power and the AC draw of the commanded current (at 48 .. 51.2 V the current alone is 8,300 .. 8,900 W AC); a REDUCED grant also keeps `kFpReduceAllowanceW` = 1,000 W above the 500 W margin, so a house load rise of about 1.5 kW does not end the session with an emergency F4 and the latch.
- **FW4-06 the watch is an obligation for the CT rules and the protection response**: an active post-raise watch counts as an open charge for FROZEN and for the FW-074 response; a watch whose data went untrusted is held open (`watch_blind`) and restarts for a full 10 minutes when the data is back; the FROZEN rule applies to EVERY raise admission (gate, START, URM environment), with or without a lease.
- **FW4-07 the safety census** (`ecco_safety_census`) reads the R1 runtime: `r1_census_is_busy` (an F4 run or an R1 bus operation: never overridable) and `r1_census_is_owed` (the recovery latch or an open record, an owed planned stop, a record not stored yet, an END AND KEEP request waiting for F4: overridable, Safe To Flash off).
- **FW4-08** a DURABLE_LOST latch alone (`r1_durable_lost_only`) no longer refuses the Save that clears it. **FW4-09** the boot fills the profile facts from the V2 cache before `r1_boot`. **FW4-12** no stale `resuming` flag after a run or at an owner restore.
- **FW4-10 one slot model** (`r1_slot_view`, `r1_slot_model_mask`): both sides of the 300 s margin, the union with the inverter-clock view (`inv_view_ok`, `inv_view_diff_s`), six equal start times cover nothing (every slot live), used by the editor, the register 244 guard and the Free Power and Dump restores (`r1_grid_slot_running`); the cached register 230 is believed only two polls after any ECCO write.
- **FW4-11** a mode change on a live slot is refused (`kEditorModeChange`; the six apply scripts pass the staged mode bits). **FW4-13** a protective step-down of register 230 with no lease that owns it sets `unowned_floor`: the Save is refused until the believed poll cache shows the register above the floor again.

## The inverter link flag (FW-075; chain entry `lnk1`, `registry/tests/_lnk1_scope.py`)

`ecco_inverter_link_ok` is display and alerting only: no start check, F4, URM, gate, protection tick or start inhibit reads `link_have` or `inverter_link_ok` (the wiring suite pins that the only readers are the
publication and its own declarations). It means what the contract says: ON iff a Modbus answer arrived within 30 s.

- The R1 pump issues no bus operation at idle (`idle_watch_enabled` is never set), and during a healthy Gentle lease the legacy writer, not the pump, is on the bus. So the pump's own successes cannot be the only
  source of answers: the success of the legacy telemetry read (registers 150..196, every 10 s) calls `ecco_r1::r1_legacy_modbus_ok(ecco_r1::r1_rt(), millis())`, three tries inside the 30 s window. The configuration
  read runs every 60 s, longer than the window, and is deliberately not counted.
- `r1_io_result` counts an operation as an answer only when it really went over the bus (`r1_purpose_is_modbus`: the F4, URM, step-down, full-read and baseline re-tick reads and writes). The durable commits
  (`IP_COMMIT`, `IP_COMMIT_SMALL`) are flash writes with no Modbus traffic and `IP_TERMINATE` ends automations in place: none of them is an answer.
- No new entity, no new bus traffic, the window, the alert YAML and the cards are unchanged. While an RTC correction or a legacy write owns the bus for more than 30 s, the telemetry poll is skipped by its own
  guards and the flag can read OFF for that time although the bus is busy (a known limit of counting only the telemetry poll; reading the RTC answers would close it).

## The incoming supply limit in amps (chain entry `sup1`, `registry/tests/_sup1_scope.py`)

The 11 kW import limit is no longer a compile-time constant. The owner's supply (63 A today, 100 A planned) is ONE persisted setting in amps on the dongle, so the upgrade needs no new firmware. Full description: `docs/dev/gentle-charge-import-limit.md`.

- **Pure functions** (`firmware/include/ecco_r1_contract.h`, mirror `registry/ecco_r1_contract.py`): `supply_cap_w(amps) = floor((amps x 216 - 2000) / 1000) x 1000 W` (63 A = 11,000 W, 100 A = 19,000 W), `supply_limit_check`, `supply_limit_defect`, `live_cap_w`, `bounded_cap_w`, `ceiling_in_force_w`, `ceiling_fact_w`, `supply_limit_decide`; `kImportCeilingMaxW` is now the compile-time hard ENVELOPE (19,000 W), `kImportCeilingDefaultW` stays 11,000 W; `static_assert`s pin 63 A to 11,000 W, 100 A to 19,000 W, the envelope plus the margin inside 100 A x 216 V and the lowest setting at or above the 3,000 W plan minimum. The contract string stays `ecco-r1/1.0`.
- **Glue** (firmware YAML, the only chain-pinned edit): the persisted global `supply_limit_a` with its integrity value `supply_limit_check` (written last, the Dump limits pattern), RAM globals `supply_cap_w`, `supply_limit_valid`, `supply_limit_arm_ms`; the validator at the top of `r1_boot`; four entities (FW-100 number `Supply Limit`, FW-101 switch `Supply Limit Write Enable`, FW-102 text sensor `Supply Limit Status`, FW-103 sensor `Supply Import Cap W`); the 60 s arm expiry in the existing 5 s interval; the live cap at the lease latch of the 1 s tick facts, at the boot restore, at the plan ingest (refused above the cap, never clamped) and at the START latch.
- **Layering.** The 11,000 W limit at 63 A does not rest on the YAML `min()` alone: `plan_check` takes `supply_cap_w` in its input, the sidecar (`r1_lease_want`, `lease_restore_ceiling`) takes `cap_w`, and the gates are fed `ceiling_in_force_w` / `ceiling_fact_w`. The F4 stop, `ecco_urm.h`, `ecco_safe_release.h` and the recovery manager logic are byte-identical. `ecco_urm_records.h` is textually unchanged but its domain check of a recorded ceiling reads `kImportCeilingMaxW` and so widens to the envelope; the live cap bounds what is written. The recovery gate reads the ceiling HELD by the record, so `ecco_r1_runtime.h` lowers it to the ceiling in force before every gate evaluation (`r1_env_live`, `r1_bound_record_ceiling`) and at boot before the record reaches the machine (see the import limit note).
- **Not wired by this change:** no Home Assistant package (at 63 A nothing in Home Assistant changes; the follow-up at the upgrade is a separate change) and the optional live-match hold.
- **The upgrade path now is:** one setting (`Supply Limit Write Enable`, then `Supply Limit`), a supervised test at the new value, then the Home Assistant follow-up. No firmware flash.

## The fw25 firmware candidate: its declared scope delta (chain entry `fw25`, parent `rmp26c`, in `registry/tests/_scope_chain.py`; pinned by `registry/tests/test_fw25_scope_delta.py`)

The candidate (the Dump loop silent after the recovery latch, DUMP-7; the planned stop at a lowered night target, D7; the bounded re-raise after a forced decrease, RR1) changes the firmware YAML and `firmware/include/ecco_r1_runtime.h` only.
Its chain entry covers the whole range of the lane, from the merge of pull request 94 to the final firmware text: the eight commits of the lane, the three residual commits (FW-R10, FW-R11 and FW-R12: eleven up to there) and every later commit that edits the firmware YAML or `ecco_r1_runtime.h` (the minors of the independent review of pull request 96). The entry names that range and never copies a count from an older note (an earlier text of this section counted eight commits in all: that was true only before the residual commits).
The delta it declares is exactly this (a text suite fails when a text drifts from it; the earlier hand count of seven fields missed `target_stop_noted`, review FW-R11):
- EIGHT RAM-only runtime fields in `R1Runtime` (none saved, none published): `target_stop_noted`, `target_wait_have`, `target_wait_start_ms`, `target_wait_plan`, `target_hold_ticks`, `target_applies_have`, `target_applies_ms`, `target_applies_plan`.
- TWO RAM-only globals in the firmware YAML (`restore_value: no`): `gentle_rr_ok_ticks`, `gentle_rr_step_a`.
- EIGHT new constants in the header: `kTargetStopWaitS` (60), `kTargetAppliesMemoryMs` (90000), `kTargetHoldMaxTicks` (16), `kReraiseStableTicks` (20), `kReraiseMarginW` (1000), `kReraiseStepA` (20), `kReraiseSettleS` (90) and `kReraiseSlewA` (40, equal to the ordinary slew of the Gentle executor).
- Not in the delta: a Modbus read or write, an operation path, an include, an entity, a setting or a substitution. The one new event line is `F4`, `TARGET_REACHED`, `NOT_VERIFIED`, written once per lease; it carries no data.

## Extending the firmware wiring (the chain rule)

The firmware YAML is chain-pinned. Every edit is an exact `(before, after)` pair in `_r1fw1_scope.EDITS`; `pre_r1fw1_firmware` undoes them byte for byte. To add an edit: append a pair (an
insertion before a unique anchor), apply it, recompute `NEW_FW_SHA`, the entry's `deltas` (`_scope_chain.measure` shows them, `includes` counts), `banned_fw_added` and the fingerprint (`_pex.sealed`), and run
`test_scope_chain.py`, `test_pex_transition.py`, `test_write_surface_invariants.py` and `test_r1_firmware_wiring.py`. Every new `.py` scope module must be `git add`ed before the pex suite runs (it lists tracked files).
NEVER hand a Gentle reason code of 89 or more to `gentle_charge_note`: the lease record's decoder rejects codes above `kReasonMax` (88) and the lease would become unreadable after a reboot; R1 texts go in the detail.
