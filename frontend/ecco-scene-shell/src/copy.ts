// Every string the shell shows lives here (UI_SPEC 3.0.8, 5.1.2, 5.1.4 and 5.4). Plain ASCII, at most 200 characters, British
// English, 24 hour clock, "80 %" with a space. test/copy.test.ts lints this file and the rendered text of every fixture.
// {braces} are filled by the model functions; a value that cannot be read is never replaced by 0, it prints "--" and a reason.

import type { ShellMode } from "./config.ts";

export const COPY = {
  /** The wordmark chip: E in OK green, 0.34em tracking (CSS). */
  brand: { first: "E", rest: "CCO" },
  titles: {
    home: "Tonight at home",
    gentle: "Gentle Charging",
    masters: "Charge and export",
    strategy: "Intelligence",
    history: "Power flow",
  } satisfies Record<ShellMode, string>,

  card: { description: "The Real House scene as the setting of an ECCO view, with live pins, the protections row and the feature cards as docks." },

  scene: {
    ariaPlate: "The house and garden",
    ariaVector: "The house and garden, drawn view",
    diagnosticsDrawn: "Scene: drawn view",
    diagnosticsPlate: "Scene: picture",
    diagnosticsNotStopped: "Stopped state: not computed (strip entities missing)",
    diagnosticsProfilePrivate: "Scene profile: private",
    diagnosticsProfileMissing: "Scene profile: generic (the named profile is not registered)",
    diagnosticsProfileInvalid: "Scene profile: generic (the named profile is not valid)",
  },

  pins: {
    home: "Home load",
    solar: "Solar",
    battery: "Battery storage",
    grid: "Grid",
    forecast: "Solar forecast today",
    kindForecast: "Forecast",
    notReporting: "not reporting",
    none: "--",
    solarIdle: "No generation",
    batteryCharging: "Charging",
    batteryDischarging: "Discharging",
    batteryHolding: "Holding",
    gridImporting: "Importing",
    gridExporting: "Exporting",
    gridNoFlow: "No flow",
    gridOutageValue: "GRID OUTAGE",
    gridOutageSub: "Mains supply lost",
    gridUnknownSub: "Grid power unknown",
    gridUnknownDetail: "The grid power reading is not available",
    forecastTomorrow: "Tomorrow",
    unitKw: "kW",
    unitW: "W",
    unitKwh: "kWh",
    unitPct: "%",
  },

  today: {
    eyebrow: "Today so far",
    kind: "Measured",
    tiles: {
      pv: "Solar",
      load: "Home use",
      grid_import: "Grid import",
      grid_export: "Grid export",
      battery_charge: "Battery in",
      battery_discharge: "Battery out",
    },
    forecastLabel: "Solar forecast",
    forecastKind: "Forecast",
    forecastNone: "Solar forecast: not available",
    tariffNow: "Tariff now",
    tariffUnknown: "Tariff now: not available",
    perKwh: "per kWh",
    notReporting: "not reporting",
  },

  protections: {
    heading: "How tonight is protected",
    dongle: { title: "The dongle protects itself.", text: "It refuses an unsafe start and keeps its own limits running." },
    ceiling: {
      title: "11 kW import limit, never raised.",
      live: "Right now the house imports {amount}.",
      untrusted: "The house import reading is not trusted right now.",
    },
    timer: {
      title: "5-minute safety timer.",
      text: "If Home Assistant is lost, the dongle stops grid charging after 5 minutes. This is not a guarantee that export stops.",
      armed: "Armed.",
      notArmed: "Not armed: no charging session is open.",
      cannotCheck: "Cannot check this right now.",
    },
    reserve: {
      titleWithValue: "Your reserve, {pct} %, is a planning limit",
      titleNoValue: "Your reserve is a planning limit",
      text: "inside ECCO. It is not a guaranteed emergency reserve.",
    },
  },

  nav: {
    ariaLabel: "Other views",
    masters: { title: "Charge and export" },
    strategy: { title: "Intelligence" },
    history: { title: "Power flow", line: "Today, yesterday, week, month and year." },
    health: { title: "System health" },
    mastersIdle: "Nothing running. Free Power ready.",
    mastersFreePower: "Free Power is running, {min} min left.",
    mastersFreePowerNoTime: "Free Power is running.",
    mastersGentle: "Gentle Charging is running.",
    mastersDumpRunning: "Dump to Grid is running.",
    mastersDumpArmed: "Dump to Grid is armed for {time}.",
    mastersDumpArmedNoTime: "Dump to Grid is armed.",
    mastersHeld: "Held: {reason}.",
    mastersUnknown: "Open Charge and export.",
    strategyAdvice: "Advice only. Tomorrow: charge to {pct} %.",
    strategyStale: "Advice is out of date.",
    strategyNone: "No advice to show right now.",
    strategyUnknown: "Advice cannot be read right now.",
    healthOk: "All systems healthy.",
    healthAttention: "{count} need a look: {first}.",
    healthAttentionNoName: "{count} need a look.",
    healthPartial: "Some readings are missing.",
    healthUnknown: "Open System health.",
  },

  advice: {
    sentence: "Advice only: ECCO shows this and applies nothing.",
  },

  placeholder: {
    notInstalled: "This card is not installed: {tag}",
    notBuilt: "This card could not be built: {tag}",
  },

  /** Words for the title chip subtitle: "Sun 13 Dec, 02:10, clear night, 3 C". */
  weather: {
    "clear-night": "clear night",
    sunny: "sunny",
    partlycloudy: "partly cloudy",
    cloudy: "cloudy",
    rainy: "rain",
    pouring: "heavy rain",
    snowy: "snow",
    "snowy-rainy": "sleet",
    fog: "fog",
    hail: "hail",
    lightning: "thunder",
    "lightning-rainy": "thunder and rain",
    windy: "windy",
    "windy-variant": "windy",
    exceptional: "unsettled",
  } as Record<string, string>,
  temperatureUnit: "C",
  heldNames: {
    HOLD_BATTERY: "Hold battery",
    SKIP_TONIGHT: "Skip tonight",
    PREPARE_POWER_CUT: "Prepare for power cut",
  } as Record<string, string>,
  heldGeneric: "an override is on",
  ringLabel: "{pct} %",
  ringAria: "Battery level {pct} %",
} as const;

export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{([a-z]+)\}/g, (_m, k: string) => String(values[k] ?? ""));
}
