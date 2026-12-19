// Stage geometry: layout classes, the lip, the plate-to-stage transform (cover and crop maths) and rectangles.
// Pure functions of numbers; no DOM. The plate canvas is 1448 x 1086 (V4 routing canvas): the drawn fallback scene, the owner's
// private plates and the V4 pack all share it, so anchors, crops, pins and routes land in the same places (UI_SPEC 3.1.4, 3.1.5).

import type { AnchorKey, RoutingData } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import type { ShellCrop, ShellLayout, ShellMode } from "../config.ts";

export interface Pt {
  x: number;
  y: number;
}
export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}
export interface Size {
  w: number;
  h: number;
}

export type LayoutClass = "narrow" | "mid" | "wide";

/** The three layouts of UI_SPEC 6.1 R5, by the SHELL's own width (container queries cannot read custom properties: fixed numbers). */
export function layoutClass(widthPx: number): LayoutClass {
  if (widthPx < 640) return "narrow";
  if (widthPx < 1000) return "mid";
  return "wide";
}

/** Wall density from 1600 px of shell width, unless the YAML forces it (R5, UI_SPEC 3.1.5). */
export function isWall(widthPx: number, wall: "auto" | boolean): boolean {
  return wall === "auto" ? widthPx >= 1600 : wall;
}
export const WALL_K = 1.25;

export const LIP_MID = 52;
export const LIP_NARROW = 44;
/** A pin never sits lower than the stage foot minus the lip minus this much. */
export const PIN_FOOT_GAP = 8;

/**
 * How far the docks overlap the foot of the stage: 52 px (44 px on a phone); none when the scene is beside the dock column
 * (side layout at 1000 px or more), where no dock overlaps the picture.
 */
export function lipFor(layout: ShellLayout, cls: LayoutClass): number {
  if (layout === "side" && cls === "wide") return 0;
  return cls === "narrow" ? LIP_NARROW : LIP_MID;
}

/** The stage height before the dock column is measured, from the table of UI_SPEC 3.1.5 (the side layout stretches to the dock column in CSS). */
export function stageHeightFor(layout: ShellLayout, crop: ShellCrop, cls: LayoutClass): number {
  if (layout === "side" || crop === "garden") return cls === "narrow" ? 340 : cls === "mid" ? 420 : 560;
  return cls === "wide" ? 270 : cls === "mid" ? 220 : 176;
}

export interface PlateTransform {
  /** Plate width, height, left and top in stage px (left and top are zero or negative). */
  pw: number;
  ph: number;
  pl: number;
  pt: number;
  /** Stage pixels per plate pixel. */
  s: number;
}

export interface Canvas {
  width: number;
  height: number;
}

const clamp = (v: number, lo: number, hi: number): number => (lo > hi ? lo : Math.max(lo, Math.min(hi, v)));

/** Maps a plate point to a stage point. */
export function toStage(t: PlateTransform, p: Pt): Pt {
  return { x: t.pl + p.x * t.s, y: t.pt + p.y * t.s };
}

/**
 * The plate COVERS the stage: pw = max(stageW, stageH * canvasW / canvasH), centred on `focus` (plate px) and clamped so no
 * empty edge shows. `minWidthFactor` widens the plate beyond cover (the phone garden crop uses 1.15 x the stage width).
 */
export function coverPlate(stage: Size, canvas: Canvas, focus: Pt, minWidthFactor = 1): PlateTransform {
  const pw = Math.max(stage.w, (stage.h * canvas.width) / canvas.height, stage.w * minWidthFactor);
  const s = pw / canvas.width;
  const ph = canvas.height * s;
  return {
    pw,
    ph,
    s,
    pl: clamp(stage.w / 2 - focus.x * s, stage.w - pw, 0),
    pt: clamp(stage.h / 2 - focus.y * s, stage.h - ph, 0),
  };
}

export interface CropResult {
  transform: PlateTransform;
  /** The stage height actually used: a band grows when the rows it must contain (plus margin) would not fit. */
  stageH: number;
  /** Plate rows visible, top and bottom. */
  rows: { y0: number; y1: number };
}

/** Rows (plate px) that a crop must contain. */
export function requiredRows(crop: ShellCrop, routing: RoutingData): { y0: number; y1: number } | null {
  if (crop === "garden") return null;
  if (crop === "sky") {
    const y = routing.anchors.main_pv.y;
    return { y0: y, y1: y };
  }
  // corridor: the battery cabinet anchor and the end of the grid route (where it meets the inverter)
  const grid = routing.power.grid;
  const gridEnd = grid[grid.length - 1]?.y ?? routing.anchors.inverter.y;
  const cab = routing.anchors.battery_cabinet.y;
  return { y0: Math.min(cab, gridEnd), y1: Math.max(cab, gridEnd) };
}

export const CROP_MARGIN = 0.08;

/**
 * Crops: `garden` is the whole canvas (focus: house and cabinet; on a phone 1.15 x the stage width with the left edge 4 % in);
 * `corridor` is a full-width band whose rows contain the battery cabinet anchor and the end of the grid route with at least 8 %
 * of the band as margin; `sky` is a full-width band centred on the main_pv anchor. Crops come from anchors, never from fixed rows.
 */
