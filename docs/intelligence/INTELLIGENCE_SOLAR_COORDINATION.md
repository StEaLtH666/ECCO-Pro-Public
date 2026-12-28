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
| Would-have-dumped record and grade (D13) | `intelligence/would_dump.py`, `intelligence/solar_record.py` (table `would_dump_log`) | called only by `runtime/solar_coord.py`, notebook switch OFF |
| Forecasts as issued and 5-minute record (D2) | `intelligence/solar_record.py`, `runtime/store.py` (`record_forecast_issue`, `record_solar_sample`, own file `solar_record.sqlite3`) | called only by `runtime/solar_coord.py`, notebook switch OFF |
| Surplus and net-benefit model (D3) | `intelligence/surplus.py` | not called |
| Strict HIGH test (D4) | `intelligence/solar_trust.py`, read-only provider `runtime/solar_coord.StoredTrust` | provider switch OFF |
| Sun pool and bought pool (D6) | `intelligence/solar_pool.py` | not called |
| Strict night advice (D8) | `intelligence/charge_target.py` (options), `intelligence/shadow_cycle.py` (`STRICT_NIGHT_ADVICE_DEFAULT`, `STRICT_TRUST_PROVIDER`) | OFF |
| Tariff for automation (A4) | `home-assistant/packages/ecco_auto_value.yaml` | needs an install go |
| Free-session source and plan (A12) | `intelligence/tariff.py` (helpers), `intelligence/free_session.py`, sensor in `ecco_auto_value.yaml` | not called |
| The one energy plan (coordination) | `intelligence/night_plan.py`, `shadow_cycle.run_cycle_with_plan`, `runtime/plan_link.py`, the source sensor in `sensor.py`, `home-assistant/packages/ecco_night_plan.yaml` | plan switch OFF; the package needs an install go |
| The wiring of all of it (round 3) | `runtime/solar_coord.py`, a few lines in `coordinator.py` and `sensor.py` | three switches, all OFF |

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
  but gets no day total. An unreadable "use until the window ends" (or morning gap) now credits no sun and advises the battery's top (it used to be left out, then the demand used whole, which could still be lower than a readable figure would have given).
* **Dates are held to the schema.** An energy plan record is valid for one slot cycle after its own time and no longer; the read-only package refuses
  any other span. A price event dated more than two minutes in the future makes the price age unavailable, so the verdict holds.
* **Better tests.** A sunny summer evening now runs through the whole cycle, with the exact strict figures pinned; the surplus tests use middle values
  that differ from the planning and cautious ones; the refill rule and the shortfall price are each tested alone; replays now include one that makes a
  wrong go and one that reaches HIGH and then runs.

## Round 3: two minor fixes and the wiring (26 Dec)

* **An unreadable figure can never lower the target.** In the strict night advice, a morning gap or a use-until-window-end that cannot be read now gives the
  battery's top (credit no sun, lift the floor to the maximum). Before, the demand was used whole, which gave 95 percent where a readable 3 kWh of use gave 100.
* **A flat, dull winter day is no longer a part day.** The "list was cut off" test (first or last hour more than 35 percent of the peak) now applies only to a day
  that is also short for its date: fewer hours of sun in the list than the hours of daylight at the site latitude (about 7 in late December, 16 in mid
  June). The dark zero rows at either end of a list are not counted as hours of sun (second pass, below). Fewer than 6 rows and a gap in the hours are
  still always partial; with no date at all the old strict reading stays.
* **The wiring (`runtime/solar_coord.py`), three switches, every one OFF.** `solar_feed.SOLAR_RECORD_ENABLED` turns on the notebook steps in the slot cycle (the
  5-minute sample every cycle, the forecasts as issued at the 21:30 and 06:00 slots, the would-have-dumped record at 21:30, its grade and the retention at
  06:00); `plan_link.PLAN_ENABLED_DEFAULT` makes the cycle build the one energy plan and shows it on the read-only sensor `sensor.ecco_energy_plan_record`;
  `solar_coord.STRICT_TRUST_ENABLED_DEFAULT` connects the strict HIGH test to the stored scored days (read only). With all three OFF nothing is called,
  no file or entity is made, and every published value is byte-identical (tests: the identity proof, and the kit suite scenario A against B).
