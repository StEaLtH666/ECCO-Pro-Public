# Can HIGH confidence be reached with the shipped settings? (synthetic study, 16 Nov 2026; season detectors redesigned 17 Nov 2026)

Status: offline, synthetic data only, nothing shipped. Suites `intelligence/tests/test_intel_shade_reachability.py` (default run about 7 minutes; sections [3] to [6] are the REFERENCE runs of the superseded detectors,
section [7] the redesigned ones; `--full` prints the wide sweep of the redesigned detectors, `--full-legacy` the old one of 16 Nov (about 25 minutes); `--quick` runs only the rule checks),
`test_intel_shade_season_redesign.py` (design set, 15 s) and `test_intel_shade_season_validation.py` (validation set, about 4 minutes).
Generators `_shade_climate.py` (design), `_shade_season_world.py` (validation), study engine `_shade_reach.py`. The owner's `PROPOSED` block in `shade_report.py` is untouched (no key added); no shipped run passes a `thresholds=` override.

## Update 17 Nov 2026: the season detectors redesigned (owner directive r10)

**Result in one paragraph.** The redesigned detectors (`detect_season_shift`, `detect_season_change_paired`; forward model: sub-hour footprints, same-day sky differential, matched-footprint pairs, equivalence tests) remove
the defect: a stable scene is flagged on at most a few percent of decision days (the superseded detectors: 54 to 74 %), no canopy movement of 0.3 or more is passed
quietly, and the false HIGH of 25 Apr 2026 is gone. A detection in the WRONG direction is rare but not zero (design, hourly, weekly: 3 of 99 planted-change days in the typical regime and 1 of 21 gradual days in the dull one;
none in the validation worlds). They do NOT meet the detection bar: planted changes are detected in the right direction on none of the validation days and on 1 of 296 design days, because the
sun path never revisits a position within the weeks of a leaf ramp (below). The consequence is the one the owner must decide: on hourly history the season criterion can never be PROVEN, so HIGH is not
reachable from hourly history alone (design stable scene: season PASS 0 %, HIGH 0 of 48 days; before: 6 of 48, reached with detectors that were quiet by chance).

**What was wrong.** (1) Midpoint keying: an hourly mean mixes about twelve sun positions; both detectors keyed it to one cell, so the drift of the sun path read as a change (block shifts of +1.4 to +2.1 in March to May,
paired LEAF_DROP in April and May, NEW_SHADING in September and October). (2) Weather: a p90 envelope and a clearest-days rule leave a bias that differs between windows. (3) Under (1) and (2) a leaf-out could only be
"caught" in the wrong direction. The suite `test_intel_shade_season_redesign.py` [1] pins it: on a clear, noise-free, UNCHANGED hourly scene the superseded detectors flag 7 of 12 decision days (both directions), the redesigned
ones none (against an archive of HEAD the same checks FAIL: HEAD flags 7 of 12 under both names).

**What changed.** A sample carries its footprint (the clear-sky-weighted share of its sub-positions on each grid node); the day's sky factor is measured on its open-sky samples and divides the day's other samples (days
without open sky or below half the clear level are dropped); only samples with overlapping footprints are compared (a 5-minute sample must also be flat against its two time neighbours). Abrupt change: per
time-of-day slot a line plus a step at the block, inverse-variance mean over slots (7-day blocks hourly, 3-day blocks at 5 minutes; step 0.25). Gradual change: the LEVEL of matched early-late pairs and the RATE of
all matched pairs scaled to the lookback (material 0.10); a detection needs one view and no contradiction, `NO_CHANGE` needs both views proven quiet by an equivalence test (95 % interval, widened by the worst-case
sun-path bias, inside +-0.10), everything else is `INSUFFICIENT_DATA` without an estimate. Day-clustered jackknife standard errors; every constant and its reason is in `SEASON_PARAMS` / `SEASON_COMMON`
in `shade.py`; none is a HIGH threshold.

