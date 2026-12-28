# Post-export edit layer (PEX)

Schema `ecco-pex/1`. Foundation entry: `pex0`. Code: `registry/tests/_pex.py`, `registry/tests/_pex0_scope.py`.
Proofs: `registry/tests/test_pex_transition.py` and `registry/tests/test_pub0_transition.py`.

## Why it exists

This repository was published as the `pub0` export of the project's earlier private development tree. `pub0` is a declared,
exact, reversible transition: its manifest (`registry/tests/fixtures/pub0_manifest.json`) records the result hash of every file it
sanitised (57 files: Home Assistant packages, the dashboard, several test suites, the capability registry and some tools).

Those files are therefore **frozen**. Editing one directly makes the `pub0` proof fail, and that is correct: the proof says that the
published files are exactly the export. The manifest cannot be regenerated here, and re-hashing an older pin is never allowed (see
[CONTRIBUTING.md](../../CONTRIBUTING.md)).

PEX is the supported way to change a frozen file after the export. Every such change is declared as a **post-export chain entry**.
The proofs then undo the declared changes exactly and check that what remains is still the `pub0` export, byte for byte.

## What is frozen

- Every `pub0` target that is not already pinned by the scope chain. The pinned artifacts (firmware YAML, durable headers, capability
  registry, transaction state machine, `deployment/ha-manifest.yaml`) keep their own chain mechanism.
- The enrolled files, whose export-era content older suites pin. The list only grows with such evidence, by an owner decision
  (O3):
  - `VERSION.yaml`;
  - since `esb1` (O3 amendment): the Energy Actions card's `package.json`, `package-lock.json` and built bundle
    `dist/ecco-energy-actions-card.js`, which the FB-B3 / FB-C3 card-folder pins and the lic0 proofs pin;
  - since `ovw1` (O3 amendment, 2026-10-09): the same card's `src/ecco-energy-actions-card.ts` and `src/config.ts`, pinned by
    the same card-folder pins and lic0 proofs (the card's `README.md` is a `pub0` target, frozen already).

The `pub0` state of a frozen file is its manifest result hash, read from the manifest and never typed by hand. For an enrolled
file it is the recorded hash of the file at the export commit (883068d).

## Making a change to a frozen or chain-pinned file

1. Make the change on a branch, as usual.
2. Add one module `registry/tests/_<id>_scope.py` with the exact `(before, after)` pairs of every edit. Generate the pairs from the
   real diff and check that they round-trip. Each reverter must expose its pairs as `.edits`.
3. Append one `Entry` at the end of `POST_EXPORT_ENTRIES` in `registry/tests/_scope_chain.py`:
   - `reverts` and `checkpoints` for the chain-pinned artifacts it edits;
   - `frozen_reverts` and `frozen_checkpoints` (the sha256 after the change) for the frozen files it edits;
   - its counted deltas and other declarations, exactly as for any chain entry;
   - its `fingerprint`, computed with `_pex.fingerprint()`. It hashes the previous entry's fingerprint, so an older entry cannot be
     rewritten without changing every later one.
4. If an older suite pins the export-era state of a file you change, read that pin through `_pex.as_of_pub0(...)`. Mark the line
   with a `PEX` comment, and add it to the ledger in `test_pex_transition.py`. Checks that protect live behaviour (safety, privacy,
   control surfaces) keep reading the live file. Declaring an edit never switches them off.
5. Use a neutral, versioned entry id (for example `dtgp1` or `hd1`). Order is merge order on `main`. If another entry lands first,
   rebase and regenerate your pairs, checkpoints and fingerprint on top of it. Never edit an entry that is already merged.

## What the proofs check

- Every post-export edit is exact: one altered character, a missing hunk or a duplicated hunk is refused.
- Every entry reproduces its recorded checkpoints, and undoing it lands on the declared state before it.
- Live files are exactly the newest declared state: an undeclared edit to any frozen or chain-pinned file fails.
- Undoing every entry reproduces the 57 `pub0` result hashes byte for byte, and `test_pub0_transition.py` proves `pub0` on that state.
- No post-export hunk and no added file spells a private value.
- The `pub0` module, its manifest and every scope module that existed at the export are byte-identical to the export.
- The pre-export chain record is unchanged, and the `pub0` proof file is hash-pinned after `pex0`.
- The fingerprints are hash-linked back to the `pub0` manifest fingerprint.

## What pex0 changed

`pex0` added the layer and its proofs. It also routed the export-era pins of three older suites through `_pex.as_of_pub0`:

- `test_fallback_recovery_dashboard.py`;
- `test_ecco_fallback_packages.py`;
- `test_ecco_shadow_check_ux.py`.

The routed pins cover:

- the dashboard history and view list;
- the Energy Actions block;
- the manifest's package count and release string;
- the `VERSION.yaml` facts;
- the set of packages that one control-surface pin covers. A package that a post-export entry declares as added is not part of
  it; the package contents are still read live.

The view-list pins kept their live part as a new live check: Fallback / Recovery, Safety and Manual Controls stay consecutive.

Two suites now read their historical baselines through the tree's full chain, so a later declared edit to a chain-pinned file is
undone first:

- `test_fallback_live_match.py`, for its one as-of measurement;
- `test_fbd1_liveness.py`, for its pre-FB-D1 firmware baseline.

`pex0` changed no firmware, Home Assistant package, dashboard, manifest or registry content.

## What esb1 changed

`esb1` builds the Energy Actions card with esbuild 0.28.1 (`registry/tests/_esb1_scope.py`, proofs in
`registry/tests/test_esb1_transition.py`). The bundle's executable code is byte-identical; only its trailing Lit licence block is
regrouped. Its frozen edits are the three enrolled card files and one routing in each of the three suites that pin the card
folder's FB-B3 state: their folder pin now reads a frozen card file as of `pub0` and every other file live, and the pinned value
is unchanged. `test_lic0_transition.py` reads the lic0-era card files the same way; its live licence checks still read the live
files.

## What acfg1 changed

`acfg1` puts the read-only Advanced / Experimental Configuration card on the dashboard (`registry/tests/_acfg1_scope.py`). Its
chain-pinned edit is one `frontend_assets` stanza in `deployment/ha-manifest.yaml`. Its frozen edits are:

- the dashboard: section 13 of the Inverter / Advanced view, and the v7.19.0 header note;
- `VERSION.yaml`: dashboard 7.19.0, staged;
- one edit in each of the two suites that pinned "exactly two frontend assets" on the live manifest. That count is an FB-B1 /
  FB-B3 fact, so it now reads the manifest as of `pub0`, and the pinned values are unchanged.

The card's own suite pins the live integration: one use of the card, one manifest stanza and the declaring entry.

## What ovw1 changed

`ovw1` rebuilds the dashboard's Overview view as nine sections (`registry/tests/_ovw1_scope.py`, proofs in
`registry/tests/test_ovw1_transition.py`). It edits no chain-pinned artifact: the manifest is untouched. Its frozen edits are:

- the dashboard: the v7.20.0 header note, and the whole Overview view block as one pair (the compact status banner keeps the
  hero's state machine, pills and vocabulary verbatim and adds the Dump to Grid lease states and both recovery-state sensors as
  inputs; the Energy Flow card's configuration is byte-for-byte the previous one; the Energy Actions card uses its new `layout: tabbed` and is followed
  directly by the Known-Good Profile bar; the Weather & Solar card's solar strip and compact daily layouts; one merged System
  Health card). Every other view is byte-identical;
- `VERSION.yaml`: dashboard 7.20.0, staged;
- the Energy Actions card's `src/ecco-energy-actions-card.ts` and `src/config.ts` (the presentation-only `layout` option; newly
  enrolled, see above), its `README.md` (a `pub0` target) and its rebuilt bundle `dist/ecco-energy-actions-card.js` (enrolled by
  `esb1`);
- one routing in each of the three suites that pin the card folder's FB-B3 state: their folder pin skips the files a post-export
  entry adds (`src/trackSelection.ts`, `test/trackSelection.test.ts`), so the pinned value is unchanged. Every changed card file
  is enrolled and read as of `pub0`. `test_lic0_transition.py` skips the added files the same way, and its two folder pins keep
  their values.

