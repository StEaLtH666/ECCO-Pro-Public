# Solar Intelligence as a coordinated input: what was built (25 Dec 2026)

Status: built and tested offline. Nothing here is installed, flashed or switched on. Every automatic behaviour defaults OFF and stays off until a
supervised proof and the owner say otherwise. The intelligence still never arms, starts, ends or changes anything: it writes numbers to read.

## In plain English

ECCO now has the pieces to treat tomorrow's sun as one coordinated input instead of a separate advice screen:

1. **A notebook for the evidence.** Every forecast can be stored exactly as it was issued, hour by hour, for both sources, with a 5-minute solar
   record beside it, and every evening a note of what a solar-surplus Dump would have done, graded the next day. A log of winter "no" answers proves
   restraint only, so the grade also asks whether sun that really was wasted was spotted.
2. **A strict test of trust.** "HIGH" from today's forecast only means there is plenty of data. The new test needs nine things to be true (enough days of
   the same leaf season, the cautious bound holding, a small and unbiased error, better than "same as lately", a recent forecast with two agreeing
   sources, no change in tree shade, enough days when solar was not held back, no wrong "go", and an honest house-use forecast). One missing item means
   NOT HIGH. It cannot be earned before about mid-July 2027.
3. **A surplus model.** It answers: if a little battery energy were sold early in the morning, would the sun refill the space that would otherwise be
   wasted, and would that earn money without buying anything back? At a flat export price the honest answer is almost always "no, keep the energy".
4. **Two stocks of energy.** The battery's energy is kept as "from the sun" and "bought or unknown". Only the sun stock may ever be sold.
5. **A stricter night-charge advice (off).** When switched on it credits tomorrow's sun only at HIGH, counts the morning before the sun is useful, and
   adds the use until the charge window ends. It can only raise the charge, never lower it.
6. **Tariff facts for automation** (a Home Assistant package, read-only): today's and tomorrow's export prices, how old they are, whether the tariff
   code is the one the owner accepted, a worth-it verdict that never counts a purchase at the cheap rate, and the free-session source.
7. **One energy plan record** for tonight and tomorrow (target, the level the morning needs, expected genuine surplus, headroom wanted, confidence,
   reasons, data age) published by a read-only package, so Gentle Charging, the dashboards and the later arranger read ONE plan.

What is NOT done: no live read (the export setting, the monthly totals, whether the account shows free sessions), no wiring into the running integration,
no Gentle target branch (work item D9 belongs to another lane), no arranger, no change to any slot, profile or limit.

## Files

| Piece | File | Default |
|---|---|---|
| Would-have-dumped record and grade (D13) | `intelligence/would_dump.py`, `intelligence/solar_record.py` (table `would_dump_log`) | not called |
| Forecasts as issued and 5-minute record (D2) | `intelligence/solar_record.py`, `runtime/store.py` (`record_forecast_issue`, `record_solar_sample`, own file `solar_record.sqlite3`) | not called |
| Surplus and net-benefit model (D3) | `intelligence/surplus.py` | not called |
| Strict HIGH test (D4) | `intelligence/solar_trust.py` | not called |
| Sun pool and bought pool (D6) | `intelligence/solar_pool.py` | not called |
| Strict night advice (D8) | `intelligence/charge_target.py` (options), `intelligence/shadow_cycle.py` (`STRICT_NIGHT_ADVICE_DEFAULT`, `STRICT_TRUST_PROVIDER`) | OFF |
| Tariff for automation (A4) | `home-assistant/packages/ecco_auto_value.yaml` | needs an install go |
| Free-session source and plan (A12) | `intelligence/tariff.py` (helpers), `intelligence/free_session.py`, sensor in `ecco_auto_value.yaml` | not called |
| The one energy plan (coordination) | `intelligence/night_plan.py`, `shadow_cycle.run_cycle_with_plan`, `runtime/plan_link.py`, `home-assistant/packages/ecco_night_plan.yaml` | not wired |