* **The optional site-file block `solar_forecast_hourly`** names up to four forecast sources (entity, attribute, format `solcast_periods` or `wh_period`).
  Absent means disabled; a refused block is reported by field path only.
* **What is honestly still missing.** The strict test also needs a held-back signal (none exists), the owner's live export capacity and prices for the
  would-have-dumped model (so the evening record is INPUTS_ONLY today and is not graded), the actual measured day for the grade, and a weather and shade
  reading for the decision day. `solar_coord.Hooks` has one optional reader for each; until they are supplied the strict test cannot say HIGH and the plan
  stays REFILL_FULL. That is the safe answer, and the tests show the plan reaches PROPOSED only when every part is supplied (`test_ecco_night_plan_e2e.py`).

## Round 3, second pass: the independent review's findings (26 Dec)

Nothing here is switched on. Each point below was found by the independent reviewer and is now fixed, with a test that fails without the fix.

* **The strict test judges the right day.** It used to look at "now plus four hours", which in the daytime is today, while the plan and the night charge
  spend the sun of the day the charge window ends. At 15:00 with clear weather today and rain tomorrow it said HIGH and the plan was proposed on
  tomorrow's rain. The cycle now names the day (the local date of the charge window's end) and the test is asked about exactly that day. If the day cannot
  be named the test is not asked and says NOT HIGH.
* **A second forecast cannot vouch for an old first one.** The forecast's age is now the oldest of the sources, so one source that stopped updating five days
  ago keeps HIGH out, whatever the other says.
* **A forecast that stopped refreshing is never stored as new.** A source is stored only when its entity says when it was last refreshed (an optional
  `fetched_attribute` that the provider writes, else the entity's last_reported, else last_updated). That time is the stored issue time, not the slot time,
  and a missing, future or older-than-18-hours time is refused with the code STATE_STALE. Home Assistant resets these times when it restarts, so a
  provider's own time (`fetched_attribute`) is the stronger proof where the provider has one.
* **A cut forecast list is partial however many dark rows pad it.** A list that runs from noon to 23:00 is 12 rows long but holds only the afternoon.
  The dark zero rows at the ends no longer count as hours of sun, so lists cut at either end in December, March and June are partial, and a flat dull
  winter day still keeps its total.
* **A measured day really is measured.** The solar total counts only when the whole daylight of that date is recorded (90 percent, no hole longer than
  30 minutes); a day recorded only from 09:00 to 15:00 no longer counts. The house-use total needs 98 percent of the day with no hole longer than 15
  minutes, and each missing bucket is filled at the day's highest power, so a skipped evening peak can only make the day look dearer, never cheaper.
* **Only finished days are scored, and a new grade is seen at once.** The day still running is not listed; the stored result is rebuilt when the decision
  day, the local date or any grade changes (it used to wait until the next decision day).
* **A grade is tried again.** While the actual day is missing the grade stays empty and is tried the next morning; UNGRADED is written only on the last
  morning of the six-day look-back, so a wrong go whose reading arrives a day late is still found.
* **Two sources must be two entities, and two providers.** Two attributes of one entity are refused, because one provider always agrees with itself.
* **Honest texts.** The two module notes that still said "not wired" now say wired through `runtime/solar_coord.py` and switched off. The two failure
  counters nothing raised are gone (the coordinator already counts `coord_failures` and `coord_timeouts`).

Proposed values (engineering values, not owner values): the 18-hour limit on a source's own refresh time (the strict test's own age limit), a refresh time
up to 2 minutes ahead is a clock difference, solar 90 percent known with no hole over 30 minutes, house use 98 percent with no hole over 15 minutes, solar
noon about 12:00 UTC (the site is in Great Britain).

## Round 4: the three minor findings that were left open (26 Dec)

Nothing here is switched on either. With every switch off the outputs are the same as before (the identity proof was run again).