The card's `callService` sites and `(domain, service)` pairs are unchanged; the new tab selection module has no regex literal and
no runtime import. `ovw1` changed no firmware, Home Assistant package, deployment, registry or behaviour.

Deployment order for dashboard 7.20.0: the Weather & Solar bundle (a manual Lovelace resource, not in the manifest) and the rebuilt
Energy Actions bundle (listed in the manifest; bump the resource URL's `?v=` so browsers reload it) go first, then the dashboard.

## What acs0 changed

`acs0` adds Advanced Configuration Stage 0, a guarded owner edit of one TOU slot's target SOC (`registry/tests/_acs0_scope.py`, proofs
in `home-assistant/tests/test_ecco_tou_target_soc_edit.py`). Its chain-pinned edit is one package stanza in the manifest. Its gate reads
six reserved fallback / failback entity ids, so it carries the owner-approved token amendment (Option A, 2026-10-12):

- `banned_files`: exactly its three files (the package, its dongle model and its suite);
- three frozen edits, one per older suite whose exact reserved-token allowlist it amends: `test_fallback_profile_schema.py`,
  `test_fallback_recovery_dashboard.py` and `test_fallback_save_scope.py`. The FB-C3 strict rule exempts exactly the shadow State id
  in the three files; the FB-B3 holder scan exempts exactly the six ids in the package and keeps its four-file list; both carry an
  exactness proof. The exact declared list and the save-scope union name the three files;
- one ordinary edit of the same kind to `test_fallback_live_match.py` (not frozen); its pairs are recorded in the scope module.

As of `pub0` each amended suite is the export byte for byte. `acs0` changed no firmware and no write surface.

## What ovw2 changed

`ovw2` is the Overview V2.1 polish and accuracy pass (`registry/tests/_ovw2_scope.py`, proofs in
`registry/tests/test_ovw2_transition.py` and, for the changed dashboard JavaScript run under node,
`home-assistant/tests/test_ecco_overview_v21.py`). It is display only and edits no chain-pinned artifact: the manifest is untouched.
It edits two files that were already frozen, so nothing new is enrolled:

- the dashboard: the v7.21.1 header note and the card edits listed in the scope module. ECCO Today and Smart Charge Strategy count
  only the solar that can arrive before their target time and show an unavailable state instead of NaN; the Overview's Battery
  estimate becomes Battery outlook; Today so far and Coming up are new read-only cards; the dead SOC Model chart series is removed
  and a chart data-status strip added; the 7-day outlook score reads the entity ids that exist; the static reserve texts show the
  live ECCO reserve setting. Coming up appears twice, each copy with one Home Assistant screen `visibility` condition: in the
  right-hand column at `(min-width: 1696px)` and under Electrical detail at `(max-width: 1695px)` (1440 px of content, where the
  sections view switches to four columns, plus the 256 px sidebar). The animated Energy Flow card, the status banner, the Energy
  Actions section and four views are byte-identical to the dashboard as of `fps1`; the Battery outlook card also keeps `fe1`'s one-line
  "Time to reserve" (read from `sensor.ecco_battery_time_to_reserve`) and the Energy Flow card keeps `fe1`'s `time_to_reserve` line;
- `VERSION.yaml`: dashboard 7.21.1, staged (`tested_in_home_assistant` stays false).

`ovw2` was first made on `f0ddeb4` (as of `ovw1`) and re-chained onto public main `451f0c24`, after `acs0`, as the fifteenth
post-export entry; its scope pairs, checkpoints and fingerprint were regenerated for that parent. It changed no firmware, Home Assistant
package, deployment, registry, Intelligence or ecco_core file, and adds no service
call. The earlier suites read the dashboard as of their own entry, so `test_ovw1_transition.py` no longer asserts that `ovw1`
is the last chain entry (its position and parent are pinned instead).

## What hd1 changed

`hd1` makes the canonical house load trustworthy (`registry/tests/_hd1_scope.py`, proofs in
`home-assistant/tests/test_ecco_house_power_hd1.py`, details in [docs/HOUSE_LOAD_HD1.md](../HOUSE_LOAD_HD1.md)).
It edits no chain-pinned artifact; the manifest is untouched because the canonical package is already deployed.
Its frozen edits are:

- the canonical package: a header note, and the house block replaced by the model entity and the derived
  `sensor.ecco_house_power`;
- the core package: the House Load Snapshot and the Model Inputs Ready gate read the canonical house load;
- the dashboard: 16 house-load reads move from the native load to the canonical one, and 7 runtime blends use their
  average alone while it is unavailable. The Inverter / Advanced register table still shows register 178;
- the Battery Outlook learning task: 0 W samples are excluded from the load profile, and no history is rewritten;
- `registry/system_health_checks.yaml`: the designed canonical-vs-raw check records the hd1 exception.

`hd1` changed no firmware, inverter write path, write surface, FE-1 package or Energy Flow card.

## What acs1 and acs1c changed

`acs1` (the guarded TOU settings editor, `registry/tests/_acs1_scope.py`) and `acs1c` (its cyclic start-time correction,
`registry/tests/_acs1c_scope.py`) edit no chain-pinned and no frozen file: the package they change
(`home-assistant/packages/ecco_tou_target_soc_edit.yaml`) is an `added_files` entry of `acs0`, neither pinned nor frozen, so neither
entry can hold a reverter for it. Each records its edit as an invertible exact-replacement transform instead, proven both ways by
`home-assistant/tests/test_ecco_tou_slot_settings_edit.py`: `acs1` as `render_stage1(<Stage 0 text>)` (62 pairs,
`home-assistant/prototypes/acs-stage1/acs_stage1_transform.py`) and `acs1c` as `render_cyclic(<Stage 1 text>)` (21 pairs,
`acs1c_transform.py`), the acs1 record unchanged. Both declare only the files they add and their fingerprint. Details:
[acs-stage1-integration.md](acs-stage1-integration.md) and [acs1c-cyclic-tou.md](acs1c-cyclic-tou.md). Neither changed any firmware,
inverter write path, write surface, manifest stanza or reserved-token allowlist.

## What acs1x changed

`acs1x` (the midnight-crossing hold, `registry/tests/_acs1x_scope.py`) adds one refusal to the same package: a start-time edit that would
move the midnight crossing to another slot boundary is refused in all four copies of the gate, and four refusal texts are rewritten so that
every value written to the result helper fits. Like `acs1c` it records its edit as a third invertible transform, `render_crossing(<acs1c
text>)` (12 pairs, `home-assistant/prototypes/acs-stage1/acs1x_transform.py`), proven
both ways by the Stage 1 suite, the acs1 and acs1c records unchanged; it declares only the files it adds and its fingerprint (sealed on
`acs1c`). No firmware, inverter write path, write surface, manifest stanza or reserved-token allowlist changed. Details:
[acs1x-crossing-hold.md](acs1x-crossing-hold.md).

## What ovw3 changed

`ovw3` puts the read-only ECCO 3D Energy Flow card (`frontend/ecco-flow-3d-card`, V2; sources and bundle unchanged) on the Overview
(`registry/tests/_ovw3_scope.py`; its integration is pinned by `tools/tests/test_flow_3d_card.py` [8]). It edits no chain-pinned
artifact: the card loads through the Lovelace resource the ECCO 3D Preview dashboard already registered, so the manifest gains no
stanza. Its frozen edits are:

- the dashboard: the v7.23.0 header note, and the card of Overview section S3, where the 3D card replaces the 2D Energy Flow card,
  configured as the card's example (the preview's configuration, generic entity naming) plus the 2D card's grid layout (not its
  `card_mod` style: the 3D card styles its own card). Every other section and view is byte-identical;
- `VERSION.yaml`: dashboard 7.23.0, staged (`tested_in_home_assistant` stays false).

