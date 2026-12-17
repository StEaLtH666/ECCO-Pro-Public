# Shade learning (offline design and code)

Status: offline, read-only, SHADOW advice only. Code: `intelligence/shade.py` and `intelligence/tools/shade_report.py`; suites:
`intelligence/tests/test_intel_shade.py`, `test_intel_shade_hourly.py`, `test_intel_shade_report.py`, `test_intel_shade_validation.py`,
`test_intel_shade_review.py`, `test_intel_shade_season_redesign.py` (the redesigned season detectors, design set), `test_intel_shade_season_validation.py` (the same on a world they were
never tuned on) and the study `test_intel_shade_reachability.py` (synthetic data only). Nothing here reads Home Assistant or InfluxDB, and nothing here is wired into the engine yet.

Owner's problem (14 Nov 2026): morning shading is significant; ECCO should learn real generation patterns, not rely on sunrise
times or forecasts. Owner's bar for any automatic pre-solar export: genuinely excellent, high-confidence solar forecasts,
positive financial benefit, and protection of the emergency battery reserve.

## 1. What the learning needs

- **Per-array PV power** (PV1 and PV2 separately) at 1-5 minute resolution. The default export interval is 300 s
  (`ShadeConfig.interval_s`). A combined PV total cannot give a per-array atlas because the arrays face different ways.
- **Sun position**, computed at runtime from Home Assistant's own location (`hass.config.latitude/longitude`) with the NOAA
  equations (`shade.sun_position`). Latitude and longitude are arguments and are never stored in the repository.
- **Array geometry** (tilt, azimuth, kWp) from the site profile, never from code.
- **A season or more of history.** A sky cell is visited on only a few days around two dates a year, so one full year is
  needed to cover the sun path (the synthetic year covers 98 % of it); 30 days covers only that month's band.

## 2. What InfluxDB holds, and what is missing

| Item | Finding | Source read |
|---|---|---|
| Per-array PV power exported | Yes, by the wildcard: all `sensor.ecco_clock_dongle_*` is included, so the dongle's PV1 and PV2 power sensors are exported (entity ids as used by the dashboard) | `influxdb/ecco_influxdb_options_v1_3.yaml:49`; `firmware/ecco_clock_dongle_stage3_4_free_power.yaml:7681-7682` (PV1 power); `home-assistant/dashboards/ecco_pro.yaml:400,402` |
| Measurement and field layout | `measurement_attr: entity_id` and field `value` (`_measurement` = the entity id) | yaml:22-23; used at `influxdb/tasks/ecco_battery_outlook_5m.flux:133-134,202-204` |
| Retention | `ecco_raw` 30 days, `ecco_5m` 730 days, `ecco_daily` indefinite | `influxdb/README.md:7-9` |
| Update cadence | HA exports each state change; the PV power cadence is not stated in the repo (house load is ~10 s) | `docs/intelligence/DATA_INVENTORY.md:19-20` |
| PV1/PV2 in `ecco_5m` | **Unknown.** The 5-minute rollup task is configured in InfluxDB and is not in this repository | `influxdb/diagnostics/ecco_canonical_5m_history_check.flux:10-12` |

So the raw export already carries what is needed; **no change to the export include list is required**. The gap is long-term:
`ecco_raw` keeps only 30 days, which is too short for an atlas. The atlas needs PV1/PV2 power in `ecco_5m` (730 days).

**Smallest change, only if the read-only check below finds PV1/PV2 absent from `ecco_5m`:** add the two PV power entities to
the existing `ecco_5m` rollup task (mean per 5 minutes). That is a **live InfluxDB change and needs the owner's separate
approval**; until then the offline code can be exercised on exports taken from `ecco_raw` (30 days) or from the HA statistics
exporter (`intelligence/tools/export_ha_statistics.py`).

Curtailment: PV is held back when the battery is full and export is at its limit, which reads as shade. The export may carry
a per-sample `"curtailed": true` (third element of a row); `learn_atlas`, `useful_starts` and `detect_season_shift` skip those
samples. **Proposed exporter rule (verify on real data):** set it when battery SOC >= about 98 % AND PV is well below clear-sky
(for example under 70 % of `shade.clear_sky_w` at a high sun) AND export sits at its limit; use an explicit curtailment signal
instead if the inverter exposes one.

