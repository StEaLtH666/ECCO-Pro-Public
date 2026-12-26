# ECCO Strategy card

Today's and tomorrow's strategies side by side: **confidence**, the **reasons** in plain words, the **planned actions** on 24 hour lanes
with a step list, the **estimated energy** and the **cost bounds**. It is read-only. It shows what ECCO is doing now and what ECCO
Intelligence advises, and it applies nothing: the card has no button, makes no service call, and its call guard (`isAllowedCall`) is the
constant `false`.

Offline and unreleased: not installed, not registered, not connected to Home Assistant (UI specification section 3.6, lane C).

## What each day shows

| Part | Today | Tomorrow |
|---|---|---|
| Headline and detail | what is running, or what ECCO has been told to do later today, or why there is no advice | "Tomorrow: charge to 80 % in 00:30 to 05:30." with the target line, the expected energy and a pointer to the Gentle card |
| Confidence | always **Not rated** ("Today follows what is running, so there is no advice to rate.") | the **lowest of three**: charge target, solar and overnight use, with each one's own word; any one not rated makes the whole **Not rated** |
| Reasoning (a closed box that opens by itself when confidence is Low or not rated, Intelligence is not OK, or the advice differs from the target that will run) | the Gentle plan's sentence, running overrides, the tariff band now, the battery outlook (an estimate) | the binding constraint, the need, solar, the reserve, and every reason code in plain words; an unknown code shows the honest fallback |
| Planned actions | four 24 hour lanes (cheap-rate slot, Gentle Charging, Free Power, Dump to Grid) with a now tick, and the step list | the same, with no now tick |
| Energy | charged so far, still to add (Estimate), grid import so far, solar so far against the forecast | solar forecast, battery tomorrow morning, grid energy for the charge, weather (all Forecast) |
| Cost | "between GBP a and GBP b" (Estimate) or **Not available** with the reason | the same, for tomorrow's rates |

The seven states of the deck are idle, planned, running (Today only), paused, stale, blocked or failed, and not enough data. A day
that cannot be advised shows no advice figure: no confidence level, no morning level, no grid energy, no price.

**How to read Tomorrow's advice (UI5).** The headline target covers a *cautious* estimate of use from the end of the charge until the **next charge window opens**
(the detail line names that time and says whether solar is counted on); it is not the level you will see in the morning. The **Battery tomorrow morning** tile is the
likely level at the time the advice states (09:00), with the forecast range (p10 to p90, for example "Likely 85 to 93 %") and its confidence, each only when published. The
reasoning box ends with one fixed line of assumptions (the engine does not publish them). When the Gentle target cannot be read, the card says "The inverter schedule charges to
N %, and Gentle is not setting a target now" instead of calling the schedule's number your Gentle target. **Cost:** when tomorrow's import rates are not all published (the ready flag is not on),
the price is an **Estimate, today's rates** (grid energy times today's lowest and highest rate, labelled as such); with no rates to estimate from it is **Not available** with the reason. The card
never prices from a guess: it needs `entities.tariff_ready` (and, for the estimate, `today_cheap_rate` and `today_peak_rate`) mapped.

## Configuration

```yaml
type: custom:ecco-strategy-card
view: both              # both | today | tomorrow | tomorrow-dock | tonight | solar | morning | road
mode: production        # production | geek
surface: flat           # flat | dock | scene   (dock and scene are Night only)
advice_bar: true        # print "Advice only: ECCO shows this and applies nothing." (default: true for view both)
status_line: true       # "Intelligence OK . Data quality OK . Updated 02:00" (default: true for view both and in Geek)
link: /dashboard-production/intelligence     # tomorrow-dock only: the "Open strategy" link
plan:
  entity_prefix: ecco_clock_dongle           # the six inverter time slots are named after it
entities:                                    # every key is optional; an entity that is not set up is said so, never read as zero
  gentle_active: binary_sensor.ecco_clock_dongle_gentle_charge_active
  ...
```