One older pin is routed: the FE-1 suite's dashboard wiring pins (`home-assistant/tests/test_ecco_battery_runtime.py` [13]) read the
2D card, so they read the dashboard as of `acs1x` (one `PEX`-commented `as_of`, in the ledger), and two new live checks require the
Overview's one flow card, 2D or 3D, to read the time-to-reserve sensor and to understand the package's statuses. The Stage 1 suite
(`home-assistant/tests/test_ecco_tou_slot_settings_edit.py`) pinned `acs1x` as the last chain entry; it now pins it as followed by
`ovw3`, as it did for `acs1c` when `acs1x` arrived.

`tools/ecco_deploy_preflight.py` knows the card (`flow-3d`) but leaves it out of its default card list, so a plan stages no copy of
the shared bundle and plans no resource change for it. The dashboard-only plan and the read-only resource prerequisite (which the
plan does not check) are in `frontend/ecco-flow-3d-card/INSTALL_PREVIEW.md` section 7. `ovw3` changed no firmware, Home Assistant
package, deployment, registry, Intelligence or ecco_core file, and adds no service call.

## What epc1 and epc2 changed

`epc1` and `epc2` (`registry/tests/_epc1_scope.py`, `_epc2_scope.py`) declare the two-master-card energy-control work on the Energy Actions
card and the dump schedule package.

- `epc1` (stage 2, read-only plan views): the card's `README.md`, `src/config.ts` and `src/ecco-energy-actions-card.ts`, all frozen, and
  the files it adds (the plan sources and their tests, the plan-core package and its tests). The card's `tsconfig.json` is left at its export
  state: enrolling it needs an owner decision (an O3 amendment) AND edits of eight pin assertions in seven suites (measured on 18 Nov 2026 in a
  scratch copy: the `len(_pex.ENROLLED) == 6` pins of `test_ovw1_transition`, `test_ovw2_transition`, `test_ecco_battery_runtime`,
  `test_ecco_intelligence_package`, `test_ecco_dump_to_grid_schedule_reliability` and `test_ecco_free_power_schedule_reliability`, and the exact
  ENROLLED set and the 62-file FROZEN count of `test_pex_transition`), so the strict type check of the card with the plan core lives in
  `frontend/ecco-plan-core/tsconfig.card.json` instead. The enrolment stays OPEN.
- `epc2` (stage 3, guarded overrides): the same three card files again, the rebuilt `dist/ecco-energy-actions-card.js` (it was stale since
  the export: the rebuild also carries every source change since), the scheduled Dump to Grid package (frozen: refuses during an override,
  raises the Stop SOC to the effective reserve) and, chain-pinned, the deployment manifest (two package stanzas). Added: the plan helper
  package, the guarded start package, their suites and the card's control sources and tests.

No firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte changes, and no new Modbus operation.

## What epc3 changed

`epc3` (`registry/tests/_epc3_scope.py`) declares only added files: the Gentle Smart Charging controller model in the plan-core package
(`src/gentleController.ts`), its closed-loop battery simulator (`test/support/batterySim.ts`) and its suite (`test/gentleController.test.ts`).
The plan-core `README.md` and `src/index.ts` it also touches are epc1 added files, so no reverter or checkpoint is needed. No firmware,
Home Assistant package, deployment, registry, Intelligence or ecco_core byte changes, there is no Modbus operation and no service call: the
model returns data and says `actuationSupported: false`.

Gentle Smart Charging v2 (18 Nov 2026) changes the CONTENT of those same three added files and of the plan-core `README.md` only: no file is added, so `epc3` is not re-sealed and no declaration changes. It stays read only (`actuationSupported: false`, `guarantee: 'NONE'`); no firmware, Home Assistant package, deployment, registry, Intelligence or ecco_core byte changes, no Modbus operation and no service call.

## 18 Nov 2026: the OVW1 pin correction, the Stage 3 limitation text and the bundle rebuild

- **`test_ovw1_transition` [1] and [2] (owner decision of 17 Nov 2026).** The card folder as of ovw1 has 28 Git-tracked files. After `epc1` and `epc2`
  added card files, the suite counted every tracked file and failed. It now sets aside exactly the files that a post-export entry NEWER than ovw1
  declares as added (read from the chain: `LATER_ADDED`, four lines, no new `_pex` call, so the PEX ledger is unchanged). Every frozen file's
  sha256, the 28-file count, the folder hash, the 26 pre-ovw1 file set and ovw1's fingerprint stay pinned; an undeclared added file, a removed
  file, an altered frozen file, an altered declaration and a re-ordered chain still fail (regression table in the status update).
- **Stage 3 limitation text.** The overrides are a partial protection (release gate RG-ST3). The same sentence stands in the card's visible
  Quick overrides block (`START_BUTTON_LIMITATION` in `src/plan/controls.ts`), the card README (an edit of epc2's README pair), the plan-core README
  and the headers of the two Stage 3 packages; `home-assistant/tests/test_ecco_stage3_limitation.py` (added by epc2) requires it word for word in
  each place and in the bundle, and that the card adds no service call or write path. The Start button itself is not bound by this: that needs a
  firmware gate (a flash), approved separately.
- **Bundle rebuild and re-seal.** `dist/ecco-energy-actions-card.js` was rebuilt (`node build.mjs`, esbuild 0.28.1, twice, byte-identical). A rebuild of
  the `HEAD` sources alone would already differ from the committed bundle in minifier names, because `epc3` made `ecco-plan-core/src/index.ts`
  re-export the controller model; the sources of `53326f2` reproduce the committed bundle byte for byte. `epc2`'s README and bundle pairs and
  checkpoints were regenerated and `epc2` was re-sealed, then `epc3` (its parent link changed).

## What ptt1 changed

`ptt1` keeps the shared tooltip of the `Power Flow Today` chart inside its card and the viewport (`registry/tests/_ptt1_scope.py`; pinned by
`home-assistant/tests/test_ecco_power_chart_tooltip.py`). The chart (`custom:apexcharts-card`) exists three times in the dashboard (Overview,
Intelligence, System; identical but for the chart height and `grid_options`). ApexCharts places its five-reading tooltip from the plot grid only
and the card's `overflow: hidden` clips it, so on the Overview chart the last reading (SOC) was cut off. It edits no chain-pinned artifact. Its one
frozen edit is the dashboard: one `apex_config.chart.events.mounted` EVAL string per chart (the chart already evaluates EVAL strings for its
TOU annotation). The dashboard version is not bumped (the precedent is `wsc1`, which changed the dashboard without a version bump of its own),
so `VERSION.yaml`, the header notes and the v7.23.0 pins are untouched.

The code is one pure function, `fit(rect, pointer, bounds, gap)`, and a small glue: a `MutationObserver` on the chart sees ApexCharts position
the tooltip (`.apexcharts-tooltip`), computes the tooltip's rectangle from its `style.left` / `style.top` (the target of ApexCharts' 0.15 s
transition, not the animated rectangle), intersects the card (`ha-card`) with the visual viewport, inset by 4 px, and moves the tooltip the
shortest way inside; only if that move would put it under the pointer is it put beside (left or right of) the pointer, or above / below it,
whichever side was already its own and fits. A tooltip that is already inside is never touched (no loop); bounds smaller than the tooltip
align it to their top left. The pointer is tracked from `mousemove`, `touchstart` and `touchmove` on the chart. Window `scroll` and `resize`
re-run the placement of a visible tooltip. Clean-up: a re-render on the same element replaces the previous instance, `chart.destroy()` is
wrapped to abort every listener and the observer, and the window listeners remove themselves when the card is detached. It writes only
`style.left` and `style.top`: never the tooltip's content, class or styling. ZERO firmware, Home Assistant package, deployment, registry,
Intelligence or ecco_core change, ZERO Modbus operation, no service call, no entity, no network access.

The code reads `window.visualViewport` and the card's DOM; it cannot see a clipping ancestor other than `ha-card` (a sticky Home Assistant
header over the top of the view is not subtracted from the visible area).

## What ovw4 changed

