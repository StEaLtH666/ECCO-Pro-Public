// Fixtures: tiles shaped like the legacy display tiles of the Production dashboard (a button-card with tap_action none, an ApexCharts card, a
// heading) and the kinds of tile that must never be folded. Entity ids are in the repository form (placeholder prefix ecco_clock_dongle).

/** A legacy display tile: a button-card with an explicit "none" tap and a read-only template. */
export const tile = (name, over = {}) => ({
  type: 'custom:button-card',
  section_mode: true,
  name,
  show_state: false,
  tap_action: { action: 'none' },
  custom_fields: { body: '[[[ const v = Number(states["sensor.ecco_clock_dongle_ecco_battery_soc"]?.state); return Number.isFinite(v) ? v.toFixed(0) + " %" : "--"; ]]]' },
  styles: { card: [{ padding: '12px' }] },
  grid_options: { columns: 'full', rows: 'auto' },
  ...over,
});

export const chart = () => ({
  type: 'custom:apexcharts-card',
  section_mode: true,
  grid_options: { columns: 48, rows: 6 },
  header: { show: true, title: 'Rates today', show_states: false },
  graph_span: '24h',
  series: [{ entity: 'sensor.ecco_clock_dongle_ecco_battery_soc', name: 'Level' }],
  card_mod: { style: ':host { background: transparent !important; }' },
});

export const heading = () => ({ type: 'heading', heading: 'Tariffs', heading_style: 'title', icon: 'mdi:currency-gbp' });
export const markdown = () => ({ type: 'markdown', content: 'A note.' });

export const good = () => ({ type: 'custom:ecco-fold-card', title: 'Tariff details', contents: 'Rates chart and tariff tiles', cards: [chart(), tile('Tariff now'), tile('Coming up')] });

/** Tiles that must NEVER be folded, each with the reason the card should give (a regular expression of it). */
export const controls = () => [
  ['a button-card with no tap_action (its default tap toggles)', { type: 'custom:button-card', name: 'X', entity: 'light.example', show_state: true }, /tap_action/],
  ['a button-card that toggles', tile('X', { tap_action: { action: 'toggle' } }), /action/],
  ['a button-card that calls a service', tile('X', { tap_action: { action: 'call-service', service: 'button.press', service_data: { entity_id: 'button.example' } } }), /action|control/],
  ['a button-card that performs an action', tile('X', { tap_action: { action: 'perform-action', perform_action: 'button.press', target: { entity_id: 'button.example' } } }), /action|control/],
  ['a hold action that toggles', tile('X', { hold_action: { action: 'toggle' } }), /action/],
  ['a double tap that navigates', tile('X', { double_tap_action: { action: 'navigate', navigation_path: '/x' } }), /action|control/],
  ['an icon tap that is not an object', tile('X', { icon_tap_action: 'toggle' }), /recognised/],
  ['a tile that names a template', tile('X', { template: 'ecco_stat' }), /template/],
  ['a confirmation on a tile', tile('X', { confirmation: { text: 'Sure?' } }), /control/],
  ['a script text that calls a service', tile('X', { custom_fields: { body: '[[[ hass.callService("button", "press", {}); return "x"; ]]]' } }), /script text/],
  ['a script text that fetches', tile('X', { custom_fields: { body: '[[[ fetch("x"); return ""; ]]]' } }), /script text/],
  ['a badge that navigates inside a heading', { type: 'heading', heading: 'X', badges: [{ type: 'entity', entity: 'sensor.example', tap_action: { action: 'navigate', navigation_path: '/x' } }] }, /action|control/],
  ['an entities card (rows can carry controls)', { type: 'entities', entities: ['switch.example'] }, /not a display type/],
  ['a native button card', { type: 'button', entity: 'button.example' }, /not a display type/],
  ['an ECCO card', { type: 'custom:ecco-controls-card' }, /not a display type/],
  ['the status strip (STOP GRID CHARGING)', { type: 'custom:ecco-status-strip-card', entities: {} }, /not a display type/],
  ['a conditional card', { type: 'conditional', conditions: [], card: { type: 'button', entity: 'button.example' } }, /not a display type/],
];

/**
 * VD-02 (review of 15 Dec 2026): the controls the guard used to MISS. Every one of these folded on 9a8ef71 (the guard read only the top-level type and the action keys); each is now kept open,
 * with the reason a person can read. The first six are the reviewer's own probe cases.
 */
