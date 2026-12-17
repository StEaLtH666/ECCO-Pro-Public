# ha_stats: reuse of recorder statistics through Home Assistant's own websocket commands

`ha_stats.py` copies the hourly SUM statistics of old statistic ids into new ones (for ECCO: the raw dongle total counters, optionally the retired
legacy daily counters before them, into the six contract aliases `sensor.ecco_energy_*_total`) so that the long periods of the Power Flow chart
and the Energy dashboard see one continuous counter. Status: source, offline suite and an isolated-instance suite; NOT used on a live system.
Whether to use it at all is an owner decision (see the options in the lane handover): the zero-risk alternative is to bind the chart to the raw
counters, which needs no write to the recorder.

One file, standard library only (runs on the PC and on the Home Assistant host's own Python). Websocket commands only, never SQL.

| Command | Writes? | What it does |
|---|---|---|
| `inventory` | no | ids, units, first and last hour, row counts, gaps, the ids the Energy dashboard names |
| `plan` | no | the dry run (also the default for everything): per pair the rows it would write, every refusal, every note, the plan digest |
| `apply` | yes | needs `--yes-write --confirm-digest <digest of the reviewed plan> --backup-dir DIR`; backup first (with a SHA-256 manifest, read back), then chunks of rows, each confirmed readable before the next |
| `bridge` | yes | joins the live sum to the imported rows (lifts the live rows with `recorder/adjust_sum_statistics`); its own dry run and digest; idempotent |
| `verify` | no | planned rows present and equal, day and month totals of the imported range equal the source's, the Energy dashboard's day totals equal to the snapshot taken before |
| `rollback` | yes | undoes a bridge, clears exactly the imported hour range (`recorder/clear_statistics` with a time range), restores rows an `--overwrite` replaced, drops metadata the run created if nothing is left |

Exit codes: 0 ok, 1 refused (an inconsistency), 2 bad arguments, 3 Home Assistant error or no connection, 4 verification failed, 5 interrupted (run the same command again).

## The rules it enforces

- Only these websocket types leave the tool: reads `get_config`, `get_states`, `recorder/info`, `recorder/get_statistics_metadata`, `recorder/statistics_during_period`, `energy/get_prefs`; writes `recorder/import_statistics`, `recorder/clear_statistics`, `recorder/adjust_sum_statistics`. A write type without `--yes-write` is refused inside the transport wrapper.
- The token comes from `--token-file` or `SUPERVISOR_TOKEN`, goes only into the websocket auth message, and is never printed or logged. Hosts: loopback and `supervisor` unless you add `--allow-host`.
- Refuses on: a source that is missing, not a sum or in another unit or unit class; a target in another unit or source; rows not on the hour or incomplete; a falling source sum; a gap above `--max-gap-hours` (24); a negative or falling planned sum; target rows that disagree with the plan; two sources (or the target's own live rows) that disagree over the hours they share; both the old and the new id named by the Energy dashboard; a recorder that is migrating; Home Assistant not RUNNING.
- Idempotent: the planned rows are a pure function of the source rows. Rows that already equal the plan are skipped; existing rows are never replaced unless `--overwrite` (then they are in the backup first). The target's own live rows are never touched: the import stops before the first of them.
- The plan digest does not depend on how much of the plan is already written, so an interrupted run is resumed by running the same command again. It does depend on the last complete hour: `plan` prints the `--until` limit it used; pass the same limit to `apply` and `verify`, or the go has to be asked again when the next hour completes.

## Why `bridge` exists

The recorder continues the running sum of a sensor from its latest SHORT-TERM (5 minute) row, never from the long-term rows. A new alias has no
short-term rows, so its first live row starts at sum 0. Imported rows end at a positive sum, so the first live hour would show a huge negative
change. `bridge` adds the missing amount to every live row from the first live hour on, so that the first live hour's change is the counter
difference since the last imported hour. The recorder then continues from the lifted short-term row.

## Pairs

`--preset ecco-energy [--device-prefix SITE]` (six aliases, one raw dongle counter each; the site's device prefix is given at run time, never stored here),
`--pair TARGET=SOURCE`, or `--map-file map.json` for several sources in time order (see `example_map.json`): an older source is used up to a cut
(`"to": "auto"` = the first complete local day of the next source), the later one from there; the two must agree over the hours they share; states
before the cut are reconstructed backwards from the later source's lifetime counter.

## Tests

`python -I -B -X utf8 tools/ha_stats/tests/test_ha_stats.py` (offline, fake recorder; the fake mimics the behaviour measured in the real engine).
The isolated-instance suite (`iso/iso_suite.py`) needs an isolated Home Assistant install and a network namespace with only loopback; it is not part of CI.