`ovw4` sets the Stage 3 plan options on the Overview's one Energy Actions card in the repository's own dashboard
(`registry/tests/_ovw4_scope.py`; pinned by `home-assistant/tests/test_ecco_energy_actions_plan_options.py`): `show_plan: true`, the `plan` block
(`entity_prefix`, the generic quoted default device slug that `tools/ecco_site_render.py` renders per site exactly as it does for the TOU Settings
cards, and `reserve`, the owner's reserve helper) and `dump_to_grid.guarded_start`. Before it the options existed only on a production dashboard, so
a render of this repository differed from it and a whole-file dashboard deploy would have removed them. It edits no chain-pinned artifact; its one
frozen edit is the dashboard (two exact (before, after) pairs). The dashboard version is not bumped (the precedent is `wsc1` and `ptt1`). The site
policy's protected layer (the Overview's flow card) is byte-identical, so the preservation gate's hash for it is unchanged. ZERO firmware, Home
Assistant package, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, no service call of its own.

## What ovw5 changed

`ovw5` gives the Solar series of each of the three `Power Flow Today` charts its own `group_by` block in the repository's own dashboard
(`registry/tests/_ovw5_scope.py`; pinned by `home-assistant/tests/test_ecco_power_flow_solar_fill.py`): `func: avg`, `duration: 5min`,
`fill: last`; four lines per chart, twelve in all. The SOC series of the same charts already has such a block. The change was applied to the
production Overview on 25 Nov 2026 first (the owner saw the tooltip list Solar alone); until this entry the repository's dashboard still had the
old text, so a whole-file dashboard deployment of a render of this repository would have put it back. It edits no chain-pinned artifact. Its one
frozen edit is the dashboard: ONE exact (before, after) pair (the Solar series, and the same with its `group_by`), found and made exactly three
times, once per chart. The post-export layer requires every declared hunk to occur exactly once, so the pair is declared as three hunks, each
reaching back through its own chart's grid options, title and series list; that also makes each occurrence provably the Solar series of a
`Power Flow Today` chart. The dashboard version is not bumped (the precedent is `wsc1`, `ptt1` and `ovw4`). The site policy's protected layer (the
Overview's flow card) is byte-identical. ZERO firmware, Home Assistant package, deployment, registry, Intelligence or ecco_core change, ZERO Modbus
operation, no service call, no entity, no network access.

**Why.** apexcharts-card (a third-party card that is not part of this repository; the installed 2.2.3, read from its source) shows the shared
tooltip with every series only while all series have the same time points; when one series has fewer, it falls back to the series nearest the
cursor. Every series of the chart is grouped per 5 minutes with `fill: 'null'` (an empty bucket becomes a null point) and the card drops the
trailing buckets of a series that hold no value (empty, or a single null point). Whenever the PV reading did not change inside the newest bucket
(evening and night) the Solar series ended one bucket before the others and the tooltip listed Solar alone. With `fill: last` an empty bucket
takes the last known value, so Solar ends with the others. Only the Solar series changed: House, Battery and Grid keep `fill: 'null'`, SOC keeps
its own `fill: last`.

**The trade-off (recorded, not removed).**

- `fill: last` has no age limit: the card offers `last`, `zero` and `null` only. A reading that keeps its last value (a held, stale value) is
  drawn flat, exactly as a steady reading would be; with `fill: 'null'` such a case showed a gap only because its bucket was empty, which is the
  very artefact that broke the tooltip. A stuck but held PV value is therefore not distinguishable from a steady one on this chart.
- An entity that goes `unavailable` still draws a gap. The card turns a state that is not a number into a null point; that makes its bucket
  non-empty, so it is not filled, and the empty buckets after it take that null as their last value, so the gap lasts until a number arrives.
  `fill: last` does not turn an outage into a flat line.
- Only buckets up to now are filled; the rest of the 24 hour span stays empty.

**A future freshness limit (not built).** The card has no age bound, so a bounded fill cannot be set on the chart alone (a bounded `last` for
Solar with `fill: 'null'` for the other four series is not possible). The option is a template sensor, used as the Solar series' entity with
`fill: last`, that reports `unavailable` unless the dongle's telemetry is live: `binary_sensor.<slug>_telemetry_online` is on and
`sensor.<slug>_last_telemetry_update` is no older than about 180 s. An outage and stale telemetry would then both draw a gap. It costs one new
Home Assistant package entity and a dashboard series-entity edit, that is another gated dashboard change and another post-export entry. It is not
built, not part of ovw5, and needs the owner's go like any dashboard change.

## What epc4 changed

`epc4` (`registry/tests/_epc4_scope.py`) declares ONE frozen edit: the Energy Actions card's rebuilt `dist/ecco-energy-actions-card.js` after the
Gentle Smart Charging work (the model review fixes G1 to G7 and the model constraints from the offline limits and authority resolution, 20 to 24 Nov
2026). It sits AFTER `ecf1` in the chain (`epc3`, `ecf1`, `epc4`): its pairs run from the bundle `ecf1` declares (the card corrections) to the bundle
the combined sources build, and its fingerprint is hash-linked to `ecf1`'s. The card never calls the model, but plan-core's index re-exports it and the
bundler keeps the model's top-level constants (the default parameters, the default policy, the provenance table and the call that builds it, and now the
max-charge-power basis table and the four actuator profiles). The Gentle work changed them, so a build of the sources is no longer byte-identical to the
bundle `ecf1` declares. The change is declared by a NEW entry instead of re-sealing `ecf1`: `ecf1` stays exactly as the card-corrections branch has it, so
that branch can go to production first and this one can be stacked on it later; undoing `epc4` lands on `ecf1`'s bundle checkpoint byte for byte.

The module holds 987 exact (before, after) pairs, generated from the real diff and round-trip-checked: 12 are the model's constants and 975 are the
minifier's renames of short names that those constants shift. Measured: the same two source trees built with the identifier minifier switched off differ in
17 regions, all inside the model's constants; and with the one file `src/gentleController.ts` put back to its text at `ecf1`'s tip, the combined tree builds
`ecf1`'s bundle byte for byte (`gentleAdvice.ts`, `gentleNight.ts` and `time.ts` add not one byte). The plan-core files the Gentle work adds or edits are
`epc1` / `epc3` added files or lie outside every pinned set, so their content is not declared. No firmware, Home Assistant package, deployment, registry,
Intelligence or ecco_core byte changes, no Modbus operation, no service call; the model stays read only.

The rebuilt bundle and the entry are ONE commit: dropping both returns to the bundle `ecf1` declares, which is consistent and just as inert. If `ecf1`
(the card corrections) or an older entry changes, the bundle is rebuilt from the new sources, the pairs and the bundle checkpoint are regenerated and
`epc4` is sealed again (its parent link changed); nothing else moves.


## What gcl1 changed

