# Retaining five-minute PV1 and PV2 history independently: design and the evidence needed first (17 Nov 2026)

Status: design only. Nothing was collected, queried or changed; no live system was touched for this document. Owner directive of 17 Nov: establish what exists, where it
is kept and for how long, what extra collection would be needed, and whether the five-minute detector can actually recognise seasonal change, BEFORE any collection
change; do not assume higher resolution solves the detection problem; the year-long structural fit is deferred.

## 1. What is already available, where, and for how long (from the repository and the earlier offline evidence)

| Source | Per-array PV1 / PV2 power? | Resolution | Retention | Confidence in this row |
|---|---|---|---|---|
| Home Assistant recorder, long-term statistics | yes (used for the 14 Nov real export) | hourly mean, min, max | indefinite | seen in real data |
| Home Assistant recorder, short-term statistics | yes | 5-minute | about 10 days | seen in real data |
| Home Assistant recorder, raw states | yes | every change | about 10 days | exporter design |
| InfluxDB `ecco_raw` (export of every `sensor.ecco_clock_dongle_*` entity by glob, `influxdb/ecco_influxdb_options_v1_3.yaml`) | probably yes: the per-array power sensors are dongle sensors | native sampling | 30 days (README) | INFERRED from the glob, not read from the live bucket |
| InfluxDB `ecco_5m` (a downsample configured directly in InfluxDB; its rollup task is NOT in the repository) | UNKNOWN: only house power is verified by a diagnostic; the canonical telemetry package defines a COMBINED `pv_power` (PV1 to PV4 total) | 5-minute | 730 days (README) | UNVERIFIED |
| InfluxDB `ecco_daily` | not for the detector (daily) | daily | indefinite | not relevant |

So per-array five-minute power certainly exists for about the last 10 days in Home Assistant and probably for 30 days in `ecco_raw`; whether any store keeps it for
months at five-minute resolution is not established. The long hourly record (what the detectors use today) is solid.

## 2. What would have to be established before any collection change (read-only, each under the owner's authorisation, none run yet)

1. Whether `ecco_raw` really holds the per-array power series, over what span and with what gap pattern. A read-only Flux check in the style of
   `influxdb/diagnostics/history_depth_check.flux` (no `to()`, no task) for the two per-array sensors, counting points per day.
2. Whether `ecco_5m` contains per-array power at all (read-only check as above against `ecco_5m`); if it does not, the rollup task would have to be extended (a live
   InfluxDB change, separate authorisation) or the history kept another way (section 3).
3. A real-data five-minute sanity run: the last 30 days of `ecco_raw` cover the current leaf fall. If the per-array series is there, one read-only export of it
   and one offline run of the detector (as was done on the 14 Nov hourly export) shows what the five-minute detector says on real autumn data. No ground truth
   exists for the canopy, so this is a plausibility check, not a validation.

## 3. Options for retaining it independently of the 10-day recorder window (design only; each needs its own approval)

A. Extend the existing `ecco_5m` rollup to carry PV1 and PV2 power (if it does not): one InfluxDB task change, 730 days at five minutes, no new infrastructure.
B. A nightly read-only export from `ecco_raw` (30-day window) into an append-only local store on the owner's PC (a small CSV per day with a hash), run by a
   scheduled task that only reads; independent of HA's purge and of the rollup task; costs one scheduled job and the PC being on.
C. Do nothing new and rely on hourly statistics only: HIGH stays unreachable (already decided).
Recommendation: decide A versus B only after sections 2.1 to 2.3 and section 4.

## 4. Can the five-minute detector actually recognise seasonal change? NOT ESTABLISHED

Synthetic evidence from the 17 Nov redesign (`SHADE_REACHABILITY.md`, unseen validation world, shipped constants): the five-minute detector flags an unchanged scene on 0
to 8 percent of days (validation 8 percent, close to the 10 percent bar); it proves stability only in weeks of May to August; and it detected the planted leaf
changes on 0 of 24 design array-days (all NOT PROVEN, none quiet). An exploratory lower threshold would have caught 7 of 24 but was not adopted and would need a new
unseen validation. So higher resolution removes the false flags and the hourly-mean mixing, but it has NOT been shown to give reliable detection: the equinox
identifiability problem (the sun path does not revisit a position inside a leaf ramp) is geometric, not a resolution effect.

Before any collection change, a bounded OFFLINE five-minute detection-power study on the synthetic world is the right first step: for each transition type (leaf fall,
leaf-out, new shading, gradual), season, weather regime and history length (3, 6, 12, 24 months of five-minute data), the share of change days detected in the right
direction, wrongly detected, quiet and NOT PROVEN, with the design and validation sets kept apart as before and no constant tuned on validation. The result decides whether
collecting five-minute history can ever raise HIGH confidence, and how many months of it are needed; if it shows no useful detection power, collecting is not
worth its cost and the year-long structural fit (deferred) is the only route. That study is not started.

## 5. Decisions

Nothing to decide yet except: approve the read-only checks in section 2 (each live read separately), and approve the offline five-minute detection-power study of
section 4 as the next solar task. HIGH confidence stays NOT_PROVEN; pre-solar export stays blocked.