**Why detection is limited (measured on the design world).** The sun's declination moves 0.3 to 0.4 degrees a day in April to May and September to November. Adjacent 21-day windows therefore share almost no sky position:
0 to 26 of about 220 late-window hours have all their footprint on grid nodes the early window supports (equinox months; June and December are full), and outside the solstices only 9 to 18 % of late hours have an earlier hour (at lag 1 to 2 days) with a footprint overlap of 0.8 or more. A pair at lag t carries a signal of (rate x t) but the same sun-path bias whatever t; the bias is the same sign for every elevation edge (the sun rises in spring,
falls in autumn: opposite to the leaf signal, which fits the old detectors catching leaf-outs only as clearings). Pooling the matched pairs of a stable scene gave a sun-path bias of 0.5 to 0.8 over 42 days against a leaf-out signal of about 0.45. Deconvolving the
nodes (Richardson-Lucy fits per window) failed on this data (median error per node 0.09 in April, 0.32 in September, from 21 days). So a ramp cannot be told from geometry without a structural assumption (a horizon profile, or a canopy gain shared by
all nodes fitted over a year); the redesign makes no such assumption and answers NOT PROVEN.

## Redesigned detectors, bars (A) to (F). Columns: stable scene flagged (any detection, either detector, any array) / season criterion PASS on the stable scene / NOT PROVEN on it / planted-change days (leaf share moved by 0.5 or more in the lookback: correct direction / wrong / quiet claim / not proven) / days with a canopy movement of 0.3 or more