## The rules that are fixed in the code

* Reserve is a hard floor; the permitted export capacity is the owner's customisable setting, read live, never a built-in number (an unset figure is
  "no run"; solar export switched off is its own blocker, because an off switch would make every spare kWh look wasted).
* Energy bought at night is never sold: the model never reads an import price, the sun pool is the most that may be sold, and a night with unknown or
  more than 1 kWh bought means no run.
* The stop level covers the LARGEST running shortfall until the next cheap window (not just the use until the sun is due), and the same function gives
  the morning level of the night plan, so a Dump can never sell below the level the night plan wants.
* A sale the sun does not refill always fails (the day is simulated with and without it; the battery must end within 0.2 kWh of the no-Dump level, any
  shortfall is valued at the day price).
* Anything unknown means keep the energy: a missing, old, unreadable or contradictory input gives "no run" or REFILL_FULL (the slot's own target).
* A plan is never above the slot's own target, and it is only below it when the sun is HIGH, the data is fresh and a genuine surplus is expected.
* Free Power is triggered only by a confirmed free session (or a price at or below zero for the whole run); a cancelled, moved or unreadable session
  ends a running run (after a short grace for a briefly unreadable list), and a readable supply ceiling of 0 means no ceiling is known.

## Corrections made after the independent review (25 Dec evening)

An independent reviewer found weaknesses in the first build. They are fixed, each with a test that fails if the fix is undone. In plain English:

* **The plan can now actually be proposed.** The surplus was worked out from a battery level that had already made room, so on a sunny day it read zero
  and the plan always said "charge full". It is now worked out from the slot's own target (what tonight charges to with no plan), and the room made
  is the share of the surplus that charging fills, not a sixth too much. A plan below the slot target still never goes under any floor.
* **The night target comes from the right slot.** The plan reads the target of the slot or slots that cover the charge window (they must agree, and the
  table must be fresh), not the "current target" reading, which follows whichever slot is active at that moment.
* **HIGH needs recent evidence.** The "better than same-as-lately" test must rest on days inside the last 21 days, the house-use test on days inside the
  last 45 days; go decisions that were never graded count against it (at most one in ten may be missing); a day with no sun against a forecast of some
  sun counts as a very large error; and a wrong go blocks HIGH for the whole 365-day window (the old text said 30 days, which was never true).
* **Unknown stays unknown.** The share of daylight with solar held back is only given when at least 90 percent of the daylight buckets carry the signal;
  one known bucket among 144 no longer reads as "nothing was held back". A forecast that starts or ends part-way through the sun is stored hour by hour
  but gets no day total. An unreadable "use until the window ends" now credits no sun (it used to be left out, which made the target lower).
* **Dates are held to the schema.** An energy plan record is valid for one slot cycle after its own time and no longer; the read-only package refuses
  any other span. A price event dated more than two minutes in the future makes the price age unavailable, so the verdict holds.
* **Better tests.** A sunny summer evening now runs through the whole cycle, with the exact strict figures pinned; the surplus tests use middle values
  that differ from the planning and cautious ones; the refill rule and the shortfall price are each tested alone; replays now include one that makes a
  wrong go and one that reaches HIGH and then runs.

## To switch things on later (each needs its own owner decision and a supervised proof)

1. Wire `PlanCapture` and the source entity (see `runtime/plan_link.py`), install `ecco_night_plan.yaml`: read-only.
2. Set `STRICT_TRUST_PROVIDER` once stored forecasts and graded days exist, then `STRICT_NIGHT_ADVICE_DEFAULT = True`.
3. Feed the notebook (hourly forecast mapping in the site file, the 5-minute record, a real held-back signal) and call the would-dump log each evening.
4. Only after the log has graded evenings, and the owner decides, any step towards arming. Nothing in this lane can arm anything (rule A10-P).
