# Gentle night planner: the current (amps) adapter

`planGentleNightAmps(input)` (`src/gentleAmps.ts`) turns the night planner's power setpoint into the value of the inverter's **grid charge current,
register 230, in amps**. It is a thin adapter over `planGentleNight`: pure data in, data out, no I/O, no clock, no state between calls, and it never throws
(unreadable input gives `INPUT_INVALID`). It applies and sends **nothing** (`actuationSupported` is `false`, label `model, not a command`), and it is **not
exported by `src/index.ts`** (the Energy Actions card bundle is pinned; a test pins that the index does not mention it). Offline and unreleased.

## The plant, and where its numbers come from

With the slot powers high, the battery-side charge current is `min(gain x reg230, plateau)`; power is that current times the battery voltage.
Measured once, on one installation (1 Dec 2026): register 230 at 185 A gave a power-limited charge of about 157 to 158 A (about 8.5 kW at about 54.5 V), so 185
is a ceiling that does not bind; register 230 at 120 A settled at 114.4 A, a gain of about 0.95; the current settled within about 90 s of a change. These are
**device characteristics from one site, kept as PROVISIONAL defaults**, not constants of nature. The taper near full is not modelled here: the night planner's
own plateau-knee-tail model decides it (one taper model only). Voltage is taken at its latest reading for the whole horizon.

| Parameter | Default | Kind | Note |
|---|---|---|---|
| `floorA` | **120 A** | OWNER_SET | lowest recommended value; configurable 60 to 185 in steps of 5, anything else is refused |
| `stepA` | 5 A | PROVISIONAL | every recommendation is a multiple of it |
| `maxOrdinaryChanges` / `dwellMin` | 8 / 10 min | PROVISIONAL | the start and a forced decrease are free of the budget |
| `slewA` | 40 A | PROVISIONAL | the executor's slew limit; a larger jump is recommended as a step of this size (`SLEWED`) |
| `gain`, `plateauA` | 0.95, 157 A | MEASURED (one site) | see above |
| `importCeilingW` | 11000 W | PROVISIONAL | the grid import limit, a **configurable setting** (`null` = no cap, and the plan says so); needs a fresh demand. 11 kW is a provisional figure for commissioning; it is meant to rise toward the capacity of the supply (a 63 A single-phase supply) after proper electrical verification |
| `chargerEfficiency` | 0.93 | PROVISIONAL | charger AC to battery DC efficiency of the import model, configurable 0.80 to 0.99 (else `PARAMS_INVALID`). Measured at one site: 0.944 at a 114 A charge and 0.954 at the 157 A plateau (about 8985 W AC for 8.57 kW DC); 0.93 keeps a margin of 1 to 2 percent. It is also handed to the planner as its own conversion efficiency, so the planner's cap and the headroom agree |
| `IMPORT_SIZING_VOLTAGE_V` | 56 V | PROVISIONAL | the import is sized at the higher of the reading and this (the charge voltage rises 1.5 to 3 V while charging). An assumption, not a bound: the sizing assumes the charge voltage stays at or below 56 V (a pack of this class can reach about 57.6 V at the very top of charge, a few watts more import); the executor's own import step-down covers that |
| `bufferMin` / `holdMarginMin` | 60 / 10 min | OWNER_SET | the planner's buffer is at least the hold margin |
| `maxReg210AgeMin`, `maxVoltageAgeMin` | 15 min | PROVISIONAL | older readings are stale |
| `settleSeconds` | 90 s | MEASURED | documented only, not used by the code |

**Nothing below 120 A is measured.** The default floor for the first live commissioning is therefore 120 A; 60 A is only the lowest value the floor may be
configured to. Lower currents need their own validation before the default floor is lowered.

## Safety invariants (each has tests, and hand-made mutants that break each one)

- Every recommended value is a multiple of the step, at least the floor, and at most `min(register 230 at lease start, register 210 read fresh)` (rounded down to
  the step). Register 210 is never modified. **No recommended value is modelled above the grid import limit**: the headroom is worked out in amps on its own, with the
  planner's formula (limit minus the demand peak plus its 20 % margin, times the charger efficiency 0.93), at the sizing voltage, rounded down, whichever limit binds the
  planner (its 8000 W bound can bind first). Ceilings at the defaults (56 V sizing, gain 0.95): 185 A at 0 W of demand (the register limit binds; the headroom is 192 A), 170 A
  at 1000 W, 150 A at 1890 W, 130 A at 2900 W; with the planner's earlier fixed 0.85 they were 175, 155, 135 and 120 A. The ceiling is the smallest of the three. A ceiling below the floor gives no recommendation, and `STOP_RECOMMENDED` when a value is in force.
