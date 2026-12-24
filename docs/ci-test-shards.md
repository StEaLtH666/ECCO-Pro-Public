# CI test shards

The `offline-tests` job of `.github/workflows/validate.yml` runs one matrix leg per test root listed in
`tools/offline_test_roots.txt`. The root `home-assistant/tests` is too slow for one job (its 59 suites add up to about
13,700 s of suite time, one of them alone about 4,100 s; as one job it was cancelled at the 240-minute job cap), so it is
split into three shards, each its own leg and its own job. This note supersedes the `plan-tests` and `offline-tests` rows of
`docs/ci/PUBLIC_CI_BASELINE.md`, which describe one leg per root.

## How it works

* `tools/offline_test_weights.json` is plain ASCII data: `{"shards": {"<root>": N}, "default_weight_s": S, "weights": {"<suite path>": seconds}}`.
  Only the suites of the split root have weights (rounded seconds from a full local run); a suite without a weight counts as
  `default_weight_s` (300), so a new suite is placed in exactly one shard without anyone editing the file.
* `python tools/run_offline_tests.py --list-matrix-json` (run by `plan-tests`) prints one `{"root", "shard": "K/N", "name"}` object per
  root and shard, in roots-file order; the job is named `Offline tests (<name>)`. `--list-roots-json` is unchanged.
* `python tools/run_offline_tests.py --root <root> --shard K/N` runs shard K. The split is a pure function of the suite paths and the
  weights: suites sorted by (weight descending, path) go one by one into the currently lightest shard (ties: lowest shard number).
  Inside a shard the suites run in path order. Without `--shard` the whole root runs, as before; `--all` always runs whole roots.
* The job cap (240 minutes), the per-suite timeouts (by root), `--parallel 2`, `fail-fast: false` and the action pins are unchanged.
  `ci-ok` still needs the `offline-tests` result to be `success`, so a failed, skipped or cancelled shard fails it.

## Fail closed (exit 2, nothing run)

A missing or unreadable weights file, one that is not plain ASCII or not valid JSON, a repeated key, an unknown or missing top-level
key, a weight or shard count that is not a positive number or integer, a `shards` entry for a root the roots file does not list, a
shard count above the root's number of suites, a `--shard` that is not `K/N` with 1 <= K <= N, an N that differs from the declared
count (so a wrong command line cannot run a subset), and `--shard` without `--root`. A weight naming no existing suite is ignored.

## Keeping the split balanced

`tools/tests/test_run_offline_tests.py` checks on the real tree that every root's shards are an exact partition of its suites and
that the three shards of `home-assistant/tests` carry summed weights within 15 percent of each other. After adding or re-timing
large suites, refresh their entries in the weights file from a full local run; the split recomputes itself. To split another root,
add `"<root>": N` to `shards` (and weights for its suites) and update the explanatory comment in `validate.yml`.