`gcl1` (`registry/tests/_gcl1_scope.py`) is the Gentle Smart Charging executor `gentle_charge` (register 230 only), steps S1 and S3. It ADDS files: the pure decision core `firmware/include/ecco_gentle_charge.h` (the 16-byte durable record and its three NEW tags `ecco_gentle_charge_data_v1`, `ecco_gentle_charge_valid_v1`, `ecco_gentle_charge_retry_v1`, the constants and the constexpr decision functions; the reason enumerator for an accepted request is `R_ACCEPT`, NOT `R_OK`: the ESP32 toolchain's `<unistd.h>` defines `R_OK` as a macro and the first S3 compile failed on it), its Python mirror `registry/gentle_charge_model.py`, the shared vectors, the host harness, the mutants, the core suite `registry/tests/test_gentle_charge_core.py`, the executor suite `registry/tests/test_gentle_charge_executor.py` and the simulator extension `registry/tests/_gentle_sim.py`. It EDITS the firmware YAML with 42 exact (before, after) hunks (`_gcl1_scope.EDITS`, the single source of truth; `pre_gcl1_firmware` reproduces the fcp2 firmware byte for byte): the Gentle globals, entities, buttons, the plan API action (appended AFTER the three existing actions), nine scripts (after the last Dump script), one 15 s watchdog (second to last: after every older 15 s watchdog, before the Manual TOU staging tick that must stay last), the boot recovery block and the include of the new header; the safety census, the lock escalation and lock age and the RTC lease predicate each gain the Gentle flags; and the mutual-exclusion gate terms (Free Power START, Dump START, six manual TOU applies, the register 244 proof apply, seven Apply buttons). The Gentle terms are placed so that older exact pins keep their text: the six manual TOU applies carry them AFTER Manual TOU Phase 1's contiguous gate block and the Gentle message branch BEFORE its rejection chain; the Free Power START carries them AFTER the metadata-corrupt term (not between the Dump terms and the fail-closed comment the Assurance Lab anchors on); the RTC predicate carries them on their own line before `dump_restore_requested`. The Free Power / Dump START and register 244 apply refusal CHAINS get no new text (the Home Assistant schedule packages model those texts in the firmware's own order). It also edits the chain-pinned `registry/transaction_state_machine.py` (two declarations, `_gcl1_scope.TSM_EDITS`, its own reverter and checkpoint). The measured deltas are 9 scripts, 78 globals, 1 API action, 2 intervals, 8 sensors, 8 binary sensors, 5 text sensors, 2 switches, 4 buttons, 2 numbers, 18 commit_record, 1 load_record, 2 load_record_status, 2 Modbus writes (gentle_charge_apply, gentle_charge_restore: each ONE FC16 of ONE word at register 230) and 6 reads, the include and ONE substitution (`ecco_gentle_arm_window_ms`, the START arm window below; none changed or removed). The set of 30 written registers is unchanged (210, 211 and the TOU table are never written by the executor). `tags_declared` names the three tags, which the FB-A / FB-B0 collision accounting then counts as later tags. Older pins and helpers touched on purpose, each commented gcl1 (none weakens an assertion): `test_write_surface_invariants.py` (two new writers, both unarmed and completion-driven, the blind-spot map gains `gentle_operation_in_progress`), `tools/analyze_write_surface.py` (ownership, obligation and arm tuples), `ecco_core/authority.py` (one write authority; the ownership tuple), `test_write_surface_analyzer_fail_closed.py` (60 modelled writes, the per-script surface), `test_sg01_phase5_hardening.py` (the writers of register 230), `tools/tests/test_advanced_config_catalogue.py` (60 write actions), `test_fallback_nvs_keyhash.py` (the three tags; the two Gentle arms and two request numbers counted on their own, the historic count line byte for byte), `test_fallback_durable_model.py` (the Gentle header is a later header in the as-of-fbb0 tag accounting), `test_fallback_invalidate.py` and `_fbb2_gates_static.py` (a fourth API action is appended last), `test_dump_safety_fcp2.py` (reads the firmware as of fcp2 through the chain), `_dump_sim.py` and `_fbb_harness.py` (cut the Gentle boot block out of the on_boot lambda they transpile; `_gentle_sim.py` runs it), `tools/firmware_areas.yaml` (area free_power; one interval run, the text-sensor index anchor). NOT done here: the Assurance Lab's recorded baseline pins the firmware and the shared simulators, so `registry/tests/assurance_lab/test_lab_replay_corpus.py` failed its catalogue-baseline / tiered-drift rows (6 rows; its 313 replay checks held) at the executor commit; the separate lab re-record change (provenance only: all 145 corpus documents re-recorded without `--allow-digest-change`, no trace digest changed, catalogue regenerated; docs/dev/ECCO_ASSURANCE_LAB_V0.md section 11) closes them; the lab harness itself (`assurance_lab/_lab_fw.py`, `test_lab_selftest_firmware.py`) learned the new interval and its other suites pass. A capability-registry record for the new transaction is NOT added (it flows into the generated advanced-config catalogue and its pinned card bundle: a separate change). If another entry merges first, `gcl1` is sealed again (its parent link changed). ARMING: the START write enable (`gentle_charge_write_enable`, ALWAYS_OFF) is time-bound exactly like the Dump limits arm: it is valid for ONE START within `ecco_gentle_arm_window_ms` (60 s) of its `turn_on_action` stamp (`gentle_arm_ms`, RAM only, wrap-safe), the existing 5 s interval turns it off once the window has passed, and a START past the window is refused through the existing not-armed path, so a write enable left on by a Home Assistant or Wi-Fi failure can never authorise a later START (the recovery arm has no window, like its Free Power and Dump precedents). Nothing is armed, flashed or installed.

## What gha1 changed

`gha1` (`registry/tests/_gha1_scope.py`) is the Home Assistant side of the Gentle charge executor (Phase 2 step B; register 230 only; offline, not installed). It ADDS
`home-assistant/packages/ecco_gentle_charge.yaml`, its suite `home-assistant/tests/test_ecco_gentle_charge_package.py` and the two integration suites
(`test_ecco_gentle_firmware_contract.py`, `test_ecco_gentle_plan_acceptance.py`). It has one CHAIN-PINNED edit, the deployment manifest (one stanza with its comment
block, so the package is listed for the supervised install), and THREE FROZEN edits, each with its own reverter and its sha256 checkpoint in `registry/tests/_scope_chain.py`
(`GHA1.frozen_checkpoints`):

1. `registry/tests/test_fallback_recovery_dashboard.py`: the FB-B3 list of packages that call an esphome action names exactly three (the Gentle package carries no
   fallback token). One pair; `acs0` amended the same suite earlier, so `acs0`'s own round trip reads it as of `acs0`.
2. The Energy Actions card README (owner decision 8 of 3 Dec 2026): one paragraph says that an override holds back ECCO's own guarded Gentle charge start as well as the
   export starts, that the guarded start refuses a Skip tonight with the reason `SKIP_TONIGHT`, and that Skip tonight holds back a START only. One pair, from the README
   as `ecf1` declares it.
3. The rebuilt card bundle `dist/ecco-energy-actions-card.js` (the same decision): 172 exact (before, after) pairs from the bundle `epc4` declares to the bundle the sources
   build now (`node build.mjs`, esbuild 0.28.1, LF). 16 pairs change text (the override wording of `controls.ts`, including the fold "What quick overrides do", and
   `present.ts`, and the Skip tonight rationale of plan-core's `overridePolicy.ts`); 156 are the minifier's renames of short names that the longer strings shift. The pairs
   are generated from the real diff and round-trip-checked (apply lands on the bundle, undo lands on `epc4`'s bundle byte for byte). The card's behaviour, its closed list
   of service calls and its three declared ids are unchanged.

The card sources, plan-core's `overrides.ts` and `overridePolicy.ts`, their tests, the Stage 3 suite and the package `home-assistant/packages/ecco_plan_helpers.yaml` that carry
the same wording are `epc1` / `epc2` added files or lie outside every pinned set, so they need no reverter. The header of `ecco_plan_helpers.yaml` is the one
existing, deployed package this entry touches: the change is comment-only (no key, template or logic moves), but the file's bytes differ from a live copy, so the install
checklist lists it as comment-only with the copy optional. No firmware, registry data, Intelligence, `ecco_core` or `VERSION.yaml` byte changes and there is no Modbus
operation.

The fingerprint of `gha1` is sealed with `_pex.sealed` (`commit` and `note` are not hashed). It is sealed again if another entry merges first (its parent link
changes). The bundle and README checkpoints are tied to the current files: any further change to a card source needs new bundle pairs, new checkpoints and a reseal.

## What gcr1 changed

`gcr1` (`registry/tests/_gcr1_scope.py`) is the capability-registry record the schema requires for the Gentle charge executor `gentle_charge` of `gcl1` (register 230 only). It edits ONE chain-pinned file, `registry/inverter_capabilities.yaml`, with three exact (before, after) pairs (`_gcr1_scope.EDITS`, the single source of truth; `pre_gcr1_capabilities` reproduces the registry as of `gcl1`, which is the pub0 registry byte for byte, because no earlier entry edits it): the new record `gentle_charge_transaction` (inserted between `dump_to_grid_transaction` and `battery_soc`) and one added `shared_with` line on each of the two records that already claim register 230 (`grid_charge_current`, `free_power_transaction`), because the validator requires the sharing to be declared on all three sides. It ADDS two files: the scope module and the suite `registry/tests/test_gentle_capability_record.py` (73 checks: the record's fields, the register 230 claimants, every number against the Gentle header and the firmware substitution, the 28 entities and nine scripts against the firmware, the write surface from the analyzer, that no other record changed, the exact scope and chain entry, 17 record mutants and 9 validator mutants). The suite is listed in the PEX ledger (`test_pex_transition.py`), because it proves its own entry through `_pex`. NO firmware, Home Assistant package, dashboard, deployment or `ecco_core` byte changes and ZERO Modbus operations: the write surface is `gcl1`'s, unchanged.

What the record CLAIMS: the executor's source shape and its offline validation only. It is classed `W2`, `current_access: read_write` (a write path exists in the firmware source), `live_proof_status: documented_not_live_proven` and `recovery_implementation_status: implemented_not_live_proven`, one whole 16-bit register (230, width 1, never bits), a durable snapshot required and an exact reread. Its `safe_min` / `safe_max` (120 / 185 A) are the executor's commissioning floor and the largest original value it accepts, ECCO limits and not inverter limits; the 60 A hard design floor is stated as not validated and the absolute hardware maximum as NOT ESTABLISHED. What it does NOT claim: any live behaviour (the executor has never been flashed or armed), any hardware proof, any verified electrical meaning of the 11 kW import limit, or any change to another record's evidence (the two partner records keep `live_proven_write`; the only change to them is the added sharing line). It has no `ha_evidence`: the Home Assistant package is a separate, uninstalled change.

The generated catalogue of the read-only Advanced Configuration card lists every registry record and is regenerated from the registry (166 records; the new record is `EXPERIMENTAL` like `dump_to_grid_transaction`: two of the 166); the card bundle is rebuilt from it and its suites, `tools/tests/test_advanced_config_catalogue.py` and the documents that state the record count are updated. These are ordinary edits (neither frozen nor chain-pinned), not declarations. `gcr1` was the newest entry when it was built; if another entry merges first, `gcr1` is sealed again (its parent link changed).

## What gcl2 changed

`gcl2` (`registry/tests/_gcl2_scope.py`) is four offline safety fixes of the installed Gentle charge executor (`firmware/include/ecco_gentle_charge.h` carries the decisions, the firmware YAML only the wiring): (A) a lease found open with no trusted clock has no slot-end bound, so every automatic release below the original passes the import test and a missing measurement holds and retries; (B) the reactive path uses its own protective floor, never the plan floor; (C) the last permitted forced decrease goes straight to the floor and, once the protective budget is spent, every increase is refused; the change counter saturates at kMaxChanges so the durable record stays decodable. It edits ONE chain-pinned file, the firmware YAML, with exact (before, after) pairs held in the scope module (the single source of truth); the reverter raises unless every pair is present exactly once and reproduces the firmware as of `gcl1` byte for byte. NOT changed: the 120 A to 185 A range, the 16-byte record, kMaxChanges (11), any global, commit site, Modbus operation or entity.

## What gcs1 changed

`gcs1` (`registry/tests/_gcs1_scope.py`) is the full 5 A to 185 A range in code and the genuine suspend (owner directive of 6 Dec 2026), offline and never armed. It edits TWO chain-pinned files with exact pairs held in the scope module: the firmware YAML (the range and trickle trap, the stop-source writer script `gentle_charge_stop_source` for the running TOU slot's source word, registers 274 to 279, the durable 8-byte stop record, the stop state text sensor, the Stop Needs Owner binary sensor, and the gates that refuse the Load buttons, Dump start and the register-244 settings while a stop record is owed) and `registry/inverter_capabilities.yaml` (the text of the record `gentle_charge_transaction`; its register list stays 230 alone). The reverters reproduce the firmware as of `gcl2` and the registry as of `gcr1` byte for byte. Register 230 is never written to 0. The live minimum stays 120 A until the owner lowers it after a measured rung. The Advanced Configuration catalogue and card bundle are regenerated (ordinary edits, not declarations). `gcs1` sits between `gcl2` and `gac1`; if another entry merges first, `gcs1` is sealed again, and `gac1` after it (each fingerprint hashes its parent's).

## What gac1 changed

`gac1` (`registry/tests/_gac1_scope.py`) is the automatic Gentle charge controller (offline, not installed, nothing armed): one Auto / Manual selector (default Manual) in `home-assistant/packages/ecco_gentle_charge.yaml`, the adaptive kernel as read-only template sensors (desired power in watts, request current in 5 A steps from 5 A to 185 A, a plain status sentence) and the Gentle charging block of the Energy Actions card (the selector, the current, the target level, the finish time and the status sentence). It adds no writer, no automation and no scheduler: the plan hand-over stays the only path to the dongle, and the card's only new calls are four settings-helper writes from the closed list in `src/plan/gentleAuto.ts` (`planActions.ts` delegates to it; the script allow-list is unchanged). It ADDS the card modules `src/plan/gentleAuto.ts` and `src/plan/gentleControls.ts`, the card suite `test/planGentle.test.ts`, the package suite `home-assistant/tests/test_ecco_gentle_auto_controller.py` and its scope module. It has no chain-pinned edit and ONE FROZEN edit with its reverter and sha256 checkpoint in `registry/tests/_scope_chain.py` (`GAC1.frozen_checkpoints`): the rebuilt card bundle `dist/ecco-energy-actions-card.js`, 944 exact (before, after) pairs from the bundle `gha1` declares to the bundle the sources build now (`node build.mjs`, esbuild 0.28.1, LF). The pairs are the new modules and the minifier's renames of short names that the added code shifts; they are generated from the real diff and round-trip-checked (apply lands on the bundle, undo lands on `gha1`'s bundle byte for byte, and every hunk mutant is refused). The package, the card sources `planActions.ts`, `controls.ts` and `controlsModel.ts` and their suites are not frozen, and the main card source, `config.ts` and the README are untouched, so they need no reverter.

The fingerprint of `gac1` is sealed with `_pex.sealed` (`commit` and `note` are not hashed). `gac1` is sealed on `gcs1` (`tsr1` follows it); if another entry merges first it is sealed again (its parent link changes). The bundle checkpoint is tied to the current card sources: any further change to a card source needs new bundle pairs, a new checkpoint and a reseal.

## What tsr1 changed

`tsr1` (`registry/tests/_tsr1_scope.py`) lets the guarded TOU editor and the TOU Settings card use the complete 0 to 100 % target SOC range in whole 1 % steps on all six slots (owner requirement of 7 Dec 2026; 5 % stays a default, never a minimum). The old floor, the greater of the inverter's shutdown SOC and ECCO's minimum battery reserve, lived only in the editor package and in the card model that mirrors it; the firmware, the Manual Controls helpers, the capability registry and the fallback profile already accept 0..100. The target SOC of a slot is a setting of its own: the bound no longer reads the shutdown sensor or the reserve helper at all, and the reserve, the shutdown SOC and the battery's own protections stay separate and unchanged. Like `acs1x` it records its edit as a fourth invertible transform on the package, `render_tsr1(<acs1x text>)` (13 pairs, `home-assistant/prototypes/acs-stage1/tsr1_transform.py`: the range test in the four copies of the gate, the removed reads, the Review's whole-number request parser, the plan notice and the header notes), proven both ways by the Stage 1 suite with the earlier records unchanged; both editor suites un-render the installed package through it with one added step. It declares only the files it adds and its fingerprint (sealed on `gac1`). The card source, tests, README and rebuilt bundle are ordinary edits (the card files are added files of `acu1`). No firmware, registry data, write surface, manifest stanza or reserved-token allowlist changed, and nothing is installed or live-proven.

## What rpn1 changed

`rpn1` (`registry/tests/_rpn1_scope.py`) declares the Energy Actions card's reserve panel (stacked on the reserve control script, `rrs1`; its parent). Frozen edits (PEX): the card's
`README.md` (one added paragraph), `src/config.ts` (one optional setting, `plan.reserve_panel`), `src/ecco-energy-actions-card.ts` (the panel's renderer and its one guarded sender, the
page state the card holds) and the rebuilt `dist/ecco-energy-actions-card.js` (the panel; the pairs run from the bundle `epc4` declares). ADDED: the panel's three sources under
`src/plan/` (`reserveActions.ts`, `reserveModel.ts`, `reservePanel.ts`), its two suites and two support files, and the scope module. Nothing chain-pinned is edited, and no
Home Assistant package, firmware, deployment, registry data, Intelligence or ecco_core byte changes. The new card files are declared ADDED so the card-folder pins (FB-B3, lic0) read
them as not part of the pub0-era folder. With `plan.reserve_panel` absent the card renders exactly as before (golden renders, and a parity run of the new sources against the live
bundle's sources over the card's fixtures); the panel calls one script and the plan call allow-list still refuses it. The one pin that changes is not in the chain: the caller allow-list
of `home-assistant/tests/test_ecco_reserve_control.py` section [7] goes from EMPTY to exactly `src/plan/reserveActions.ts` (a deliberate, owner-visible change).

## What rmp23 changed

`rmp23` (`registry/tests/_rmp23_scope.py`) declares the ramp-up integration wave of 23 Dec 2026: six reviewed lane branches (ha-fixes, timed-sessions, session-cards, charging-card, strategy-card, solar-skill) merged one at a time on public main `e5367727`
with no conflict. Chain-pinned edit: `deployment/ha-manifest.yaml` (one stanza and its comment for the new read-only package `ecco_session_outcome_alerts.yaml`, and the schedule gate's comment names the third figure of the Dump power cap). Frozen edits (PEX):
the Dump to Grid schedule package (the retry of two brief firmware refusals and the arm check on the slot targets), the Free Power schedule package (the retry of three brief firmware refusals), the profile actions package (a whole-number event
number for Re-activate and Accept), `test_ecco_dump_to_grid_schedule_package.py` (the checks for the new Dump text) and `test_failback_shadow_evaluator.py` (its Z11 proof declares a second class of read-only readers of the two schedule result helpers:
a reader that also wakes on a change of one, as the entity_id of a state trigger; the session outcome alerts package is the one member, every other occurrence of a helper id is still refused, the first reader class still refuses a trigger, and new
positive and negative controls pin both). ADDED: the new package and its suite, the PV skill gate documents, tests and tool, the Exporting card's limits module and the scope module. Nothing else is chain-pinned or frozen and edited. Every change only
refuses more, retries a brief refusal inside the same limit or says it in plainer words; no firmware, registry data, ecco_core or Modbus operation changes and nothing is installed.

Older suites that read the changed packages: `test_ha_r9_missed_runs.py` reads the package as of `sup1` (one declared `_pex.as_of` call, ledger entry added) before undoing r9, because the new Dump arm branch repeats one anchor of r9's reverter. The assurance lab
has a third source generation, `ramp23` (`_lab_trace.GENERATIONS`; its overlay documents are in `registry/tests/assurance_lab/corpus/ramp23/`, re-recorded with `rerecord_corpus.py --generation ramp23`): a coupled world now publishes the six slot target
sensors (registers 268 to 273) and starts them at the synthetic value `SLOT_TARGET_LAB` (10), because the new Dump arm check refuses a slot target at or above the Stop SOC and the lab's synthetic 20 equals the Stop SOC 20 % of its Dump runs.

## What rmp26a changed

`rmp26a` (`registry/tests/_rmp26a_scope.py`) declares the integrate stage of pull request 95 (26 Dec 2026): three reviewed wave-2 lane branches (gentle-ha, defects, dashboards) merged one at a time onto public main `f883c100` with no conflict.
Chain-pinned edit: `deployment/ha-manifest.yaml`, nine pairs that only ADD comment lines above existing stanzas (the dongle-lost notice, the alert helpers, the alert scripts, the alerts, the session outcome alerts, the readiness package and the Gentle nightly package;
the Production dashboard stanza and the card bundle comment). No key, value or stanza is added, removed or changed and every `restart_required` is as it was. Frozen edits (PEX): none; none of the files the three lanes changed is a `pub0` target or an enrolled file, so the
`pub0` proof and the frozen-file checkpoints are untouched. ADDED: the Gentle unattended night suite, the Strategy card's Morning and Tonight modules, examples and tests, the status strip's session test, the scene shell's pin test and the scope module.

The same stage grows two counts that are not chain entries: `registry/ecco_entity_contract.json` lists the readiness token `RESTORE_MODE_NOT_FULL` as the 18th readiness token (unattended only, owner WP2) and its content hash is rewritten, and `registry/tests/test_r1_contract_parity.py`
expects 18 ordered readiness tokens and the new entry word for word. `tools/offline_test_weights.json` carries the measured times of the new and changed home-assistant suites so that the three CI shards stay balanced. Nothing else is chain-pinned or frozen and edited.
No firmware, registry data, `ecco_core` or Modbus operation changes and nothing is installed.

## What rmp26b changed

`rmp26b` (`registry/tests/_rmp26b_scope.py`) is the core re-seal of pull request 95 after its text round and its fix round (26 and 27 Dec 2026). It is appended after `rmp26a` and declares only wording that came after the `rmp26a` seal.
Chain-pinned edit: `deployment/ha-manifest.yaml`, six pairs that each replace ONE comment line with another comment line (the final inverter wording of the alarms and of the dongle-lost notice, the quiet rule of the readiness-lost warning as it now is, including the busy-house case of the fix round, the word recovery mode);
no key, value or stanza changes and every `restart_required` is as it was. Frozen edits (PEX), wording only, three pairs: one sentence of `home-assistant/packages/ecco_fallback_status.yaml` (the export mode named in the drifted-export text is ECCO's own setting, not a box on the inverter screen),
the matching safe diagnostic step of `registry/health_reason_codes.yaml`, and one line of the frozen suite `home-assistant/tests/test_ecco_shadow_check_ux.py`: the suite pins the subline template of the status package to its FB-B3 sha256, the sentence above moved that template on purpose, so the suite now reads the package as of pub0
(`_pex.as_of_pub0`, the same way other frozen readers do) and the pinned value stays; no check is loosened. The declared text of that pair spells the PUB0 call token as two adjacent string literals, because the ledger scan of `test_pub0_transition.py` counts that token in every test source.
ADDED: the scope module. Every digest was computed by a script from the real files (the `rmp26a` states are `git show` copies of the sealing commit) and the fingerprint by `_pex.fingerprint`.
The same stage adds three rows (HA-115 to HA-117) to `registry/ecco_entity_contract.json` for the helpers and the sensor the Morning report reads, and rewrites the contract's content hash. Nothing else is chain-pinned or frozen and edited.
No firmware, registry data, `ecco_core` or Modbus operation changes and nothing is installed. A pull request stacked on this one that adds a post-export entry must be sealed behind `rmp26b`.

## What rmp26c changed

`rmp26c` (`registry/tests/_rmp26c_scope.py`) is the honest re-seal of pull request 96 stacked on pull request 95 (27 Dec 2026). It is appended after `rmp26b`, so its parent is `rmp26b`. The two branches changed disjoint sets of files since the merge of pull request 94, so every pin that went red on the stacked tree was a record that one branch declared and the other did not know about; `rmp26c` declares what pull request 96 changed in files that earlier records pin.
Chain-pinned edit: `deployment/ha-manifest.yaml`, ONE exact pair (the eight package stanzas and the 69-file kit comment; described after the table below). The firmware YAML is the edit of the entry `fw25`, below. Frozen edits (PEX), three files and six exact pairs, all of them stricter only or an exact count that stays exact:
- `home-assistant/packages/ecco_free_power_schedule.yaml`, four pairs: a comment block that says a booking of the standing-permission arranger goes through the same helpers an owner uses; the new helper `input_text.ecco_free_power_start_press_context` (the context id of the running start script, written right before each press and cleared when the run ends, so that the lease guard can tell ECCO's own press from any other); ONE more term in the start script's press condition (a booking of the arranger is pressed only while `sensor.ecco_auto_origin_free_power` reads AUTO; a booking the owner armed, a booking with no origin record and a house without the automatic path pass it as before) and the write of the context id before the press; and the clearing of the helper when the result has been written.
- `home-assistant/tests/test_ecco_shadow_check_ux.py`, one pair (one line): its per-package surface pin counts the new helper (`input_text` 2 in the Free Power schedule package; still an exact count, no check is loosened).
- `registry/tests/test_failback_shadow_evaluator.py`, one pair: its Z11 proof lists the files that may name the two schedule result helpers; `ecco_auto_permission.yaml`, `ecco_auto_sessions.yaml` and `ecco_lease_guard_auto.yaml` name them inside Jinja state reads only (never a write), so they join the declared read-only readers. The proof still requires `reader_problems()` clean for each (no helper named outside a `states()` read, no shadow token).

ADDED: 52 files, counted by script from `ADDED_FILES`: the eight packages (`ecco_auto_evidence`, `ecco_auto_messages`, `ecco_auto_permission`, `ecco_auto_sessions`, `ecco_auto_value`, `ecco_export_permission`, `ecco_lease_guard_auto`, `ecco_night_plan`), fifteen Home Assistant suites and support files, eight intelligence modules with eleven test files, three runtime modules of the integration with five test files, the document `docs/intelligence/INTELLIGENCE_SOLAR_COORDINATION.md` and the scope module. The folder pins of the older suites skip them as files a post-export entry added.
Not declared by the chain, because none of these files is a `pub0` target, an enrolled file or a chain-pinned artifact: the stale pins that pull request 96's own change left, repaired in the same stacking work and none loosened (three pins of `test_ecco_free_power_schedule_reliability.py`, the count in `tools/firmware_areas.yaml`, one pin of `tools/tests/test_ecco_site_render.py`, the pinned guard text of `test_dump_lockout_containment_sg02.py`, the kit pins of the two update runbook suites, the exit style of ten suites and the simulator `registry/tests/_dump_sim.py`), and one reworded comment line of `ecco_auto_sessions.yaml`, which is an ADDED file.
ZERO firmware, `ecco_core`, registry data or Modbus operation is changed by this entry; nothing is installed. The 11 kW import alert stays a WARNING and the Real House card and artwork are untouched.

The digests the chain declares for this entry, recomputed from the real files by a script (sha256 over LF text) and found in `registry/tests/_scope_chain.py`:

| file | state before (declared by) | state after `rmp26c` |
|---|---|---|
| `home-assistant/packages/ecco_free_power_schedule.yaml` | `4b3d0c3c24305287a088b0c98b601af1062faf3d612deb214eb38fbdd481b6a8` (`rmp23`) | `2e27440704349047e2d6c46bb537477250f7bf4d4e4538d80261ad8feb9b2f20` |
| `home-assistant/tests/test_ecco_shadow_check_ux.py` | `0f8b4f1dae805b0713512746dc723cdb75b16710a44c3c65461b81fb58fe3036` (`rmp26b`) | `20ca60042a939abfa8158471808952d26790e8756c9fb75d3e71c859d4ed932e` |
| `registry/tests/test_failback_shadow_evaluator.py` | `9ba21a3511060d49e57ca08abe75b6ec5c7f8ace4d0ddf1f3b092517fbbf8899` (`rmp23`) | `8e50e00db70bda4a087e994050962e84a476b4fbbe010bc99e603c6bd6c97cb3` |
| `deployment/ha-manifest.yaml` (chain-pinned) | `10380509dd4f92cdcb2da6a03ffa8227d6ecb5c00e4c6559c6f52adfa6695e91` (`rmp26b`) | `23454bffc002e88fdf4d05caa8932a48dbc97194441883049da1d3f3c2d75a27` |

The chain-pinned manifest `deployment/ha-manifest.yaml` is edited by this entry (28 Dec 2026, the manifest re-seal), ONE exact pair declared in `registry/tests/_rmp26c_scope.py` (`MANIFEST_EDITS`, with its reverter `pre_rmp26c_manifest`) and listed in the entry's `reverts` and `checkpoints`. The pair does two things in one place, right after the intent package. First, it appends the stanzas of the eight pull request 96 packages (`ecco_auto_evidence`, `ecco_export_permission`, `ecco_auto_value`, `ecco_auto_permission`, `ecco_night_plan`, `ecco_auto_sessions`, `ecco_auto_messages`, `ecco_lease_guard_auto`), each with a comment that says what it is, what it needs and how it installs (`restart_required: true` for the six that add helpers or automations, `false` for the two that install by a reload, the night plan package with template entities only and the automatic value package with template entities and two input texts). The deploy list named 43 of the 52 package files and now names 51, because the schedule gate it already names refuses by design when two of them are missing (without the permission package every armed schedule is disarmed, without the export permission package every Dump to Grid start is refused; both fail closed). The Time-of-Use schedule adapter stays unlisted on purpose: it is not a pull request 96 file and `test_ecco_fallback_packages.py` pins that it is not listed. Second, the kit comment in the same place says 69 files, the number the kit tool builds with this tree, instead of 61. No existing stanza, key or value changes, and the list installs and enables nothing by itself. Both digests in the table were recomputed by a script (sha256 over LF text) from the real file at the commit before the manifest edit and at the tip, and equal the `rmp26b` and `rmp26c` checkpoints in `registry/tests/_scope_chain.py`. The entry's fingerprint is `_pex.fingerprint` of its parent's fingerprint and every declaration above, as for every entry.

## What fw25 changed

`fw25` (`registry/tests/_fw25_scope.py`) is the firmware candidate of pull request 96: the Dump to Grid loop stays silent while the recovery latch is set (DUMP-7), a Gentle lease that reaches a lowered night target waits for the planned stop to be verified (D7), and a raise after a forced decrease needs the proven import margin and at most 20 A (the bounded re-raise, RR1). It is appended after `rmp26c`, so its parent is `rmp26c`. A pull request stacked on this one that adds a post-export entry must be sealed behind `fw25`.
Chain-pinned edit: the firmware YAML `firmware/ecco_clock_dongle_stage3_4_free_power.yaml`, eight exact pairs over the WHOLE RANGE of the lane (from the merge of pull request 94 to the final firmware text, never a count of commits copied from an older note): (a) two RAM-only globals, `gentle_rr_ok_ticks` and `gentle_rr_step_a` (`restore_value: no`, initial 0); (b) the entry script of the Dump controller returns early while the recovery latch is set, and (c), (d) the two "the lease is no longer live" checks of the Dump loop read the same latch (stricter only: the recovery manager owns every inverter write while the latch is set); (e) the Gentle tick clears `gentle_rr_ok_ticks` when it resets its counters; (f) it keeps the stable-margin tracker of the bounded re-raise; (g) it waits for the planned stop to be VERIFIED before a lease ends at a lowered plan target (at most 60 s of one stay and 16 lease ticks); and (h) it asks a raise after a forced decrease only when the import has kept its margin for 300 s, and then by at most 20 A (every other request goes to `check_request()` as before). The entry's measured delta is `globals: 2`; no script, sensor, button, interval, substitution, include or Modbus operation is added or removed. Frozen edits: none.
The runtime header `firmware/include/ecco_r1_runtime.h` changed too and is not a chain-pinned artifact; `registry/tests/test_fw25_scope_delta.py` pins its eight RAM-only fields and eight constants (see `R1_WIRING.md`, the section on the fw25 firmware candidate).
ADDED: 5 suites (`test_fw25_comments`, `test_fw25_dump_latch`, `test_fw25_reraise`, `test_fw25_scope_delta`, `test_fw25_target_stop`), three C++ harnesses and the scope module (9 files, counted by script). The compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers). Nothing is installed or flashed.

| file | state before (declared by) | state after `fw25` |
|---|---|---|
| `firmware/ecco_clock_dongle_stage3_4_free_power.yaml` | `ed881ac6a62cf6e4a8fe1cee6c77f2daf49da693be55e46402fd74b1f26dd9e6` (`sup1`) | `b4fcc786493db8b717e37e623c0b41c50d6ee56aa0e90916eda29ad7806ae723` |
