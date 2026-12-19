// The whole view model of the shell, computed by one pure function from configuration, states, the clock and measured sizes.
// The element only wires it to the DOM; every number and sentence on screen is built here or in the model modules it calls, so a
// fixture test can exercise every mode at every width without a browser.

import { v4Layout, type ArtworkLayout } from "../../../ecco-flow-3d-card/src/scene/iso.ts";
import type { RoutingData } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import type { StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { ShellConfig, ShellFocus } from "../config.ts";
import { GENERIC_PROFILE } from "../profile/generic.ts";
import { layerRouting } from "../profile/layer.ts";
import type { ProfileResolution } from "../profile/types.ts";
import type { GaugeModel } from "../view/gauge.ts";
import {
  cropPlate,
  gaugeOnScene,
  gaugeRect,
  isWall,
  layoutClass,
  lipFor,
  stageHeightFor,
  toStage,
  type Anchors,
  type LayoutClass,
  type PlateTransform,
  type Rect,
  type Size,
} from "./geometry.ts";
import { FOCUS_PRESETS, cropFocus, dimmedRoutes, focusStageHeight } from "./focus.ts";
import { buildNav, type HealthWordFn, type NavTile } from "./nav.ts";
import { readActivity, readNodes, type Activity, type NodeReadings } from "./nodes.ts";
import { buildPins, placePins, selectPins, titleChipBox, type PinKey, type Placement, type PinSpec, type TitleChipBox } from "./pins.ts";
import { buildProtections, type ProtectionItem } from "./protections.ts";
import { buildRoutes, type RouteVM } from "./routes.ts";
import { chooseScene, effectiveScene, plateRef, type PlateRef, type SceneChoice } from "./sceneChoice.ts";
import { computeStopped, type StoppedResult } from "./stopped.ts";
import { buildTitle, type TitleVM } from "./title.ts";
import { buildToday, type TodayVM } from "./today.ts";
import { COPY } from "../copy.ts";

export const SIDE_COLUMN_W = 440;
export const SIDE_COLUMN_W_WALL = 520;
export const SHELL_GAP = 14;

export interface Measured {
  pins?: Partial<Record<PinKey, Size>>;
  chip?: Size | null;
  stage?: Size | null;
}

export interface ModelInput {
  config: ShellConfig;
  states: StatesLike;
  nowMs: number;
  timeZone?: string;
  /** Content width of the shell (what its container queries see). */
  shellW: number;
  measured?: Measured;
  gauge?: GaugeModel | null;
  healthFn?: HealthWordFn;
  /** The scene profile in force (profile/registry.ts resolveProfile); absent: the generic profile. */
  profile?: ProfileResolution;
}

const GENERIC_RESOLUTION: ProfileResolution = { profile: GENERIC_PROFILE, source: "generic", note: null };

export interface ShellModel {
  cls: LayoutClass;
  wall: boolean;
  lip: number;
  stage: Size;
  /** CSS --sh: the stage height (a band may have grown to hold its required rows). */
  sh: number;
  transform: PlateTransform;
  scene: SceneChoice;
  plateRef: PlateRef | null;
  /** The media ids the profile in force may resolve (the only ids the shell's one websocket message may name). */
  mediaIds: string[];
  focus: ShellFocus | null;
  profile: ProfileResolution;
  readings: NodeReadings;
  activity: Activity;
  routes: RouteVM[];
  routing: RoutingData;
  layoutV4: ArtworkLayout;
  specs: PinSpec[];
  placement: Placement;
  chip: TitleChipBox;
  title: TitleVM;
  stopped: StoppedResult;
  aura: { x: number; y: number; accent: "gentle" | "free" | "battery"; idle: boolean } | null;
  gauge: { model: GaugeModel; rect: Rect; grey: boolean } | null;
  gaugeOnScene: boolean;
  today: TodayVM | null;
  nav: NavTile[];
  protections: ProtectionItem[];
  advice: boolean;
  /** The forecast words shown in the advice bar instead of a pin (phone width only); null otherwise. */
  adviceForecast: string | null;
  diagnostics: string[];
}

/** The stage size before it is measured: the side layout puts the dock column beside the scene from 1000 px. */
export function estimateStage(layout: "side" | "band", cls: LayoutClass, shellW: number, h: number): Size {
  if (layout === "side" && cls === "wide") return { w: Math.max(200, shellW - (shellW >= 1600 ? SIDE_COLUMN_W_WALL : SIDE_COLUMN_W) - SHELL_GAP), h };
  return { w: Math.max(200, shellW), h };
}

export function buildShellModel(inp: ModelInput): ShellModel {
  const c = inp.config;
  const cls = layoutClass(inp.shellW);
  const wall = isWall(inp.shellW, c.wall);
  const lip = lipFor(c.layout, cls);
  const resolution = inp.profile ?? GENERIC_RESOLUTION;
  const profile = resolution.profile;
  const focus = c.focus;
  // the profile's routing numbers first, the YAML `scene.routing` on top (the page's own configuration wins)
  const layoutV4 = v4Layout(2.0, layerRouting(profile.routing, c.scene.routing));
  const routing = layoutV4.routing;
  const anchors = routing.anchors as Anchors;

  const baseH = focus ? focusStageHeight(focus, cls) : stageHeightFor(c.layout, c.crop, cls);
  const measuredStage = inp.measured?.stage && inp.measured.stage.w > 0 && inp.measured.stage.h > 0 ? inp.measured.stage : null;
  // the side layout stretches the stage to the dock column, so only a measured height is trusted there
  const stageIn = measuredStage && c.layout === "side" && cls === "wide" ? measuredStage : estimateStage(c.layout, cls, inp.shellW, baseH);
  const crop = focus ? cropFocus(focus, stageIn, routing.canvas, routing, cls, focus === "full" ? undefined : profile.focus?.[focus]) : cropPlate(c.crop, stageIn, routing.canvas, routing, cls);
  const stage: Size = { w: stageIn.w, h: crop.stageH };
  const transform = crop.transform;

  const scene = chooseScene(inp.states, c.scene, inp.nowMs, inp.timeZone, profile);
  const sceneCfg = effectiveScene(c.scene, profile);
  const readings = readNodes(inp.states, c.nodes);
  const activity = readActivity(inp.states, c.strip_entities);
  const stopped = computeStopped(c.strip_entities, inp.states, inp.nowMs, inp.timeZone, c.strip_f4_always);
  const routes = buildRoutes(layoutV4, readings, { stopped: stopped.stopped, scale: transform.s, hide: profile.hide, dim: dimmedRoutes(focus, c.chrome.dim_routes) });

  const title = buildTitle(c.mode, c.title, inp.states, c.scene, inp.nowMs, inp.timeZone);
  const chipEst = titleChipBox(title.headline, cls, c.layout === "band", focus ? FOCUS_PRESETS[focus].compactChip : false);
  const chip: TitleChipBox = inp.measured?.chip ? { ...chipEst, w: inp.measured.chip.w, h: inp.measured.chip.h } : chipEst;

  const useGaugeOnScene = gaugeOnScene(c.mode, cls, !!inp.gauge);
  const gRect = useGaugeOnScene ? gaugeRect(stage, transform, anchors, lip, 220, chip) : null;
  const obstacles: Rect[] = [chip, ...(gRect ? [gRect] : [])];

  // the 220 px gauge on the cabinet IS the docked ring of the Gentle view: the battery pin then carries no mini ring (no duplicate level)
  const specs = selectPins(
    buildPins(c.mode, readings, {
      solar: !!c.nodes.solar,
      house: !!c.nodes.house,
      battery: !!c.nodes.battery_power,
      grid: !!c.nodes.grid_power || !!c.nodes.grid_outage,
      forecast: !!c.nodes.solar_forecast_today,
    }).map((p) => (useGaugeOnScene && p.key === "battery" ? { ...p, ring: null } : p)),
    c.chrome.pins,
  );
  // K1 (F8): on a phone the forecast is not a pin over the array (the scene is only 176 to 340 px high there and the pin covered the array): its words go into the advice bar under the scene instead
  const forecastSpec = cls === "narrow" ? specs.find((p) => p.key === "forecast") ?? null : null;
  const adviceForecast = forecastSpec ? [forecastSpec.label, forecastSpec.value.unit ? `${forecastSpec.value.text} ${forecastSpec.value.unit}` : forecastSpec.value.text].join(" ") + (forecastSpec.sub ? `, ${forecastSpec.sub}` : "") : null;
  const placement = placePins(forecastSpec ? specs.filter((p) => p.key !== "forecast") : specs, { stage, transform, anchors, cls, lip, obstacles, sizes: inp.measured?.pins });

  const showAura = c.chrome.aura ?? (c.mode === "home" || c.mode === "gentle" || c.mode === "masters");
  const cab = toStage(transform, anchors.battery_cabinet);
  const charging = (activity.gentle || activity.free) && !stopped.stopped;
  const aura = showAura ? { x: cab.x, y: cab.y, accent: activity.gentle ? ("gentle" as const) : activity.free ? ("free" as const) : ("battery" as const), idle: !charging } : null;

  const today = c.mode === "home" ? buildToday(inp.states, c.today) : null;
  const nav = c.mode === "home" ? buildNav(inp.states, c.strip_entities, c.nav, inp.nowMs, inp.timeZone, inp.healthFn) : [];
  const protections = buildProtections(c.mode, { states: inp.states, config: c.protections, readings, deadmanId: c.strip_entities?.deadman_armed });

  const diagnostics: string[] = [];
  if (c.diagnostics) {
    diagnostics.push(sceneCfg.pack || sceneCfg.media ? COPY.scene.diagnosticsPlate : COPY.scene.diagnosticsDrawn);
    // the profile line appears only when something is worth saying: a private profile in use, or a named one that could not be used
    if (resolution.source === "private") diagnostics.push(COPY.scene.diagnosticsProfilePrivate);
    else if (resolution.note === "named-missing") diagnostics.push(COPY.scene.diagnosticsProfileMissing);
    else if (resolution.note === "named-invalid") diagnostics.push(COPY.scene.diagnosticsProfileInvalid);
    if (!stopped.computed) diagnostics.push(COPY.scene.diagnosticsNotStopped);
  }

  return {
    cls,
    wall,
    lip,
    stage,
    // beside the dock column the stage stretches to it in CSS: --sh is only its MINIMUM (a measured height would ratchet and never shrink)
    sh: c.layout === "side" && cls === "wide" ? baseH : crop.stageH,
    transform,
    scene,
    plateRef: plateRef(scene.key, sceneCfg),
    mediaIds: sceneCfg.media ? Object.values(sceneCfg.media) : [],
    focus,
    profile: resolution,
    readings,
    activity,
    routes,
    routing,
    layoutV4,
    specs,
    placement,
    chip,
    title,
    stopped,
    aura,
    gauge: inp.gauge && gRect ? { model: inp.gauge, rect: gRect, grey: stopped.stopped } : null,
    gaugeOnScene: useGaugeOnScene,
    today,
    nav,
    protections,
    advice: c.mode === "strategy",
    adviceForecast,
    diagnostics,
  };
}
