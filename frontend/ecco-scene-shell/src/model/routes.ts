// Routes: the power wires drawn over the plate. Direction and speed follow the SIGN and SIZE of the power exactly as the Real House
// card does (core/motion.ts: motionFor and particleLapS, the same lap curve). A route carries packets only while its magnitude is
// above 50 W; below that it is a dim dashed wire; under data-stopped every route is dead and nothing moves (UI_SPEC 3.1.5).

import { buildFlowEdges, type FlowEdge, type FlowId } from "../../../ecco-flow-3d-card/src/core/power.ts";
import { motionFor, particleLapS } from "../../../ecco-flow-3d-card/src/core/motion.ts";
import { routeTracks, type ArtworkLayout } from "../../../ecco-flow-3d-card/src/scene/iso.ts";
import type { PowerRouteKey, Pt } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import type { NodeReadings } from "./nodes.ts";

/** Packets only above this magnitude (UI_SPEC 3.1.5). */
export const PACKET_MIN_W = 50;
/** The shell CSS moves the dash pattern by this many screen px per animation cycle (scene.css keyframes ecco-scene-run). */
export const DASH_CYCLE_PX = 74;
/** The fastest dash cycle drawn (about 740 screen px a second): above it the packets would be a blur, whatever the power. */
export const MIN_CYCLE_S = 0.1;

export type RouteState = "moving" | "idle" | "dead";
/** The accent variable a route is drawn in (read by `.ecco-route { stroke: var(--rc) }`). */
export type RouteColour = "--ecco-solar" | "--ecco-battery" | "--ecco-import" | "--ecco-export" | "--ecco-house";

export interface RouteVM {
  key: PowerRouteKey;
  flow: FlowId;
  colour: RouteColour;
  /** SVG path strings in plate px (the part in sight; the buried stretch is not drawn). */
  d: string;
  state: RouteState;
  /** Energy travels against the drawn direction (battery charging, grid exporting). */
  reversed: boolean;
  magnitudeW: number | null;
  /** Seconds for one dash-pattern cycle, or null when nothing moves. */
  cycleS: number | null;
  lengthPlatePx: number;
  /** Outside the page's focus: drawn at reduced strength (never removed, never while the system is stopped). */
  dim: boolean;
}

const FLOW_OF: Record<PowerRouteKey, FlowId> = { solarMain: "solar", solarGarage: "solar", battery: "battery", grid: "grid", home: "home" };

export function polylineLength(points: Pt[]): number {
  let n = 0;
  for (let i = 1; i < points.length; i++) n += Math.hypot(points[i]!.x - points[i - 1]!.x, points[i]!.y - points[i - 1]!.y);
  return n;
}

function colourOf(flow: FlowId, edge: FlowEdge): RouteColour {
  if (flow === "solar") return "--ecco-solar";
  if (flow === "battery") return "--ecco-battery";
  if (flow === "home") return "--ecco-house";
  return edge.reversed ? "--ecco-export" : "--ecco-import";
}

export interface RouteOptions {
  stopped: boolean;
  scale: number;
  /** Routes the house does not have (a profile's `hide`): not drawn at all. */
  hide?: readonly PowerRouteKey[];
  /** Routes outside the page's focus: drawn dimmed. Ignored while stopped, so an alarm look is never toned down. */
  dim?: readonly PowerRouteKey[];
}

/**
 * One RouteVM per drawn power route. `scale` is stage px per plate px. The single configured solar reading drives the main array
 * route only (the Real House card's behaviour with one array); the garage route is drawn idle.
 */
export function buildRoutes(layout: ArtworkLayout, r: NodeReadings, opts: RouteOptions): RouteVM[] {
  const edges = buildFlowEdges({ solarW: r.solarW, batteryW: r.batteryW, gridW: r.gridW, homeW: r.houseW });
  const byFlow = new Map<FlowId, FlowEdge>(edges.map((e) => [e.id, e]));
  const keys: PowerRouteKey[] = ["solarMain", "solarGarage", "battery", "grid", "home"];
  const out: RouteVM[] = [];
  for (const key of keys) {
    if (opts.hide?.includes(key)) continue;
    const dim = !opts.stopped && !!opts.dim?.includes(key);
    const flow = FLOW_OF[key];
    let edge = byFlow.get(flow)!;
    if (key === "solarGarage") edge = { id: "solar", magnitudeW: null, idle: true, unknown: false, reversed: false };
    const length = polylineLength(layout.routes[key]);
    const tracks = routeTracks(layout, key);
    const colour = colourOf(flow, edge);
    const mag = edge.magnitudeW;
    if (opts.stopped) {
      out.push({ key, flow, colour, d: tracks.drawn, state: "dead", reversed: false, magnitudeW: mag, cycleS: null, lengthPlatePx: length, dim });
      continue;
    }
    const m = motionFor(edge, false);
    const moving = m.moving && mag !== null && mag > PACKET_MIN_W;
    let cycleS: number | null = null;
    if (moving && length > 0 && opts.scale > 0) {
      const lap = particleLapS(m, length);
      cycleS = Math.min(12, Math.max(MIN_CYCLE_S, (DASH_CYCLE_PX * lap) / (length * opts.scale)));
    }
    out.push({ key, flow, colour, d: tracks.drawn, state: moving ? "moving" : "idle", reversed: moving ? edge.reversed : false, magnitudeW: mag, cycleS, lengthPlatePx: length, dim });
  }
  return out;
}