DESIGN set (the study's own seeds, regimes, years and tree geometry):

| scene | stable flagged | season PASS | NOT PROVEN | planted change: right / wrong / quiet / not proven | movement >= 0.3 |
|---|---|---|---|---|---|
| hourly typical (4 seeds, weekly, 384 days) | 3 % | 0 % | 97 % | 0 / 3 / 0 / 96 of 99 | 120 days, PASS on 0 |
| hourly sunny (4 seeds, weekly, 384 days) | 0 % | 0 % | 100 % | 1 / 0 / 0 / 98 of 99 | 120 days, PASS on 0 |
| hourly dull (4 seeds, weekly, 384 days) | 1 % | 0 % | 99 % | 0 / 0 / 0 / 98 of 98 | 119 days, PASS on 0 |
| 5-minute typical (1 seed, biweekly, 48 days) | 0 % | 8 % | 92 % | 0 / 0 / 0 / 12 of 12 | 16 days, PASS on 0 |
| 5-minute dull (1 seed, biweekly, 48 days) | 8 % | 0 % | 92 % | 0 / 0 / 0 / 12 of 12 | 14 days, PASS on 0 |

VALIDATION set (new seeds, 2026 to 2027, other tree blocks with a soft crown edge, a third array, a sky model the learner does not share, 5-minute and hourly; looked at once, no constant changed afterwards):

| scene | stable flagged | season PASS | NOT PROVEN | planted change: right / wrong / quiet / not proven | movement >= 0.3 |
|---|---|---|---|---|---|
| hourly typical (3 arrays, biweekly, 46 days) | 0 % | 0 % | 100 % | 0 / 0 / 0 / 12 of 12 | 13 days, PASS on 0 |
| hourly dull (3 arrays, biweekly, 46 days) | 4 % | 0 % | 96 % | 0 / 0 / 0 / 12 of 12 | 15 days, PASS on 0 |
| 5-minute typical (3 arrays, biweekly, 24 days) | 8 % | 0 % | 92 % | 0 / 0 / 0 / 6 of 6 | 7 days, PASS on 0 |

HIGH on the design world (typical weather unless named; 48 decision days every 14 days; forecast error 10 / 15 / 25 %): seasonal scene

| regime | 10 % | 15 % | 25 % | stable scene (15 %) |
|---|---|---|---|---|
| typical | 0 of 48 | 0 of 48 | 0 of 48 | 0 of 48 (season PASS 0, other 12 criteria pass on 23) |
| sunny | 0 of 48 | 0 of 48 | 0 of 48 | 0 of 48 (season PASS 0, other 12 criteria pass on 22) |
| dull | 0 of 48 | 0 of 48 | 0 of 48 | 0 of 48 (season PASS 0, other 12 criteria pass on 27) |

Bar status: (A) false flags at most 10 %: MET (design and validation; the largest is the 5-minute validation world, see the table). (B) correct-direction detection on at least 80 % of planted-change days: NOT MET
(0 % on the validation worlds; design hourly 1 of 296, design 5-minute 0 of 12). Limiting factor: the identifiability limit above, not noise. Wrong-direction detections: design hourly typical 3 of 99, validation none. (C) HIGH never reached with a canopy movement of 0.3 or more: MET (the 25 Apr 2026 false HIGH is gone because the criterion
now needs a proven absence of change, and the old pair of quiet verdicts came from detectors blind to a slow thinning). (D) insufficient evidence gives `INSUFFICIENT_DATA` and NOT PROVEN: MET (sparse, gappy, all-cloudy, empty, NaN,
curtailed inputs are tested). (E) reachability: hourly season PASS and HIGH on stable scenes 0 %; HIGH was 6 of 48 (typical, 15 %) before. The other criteria alone explain the remaining gap on the days where the season
criterion is not the gate: `zero_false_go` (23 of 48), `p10_bound_morning` (13 of 48); 23 of 48 days have all 12 other criteria passing, so with a provable season criterion HIGH would be reachable on up to
about half the days. (F) 5-minute: the existing 5-minute tests pass; the 5-minute false-flag rate with weather is within the bar (design 0 % typical, 8 % dull; validation 8 %), and the season criterion passed on a stable
scene on 4 of 48 days (typical: 24 May and 2 Aug 2025, 4 Jul and 29 Aug 2026), i.e. in the weeks the sun path overlaps itself.

**Owner decisions (recommendations in the work report).** (1) Keep the r8 rule (PASS needs a proven no-change from BOTH detectors) and accept that hourly history cannot reach HIGH, or change it for hourly history only (not
recommended without a validated calendar guard). (2) Make the 5-minute rollup of the two PV power sensors a prerequisite of HIGH (the 5-minute path proves stability in the weeks the sun path overlaps itself and flags nothing falsely).
(3) Commission the next redesign: a year-long structural fit (a canopy gain shared by all shaded nodes, loadings smooth in space), which is the only route to reliable detection at the equinoxes.

## Reference run of 16 Nov 2026 (the SUPERSEDED detectors): question and finding

The sections below describe the superseded detectors; their numbers are reproduced by the reference runs (`X.legacy_detectors()`), which stay in the suite as the record of the defect.


Owner (16 Nov): prove the HIGH criteria are reachable with the shipped settings on a long hourly history with changing seasons and realistic shading; check the paired-cell requirement and the 21 / 42-day windows against the data density; do not loosen anything; missing evidence stays NOT_PROVEN.

**Finding: (B) HIGH is practically unreachable on hourly history with the shipped settings.** It exists (all 13 criteria PASS on real runs of `assess()`), but on 19 of 432 decision days (4 %) over three weather regimes and three forecast-error levels, and on 15 of 144 (10 %) even when the scene never changes. The cause is not missing data. The season criterion blocks 38 to 41 of 48 days in every regime, mostly as a measured FAIL, because the hourly detectors flag a scene that has not changed.

## Method

24 months of hourly statistics (Jan 2025 to Dec 2026), two arrays, fake site 52 N 0 E. Trees: a line east / south-east (crown top 32 degrees) and south / south-west (24 degrees); canopy leaf share 0 to 1 with leaf-out about 15 Apr to 15 May and leaf fall about 15 Oct to 26 Nov (seeded year shifts); hourly mean of twelve 5-minute sun positions; per-hour noise +-3 %; no curtailed day, curtailment declared. Weather: a Markov chain of clear / partly / overcast days with monthly shares and persistence. Regimes: typical (clear days 15 %, mostly overcast winters), sunny (clear 33 %), dull (clear 7 %). Forecasts: two sources, unbiased noise, daily error 10, 15 and 25 %. Decision-day inputs (age, two agreeing sources, rain flag) are GOOD, requirement 9 / 3 kWh as in the other suites. For each decision day (every 14 days from 1 Mar 2025, 48 days) the CLI call `assess()` is run on the forecasts of the preceding 26 weeks. A memoised atlas speeds the sweep; on sampled days a full unpatched `assess()` gives byte-identical evidence (asserted).

## Result 1: reachability (HIGH days of 48, month of each)

| regime | error 10 % | error 15 % | error 25 % |
|---|---|---|---|
| typical | 2 (Apr, Sep 2026) | 1 (Apr 2026) | 0 |
| sunny | 2 (Aug 2025, Sep 2026) | 3 (Aug, Sep 2025, Sep 2026) | 2 (Sep, Dec 2026) |
| dull | 4 (Jun, Jul 2025, Aug 2026) | 4 (same) | 1 (Aug 2026) |

HIGH never occurs in Jan, Feb, Mar, May, Oct or Nov. Blockers (typical, 15 %, days of 48): season criterion 40, `zero_false_go` 22, `p10_bound_morning` 16. When all 12 other criteria pass (23 days) the season criterion lets HIGH through on 1. At 25 % error `median_daily_error` blocks 33 days (it passes at 10 and 15 %); at 25 % the two sources also agree on only 52 % of days (93 % at 10 %). `zero_false_go` fails where the window holds many go decisions (median 92 on its FAIL days, 62 on PASS days): one wrong go in the window is enough. Stable scene, 15 %: HIGH on 6 / 3 / 6 days (typical / sunny / dull). Every HIGH day is sound and never on a day the paired check could not run (asserted).

## Result 2: data density and detector behaviour (4 weather seeds, 384 weekly decision days per regime)

| | typical | sunny | dull |
|---|---|---|---|
| paired check conclusive on both arrays | 68 % (summer 42 %) | 66 % (summer 8 %) | 73 % |
| median common / shaded cells (need 20 / 10) | 39-107 / 9-35 | 43-115 / 9-34 | 33-100 / 20-32 |
| block detector conclusive (needs 8 samples per block, has 28-42) | 93 % | 83 % | 99 % |
| STABLE scene flagged as changed (paired / block) | 64 % (27 / 55) | 54 % (26 / 47) | 74 % (27 / 67) |
| stable scene: season criterion PASS | 25 % | 23 % | 19 % |
| planted leaf change (98-99 days): any FAIL / missed / not proven (any FAIL, whatever its direction: see Reading 4) | 77 / 16 / 6 | 69 / 12 / 18 | 72 / 19 / 7 |

Reading: (1) common cells are plentiful (the 21 / 42-day windows fit the density); what the paired check lacks is SHADED cells in summer (the sun is above the trees, median 9 under the minimum of 10) and common cells in the weeks the sun path moves fast. (2) By the study's clear-day rule (a day scoring at least 0.9 of the year's 95th percentile) a 21-day window holds a median of 0 clear days in winter and 2 to 11 elsewhere, yet the check is conclusive on 91-94 % of winter days: it keeps the 4 best days even if none is clear, so scarcity of clear days is not reported as missing evidence. (3) The detectors flag a stable scene on half or more of the days (the independent review showed this is not noise but a systematic seasonal bias: on a clear, noise-free, unchanged scene the hourly detectors already flag 56 % of days (block 50, paired 25) while the same data at 5 minutes flags 0 %. An hourly mean mixes several sun positions; as the sun path drifts through the year the mix changes, and both detectors read that as a change: block shifts of +1.4 to +2.1 in March to May read as transmission_up, the paired check says LEAF_DROP_OR_CLEARING in April and May and NEW_SHADING in September and October. Weather lifts the figure to 75 %), so the season criterion FAILs about as often on a stable scene (65 %) as on the changing one (65 % against 64 %). (4) A leaf fall is missed on 29 % of change days (leaf-out 4 %), but the review (four typical seeds, weekly decision days) found every one of the 42 leaf-out catches to be a WRONG-direction verdict (transmission_up or LEAF_DROP_OR_CLEARING, never NEW_SHADING or transmission_down_suspected): the real leaf-out detection power is effectively zero and those catches are the spring false flags. The caught / missed counts in this document count any FAIL on a change day, not a correct-direction detection; HIGH was reached once with the canopy mid-transition (typical, 25 Apr 2026, leaf share 0.45; pinned as an open issue in the suite), never on a planted-change day (leaf share moved by 0.5 in 42 days). (5) A kept 5-minute record is no cure: paired conclusive on only 34 % (typical), 15 % PASS on a stable scene.

