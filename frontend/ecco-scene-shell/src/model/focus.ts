// The focus engine (L2-C2): named views of the scene. A page says what it is about (`focus: battery`) and the shell crops the plate
// to that part of the garden, sets the stage height for the width class, tones down the routes that are not the page's subject and
// can leave out pins. Pure: numbers in, numbers out.
//
//   full       the whole garden (the garden crop). Heights 340 / 420 / 560 (narrow / mid / wide).
//   battery    the battery cabinet, its route and the inverter, fitted into the stage (side layout, the Gentle page). 300 / 380 / 520.
//   grid       a full-width band: the battery cabinet and the grid route down to the inverter, plus the pylon when it is close
//              enough to share the band. 176 / 230 / 270, and the band GROWS when its rows need more.
//   solar      a full-width band on the main array. 190 / 240 / 300.
//   panorama   a compact full-width strip centred between the array and the house: the setting above a chart. 150 / 190 / 240.
//
// The region of each focus comes from the anchors of the routing in force (the V4 numbers, or a private profile's), never from fixed
// rows, unless a profile names the region itself. A pin whose anchor lies outside the crop is clamped to the stage edge (pins.ts) and
// is never dropped for that reason.

import type { PowerRouteKey, RoutingData } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import type { ShellFocus } from "../config.ts";
import { bandCrop, cropPlate, fitPlate, type Canvas, type CropResult, type LayoutClass, type PlateRegion, type Size } from "./geometry.ts";

export type FocusKind = "cover" | "fit" | "band";

export interface FocusPreset {
  kind: FocusKind;
  /** Stage height (px) by width class, before a band grows to hold its rows. */
  heights: Record<LayoutClass, number>;
  /** The power routes that are the page's subject; the others are dimmed (never removed). */
  routes: readonly PowerRouteKey[] | "all";
  /** Dim the routes outside `routes` unless the page's `chrome.dim_routes` says otherwise. */
  dimByDefault: boolean;
  /** A compact title chip (no subtitle) at every width. */
  compactChip: boolean;
}

const h = (narrow: number, mid: number, wide: number): Record<LayoutClass, number> => ({ narrow, mid, wide });

export const FOCUS_PRESETS: Record<ShellFocus, FocusPreset> = {
  full: { kind: "cover", heights: h(340, 420, 560), routes: "all", dimByDefault: false, compactChip: false },
  battery: { kind: "fit", heights: h(300, 380, 520), routes: ["battery", "grid"], dimByDefault: true, compactChip: false },
  grid: { kind: "band", heights: h(176, 230, 270), routes: ["grid", "battery"], dimByDefault: true, compactChip: false },
  solar: { kind: "band", heights: h(190, 240, 300), routes: ["solarMain", "solarGarage"], dimByDefault: true, compactChip: false },
  panorama: { kind: "band", heights: h(150, 190, 240), routes: "all", dimByDefault: false, compactChip: true },
};

export const focusStageHeight = (focus: ShellFocus, cls: LayoutClass): number => FOCUS_PRESETS[focus].heights[cls];

/** The pylon joins the grid band only when the band would not need more than this many plate rows to hold it. */
export const GRID_PYLON_MAX_SPAN = 330;
/** Plate px of room around the battery view's subject. */
export const BATTERY_PAD = 70;
/** Plate rows above and below the main array anchor in the solar band, and above and below the middle of the panorama. */
export const SOLAR_HALF_SPAN = 100;
export const PANORAMA_HALF_SPAN = 50;

const clampTo = (v: number, lo: number, hi: number): number => Math.max(lo, Math.min(hi, v));

/**
 * The region a focus is about, from the anchors and routes of `routing` (null for `full`). Bands use only the rows (`y0`, `y1`);
 * `battery` is fitted by its whole rectangle. A profile's own region for the focus replaces the computed one.
 */
export function focusRegion(focus: ShellFocus, routing: RoutingData, own?: PlateRegion): PlateRegion | null {
  if (focus === "full") return null;
  if (own) return own;
  const { width, height } = routing.canvas;
  const a = routing.anchors;
  const rows = (y0: number, y1: number): PlateRegion => ({ x0: 0, x1: width, y0: clampTo(y0, 0, height), y1: clampTo(y1, 0, height) });
  switch (focus) {
    case "battery": {
      const pts = [a.battery_cabinet, a.inverter, ...routing.power.battery];
      const xs = pts.map((p) => p.x);
      const ys = pts.map((p) => p.y);
      return {
        x0: clampTo(Math.min(...xs) - BATTERY_PAD, 0, width),
        x1: clampTo(Math.max(...xs) + BATTERY_PAD, 0, width),
        y0: clampTo(Math.min(...ys) - BATTERY_PAD, 0, height),
        y1: clampTo(Math.max(...ys) + BATTERY_PAD, 0, height),
      };
    }
    case "grid": {
      // the cabinet row and the end of the grid route (where it meets the inverter), as the corridor crop; the pylon joins when it is near
      const gridEnd = routing.power.grid[routing.power.grid.length - 1]?.y ?? a.inverter.y;
      let y0 = Math.min(a.battery_cabinet.y, gridEnd);
      let y1 = Math.max(a.battery_cabinet.y, gridEnd);
      const py = a.pylon_light.y;
      if (Math.max(y1, py) - Math.min(y0, py) <= GRID_PYLON_MAX_SPAN) {
        y0 = Math.min(y0, py);
        y1 = Math.max(y1, py);
      }
      return rows(y0, y1);
    }
    case "solar":
      return rows(a.main_pv.y - SOLAR_HALF_SPAN, a.main_pv.y + SOLAR_HALF_SPAN);
    case "panorama": {
      const mid = (a.main_pv.y + a.house.y) / 2;
      return rows(mid - PANORAMA_HALF_SPAN, mid + PANORAMA_HALF_SPAN);
    }
  }
}

/** The crop of a focus: where the plate sits in the stage, and the stage height actually used (a band may grow to hold its rows). */
export function cropFocus(focus: ShellFocus, stage: Size, canvas: Canvas, routing: RoutingData, cls: LayoutClass, own?: PlateRegion): CropResult {
  const region = focusRegion(focus, routing, own);
  if (!region) return cropPlate("garden", stage, canvas, routing, cls);
  if (FOCUS_PRESETS[focus].kind === "fit") return fitPlate(stage, canvas, region);
  return bandCrop({ y0: region.y0, y1: region.y1 }, stage, canvas);
}

/** Which routes are drawn at reduced strength: those outside the focus's subject, when dimming applies. */
export function dimmedRoutes(focus: ShellFocus | null, dimRoutes: boolean | undefined): readonly PowerRouteKey[] {
  if (!focus) return [];
  const preset = FOCUS_PRESETS[focus];
  const on = dimRoutes ?? preset.dimByDefault;
  if (!on || preset.routes === "all") return [];
  const all: PowerRouteKey[] = ["solarMain", "solarGarage", "battery", "grid", "home"];
  return all.filter((k) => !(preset.routes as readonly PowerRouteKey[]).includes(k));
}