- Amps are rounded **up** to the step, so the plan never under-delivers. If the clamp to the ceiling or the slew limit delivers less than the planner asked, the plan is AT_RISK.
- The target is never lowered. **Hold-reaches-target:** the recommendation must always satisfy this property, so that a bounded hold never misses the target silently: the
  recommended value, held for the rest of the window, reaches the target by the window end minus `holdMarginMin` (10 minutes), judged in the planner's pessimistic world
  (`holdReachesTarget`). Status `OK` implies it. Otherwise the status is `AT_RISK` and the value is one of three: the ceiling (the highest allowed value, when the target
  cannot be reached or the held value cannot be shown to reach it); the step toward the ceiling when the jump exceeds the slew limit (`SLEWED`, judged on holding that
  step); or, when a change is **held** (by the planner: dwell, budget or the knee; or by the adapter's own check of the dwell and the budget from `inForce`), the value in
  force, with `AT_RISK_CHANGE_HELD` and `holdReachesTarget: false`. A planner `KEEP` at its own ceiling is not a hold: the value goes to the ceiling.
- Fail closed, nothing guessed: a missing or stale register 210, voltage or SOC, an implausible voltage, a register 230 at lease start under the floor or above 185 A,
  an invalid parameter, a missing `lastWrittenA`, a missing or invalid `inForce` while a value is in force, and every planner refusal give no value and a code. A value
  that is not what the controller last wrote is `FOREIGN_CHANGE`; before the first write (`lastWrittenA` null) the register must still hold the original value.
- A register value above the ceiling is forced down to it (`FORCED_TO_CEILING`, output `forced`), also where the plateau hides it from the power model. It is free of the
  budget and the dwell and is **never slewed**: the ceiling outranks the slew limit.

## Interface

Input: the planner's own fields (target, buffer, window, clock day, elapsed minutes, drain bound, SOC and its age, previous SOC, capacities, household demand) plus
`reg230OriginalA`, `reg210A` and `reg210AgeMin`, `batteryVoltageV` and `batteryVoltageAgeMin` (all required and fresh), `reg230NowA` (null until the controller has
written), `lastWrittenA` (required; null = nothing written yet), `inForce` (`lastChangeAtMin`, `changesUsed`; required while a value is in force), and optional `gain`,
`plateauA`, `floorA`, `overrides`. Output: `register230A` (or null), `change` (START, KEEP, INCREASE, DECREASE, STOP, NONE), `ordinaryChange` (draws on the budget),
`forced`, `neededA`, `ceilingA` and `bindingLimit` (the register limits or the grid headroom), `holdReachesTarget`, `plannerStatus`, `plannerCodes`, `plannerReasons`,
`expectedFinish`, the full `planner` result, `codes` and `explanation` of the form `CODE: text`. Pure helpers `ampsToBatteryW` and `batteryWToRegisterA` return null
and a reason code for unknown, negative or non-numeric input.

## How it uses the planner

Setpoint = modelled battery-side watts of the register value (`setpointOvershoot` fixed at 1); path `UNCONSTRAINED` with the change budget and dwell as `params`; the
two register limits are named `BATTERY_DC` ceilings; the lowest setpoint is the floor's power. The planner's own checks stay intact. Its 8000 W setpoint bound stays: a
floor above about 8000 / (0.95 x V) amps (155 A at 54.5 V) is refused by it, and a night needing more power is AT_RISK at the ceiling. With the 120 A floor and the
provisional 11 kW import limit the household demand must stay under about 3.4 kW (3400 W is accepted, 3500 W refused), otherwise no value is recommended.

## The headline behaviour

The plan always recommends the best allowed rate, from the import headroom, the real SOC and the time left, and it adjusts that rate as they change. It does not refuse a night
because a conservative sizing assumption is in the way (the sizing is the measured charger efficiency with a small margin, and the import limit is a setting to be raised
once the supply is verified); it declares `AT_RISK` honestly when the allowed rate cannot meet the deadline. It gives no value only for inputs that are missing, stale or
invalid, or when a limit really is below the floor.

## What it does not do, and what the executor enforces

It does not write register 230, send anything, run in the dongle, restore the original value, count writes, or handle a lost plan or link: those belong to the separate
dongle executor, which calls it every re-plan tick (10 minutes) with fresh readings, writes only a value that differs from the one in force, reads the register back and
passes it as `reg230NowA` with `lastWrittenA` and the `inForce` record, stops on `FOREIGN_CHANGE` or `STOP_RECOMMENDED`, and restores `reg230OriginalA` itself. Any in-window
hold of the last value after a lost plan, and the restore after it, are the executor's job; this module only guarantees that a value it recommends can be held to the
end of the window (the property above). The executor's own limits (design section 2.3 point 3) are: a slew of at most 40 A per change, which **is modelled here**; and no
reduction in the last hour before the aim, no change in the taper (SOC within 2 points of the target), and at most 3 forced decreases a night, which are **enforced by
the executor only** (`forced` is there for its cap). The executor refuses a request outside its limits and never clamps it silently; a refused request leaves
`reg230NowA` unchanged, so the planner asks again at the next tick.

## Tests

`test/gentleAmps.test.ts`: conversions by hand, the fail-closed table, change rules, a regression test for each review finding, seeded sweeps of 4000 random nights (every
limit, the import model, the slew, the forced flag, the held cases), the hold property against the independent truth battery, closed loops with the register value in the
loop for 14 nights (three seeds each) at floor 60 A and, for the feasible ones, at the default floor, and the static pins. Run from this folder:
`node --test --test-concurrency=1 "test/gentleAmps.test.ts"`.
