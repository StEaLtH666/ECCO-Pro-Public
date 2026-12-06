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