## 3. Read-only export (spec)

Check first (read-only): does `ecco_5m` hold `sensor.ecco_clock_dongle_ecco_pv1_power` / `..._pv2_power` for the last 365 days?
Then export, per array (Flux, no `to()`, 5-minute means, UTC):

    from(bucket: "ecco_5m") |> range(start: -730d)
      |> filter(fn: (r) => r._measurement == "<PV entity id>" and r._field == "value")
      |> aggregateWindow(every: 5m, fn: mean, createEmpty: false)

(Use `ecco_raw` and `-30d` for the short initial run. InfluxQL equivalent: `SELECT MEAN("value") ... GROUP BY time(5m)`.)
The exporter, run by the owner locally with their own credentials (not in this repository), writes JSON that
`shade.load_export` reads:

    {"format": "ecco-shade-export-v1", "interval_s": 300,
     "arrays": {"pv1": [[<utc epoch of interval start>, <mean watts>, <optional curtailed true>], ...], "pv2": [[...], ...]}}

Rows that are off the interval grid, negative, non-numeric or NaN are dropped on load. No site values, entity ids or
credentials are in the format; the array names are labels the owner chooses.

## 3b. Hourly-statistics mode (what Home Assistant keeps for ever)

Read from `intelligence/tools/export_ha_statistics.py` and `history.py`: the recorder's **long-term statistics** (table
`statistics`) hold one row per UTC hour with mean/min/max for every measurement-class sensor, indefinitely; the **short-term**
table (`statistics_short_term`) holds 5-minute rows for about 10 days only. So the per-array PV power statistics give
**hourly means for the whole history, or 5-minute means for the last ~10 days**; not 5-minute data for a year. (The statistic
exists only if the entity has a measurement state class and was not excluded from the recorder: check on the real database.)

`ShadeConfig.for_interval(3600)` (or `parse_export_with_config`) switches `learn_atlas`, `useful_starts` and
`detect_season_shift` to hourly means: the clear-sky expectation is the mean over the same hour on the same sun path (zero while
the sun is down, as the measured mean is), the sample goes into the cell of the hour's clear-sky-weighted mean sun position,
cells are 6 x 3 degrees, empty cells next to sampled ones are filled from the 3 x 3 neighbourhood (hour-spaced samples leave
gaps), the useful start is interpolated between hour centres, and the season detector uses 7-day blocks with threshold 0.3.

Measured on four synthetic shaded sites (`test_intel_shade_hourly`: one year, hourly means of the same 5-minute data;
hourly minus 5-minute): transmission error on shared sun-path points -0.011 on average (range -0.045 to +0.011), day hour-factor
error -0.026, morning hour-factor error -0.012, useful-start p10 error +7 min (range -1 to +19 min; both modes within 20 min of
the planted start). That held on a YEAR of data with the clear-sky model's orientation right. It is not a general "no loss in accuracy":
the measured conditions are in section 3e (distinct days, orientation error) and the first real-data check, on a 10-day window, found none
of the dark cells the 5-minute mode found. What the hourly mode loses is **spatial detail**: the truly dark cells are learned at 0.19 / 0.15 / 0.17 transmission by the 5-minute mode against
0.40 / 0.30 / 0.54 hourly (wide tree blocks), and trunks about 4 degrees wide (an hour of sun moves ~15 degrees) are blurred
in both modes (0.79 vs 0.90). Use the 5-minute mode for the last 10 days as a cross-check, hourly for the long baseline.

## 3c. Reusable history tools (`tools/ha_history_export.py` and `intelligence/tools/history_convert.py`)