## Result 3: candidate corrections (typical regime, same data; none shipped)

Evaluated only through `thresholds=` or the named experimental helpers in `_shade_reach.py`. Seasonal scene PASS / FAIL / not proven (%), stable scene false FAIL (%), planted changes caught / missed (of 99), HIGH days of 48 on the stable scene:

| candidate | PASS / FAIL / NP | false FAIL | caught / missed | HIGH |
|---|---|---|---|---|
| shipped 21 / 42 | 22 / 65 / 12 | 64 | 77 / 16 | 6 |
| 28 / 56 days | 21 / 66 / 13 | 65 | 77 / 15 | 6 |
| 42 / 84 days | 17 / 68 / 14 | 69 | 73 / 17 | 5 |
| windows by clear-day count (5 clear days per window, up to 84) | 17 / 64 / 20 | 65 | 76 / 11 | 6 |
| at least 5 clear days in the shipped windows, else NOT_PROVEN | 6 / 65 / 29 | 64 | 77 / 0 | 2 |
| absolute-shift block detector, 0.15 | 17 / 72 / 10 | 67 | 78 / 17 | 4 |
| absolute-shift block detector, 0.25 | 31 / 49 / 21 | 45 | 51 / 33 | 6 |

Safety on the same data: no candidate catches materially more planted changes than the shipped windows (78 against 77 at best); no candidate lowers false detections by 10 points without losing at least 20 % of the catches; every candidate keeps a missing paired result NOT_PROVEN. Caveat from the review: the caught / missed columns count any FAIL, wrong-direction ones included, so they are not valid for ranking candidates; the false-FAIL and PASS columns are, and they still show that window length is not the lever.