`theme`, `perf`, `motion` and `wall` are the common keys of the design package. [`examples/full.yaml`](examples/full.yaml) names every
entity key; the other examples show the small Home dock, one dock for a scene shell, and Geek mode.

**Five optional Gentle keys (23 Dec 2026).** They let the card say who starts tonight's Gentle charge and whether it is ready, instead of promising it:
`gentle_automation` (`input_boolean.ecco_gentle_automation_enabled`, the owner's standing setting), `gentle_unattended`
(`input_boolean.ecco_gentle_unattended_allowed`), `gentle_readiness` (**the raw** `sensor.ecco_readiness_gentle`: its attributes
`attended_blockers` and `unattended_blockers` are read, so never point it at the `_display` copy), `gentle_readiness_held`
(`sensor.ecco_readiness_gentle_display`, the display twin whose `held` attribute names the tokens that are not yet failing for 20 seconds) and
`gentle_scheduler` (`automation.ecco_gentle_nightly_start`, shown, never toggled). `gentle_auto_inputs` must stay configured too (it tells that only
the window is missing). Leave them out and the card says it cannot tell, never that ECCO will start Gentle. **Wire `gentle_readiness_held` as well as
`gentle_readiness`:** without the twin the card briefly says "not ready" for about 5 seconds every minute (the dongle's configuration re-read lowers the
live match for that long), and nothing else would show it; the Production dashboard test pins both ids on every strategy card.
The nightly start is due at the window start plus the owner's start offset (helper `ecco_gentle_start_offset_min`, 0 to 60 minutes): the card says ECCO
checks "when the window opens", which is exact only at offset 0; with a set offset the check can be up to an hour later (a key for the offset is a
possible later change). The nightly start automation exists only after the bundled install; until then `gentle_scheduler` reads unavailable and the
card says it does not know.

**Five more optional keys (25 Dec 2026).** `nightly_next_start` (`sensor.ecco_nightly_next_start`, the instant ECCO's nightly start is due; the Tonight list adds a row for it only while ECCO is the one set to
start Gentle), `nightly_last_result` and `nightly_last_attempt` (`input_text.ecco_nightly_last_result` and `input_text.ecco_nightly_last_attempt`, read by the Morning report), `solar_accuracy` (a percent
sensor; leave it out until ECCO publishes that record) and `solar_dampening` (`sensor.ecco_intent_pv_dampening`, the Solar trust view). The Production dashboard names the first three, for the Tonight list
and the Morning report at the top of its Gentle page (26 Dec 2026); Solar trust and Road to everyday use are in the card but on no dashboard yet.

ECCO Intelligence is **not** configured: its entity ids are the contract's own (`ecco-intel-entities/1`) and are held as defaults in the
Intelligence card that this card imports, so the dashboard YAML never names them (data map F-5).

### One statement per view

"Advice only: ECCO shows this and applies nothing." is written once per view. The card that holds both days prints it in its bar; every dock
carries the **Advice only** pill instead. When two single-day cards sit in a scene shell, the shell prints the sentence once and these cards
leave `advice_bar` off.

## Four more views (25 Dec 2026, display only, nothing new is read from a place that does not exist)

Each is `view:` of the same card, so it ships in the one bundle; none has a control, a link or a call. Every unreadable input is said in words, never drawn as a calm figure.

- **`view: tonight`: one list of the night, 18:00 to 08:00, over midnight.** The steps of Today and Tomorrow in order, each with who acts: the inverter (its own schedule), ECCO,
  you (an override you switched on, or a window that waits for you), or "Not known" when the Gentle settings cannot be read. Advice from Intelligence is listed apart under its own
  heading and never as a plan. Before 08:00 it is the night in progress; from 08:00 the coming night. One divider names the date after midnight. An empty list says "Nothing is
  planned" only when every source was read; otherwise it says the night cannot be listed in full. A Free Power or Dump to Grid run that is on now is a "Now" row of ECCO's even when
  nobody armed it (a run started by hand has no step of its own), and while one runs the list does not say the inverter charges on its own schedule. A running flag that cannot be read
  (or is not set up) puts the footnote under the list and never lets it read as a quiet night. A cheap-rate window that is open now is listed as open at any hour of the night, also
  one that opened before midnight, with its close across midnight; its close is the inverter's own, and "your original settings are put back" is said only while a Gentle charge runs.
  While a Gentle charge runs, only the window that contains now is ECCO's; a later window still says who will start it.
- **`view: solar`: Solar trust.** Made so far today against the weather services' forecast for today, tomorrow's one figure (corrected, or the weather services' with the reason it is not
  corrected), the forecast accuracy and the data behind it (Intelligence's state, data quality, confidence, the time of the last result), with the one advice-only sentence. The
  accuracy tile reads the optional `solar_accuracy` sensor (a percent); until ECCO publishes such a record it says "Not measured yet", and a record that cannot be read says so. The optional
  `solar_dampening` sensor (`sensor.ecco_intent_pv_dampening`, 0 to 1) shows as "Forecast counted at 85 %", the share of the weather services' figure ECCO counts on; a factor outside 0 to 1 is not shown as a share.
- **`view: morning`: Morning report.** Who controlled last night's charge and its last result (from `nightly_last_result` and `nightly_last_attempt`, only when the attempted window started in
  last night, 18:00 the evening before to 08:00 this morning: an older result, the night before last included, is never called last night's), the window, the battery level now and the Gentle target, and the grid and battery energy counted **since midnight** (said so on
  the card; a night that starts before midnight shows only the part after it). No cost figure and no battery-at-start figure: neither is a sensor today. Every first word the nightly
  start writes is classified: started (STARTED); not started (SKIPPED, SKIPPED BY DESIGN, FIX INPUT, BLOCKED, and GAVE UP when the package says nothing changed); **not confirmed** (SKIPPED INTERRUPTED,
  BLOCKED UNKNOWN, and GAVE UP with the reason START_FAILED, or after a retry that was made but not confirmed (the package says "the retry was not confirmed"), after which the package itself says ECCO
  cannot say that nothing changed: the card says the start was not confirmed, never "did not start", and names nobody); pending (ASKED, REQUESTING, WAITING); ended (FINISHED, ENDED, ENDED EARLY, ENDED NOT SEEN: the night's own report); anything else is "other" and is never read as a start. The reason
  codes are never printed (the card strips them, and uses its own plain sentence where the package's contains a technical word). A package sentence that is too long for the line is cut at the last whole
  sentence or clause, never inside a word. "Who controlled it" names the inverter's own schedule only for a plain "not started"; a session that was already open, an override of yours (read or unreadable),
  a start that was not confirmed, a missing record and a record replaced by a later window all say "Not known". A night that ran and ended says "ECCO's Gentle charge" (the package does not say who
  pressed start). A record for a window that began after last night ended is said to have replaced last night's record.
  The three pending texts are never read as a start and never as last night's start, and each is told in the words of its own step: ASKED means ECCO is **checking** whether Gentle can start and nothing
  has been asked yet; REQUESTING means ECCO **has asked** and the answer is not recorded; WAITING means the first request was **refused** (or, when the reason is START_FAILED, **not confirmed**: the package says so itself) and ECCO asks once more a few minutes later. While the window began
  no more than 75 minutes ago (the package's longest start delay of 60 minutes plus its own 11 minute run, and a margin) the card says the step is under way; after that: "The check for last night did not
  finish, so nothing is known to have been asked" (ASKED), "ECCO asked Gentle to start last night, but no answer was recorded" (REQUESTING), or that the first request was refused (or not confirmed) and no answer to a second try
  was recorded (WAITING). Either way "Who controlled it" says "Not known".
  **This view may be on a dashboard only while the nightly start package writes these texts** into `nightly_last_result` before it records the attempt. Without them a Home Assistant
  restart between the attempt and the answer leaves the previous night's STARTED text beside the new attempt, and nothing on the card can tell the two apart. The nightly package of the ramp25 build does
  write them (ASKED in the action right before the attempt is recorded, then REQUESTING or WAITING, then the night's own outcome), and the dashboard generator wires this view at the top of the Gentle page
  (26 Dec 2026; the Tonight list sits beside it). The card test reads the package and fails on any first word it does not know, and `test_ecco_product_dashboards.py` pins the order of the two writes: run both
  whenever the nightly package changes.
- **`view: road`: Road to everyday use.** For Gentle Charging, Free Power, Dump to Grid and Solar Intelligence: what it does now (read live), then the proof and the next step written down in
  the `road:` block of the card configuration (`proof:` and `next:`, plain ASCII, at most 200 characters, per feature). They are labelled as recorded by hand, not measured now, and nothing reads them.

**Extension point: the energy plan panel.** It does not exist because its plan sensors do not. When they do, it is a new builder beside `model/panels.ts` with the same inputs (the states, the
configuration and the two day models), a new view name in `config.ts` and one case in `view/panels.ts`; nothing here names a plan sensor.

## Where each figure comes from

* ECCO Intelligence: read through `deriveModel` of the Intelligence card, unchanged: the contract check, the null rule, the validity rule,
  the same-publish rule and the watchdog. The build imports that file and cuts only its element registration (`build.config.mjs`).
* The cheap-rate window: the six inverter time slots (`readTouTable` of the Energy Actions plan adapter), because the window sensors are
  unavailable for about seven hours a day.
* Armed Free Power and Dump to Grid schedules: the owner's helpers. Overrides (Hold battery, Skip tonight, Prepare for power cut): only
  while the owner has one running (`readOverrideHelpers`). Intelligence never proposes an override; the reasoning box says so.
* The sun curve: the **shape** of one provider's hourly forecast, read from the Solcast sensor's `detailedHourly` attribute by the Weather
  and Solar card's own parser. The ECCO blend sensors carry only the daily total, so the figure shown is the blend and the curve is labelled
  as a forecast shape.
* Cost: grid energy times the day's lowest and highest rate, only when the energy and both rates read (data map D05); never an invented price.
* Tomorrow's weather: the daily forecast of the weather entity, through the one read-only message `weather/subscribe_forecast`.

## Reason codes

`src/model/reasonWords.ts` holds the code-to-words table. `test/reasonWords.test.ts` reads the integration source on every run: every code
the integration can publish has words (an exact entry, a pattern such as `DECISION_D3_OPEN`, or a family such as `HISTORY_*`), and every exact
entry is a code that still exists. A code with no words reads "ECCO Intelligence gave a reason this card does not know ({code})." The
specification's proposed words were checked code by code; the differences are listed in the lane handover.

## Honest numbers

A figure that is not a plain fact says what it is (Measured, Estimate, Forecast); an estimate carries a tilde and a dotted underline. A figure
with no source says "Not available" at figure size with its reason and prints no digit. An entity that never fired reads `unknown` and is not
"unavailable". The card never describes advice as something ECCO has done.

## Build and test

```
npm run build        # dist/ecco-strategy-card.js (esbuild; one ES module)
npm test             # node --test --test-concurrency=1 "test/*.test.ts"   (Node 24 type stripping; set NODE_OPTIONS=--max-old-space-size=2048)
npm run typecheck    # tsc --noEmit
```

```
node preview/capture.mjs <outDir> [--only <name>]    # headless Chrome: 21 jobs (states, widths 360 to 1600, flat, dock, light, Geek, wall)
```

`preview/capture.mjs` inlines the built bundle into a static page with a stand-in `hass`, probes the real layout engine (overflow, text size,
tap targets, lanes, meters) and takes screenshots. The width is a wrapper around the card (the card uses container queries only). Keep the
output folder outside every repository. It proves the card's own markup and CSS, not Home Assistant's behaviour.

`node_modules` is a directory junction to another card's copy (no download). The tests read the golden contract fixtures of
`intelligence/tests/fixtures/advisory_contract` in place.

## Not proven here (needs a real Home Assistant frontend or hardware)

Hosting by tag inside the scene shell, the Companion app, a real forecast subscription, `backdrop-filter` and container queries on the wall
tablet, and real recorder data. Each is marked UNPROVEN in the lane handover.
