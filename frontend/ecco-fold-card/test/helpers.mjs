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
