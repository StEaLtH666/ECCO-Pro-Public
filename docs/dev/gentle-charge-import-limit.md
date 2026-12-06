# Gentle Charge: the enforced import limit and its upgrade path

Applies to the dongle executor `gentle_charge` (register 230 only; `firmware/include/ecco_gentle_charge.h`). Never armed by this change; no live write is authorised by it.

## What is enforced today

- **11 kW** (`kImportCeilingMaxW`) is the enforced grid-import limit for initial commissioning. It is temporary, not the target.
- A plan's import ceiling above it is **refused** (never clamped); a plan that carries none gets the 11 kW default (`kImportCeilingDefaultW`).
- The limit is judged on the dongle every 15 s, from dongle-local data only (the grid CT power and the external CT current of the same 10 s Modbus read): the 30 s mean above the ceiling, or the latest sample above it by more than 500 W, is a breach and is answered at the first detecting tick by a decrease of register 230 sized to the excess (the last of the three permitted forced decreases goes straight to the floor), never below the protective floor (the dongle's own 120 A default, raised only by the dongle's own staged minimum current, never by the plan), never an increase; once the forced budget is spent every raise request is refused. At the floor, with the forced budget spent, with a failed protective write or with a stale CT the situation is a standing condition (sensor, reason code, status text) instead of silence.
- The restore of an automatic end (target reached, plan lost and the like) judges the larger of the 30 s mean and the LATEST sample (the same amps form included): a sudden import step on the tick of the end holds the lowered value (and the protective answer keeps working in the hold) instead of restoring into the step on a lagging mean. The owner's END is never gated.

## Why 11 kW and how it ties to the supply

The owner's supply is a 63 A single phase. Its capacity at the lowest plausible voltage is `kSupplyFuseA x kSupplyMinVoltageV = 63 x 216 = 13,608 W`. The enforced limit plus the stated margin must stay inside it, and the header says so as a compile-time rule:

    kImportCeilingMaxW + kSupplyMarginW <= kSupplyFuseA * kSupplyMinVoltageV      (11,000 + 2,000 <= 13,608)

## The upgrade path (one reviewed change of named constants)

To move towards the verified capacity (for example 15 kW) change ONLY these constants, in the header and in its Python mirror `registry/gentle_charge_model.py`, then re-pin the vectors (`registry/tests/_gentle_charge_vectors.py`) and the digest in `registry/tests/test_gentle_charge_core.py`:

1. `kSupplyMinVoltageV` (216 V today): raise it only on measured evidence of the grid voltage at the site (a statutory 230 V minus 6 % is 216 V; 240 V is the static upper bound).
2. `kSupplyMarginW` (2,000 W today): lower it only with a stated reason; the static_assert fails the build if the margin is gone.
3. `kImportCeilingMaxW` (and `kImportCeilingDefaultW` if the default should follow).

15 kW needs about 63 A x 240 V = 15,120 W of capacity, so it is reachable only with a verified voltage of about 240 V and a small margin; the static_assert refuses any combination the supply cannot carry.

## Owed before the limit is relied on

- DONE 3 Dec 2026 (read-only live check, nothing written): the external CT current frames of this single-phase site are on L1 with import positive, and they under-read the CT power channel by about 8 to 16 percent. So the amps form is NOT treated as a calibrated or independently validated current limit: the estimate used is max(CT power, current x lowest plausible voltage), the CT power channel stays the authority, and the amps form can only ADD protection (a missing, negative, implausible or lower current changes nothing). A clamp-meter reading on the incoming tail during a night's charge would settle which channel is truthful and is wanted before any raise above 11 kW (not before the 11 kW commissioning).
- The electrical verification of the 63 A supply and the grid voltage range at the site (owner).

## Phase 3a (offline only): the full 5 to 185 A range and the genuine suspend

Owner directive of 6 Dec 2026. Nothing here is installed, armed or hardware-proven; the live minimum stays 120 A until the owner lowers it on the dongle.