`tools/ha_history_export.py` (offline data tooling in the repository root `tools/`, outside the intelligence package and never imported by the engine; the Intelligence arithmetic scan is unchanged and the exporter has its own safety tests in `tools/tests/test_ha_history_export.py`) is a generic read-only exporter run on the Home Assistant host (`python3 -I - <base64 request> < tools/ha_history_export.py > out.json`):
GET requests through the Supervisor proxy with `SUPERVISOR_TOKEN` (never printed), raw history (about 10 days) or statistics. Home Assistant has
no REST route for statistics, so that mode sends the websocket auth message and ONE read-only `recorder/statistics_during_period` query per entity
(the SQLite exporter `export_ha_statistics.py` remains the alternative). Not yet run against a real Home Assistant: the tests use a fake proxy.
`history_convert.py` turns that JSON into the shade export and the ghost export (`ecco-intel-ghost-export/1`, accepted by `ghost.parse_export` on
`dev/intel-value-ghost`), with entity ids from the git-ignored profile section `history_export` (placeholders in `site_profile.example.json`) and the
ghost data lessons (slot-midpoint pricing, imbalance into load with metered import exact, midnight resets, `unavailable` gaps). Curtailment rule
(proposed, unverified on real data): flagged when SOC >= 98 % and export is at least 95 % of the limit.

## 3d. Fixes from the first real-data validation (synthetic tests in `test_intel_shade_validation.py`; all thresholds are proposals)

- **Useful start.** The share-of-clear-sky definition (at least half of an UNSHADED sky) found a start on only part of the days at a heavily
  shaded site (54 % 5-minute / 41 % hourly on the test site). `useful_starts_absolute` adds the second definition: the first time the site total
  (or one array) reaches 300 / 500 / 1000 W (configurable), 100 % of the days at 300 and 500 W on the same site. Hourly data only know the hour:
  the start is the beginning of the first hour whose mean reached the level and `resolution_min` says 60. `useful_start_distribution(..., abs_starts=)` reports both.
  Review fixes (SL-07): hourly percentiles are nearest-rank, so p10 / p50 / p90 are always an observed hour (an interpolation between 08:00 and 09:00 reported
  08:30, which hourly data cannot know; 5-minute data keep the linear interpolation); and "two consecutive samples" (5-minute data, absolute and relative definition, and
  consecutive hours in the hourly relative definition) now means consecutive in TIME: a missing sample between two spikes no longer joins them, and the last sample
  before 14:00 can count when the 14:00 sample holds the level. Only data with gaps are affected.
