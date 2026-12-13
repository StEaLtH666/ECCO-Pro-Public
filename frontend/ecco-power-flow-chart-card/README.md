# ECCO Power Flow chart card

The ONE Power Flow chart definition of the ECCO dashboards (it replaces the three ApexCharts copies). A dependency-free ES module with its
own SVG drawing: no third-party chart library, no build step. Status: source and tests only, NOT installed, NOT live-proven.

## Periods and data

| Period | Draws | Data (read-only websocket queries) |
|---|---|---|
| Today, Yesterday | Solar, House, Battery, Grid power and the battery SOC over the local day (the 23 and 25 hour days of a clock change included) | `history/history_during_period` (minimal response); when the recorder no longer holds the day, `recorder/statistics_during_period` hourly means, and the card says so |
| This week (Mon to Sun), This month, This year, Last year | Energy per day (week, month) or per month (year): Solar, House, Battery net, Grid net, SOC mean, with totals and "Self-powered" beneath | `recorder/statistics_during_period`, statistic `change` of the energy counters (state_class total_increasing) |

Previous and next page any period; next stops at the present. Tapping a legend chip hides a series (view state only; nothing is stored).
Hover or touch shows a tooltip kept inside the card. Gaps stay gaps: a break of more than 20 minutes, or an unavailable reading, is never
interpolated. Sign convention (contract HA-202): battery positive = charging, grid positive = import; `battery_charge_positive: false` and
`grid_import_positive: false` flip a sensor that reports the other way.

## Configuration

```yaml
type: custom:ecco-power-flow-chart-card
title: Power Flow
default_period: today          # today | yesterday | week | month | year | lastyear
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
```

## Read-only

No service call, no button press, no write. The only calls are `history/history_during_period` and `recorder/statistics_during_period`
through `hass.callWS` (one place in the source; the tests pin both the count and the two type names). A slow answer for a period the owner
has moved away from is ignored. Past periods are cached for the session; the current one is re-queried every `refresh_s`.

## Tests

`npm test`: periods (DST, weeks, leap February), parsing, bucketing, the query plan, the model, geometry, tooltip placement, rendering, the
element with a fake `callWS` (navigation, caching, a race, a failed query) and source guards.