* **The plan shows the sun of the day it judges, also after midnight.** Between midnight and the end of the charge window the strict test rightly judges
  TODAY, but the plan record still showed tomorrow's cautious and middle sun beside that label, and the low-side ratio put on today's sun came from tomorrow's
  band. With a clear today and a dull tomorrow at 02:00 the plan showed 4.5 and 4.8 kWh as HIGH for a 45 kWh day. The strict advice and the plan record now
  use the band of the judged day (the day the charge window ends) for both the figures shown and the ratio; a judged day with no usable band gets no sun
  credit. The plan record keeps its key names (`tomorrow_p10_kwh`, `tomorrow_p50_kwh`): after midnight they hold today's figures. The envelope's own hourly
  view is unchanged, so the advice with the switches off is byte for byte what it was.
* **A forecast that only LOOKS fresh is now named in the trust output.** Without a `fetched_attribute`, the time Home Assistant last wrote an entity's state proves
  only that the entity was written, not that the provider fetched a new forecast: an integration that re-writes its state on a timer from cached data would
  look fresh for ever (not only for 18 hours after a restart). The code cannot tell the two apart, so it says so instead of hiding it: every verdict of the
  strict test carries a note (`FORECAST_FRESHNESS_WEAK`) that names the sources counting for the decision day which have no `fetched_attribute`, and the
  diagnostics list, for every source, whether its proof is `PROVIDER_FETCH_TIME` or `STATE_WRITE_TIME`. The note never changes the label. **Owner decision
  before the strict switch is turned on:** name a `fetched_attribute` for every source that counts towards HIGH (after a supervised look that the provider
  really writes its own fetch time there), or accept the weaker proof knowingly. Nothing has been checked against a real provider yet.

* **A forecast list that holds only dark hours is not a day of no sun.** A list from 16:00 to 23:00, or from 00:00 to 06:00, with every figure 0 used to
  count as a whole day and was given a day total of 0 kWh. Such a list is now partial and gets no day total. A list counts as a whole day of no sun only
  when its hours reach over the hours the sun can be up on that date (solar noon is read as anywhere between 12:00 and 13:00 local time, the stricter
  reading); a full 24-hour list of zeros is still whole. Without a date the longest day of the year is the measure. The only effect of a wrong "partial"
  is that no day total is stored for that day; the hourly figures are kept.

## Round 5: the weak-proof note now reaches the plan record (26 Dec, review finding P96SF-6)

Nothing here is switched on either, and with every switch off the outputs are the same as before (the identity proof was run again).

* **A plan that rests on a forecast that only looks fresh now looks different.** Round 4 put the `FORECAST_FRESHNESS_WEAK` note on every verdict of the strict test,
  but the cycle kept only the label and the first blocker, so the energy plan record could not show the weakness: a HIGH plan on weak proof read exactly like one on
  strong proof, and the weakness showed only in the diagnostics. Now the names of the sources that count for the decision day and rest on the state's write time only are
  carried into the plan record, in ONE new field of its solar part, `weak_freshness_sources` (a list of source names, at most eight, never an entity id or a value). The
  field is present only when there are such sources: a record without them has exactly the keys it always had, and the record is only built when the plan switch is on.
  It is shown and never a gate: the label, the status and every number are unchanged. The engine reads the names from the provider (`weak_sources`, set by the provider at
  each verdict), not by reading the note's text. **Owner decision before the strict switch is turned on (unchanged):** name a `fetched_attribute` for every source that
  counts towards HIGH, or accept the weaker proof knowingly; until then a HIGH plan shows the field.

## To switch things on later (each needs its own owner decision and a supervised proof)

1. Turn on `PLAN_ENABLED_DEFAULT` (the wiring exists, round 3) and install `ecco_night_plan.yaml`: read-only.
2. Turn on the strict test switch once stored forecasts and graded days exist, then `STRICT_NIGHT_ADVICE_DEFAULT = True`.
3. Turn on the notebook switch, add the `solar_forecast_hourly` block to the site file, and supply a real held-back signal and the owner's live settings through `solar_coord.Hooks`.
4. Only after the log has graded evenings, and the owner decides, any step towards arming. Nothing in this lane can arm anything (rule A10-P).