- **Season change (the two detectors were redesigned on 17 Nov 2026, owner directive r10; numbers, tables and limits: `docs/intelligence/SHADE_REACHABILITY.md`).** The old
  detectors keyed every sample to the sun position at its midpoint and compared p90 envelopes, so an hourly mean (twelve sun positions) read the drift of the sun path through
  the year as a change of the scene: an unchanged hourly scene was flagged on 54 to 74 % of days, and a leaf-out was "caught" only in the wrong direction. They are kept, unchanged and
  private, as `_legacy_detect_season_shift` / `_legacy_detect_season_change_paired` (nothing shipped calls them) so that the suites can show the defect. The redesigned
  `detect_season_shift` and `detect_season_change_paired` (same names, same verdict vocabulary, same call from `assess`) work forward: a sample carries its FOOTPRINT (the
  clear-sky-weighted share of its sub-positions on each node of the sky grid: an hour integrates its twelve 5-minute positions); the weather is cancelled by a same-day differential
  (the day's sky factor is the clear-sky-weighted mean over the day's OPEN-sky samples, taken from the long-term atlas; a day with none, or below half the clear level, is dropped, not
  guessed); two samples are compared only when their footprints overlap, so the drift of the sun path cancels (a 5-minute sample must also be flat against its two time neighbours,
  because a sample beside an edge of the shade moves with the sun path alone). `detect_season_shift` (ABRUPT change): for each block (hourly 7 days, 5-minute 3 days) every time-of-day
  slot's series over the days before it is fitted by a line plus a step at the block; `transmission_up` = a step of at least 0.25 and 3 standard errors, `transmission_down_suspected`
  = two consecutive blocks down, `no_change` = at least two blocks PROVEN inside +-0.25 and no block with ambiguous evidence. `detect_season_change_paired` (GRADUAL change): the matched
  early-late pairs give a LEVEL (mean difference) and all matched pairs of the lookback give a RATE scaled to the lookback; a detection needs one view at least 0.10 beyond the worst-case
  sun-path bias and 3 standard errors with no contradiction from the other, `NO_CHANGE` needs BOTH views proven quiet (the 95 % interval, widened by the bias, inside +-0.10: an
  equivalence test, so missing precision is never a pass), anything else is `INSUFFICIENT_DATA` with no estimate (the numbers it had are under `diagnostic`). Standard errors are day-clustered
  jackknives. Every constant, with its reason, is in `SEASON_PARAMS` / `SEASON_COMMON` in `shade.py`; none is a HIGH threshold and the PROPOSED block is unchanged. **What this cannot do:**
  around the equinoxes the sun path never revisits a position within the weeks of a leaf ramp, so an hourly record has no matched footprints there and no hourly check can tell a
  ramp from the drift of the sun path (measured and explained in the reachability document): on hourly means the paired check is `INSUFFICIENT_DATA` almost always, the season criterion is
  NOT PROVEN, and HIGH is not reachable from hourly history alone; a 5-minute record proves stability only in the weeks of the year when the sun path overlaps itself. Detection of a
  planted change in the right direction was 0 % on the validation worlds; that is a finding, not a pass.
  **Season criterion rules (SL-01, revised by owner decision r8; `confidence_evidence`).** The criterion judges every array of EITHER input (`season_verdicts`, the block
  detector; `paired_season`, the paired-cell comparison) on BOTH verdicts, and there are three outcomes:
  - **FAIL = a measured detection** on any array: the block detector says `transmission_up` or `transmission_down_suspected`, or the paired check says
    `LEAF_DROP_OR_CLEARING` or `NEW_SHADING`. A detection outranks missing evidence: a paired `INSUFFICIENT_DATA` next to a detection is still a FAIL.
  - **PASS = both checks conclusive and quiet on every array**: block detector `no_change` AND paired `NO_CHANGE` (the exact strings; nothing else counts).
  - **INSUFFICIENT_DATA = NOT PROVEN**, in every other case: a paired `INSUFFICIENT_DATA` (the paired check could not run, for example too few common or shaded
    cells), a paired verdict that is missing or not recognised, `paired_season` not supplied (None or empty) while `season_verdicts` is, a block verdict of
    `insufficient_data`, missing or not recognised, an array present in only one input, or nothing supplied.
  The earlier documented exception is **removed**: a paired `INSUFFICIENT_DATA` no longer passes because the block detector said `no_change`. The block detector needs
  one block to jump by 0.3 and cannot see a slow thinning of the canopy, so its `no_change` is not evidence about that case; the block detector stays informative (its
  detections are still reported and still FAIL), it just cannot stand in for the paired check. On the first real hourly window the paired check had too few common
  cells on both arrays; under the old rule the criterion passed on the block detector alone, under this one it is NOT PROVEN until the paired check can run
  (more clear days in both windows, or a 5-minute export). The thresholds are unchanged (the PROPOSED block and the paired-check constants in `shade.py` were not touched).
  The criterion's `detail` starts with `FAIL (measured ...)`, `NOT PROVEN (evidence missing ...)` or neither (PASS), and `problems` lists one line per array and reason,
  prefixed `measured:` or `not proven:` (for example `not proven: pv2: paired verdict INSUFFICIENT_DATA (the paired check could not run; 9 common cells)`).
