# Gentle Charge: the enforced import limit and its upgrade path

Applies to the dongle executor `gentle_charge` (register 230 only; `firmware/include/ecco_gentle_charge.h`). Never armed by this change; no live write is authorised by it.

## What is enforced today

- **11 kW** (`kImportCeilingMaxW`) is the enforced grid-import limit for initial commissioning. It is temporary, not the target.
- A plan's import ceiling above it is **refused** (never clamped); a plan that carries none gets the 11 kW default (`kImportCeilingDefaultW`).
- The limit is judged on the dongle every 15 s, from dongle-local data only (the grid CT power and the external CT current of the same 10 s Modbus read): the 30 s mean above the ceiling, or the latest sample above it by more than 500 W, is a breach and is answered at the first detecting tick by a decrease of register 230 sized to the excess, never below the floor, never an increase. At the floor, with the forced budget spent, with a failed protective write or with a stale CT the situation is a standing condition (sensor, reason code, status text) instead of silence.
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

- A read-only live check of the external CT current channel (which of the two frames is the import phase, its sign and its calibration) before the amps form is trusted; until then it can only ADD protection (a missing, negative or implausible current changes nothing).
- The electrical verification of the 63 A supply and the grid voltage range at the site (owner).
