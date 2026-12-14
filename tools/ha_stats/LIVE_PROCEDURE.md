# Live procedure: reuse of historical statistics (checklist)

Status: DRAFT, never run on a live system. A live apply is a SEPARATE owner authorisation; the tool and this list only make it safe to ask.
Nothing below is done by the lane that wrote it. Evidence classes in brackets refer to the lane handover.

Safest answer first: if any step below refuses, or the owner does not want the recorder touched, DEFER. The chart can be bound to the raw dongle
counters instead (option 1 of the handover): no recorder write, history from the first day the dongle was recorded.

## 0. Preconditions (all must be true; otherwise stop)

- [ ] The owner has authorised THIS live apply in writing in the session (not the dry runs: those are read-only and covered by the usual read-only rule).
- [ ] The release that adds the six alias counters (`sensor.ecco_energy_*_total`, package ecco_canonical_telemetry) is installed and Home Assistant has run for at least 10 minutes since: each alias shows a numeric state and has at least one 5 minute statistic row.
- [ ] Nothing else is changing the recorder: no restart, no other import, no Home Assistant update planned for the next 30 minutes. A restart is survivable (the tool resumes) but then the step is repeated, not skipped.
- [ ] The Energy dashboard preferences name the RAW dongle counters (as since 13 Dec), not the aliases. The dry run checks this.
- [ ] The first run is not within 3 minutes either side of a full hour (the hourly statistics are compiled then); the tool copes, but the log is easier to read.

## 1. Read-only first (no owner go needed beyond the usual read rule)

Run through the audited host route (SSH add-on, `SUPERVISOR_TOKEN` from the host's environment, `--url http://supervisor/core`), feeding the file on stdin like the exporter:

    python3 -I - inventory --url http://supervisor/core --preset ecco-energy --device-prefix <site> < ha_stats.py

- [ ] Every one of the six raw ids has statistics: unit kWh, has_sum true. Note the first and last hour and the row count of each (expect about 94 days from 12 Sep 2026 [MEASURED 14 Dec, five of the six]); the load counter was NOT in the 14 Dec inventory: read it now. If a raw id has no statistics, stop: that pair cannot be copied.
- [ ] `energy_dashboard_ids` lists the raw ids and none of the six aliases.
- [ ] If the legacy ids (retired daily counters) are to be included: add their ids to a map file (`example_map.json`), inventory them too, and note the hour where their sum falls (a reset on 6 Dec 2026 is known [MEASURED 13 Dec]); the segment's end must be before the next source starts and before any fall.

## 2. Backup (two layers; the coordinator takes the host backup)

- [ ] Full Home Assistant backup by the coordinator's audited route (`u2_ws.py backup-full` with the stored key), listed and checked before the first write.
- [ ] Export of every source series offline: `tools/ha_history_export.py` statistics mode, hourly, whole range, stored under the offline evidence folder (never in a repository).
- [ ] The tool's own backup is made by `apply` (the whole target series and metadata, SHA-256 manifest, read back) into `--backup-dir`; give a directory on the host that survives an add-on restart and copy it offline afterwards.

## 3. Dry run and review

    python3 -I - plan --url http://supervisor/core --preset ecco-energy --device-prefix <site> < ha_stats.py

- [ ] Exit 0. All six pairs `OK` (or `NOOP` if already done). No `REFUSED` line.
- [ ] Per pair: the planned range starts at the first hour of the old series and ends the hour BEFORE the first live row of the alias; `bridge needed`.
- [ ] Notes read and understood: gaps (hours missing in the source stay missing; their energy lands in the next row's change), counter resets, anchoring.
- [ ] The overlap lines (old ids against each other, or against the alias's live rows) show 0 bad blocks. Any bad block: stop and look.
- [ ] No `ENERGY_DASHBOARD_CHANGES` and no `DOUBLE_COUNT_RISK`.
- [ ] Record the `plan digest` (64 hex characters) AND the `--until` limit the plan prints. This is what the owner approves; the tool refuses to apply anything else. Pass the same `--until` to `apply` (and to `verify`), otherwise the digest changes when the next hour completes and the go has to be asked again.
- [ ] OWNER GO for this digest (separate authorisation, per session).

## 4. Apply (history)

    python3 -I - apply --url http://supervisor/core --preset ecco-energy --device-prefix <site> --until <the limit of the plan> --backup-dir <dir> --confirm-digest <digest> --yes-write < ha_stats.py

- [ ] Exit 0 and `written` equals the planned rows for all six; `energy_snapshot_equal` is true (the Energy dashboard's day totals did not move).
- [ ] Exit 5 (interrupted, or a chunk not readable in time): do NOT improvise. Check Home Assistant is running, then run the same command again; it resumes. Report the exit 5 first.
- [ ] Any other non-zero exit: stop, report, do not retry with another tool.

## 5. Bridge (the join)

    python3 -I - bridge --url http://supervisor/core --run-dir <dir>/run_<stamp>_<id> < ha_stats.py          # dry run: shows the lift per pair
    python3 -I - bridge ... --yes-write --confirm-digest <bridge digest> < ha_stats.py

- [ ] Dry run: `OK` for each pair with a plausible delta (about the energy of the old series: some hundreds to thousands of kWh), or `NOOP` if the alias has no live row yet (then wait for the next 5 minute row and repeat).
- [ ] `BRIDGE_ACROSS_RESET` or `NEGATIVE_CHANGE`: stop and report; the join is then done by hand with the owner.
- [ ] After the apply: run it again: `NOOP` (already bridged).

## 6. Verify

    python3 -I - verify --url http://supervisor/core --preset ecco-energy --device-prefix <site> --run-dir <dir>/run_<stamp>_<id> < ha_stats.py

- [ ] Exit 0, every pair `complete`, `conservation` worst difference below 1e-6 for day and month.
- [ ] `energy_dashboard_unchanged` true.
- [ ] Wait for the next full hour: the alias's first hourly rows after the bridge must show a change near the counter's real step (not negative, not a spike).
- [ ] Production Power Flow: This week, This month, This year show the old days; compare one day total with the Energy dashboard's figure for the same day (they differ only by the 0.1 kWh rounding of the alias).
- [ ] Developer tools, Statistics: no new "unit changed" or "no state" issue for the six aliases.

## 7. Rollback (only on the owner's word)

    python3 -I - rollback --url http://supervisor/core --run-dir <dir>/run_<stamp>_<id> --yes-write < ha_stats.py

Undoes the bridge (newest first), clears exactly the imported hour range, restores rows an `--overwrite` replaced, and drops metadata the run created if nothing is left. It refuses (`TARGET_CHANGED_SINCE_IMPORT`) if a row in the imported range was changed by someone else.
Not covered: a Home Assistant "statistics fix" run by hand afterwards; restore from the host backup in that case.

## 8. After

- [ ] Report to the bridge and the status inbox: digest, run folder, exit codes, row counts, the verify output.
- [ ] Remove the add-on copy of the script and the backup directory from the host after copying them offline.