- **Curtailment.** `backtest(max_curtailed_share=...)` reports each day's curtailed share and can exclude throttled days from the day-total scoring while
  still scoring their un-curtailed mornings; the evidence gains "enough un-curtailed validated days" (INSUFFICIENT_DATA when too few). Review fixes (SL-05, SL-06): the
  count includes only scored (non-excluded) days with at most `uncurtailed_share_max` of their daylight hours curtailed; it counts at all only when a curtailment signal
  existed (the exporter declared `curtailment_configured` True, read by the CLI from the export's `_report`, or there is no declaration and flagged samples were seen:
  `curtailment.configured`, `curtailment.flag_seen`; a declaration of False always wins, even over flagged samples, and the criterion's detail says which case applied),
  because without a signal every day looks un-curtailed; `curtailment.n_excluded_correction_pairs` counts the days dropped from the trailing
  correction by the exclusion whatever their date (the correction looks back past `first_day`, so excluded days before the scored range change the forecasts too;
  `n_excluded_days` counts only the scored range). The CLI takes `--max-curtailed-share`.
- **Forecast bias.** `forecast_bias` (median actual / forecast overall, by month, by day class) with a warning outside 0.8 - 1.25: "the forecast is
  biased; the per-day correction does not remove it; HIGH is not reachable until corrected". It is a criterion and is listed under `warnings`. Review fix (SL-02): the band is
  applied to the overall median AND to every calendar month with at least `bias_min_days` (10) scored days (inclusive edges, on the unrounded medians); opposite monthly
  biases no longer cancel in the pooled median (on the first real window the pooled median was inside the band while the two months covering 43 of the 48 days were each outside it, one below and one above). The
  warning lists the offending months with the side of the band each is on (below or above; a median shown as 0.8 can still be just under the edge); a month with fewer days is reported under `by_month` and `months_not_judged`, not judged.
- **Orientation.** `shade_report.orientation_sensitivity` reruns the backtest for perturbed tilt / azimuth (all arrays and each alone) and returns the spread
  of the hourly and morning errors with and without the shade factors (on the synthetic site the factors absorb part of the swing). `fit_orientation_clear_days`
  is a conservative, per-array fit on the highest-energy days (non-curtailed hours, sun at least 14 degrees up, median-scaled relative L1 residual, coarse grid);
  it returns `NOT_IDENTIFIABLE` with the candidate region when the best residual exceeds 0.2 or the candidates within 10 % of the best span more than 25 degrees
  of azimuth or 30 of tilt, or (SL-08) when the best candidate, or the candidate region, reaches the EDGE of the search grid (the true optimum may lie outside it; the
  edge is named in `reasons` and `on_grid_edge`). Its answer is always labelled `basis: inferred` and never replaces a configured or measured orientation.
- **Atlas days gate.** Review fix (SL-04): the evidence's atlas criterion keeps a coverage FAIL as a FAIL; an hourly atlas whose distinct-day count is absent, not finite or
  under 14, an unknown sample interval, or a coverage that is not a share between 0 and 1 is INSUFFICIENT_DATA (before, the gate was silently skipped on such input).

## 3e. Hourly mode on a short window: measured conditions

`shade.HOURLY_MIN_DAYS` (= 4) is derived by the test (synthetic autumn, 25 % clear days, half-leaf canopy, clear-sky model orientation off by up to 10 degrees):
the fewest distinct days from which the hourly atlas found at least 80 % of the interior dark cells with at most 5 % false dark (three days find none: a cell needs
at least 4 samples (`min_count`) on at least 3 distinct days (`min_days`), and a cell gets about one hourly sample per day, so three days give three samples).
It is a floor that is set by the cell sample minimum, and it is conditional: with the model's orientation 25 degrees off, the hourly mode
misses the shade at any number of days (21 and 63 tested), which is the most likely reason the real 10-day window found none. The evidence therefore uses the proposal
`min_hourly_atlas_days = 14` (INSUFFICIENT_DATA for the atlas criterion below it) and the 5-minute mode stays the cross-check.

## 3f. Known limits

- **Shade / orientation confound.** A string leaning west makes little in the morning even with no shade at all; the atlas cannot tell a poorly known orientation
  from shade except by shape: a step change in transmission over a few degrees of sun position is the shade signature, a smooth rise is the orientation. On a short
  autumn record the orientation is not identifiable (see `fit_orientation_clear_days`), so the factors partly absorb it.
- **Thresholds are proposals,** judged on synthetic data and a short autumn window; they need whole-year data (leaf-on and leaf-off, the full sun path, curtailment-free days).
- **Curtailment and forecast bias** can each block HIGH on their own; fixing the bias needs corrected forecasts, not more shade learning.
- **The season criterion needs the paired check to run.** The redesigned paired check needs matched footprints in the early and the late window; on hourly means it has too few of
  them almost everywhere (and none around the equinoxes), so the criterion is NOT PROVEN (listed under `not_proven`, not `failed`), and HIGH stays out of reach on hourly history alone.
  That is deliberate (owner decision r8, kept by the r10 redesign): the thresholds are not loosened to reach HIGH on the current data, and the block detector does not make up for the
  missing evidence. Whether to keep that rule for hourly history, or to ask for 5-minute history or another evidence source, is an owner decision (see the reachability document).
- **Reachability of HIGH (measured on synthetic data).** 16 Nov 2026, superseded detectors: HIGH on only a few percent of decision days, the season criterion the usual gate because
  the detectors flagged a stable scene on 54 to 74 % of days (and one HIGH was reached with the canopy mid-transition). 17 Nov 2026, redesigned detectors: a stable scene is flagged on at
  most a few percent of days, no HIGH is reached with a canopy movement of 0.3 or more, and HIGH is NOT reachable from hourly history alone (the season criterion cannot be proven);
  measurement, cause, tables and options: `docs/intelligence/SHADE_REACHABILITY.md`, suites `test_intel_shade_reachability.py`, `test_intel_shade_season_redesign.py`,
  `test_intel_shade_season_validation.py`.
- **UTC days.** The day windows built from epoch days (`_clearest_days`, the early and late windows of the paired check, the per-day grouping in the atlas and the season detectors)
  are UTC days, not local days. Harmless for a comparison of sun-position cells (a UTC day is a whole day of sun), but a "day" in those counts is not a local calendar day.
- **`validated_days` counts every row,** including the days excluded from the day-total scoring by `max_curtailed_share`. The un-curtailed-day count and the P10 coverage each
  need 60 scored (non-excluded) days of their own and the bias needs 10, so HIGH is not reachable on a short scored history; the median-error bound alone (an order-statistic
  bound) can already be computed from 8 scored days.
- **Curtailment signal.** The count of un-curtailed days is only meaningful where a curtailment signal exists; the export's `_report.curtailment_configured` is the exporter's
  declaration (history_convert already writes it). An export without it is treated as unknown, and with no flagged sample the criterion is INSUFFICIENT_DATA.
- Nothing here enables, schedules or recommends exporting before solar; that stays prohibited.

## 4. What runs offline now, what needs integration

Offline now (tested): NOAA sun; per-array clear-sky power; the atlas (weighted p90 of measured / clear-sky per azimuth x
elevation cell, minimum 6 samples on 3 days, normalised so a constant PR or unit error cancels); coverage report; hour
factors (0-1, unlearned cells fall back to 1 with `ok` / `partial` / `unlearned` flags); learned useful-PV start
(p10/p50/p90 and delay against the clear-sky start); leaf-season shift detector; calibration with and without factors.
Season rule: sample weight = max(0.5^(age/45 d), 0.6 x kernel on day-of-year distance), so last year's same season counts
and recent days dominate; samples after the as-of time are ignored.

Needs integration (not done): (a) the owner-run exporter and the PV1/PV2 availability check above; (b) a site-profile entry
for the two arrays (tilt, azimuth, kWp) and a runtime location argument; (c) a nightly job that learns the atlas as of
midnight and stores it as JSON next to the other local learning state; (d) the engine call sites below.

Synthetic evidence only so far (planted trees, clouds, 3 % noise, wrong PR): silhouette error 0.03 mean, hourly MAE down
77 % with factors, useful start within 30 min of the planted value. Real sites differ; the real figures come from step (a).

## 5. Feeding Intelligence (SHADOW advice only)

- `pv.pv_hour_shape` (14-day median shape) is the base. `shade.shade_hour_shape(base, factors)` multiplies it by the
  combined factors and renormalises, so the **day total is unchanged**: the whole-day ratio in `pv.PvModel` already carries
  average shade, and only the distribution moves (the calibration reports this "keep total" variant separately).
- `useful_pv_start` (hourly means, ~30 min resolution) can be replaced by `useful_start_distribution`: a learned p10/p50/p90
  start per date instead of a sunrise-based one. `pv.py` is untouched; integration would sit behind a new default-off
  option in `engine.py` and the output stays advice with a coverage note ("hours not learned: ...").
- Low coverage (`partial` / `unlearned`) must lower the confidence the existing `Advice` reports, never raise it.

## 6b. Forecast calibration and the HIGH-confidence evidence (`intelligence/tools/shade_report.py`)

Read-only CLI plus pure functions. `backtest()` is walk-forward: day D is predicted with the atlas as of D's local midnight, from the
recorded day forecast (scorecard `pv_kwh:day` rows, or a JSON of daily forecasts per source: Forecast.Solar, Solcast), spread over the
clear-sky hour shape with and without the shade factors (same day total), and scored against actual generation: hourly MAE and
bias, morning error, whole-day error, median daily error, P10 lower-bound coverage (day and morning). `confidence_evidence()` returns
PASS / FAIL / INSUFFICIENT_DATA per criterion with the numbers; **HIGH only if every criterion passes, otherwise NOT_PROVEN**.
Output format (owner decision r8: a measured FAIL is not the same as missing evidence): `classification` (`HIGH` / `NOT_PROVEN`), `blocking` (every criterion that is
not PASS, in criteria order), and two lists that split it, both in criteria order: `failed` (status FAIL: the data showed it) and `not_proven` (status INSUFFICIENT_DATA:
the evidence is missing, nothing was measured against the data). `blocking` is their union; the classification strings and the other keys (`criteria`, `warnings`,
`thresholds`, `note`) are unchanged. The CLI prints this JSON as it is, so both lists appear next to `blocking`. A day can be NOT_PROVEN with `failed` empty (for example
only the paired season check could not run) or with `failed` non-empty (a measured problem the owner has to act on); the two are different next steps.
What the season criterion needs to PASS (`no_leaf_season_shift`), on every array: (1) a block-detector verdict `no_change`; (2) a paired-cell verdict `NO_CHANGE`
(which needs enough common and shaded cells in both windows, so on hourly data a window with few clear days gives `INSUFFICIENT_DATA`); (3) no detection on either
check. The block detector's `no_change` never replaces (2). With a decision day `assess()` computes and passes both; without one the criterion is NOT PROVEN ("not supplied").
All thresholds are in one block, `PROPOSED, for the owner`: 60 validated days; P10 bound held on at least 90 % of days with a Wilson
lower bound of at least 0.80 (whole day and morning); upper 95 % bound of the median whole-day error at most 15 %; shade factors not
worse than none; forecast issued at most 18 h ago; the two sources within 25 % of each other; no rain / heavy-cloud flag; at least
90 % of the day's sun path learned on every array; no leaf-season shift in the last 21 days (block detector) and none between the two paired
21-day windows (paired-cell comparison), both conclusive on every array; zero false go over at least 10 go
decisions (a missed opportunity is acceptable, a wrong go is not; the do-nothing baseline has none by construction). A missing
input is INSUFFICIENT_DATA, never a pass. Planted site (hourly statistics mode, 137 days): shade factors cut the hourly MAE from 100
to 82 Wh and the morning hourly MAE from 123 to 83 Wh; the morning P10 bound holds 92 % with them and 85 % without; 67 go decisions,
no false go, 16 missed of 83 opportunities. Synthetic only: the real answer needs the real forecasts and a season of data.
This evidence does NOT enable pre-solar export, which stays prohibited until the reserve, economic and forecasting safeguards are proven.

## 6. The pre-solar export gate (stays BLOCKED)

Nothing in this module enables, schedules or recommends exporting the battery before solar. The gate needs all three:

1. **HIGH confidence from the calibration.** `shade.calibrate` returns the hourly and whole-day error with and without
   factors over at least 30 days and an `indicative_bar_met` flag against illustrative thresholds (30 days, whole-day MAPE
   at most 15 %, hourly gain at least 10 %). That is evidence for the owner's "genuinely excellent" bar; the thresholds and
   the decision are the owner's, and the report must be made on real forecasts and real actuals, not the synthetic ones.
2. **Positive net benefit** from the net-value model (a separate module, being written in another branch), including the
   cost of being wrong (a forecast miss leaves the battery empty at the evening peak).
3. **The emergency reserve enforced on the dongle (gate G1).** Advice-side reserve checks (`config.effective_reserve`) are
   not enforcement; the reserve must hold in the deterministic ESP safety layer independently of Home Assistant.

Until all three are met and the owner authorises it, the output is a learned useful-PV time and a confidence note.