export const hiddenControls = () => [
  ['a button-card whose custom field embeds an entities card (rows can carry controls)', tile('X', { custom_fields: { ctl: { card: { type: 'entities', entities: ['switch.example'] } } } }), /custom_fields\.ctl\.card is a nested entities card/],
  ['a button-card whose custom field embeds a tile card of the STOP button', tile('X', { custom_fields: { ctl: { card: { type: 'tile', entity: 'button.example' } } } }), /custom_fields\.ctl\.card is a nested tile card/],
  ['a button-card whose tap opens the more-info dialog of a button entity (the card entity)', tile('X', { entity: 'button.example', tap_action: { action: 'more-info' } }), /tap_action opens the more-info dialog.*button\.example/],
  ['a heading whose badge shows a switch entity', { type: 'heading', heading: 'X', badges: [{ type: 'entity', entity: 'switch.example' }] }, /badges\[0\] is a nested entity card/],
  ['a button-card whose more-info action names a switch', tile('X', { tap_action: { action: 'more-info', entity: 'switch.example' } }), /more-info dialog.*switch\.example/],
  ['a button-card whose hold action opens a script entity', tile('X', { hold_action: { action: 'more-info', entity: 'script.example' } }), /hold_action opens the more-info dialog.*script\.example/],
  ['a double tap that opens an input_boolean', tile('X', { double_tap_action: { action: 'more-info', entity: 'input_boolean.example' } }), /double_tap_action opens the more-info dialog/],
  ['a more-info on an input_number, a number, a select, a light and a lock (each dialog carries a control)', tile('X', { entity: 'input_number.example', tap_action: { action: 'more-info' }, hold_action: { action: 'more-info', entity: 'select.example' }, double_tap_action: { action: 'more-info', entity: 'lock.example' } }), /more-info dialog/],
  ['a more-info on an entity the guard cannot read (not an id)', tile('X', { tap_action: { action: 'more-info', entity: 'not an id' } }), /more-info dialog.*not an id/],
  ['a more-info whose entity is not text', tile('X', { tap_action: { action: 'more-info', entity: ['sensor.a'] } }), /more-info dialog.*unreadable/],
  ['a more-info on a template the guard cannot resolve', tile('X', { tap_action: { action: 'more-info', entity: '[[[ return "button.x"; ]]]' } }), /more-info dialog|script text/],
  ['an embedded card two levels down, not in a card slot', tile('X', { custom_fields: { a: { b: { type: 'button', entity: 'button.example' } } } }), /custom_fields\.a\.b is a nested button card/],
  ['an embedded ECCO card (any custom card, wherever it sits)', tile('X', { custom_fields: { a: { b: { c: { type: 'custom:ecco-controls-card' } } } } }), /nested custom:ecco-controls-card card/],
  ['an embedded button-card that does not say tap_action (its default tap toggles)', tile('X', { custom_fields: { a: { card: { type: 'custom:button-card', name: 'n' } } } }), /custom_fields\.a\.card: a button-card must say tap_action/],
  ['an embedded card in a list of cards', tile('X', { custom_fields: { a: { cards: [{ type: 'markdown', content: 'x' }, { type: 'entities', entities: [] }] } } }), /cards\[1\] is a nested entities card/],
  ['a markdown tile that embeds a conditional card', { type: 'markdown', content: 'x', card: { type: 'conditional', conditions: [], card: { type: 'button', entity: 'button.example' } } }, /nested conditional card/],
  // H-01 (independent review of 16 Dec 2026): the ApexCharts exemption belongs to a card of type custom:apexcharts-card, NOT to any object that happens to be called series, yaxis,
  // apex_config or all_series_config. The first four of these folded on 4515eb5 (the exemption was keyed on the option name, anywhere in a tile); each is the reviewer's own probe case.
  ['H-01: a button-card custom field named series that embeds an entities card', tile('X', { custom_fields: { series: { card: { type: 'entities', entities: ['switch.example'] } } } }), /custom_fields\.series\.card is a nested entities card/],
  ['H-01: a button-card custom field named yaxis that embeds the tile card of the STOP button', tile('X', { custom_fields: { yaxis: { card: { type: 'tile', entity: 'button.example' } } } }), /custom_fields\.yaxis\.card is a nested tile card/],
  ['H-01: a button-card custom field named apex_config that embeds a button card', tile('X', { custom_fields: { apex_config: { card: { type: 'button', entity: 'button.example' } } } }), /custom_fields\.apex_config\.card is a nested button card/],
  ['H-01: a button-card custom field named all_series_config that embeds a button-card with no tap_action', tile('X', { custom_fields: { all_series_config: { card: { type: 'custom:button-card', entity: 'switch.example' } } } }), /custom_fields\.all_series_config\.card: a button-card must say tap_action/],
  ['H-01: the same names on a markdown tile (not an ApexCharts card) hide nothing either', { type: 'markdown', content: 'x', series: [{ type: 'entities', entities: ['switch.example'] }], yaxis: { card: { type: 'button', entity: 'button.example' } } }, /series\[0\] is a nested entities card|yaxis\.card is a nested button card/],
  ['H-01: an ApexCharts-named block directly on a button-card, with a nested card two levels down', tile('X', { apex_config: { a: { b: { type: 'custom:ecco-controls-card' } } } }), /apex_config\.a\.b is a nested custom:ecco-controls-card card/],
];

