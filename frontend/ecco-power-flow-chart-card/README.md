# ECCO Power Flow chart card

The ONE Power Flow chart definition of the ECCO dashboards (it replaces the three ApexCharts copies). A dependency-free ES module with its
own SVG drawing: no third-party chart library, no build step. Status: source and tests only, NOT installed, NOT live-proven.

## Periods and data

| Period | Draws | Data (read-only websocket queries) |
|---|---|---|
| Today, Yesterday | Solar, House, Battery, Grid power and the battery SOC over the local day (the 23 and 25 hour days of a clock change included) | `history/history_during_period` (minimal response); when the recorder no longer holds the day, `recorder/statistics_during_period` hourly means, and the card says so |
| This week (Mon to Sun), This month, This year, Last year | Energy per day (week, month) or per month (year): Solar, House, Battery net, Grid net, SOC mean, with totals and "Self-powered" beneath | `recorder/statistics_during_period`, statistic `change` of the energy counters (state_class total_increasing); a year also reads the DAILY change of the four counters of the Self-powered split (one more message) |

The day totals come from the HOURLY `change` of the energy counters (a day is the sum of its hours; the hours also feed the Self-powered split).

## Self-powered (an estimate)

Self-powered is the share of the house's use that did **not come from the grid**: solar and battery both count, and grid energy that only
charges the battery is **not** counted as house use. The old figure divided all grid import by house use, so a night of grid charge made it read 0 percent
while the battery supplied the house next morning. Per time bucket (an hour in the day views, a day in the week, month and year views) the card works out:

- solar to the house = min(solar, house); solar to the battery = min(battery in, solar - solar to the house);
- grid to the battery = min(import, battery in - solar to the battery); grid to the house = clamp(import - grid to the battery, 0, house);
- Self-powered = 1 - sum of the grid to the house / sum of the house use (buckets are summed, never an average of percentages).

It needs the `solar`, `house`, `import` and `charge` energy counters. Without them (or when its buckets cover under 90 percent of the period's house use) the card shows the old
ratio and labels it **Lower bound**. The tile says **Estimate** and a one-line definition sits under the totals: the counters have a resolution of 0.1 kWh and the battery's
charging losses are not known, so the figure can be a little low.

Previous and next page any period; next stops at the present. Tapping a legend chip hides a series (view state only; nothing is stored).
Hover or touch shows a tooltip kept inside the chart, and only over the plot (not over the period buttons, the legend or the totals); on a touch screen it sits above the finger and
stays until the next tap. The chart is drawn at the inner width of its box with ONE height rule (`chartHeight`): 300 px on a phone, 0.62 of the width from 420 px (300 to 380), 0.40 from 700 px
(380 to 440), 0.30 from 1200 px (440 to 520), at most 70 percent of the viewport height on a landscape phone. On a phone the axis labels are thinned (a day every 6 hours, a month 1, 10, 20, 30, a year by initial),
the Level axis keeps a narrow margin and the legend, signs and totals are compacted. In the long views the Level is a daily (year: monthly) average and says so. Gaps stay gaps: an unavailable or unknown reading is never
interpolated. A quiet series is NOT a gap: Home Assistant stores a state only when it CHANGES, so a reading that holds for hours (the battery at exactly
3 kW through a whole charge, a solar sensor at 0 W all night) has one row; the card holds that last VALUE across the quiet, as Home Assistant's own history graph does
(UIFIX, isolated Home Assistant finding D2-10), **but only while the recorder was running**: when not one of the drawn series recorded anything for more than 15 minutes
(Home Assistant was not running, for example during a restart or a power cut), no value is held through that stretch (VD-04). The line runs to the last moment anything was
recorded and stops there, the tooltip reads "no data" inside the stretch, and a note under the chart says from when to when nothing was recorded. A pause of 15 to 20 minutes is
shorter than the 20 minute bound after which a gap is drawn, and it is never drawn as a straight line across it either: the line is broken at every such pause (H-03). A series that has no
row of its own after the pause is not held again after the pause until that series has a row of its own (Home Assistant writes a row for every entity when it starts, so after a restart every
series has one). The tooltip rule is decided for each series (H-04): on a day in which one series is drawn from hourly statistics, that series keeps its nearest-hour reading, and the
series drawn from the recorder still read "no data" inside a break, with the note under the chart. A chart with one series cannot
compare, so a quiet stretch of that one series is shown as a gap. The same note appears when every series was perfectly still for 15 minutes: that cannot be told apart from a
Home Assistant that was not running, and the card prefers to say "nothing was recorded" over drawing a charge that may already have ended. The card holds a value; it never invents
a new one. **Sign convention, the same in EVERY period:** above zero means the battery is charging and the grid is importing. The long
periods are charge minus discharge and import minus export; the day views draw the power sensor as it is unless `battery_charge_positive: false`
or `grid_import_positive: false` flips a sensor that reports the other way. The dongle's battery sensor and its alias `sensor.ecco_battery_power`
report DISCHARGE as positive, so the Production dashboard sets `battery_charge_positive: false` (the grid sensor already reports import as
positive). The card prints one line under the legend that says which way each drawn series reads. (The contract's wording for the battery
alias, HA-201 and HA-202, describes the sign the other way round; this README states what the built entities report.)

## Configuration

```yaml
type: custom:ecco-power-flow-chart-card
title: Power Flow
default_period: today          # today | yesterday | week | month | year | lastyear
battery_charge_positive: false # optional: set false for a sensor that reports DISCHARGE as positive (the dongle's battery sensor does)
grid_import_positive: true     # optional: set false for a sensor that reports EXPORT as positive
entities:                      # at least one of: solar, house, battery, grid, soc
  solar: sensor.<id>
  house: sensor.<id>
  battery: sensor.<id>
  grid: sensor.<id>
  soc: sensor.<id>
energy:                        # long-term statistics of the cumulative counters, for the long periods and past days' totals
  solar: sensor.<id>           # keys: solar house import export charge discharge
today:                         # the running daily counters, for today's totals
  solar: sensor.<id>
refresh_s: 300                 # re-query the current period this often (30 to 3600)
chart_height: 420              # optional: a fixed chart height in px (200 to 800); the default follows the width
```

## Read-only

No service call, no button press, no write. The only calls are `history/history_during_period` and `recorder/statistics_during_period`
through `hass.callWS` (one place in the source; the tests pin both the count and the two type names). A slow answer for a period the owner
has moved away from is ignored. Past periods are cached for the session; the current one is re-queried every `refresh_s`.

## Tests

`npm test`: periods (DST, weeks, leap February), parsing, bucketing, the query plan, the model, geometry, tooltip placement, rendering, the
element with a fake `callWS` (navigation, caching, a race, a failed query) and source guards.