export function cropPlate(crop: ShellCrop, stage: Size, canvas: Canvas, routing: RoutingData, cls: LayoutClass): CropResult {
  if (crop === "garden") {
    const a = routing.anchors;
    const focus = { x: (a.house.x + a.battery_cabinet.x) / 2, y: (a.house.y + a.battery_cabinet.y) / 2 };
    let t = coverPlate(stage, canvas, focus, cls === "narrow" ? 1.15 : 1);
    if (cls === "narrow") t = { ...t, pl: clamp(-0.04 * stage.w, stage.w - t.pw, 0) };
    return { transform: t, stageH: stage.h, rows: { y0: -t.pt / t.s, y1: (stage.h - t.pt) / t.s } };
  }
  // full-width band
  return bandCrop(requiredRows(crop, routing)!, stage, canvas);
}

/**
 * A full-width band whose rows contain `need` (plate px) with at least CROP_MARGIN of the band as margin on each side: the band
 * GROWS when the rows would not fit (it never crops them away), then is centred on the rows and kept inside the canvas.
 */
export function bandCrop(need: { y0: number; y1: number }, stage: Size, canvas: Canvas): CropResult {
  const s = stage.w / canvas.width;
  const span = Math.max(need.y1 - need.y0, 0);
  // the band must show the required rows plus CROP_MARGIN of the band on each side: band >= span / (1 - 2 * margin)
  const minRows = span / (1 - 2 * CROP_MARGIN);
  let stageH = stage.h;
  if (stageH / s < minRows) stageH = Math.ceil(minRows * s);
  const rowsVisible = Math.min(canvas.height, stageH / s);
  const mid = (need.y0 + need.y1) / 2;
  const y0 = clamp(mid - rowsVisible / 2, 0, canvas.height - rowsVisible);
  const transform: PlateTransform = { pw: stage.w, ph: canvas.height * s, s, pl: 0, pt: -y0 * s };
  return { transform, stageH, rows: { y0, y1: y0 + rowsVisible } };
}

/** A region of the plate (plate px) that a view is about. */
export interface PlateRegion {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

/**
 * The plate scaled so the whole `region` is in sight, centred on it. The scale never drops below cover (no empty edge shows) and
 * never exceeds the plate's own pixels (1 : 1): when the stage is a different shape than the region the plate shows more around it.
 * If cover would cut the region (a very wide region in a tall stage) cover wins: an empty edge is never drawn.
 */
export function fitPlate(stage: Size, canvas: Canvas, region: PlateRegion): CropResult {
  const rw = Math.max(1, region.x1 - region.x0);
  const rh = Math.max(1, region.y1 - region.y0);
  const cover = Math.max(stage.w / canvas.width, stage.h / canvas.height);
  const s = Math.max(cover, Math.min(stage.w / rw, stage.h / rh, 1));
  const pw = canvas.width * s;
  const ph = canvas.height * s;
  const cx = (region.x0 + region.x1) / 2;
  const cy = (region.y0 + region.y1) / 2;
  const transform: PlateTransform = { pw, ph, s, pl: clamp(stage.w / 2 - cx * s, stage.w - pw, 0), pt: clamp(stage.h / 2 - cy * s, stage.h - ph, 0) };
  return { transform, stageH: stage.h, rows: { y0: -transform.pt / s, y1: (stage.h - transform.pt) / s } };
}

// ---- rectangle helpers ----------------------------------------------------------------------------------------------------
export const rectsOverlap = (a: Rect, b: Rect, gap = 0): boolean => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;
export const centre = (r: Rect): Pt => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 });
export const insideRect = (inner: Rect, outer: Rect): boolean => inner.x >= outer.x && inner.y >= outer.y && inner.x + inner.w <= outer.x + outer.w && inner.y + inner.h <= outer.y + outer.h;

export type Anchors = Record<AnchorKey, Pt>;

/** Where the gauge sits when it is drawn on the scene: centred on the battery cabinet, kept inside the stage and above the lip. */
export function gaugeRect(stage: Size, t: PlateTransform, anchors: Anchors, lip: number, size = 220, avoid?: Rect): Rect {
  const c = toStage(t, anchors.battery_cabinet);
  const maxY = stage.h - lip - PIN_FOOT_GAP - size;
  const r: Rect = { x: clamp(c.x - size / 2, 8, stage.w - 8 - size), y: clamp(c.y - size / 2, 8, maxY), w: size, h: size };
  // K1 (F8): the gauge never lies on the title chip. When the cabinet's own spot would cover the chip it moves down below the chip (or, on a stage too short for that, to its right).
  if (avoid && rectsOverlap(r, avoid, 4)) {
    const below = avoid.y + avoid.h + 8;
    if (below <= maxY) return { ...r, y: below };
    return { ...r, x: clamp(avoid.x + avoid.w + 8, 8, stage.w - 8 - size) };
  }
  return r;
}

/** The gauge is drawn on the scene only from 640 px of shell width, only in gentle mode, and only while the dock child supplies a model. */
export function gaugeOnScene(mode: ShellMode, cls: LayoutClass, hasModel: boolean): boolean {
  return mode === "gentle" && cls !== "narrow" && hasModel;
}