## Proposal (the owner's decision; nothing built)

Keep every shipped threshold; adopt none of the candidates above. The one correction recommended: commission an offline redesign of the season check (hourly first; the 5-minute mode needs it too: with weather an unchanged 5-minute scene is still flagged on 40 % of days, clear 5-minute 0 %). The deciding numbers (block threshold 0.3, 7-day blocks, 8 samples, paired material 0.1, shares 0.5 / 0.7) are defaults inside `shade.py`, not in the `PROPOSED` block, whose only season keys are the two window lengths measured above. Acceptance bar on this generator: stable scene falsely flagged on at most 10 % of days; at least 80 % of change days caught, leaf fall and leaf-out both, counted only when the verdict has the correct direction (leaf fall: transmission_up or LEAF_DROP_OR_CLEARING; leaf-out or new shading: NEW_SHADING or transmission_down_suspected); fewer than 5 clear days per window reported as NOT_PROVEN; HIGH reached on stable scenes in the months with clear days. New keys in the `PROPOSED` block would be the owner's decision. Option (not recommended alone): the 5-clear-day rule turns all 16 missed change days into NOT_PROVEN but cuts the season PASS share from 22 to 6 %.

## Limits

Synthetic: the generator and the learner share one clear-sky model; beam and diffuse light are scaled by the same sky factor; trees are blocks with sharp edges (a softer crown may flag less); one weather realisation per regime in Result 1 (four in Result 2); a 26-week forecast window and the 9 / 3 kWh requirement are parameters; decision-day inputs are GOOD. Sensitivity (review): hourly with weather and noise, sharp tree edges 75 % false flags, a soft 4-degree crown edge 65 %, a cloud-dependent beam and diffuse split 47 %; the clear-sky floor stays 45 to 56 %. Read 54 to 74 % as the upper range of a real effect, not as a rate on a real site. The result says nothing about real data, which the first real hourly window already showed to be too short for the paired check. Nothing here enables pre-solar export.