/**
 * H-02 (independent review of 16 Dec 2026): a tile that NAMES an entity which carries a health, alarm, fault, warning, latch or alert state is never folded, whatever the tile does with it
 * (a display with tap none, a more-info on a sensor, an ApexCharts series, a script text). Before, only the build-time name test of the generated dashboards protected these, so an edit
 * made in the Home Assistant interface could fold them. The first three are the reviewer's own probe cases (each folded on 4515eb5).
 */
export const healthTiles = () => [
  ['a markdown card that shows the recovery latch', { type: 'markdown', content: "Recovery latch: {{ states('binary_sensor.ecco_recovery_latch') }}" }, /binary_sensor\.ecco_recovery_latch/],
  ['a button-card that shows an alert, tap none', { type: 'custom:button-card', entity: 'binary_sensor.ecco_alert_active', show_state: true, tap_action: { action: 'none' } }, /binary_sensor\.ecco_alert_active/],
  ['a button-card that shows the inverter fault code, more-info on the sensor', { type: 'custom:button-card', entity: 'sensor.ecco_clock_dongle_ecco_inverter_fault', show_state: true, tap_action: { action: 'more-info' } }, /inverter_fault/],
  ['the inverter state read inside a script text', tile('X', { custom_fields: { body: '[[[ return states["sensor.ecco_clock_dongle_ecco_inverter_system_state"].state; ]]]' } }), /inverter_system_state/],
  ['an ApexCharts series on the inverter warning', { ...chart(), series: [{ entity: 'sensor.ecco_clock_dongle_ecco_inverter_warning', name: 'W' }] }, /inverter_warning/],
  ['a nested card that shows an alarm', tile('X', { custom_fields: { a: { card: { type: 'markdown', content: "{{ states('binary_sensor.ecco_example_alarm') }}" } } } }), /binary_sensor\.ecco_example_alarm/],
  ['a tile naming a warning switch (a display with tap none)', tile('X', { entity: 'switch.ecco_example_warning', tap_action: { action: 'none' } }), /switch\.ecco_example_warning/],
  ['a tile naming a health entity in a card_mod style', tile('X', { card_mod: { style: "ha-card::after { content: '{{ states(\"sensor.ecco_example_health\") }}'; }" } }), /sensor\.ecco_example_health/],
  ['a read-failures counter', tile('X', { entity: 'sensor.ecco_clock_dongle_telemetry_read_failures_since_boot', tap_action: { action: 'none' } }), /read_failures/],
  ['a planned stop owed flag', tile('X', { entity: 'binary_sensor.ecco_clock_dongle_ecco_planned_stop_owed', tap_action: { action: 'none' } }), /stop_owed/],
  ['an entity named in an object key', tile('X', { custom_fields: { 'sensor.ecco_example_error': 'x' } }), /sensor\.ecco_example_error/],
];

/** Display tiles that are NOT health entities and still fold (the rule must not refuse everything). */
export const plainDisplays = () => [
  ['the battery level', tile('X', { entity: 'sensor.ecco_clock_dongle_ecco_battery_soc', tap_action: { action: 'none' } })],
  ['a tariff rate', tile('X', { custom_fields: { body: '[[[ return states["sensor.example_import_rate"].state; ]]]' } })],
  ['an ApexCharts rate chart', { ...chart(), series: [{ entity: 'sensor.example_import_rate', name: 'Rate' }] }],
  ['the word alert in a name, not in an entity id', tile('Alert settings and the latch words', { custom_fields: { body: 'Nothing to alarm about: health tips, recovery plans, errors of the past' } })],
];