- **Range.** The code accepts 5 to 185 A in 5 A steps (`kHardFloorA` 5; the dongle number Gentle Charge Minimum Current takes 5 to 185, default and restored value 120). The protective floor is that staged minimum (0 = 120 A, never below 5 A); the plan floor still limits ordinary requests only. The slew (40 A) limits increases only. A commanded current under 20 A is a trickle that stays under 300 W, so "charging over" is never judged there and never while a stop is pending, in force or being resumed (`charging_over_now`).
- **When a stop is taken.** Only inside a Gentle lease (ACTIVE or HOLDING), with the CT fresh, the clock trusted and the bus free, when the protective answer is already at the floor (or its forced budget is spent) and the import is still above the ceiling for two ticks. At most 3 stop cycles per lease. Register 230 is never written to 0 and nothing assumes that 0 stops the charger.
- **Which slot.** The dongle reads registers 250 to 279 fresh and identifies the running slot itself: its window holds now on the trusted clock with a 2 minute margin, its source word is exactly 1, and it is the only such slot (`pick_running_slot`). Otherwise nothing is written (state AT_MINIMUM_NOT_SUSPENDED, the lease holds the floor, the next try waits 300 s).
- **The write.** `gentle_charge_stop_source` makes six literal one-word writes (registers 274 to 279, 0 = none, 1 = grid), taken with the Gentle and the shared write ownership flags held and after the other writers' flags were found clear. The 8-byte stop record (tag `ecco_gentle_stop_v1`: PENDING, then STOPPED) is committed durably BEFORE the write; a reread follows it.
- **Verified or written back.** SUSPENDED is claimed only after 3 consecutive ticks within 90 s that show the charge off on two legs: battery charge power at most 300 W and a grid import drop of at least max(100 W, half the charger's draw at the interrupted current). House load is not used. Otherwise the source is written back (exact re-tick) and the state stays AT_MINIMUM_NOT_SUSPENDED (the next stop waits 300 s).
- **Resume.** Automatic only while SUSPENDED in a healthy lease with fresh CT and time, the forced budget not spent, 300 s since the stop write and 3 ticks of headroom (import plus the charger at the current in force plus the margin within the ceiling). The state reads RESUMING until the charge exceeds 300 W (or 90 s). A second breach stops again and counts toward the 3 cycles; after the third the suspension is kept until slot end or the owner's END.
- **Every end restores the source first.** The owner's END, an automatic end, slot end + 10 minutes and a boot all re-tick the source word (exact: 0 to 1, reread) and only then restore register 230. The restore's import test assumes the charger OFF while a stop is pending or in force. The owner's END is never gated. A source word that is neither 0 nor 1 is never written over (the record is cleared and STOP_FOREIGN is raised). A stop never outlives the lease: at boot a record with word 0 is re-ticked, with word 1 cleared, anything else cleared with no write; a record that cannot be loaded blocks every new stop. START and Accept Current State refuse while a record is owed.
- **Surfaces.** New text sensor `ecco_gentle_stop_state` (`sensor.ecco_clock_dongle_ecco_gentle_stop_state`): exactly NONE, SUSPENDED, AT_MINIMUM_NOT_SUSPENDED or RESUMING. New reason codes 33 to 39, 51 and 52 (`R_STOP_*`). No new helper or Home Assistant entity.
- **Limits, stated plainly.** The verification relies on dongle-local measurements only; with daytime PV charging the battery the charge leg fails and a stop is judged unverified and written back (conservative). An owner untick that writes 0 while the dongle already holds 0 is indistinguishable from the dongle's own stop. Stop cycles are RAM only (a reboot clears the count, but a reboot also re-ticks the source first). The slot window uses the dongle's clock against the inverter's own, with the 2 minute margin. In the firmware `script.execute` is asynchronous, so the register 230 restore follows the source re-tick on the next 15 s tick (the offline simulator completes both in one call).
- **Tests.** Core: `registry/tests/test_gentle_charge_core.py` (vectors, golden values, mutants). Executor: `registry/tests/test_gentle_charge_executor.py` (the real firmware text in a simulator: stop verified, not verified, refusals, foreign and owner changes, resume and three cycles, trickle, restore with the charger off, orphans and boot, power-cut sweep, firmware mutants). Chain and record: entry `gcs1` (`registry/tests/_gcs1_scope.py`).
