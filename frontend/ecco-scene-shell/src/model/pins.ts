// Pins: the live figures drawn ON the scene in the Real House pill idiom (UI_SPEC 1.4 I2, 3.1.5), and where they go.
//   buildPins   figures in, display model out (every text comes from copy.ts or a reading; unreadable is "--" and "not reporting")
//   placePins   anchors, crop and layout in, boxes out: anchor-relative, a collision pass along the anchor's leader (up to 24 px),
//               then dropping the least important pin (Solar, then Home load); never lower than stage height - lip - 8 (R11).
// Pure: no DOM. The element measures the real pin boxes after rendering and feeds them back as `sizes`.

import type { AnchorKey } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import type { ShellMode } from "../config.ts";
import { COPY, fill } from "../copy.ts";
import { PIN_FOOT_GAP, centre, rectsOverlap, toStage, type Anchors, type LayoutClass, type PlateTransform, type Pt, type Rect, type Size } from "./geometry.ts";
import { classifyGrid, classifyBattery, type NodeReadings } from "./nodes.ts";
import { kwhText, powerText } from "./format.ts";

export type PinKey = "home" | "solar" | "battery" | "grid" | "forecast";
export type PinTone = "house" | "solar" | "battery" | "import" | "export" | "alert" | "warn" | "neutral";
export type IconKey = "home" | "sun" | "battery" | "pylon" | "forecast";

export interface PinSpec {
  key: PinKey;
  anchor: AnchorKey;
  tone: PinTone;
  icon: IconKey;
  label: string;
  value: { text: string; unit: string | null };
  sub: string | null;
  /** An extra sentence for screen readers (and the title), not drawn. */
  detail: string | null;
  kind: string | null;
  idle: boolean;
  unknown: boolean;
  /** The battery pin carries a mini ring with the level. */
  ring: { pct: number } | null;
  aria: string;
}

/** Below this the pin is drawn idle (dim border, no glow). The same 50 W gate as the route packets. */
export const IDLE_PIN_W = 50;

/** Importance: higher is placed first and dropped last. Battery and Grid are never dropped (grid outage is safety information). */
export const PIN_PRIORITY: Record<PinKey, number> = { battery: 5, grid: 4, home: 3, forecast: 3, solar: 2 };
export const DROP_ORDER: readonly PinKey[] = ["solar", "home"];

const UNKNOWN_VALUE = { text: COPY.pins.none, unit: null };

function value(w: number | null): { text: string; unit: string | null } {
  const p = powerText(w);
  return p ? { text: p.value, unit: p.unit } : UNKNOWN_VALUE;
}

const ariaOf = (label: string, v: { text: string; unit: string | null }, sub: string | null, detail: string | null): string =>
  [label + ":", v.unit ? `${v.text} ${v.unit}` : v.text, sub ? `, ${sub}` : "", detail ? `. ${detail}` : ""].join(" ").replace(/\s+,/g, ",").replace(/ \./g, ".").replace(/:\s+/, ": ").trim();

export function buildPins(mode: ShellMode, r: NodeReadings, nodesConfigured: Partial<Record<"solar" | "house" | "battery" | "grid" | "forecast", boolean>>): PinSpec[] {
  const pins: PinSpec[] = [];
  const P = COPY.pins;
  if (mode === "history") return pins;
  if (mode === "strategy") {
    if (nodesConfigured.forecast) {
      const today = kwhText(r.forecastTodayKwh);
      const tomorrow = kwhText(r.forecastTomorrowKwh);
      const v = today === null ? UNKNOWN_VALUE : { text: today, unit: P.unitKwh };
      const sub = today === null ? P.notReporting : tomorrow === null ? null : `${P.forecastTomorrow} ${tomorrow} ${P.unitKwh}`;
      pins.push({ key: "forecast", anchor: "main_pv", tone: "solar", icon: "forecast", label: P.forecast, value: v, sub, detail: null, kind: P.kindForecast, idle: today === null, unknown: today === null, ring: null, aria: ariaOf(P.forecast, v, sub, P.kindForecast) });
    }
    return pins;
  }
  const wantHome = mode === "home" || mode === "gentle";
  if (nodesConfigured.battery) {
    const bw = r.batteryW;
    const st = classifyBattery(r);
    const v = bw === null ? UNKNOWN_VALUE : value(bw);
    const sub = st === "unknown" ? P.notReporting : st === "charging" ? P.batteryCharging : st === "discharging" ? P.batteryDischarging : P.batteryHolding;
    pins.push({
      key: "battery",
      anchor: "battery_cabinet",
      tone: "battery",
      icon: "battery",
      label: P.battery,
      value: v,
      sub,
      detail: r.socPct === null ? null : `${Math.round(r.socPct)} ${P.unitPct}`,
      kind: null,
      idle: st === "idle" || st === "unknown",
      unknown: bw === null,
      ring: r.socPct === null ? null : { pct: r.socPct },
      aria: ariaOf(P.battery, v, sub, r.socPct === null ? null : `${Math.round(r.socPct)} ${P.unitPct}`),
    });
  }
  if (nodesConfigured.grid) {
    const g = classifyGrid(r);
    let tone: PinTone = "import";
    let v = value(r.gridW);
    let sub: string | null = null;
    let detail: string | null = null;
    if (g === "outage") {
      tone = "alert";
      v = { text: P.gridOutageValue, unit: null };
      sub = P.gridOutageSub;
    } else if (g === "unknown") {
      tone = "warn";
      v = UNKNOWN_VALUE;
      sub = P.gridUnknownSub;
      detail = P.gridUnknownDetail;
    } else if (g === "importing") sub = P.gridImporting;
    else if (g === "exporting") {
      tone = "export";
      sub = P.gridExporting;
    } else sub = P.gridNoFlow;
    pins.push({ key: "grid", anchor: "pylon_light", tone, icon: "pylon", label: P.grid, value: v, sub, detail, kind: null, idle: g === "flat" || g === "unknown", unknown: g === "unknown", ring: null, aria: ariaOf(P.grid, v, sub, detail) });
  }
  if (wantHome && nodesConfigured.house) {
    const v = value(r.houseW);
    const unknown = r.houseW === null;
    const sub = unknown ? P.notReporting : null;
    pins.push({ key: "home", anchor: "house", tone: "house", icon: "home", label: P.home, value: v, sub, detail: null, kind: null, idle: unknown, unknown, ring: null, aria: ariaOf(P.home, v, sub, null) });
  }
  if (wantHome && nodesConfigured.solar) {
    const v = value(r.solarW);
    const unknown = r.solarW === null;
    const none = r.solarW !== null && r.solarW < 5;
    const sub = unknown ? P.notReporting : none ? P.solarIdle : null;
    pins.push({ key: "solar", anchor: "main_pv", tone: "solar", icon: "sun", label: P.solar, value: v, sub, detail: null, kind: null, idle: unknown || (r.solarW ?? 0) <= IDLE_PIN_W, unknown, ring: null, aria: ariaOf(P.solar, v, sub, null) });
  }
  return pins;
}

// ---- sizes (estimates; the element replaces them with measured boxes) --------------------------------------------------------
export function estimatePinSize(p: PinSpec, cls: LayoutClass): Size {
  const narrow = cls === "narrow";
  const badge = narrow ? 26 : 32;
  const valueFs = narrow ? 16 : 20;
  const pad = narrow ? 14 : 19;
  const valueW = (p.value.text.length + (p.value.unit ? p.value.unit.length * 0.7 : 0)) * valueFs * 0.58;
  const labelW = Math.max(p.label.length * 6.6, (p.sub?.length ?? 0) * 6.4);
  const ringW = p.ring ? 48 : 0;
  const w = Math.ceil(pad + badge + (narrow ? 6 : 8) + Math.max(valueW, labelW) + ringW);
  const h = Math.ceil((narrow ? 10 : 14) + Math.max(badge, 14 + valueFs * 1.1 + (p.sub ? 13 : 0)));
  return { w: Math.min(w, narrow ? 190 : 260), h };
}

export interface TitleChipBox extends Rect {
  compact: boolean;
}

/**
 * The title chip: a box at the top left. In a narrow band the subtitle is dropped (compact) so the band keeps room for the pins;
 * a view that asks for it (the Power flow panorama) is compact at every width.
 */
export function titleChipBox(title: string, cls: LayoutClass, band: boolean, alwaysCompact = false): TitleChipBox {
  const narrow = cls === "narrow";
  const compact = (narrow && band) || alwaysCompact;
  const x = narrow ? 10 : 14;
  const y = narrow ? 10 : 14;
  const w = Math.max(narrow ? 120 : 160, Math.ceil(title.length * (narrow ? 8.8 : 11.8) + (narrow ? 24 : 32)));
  const h = compact ? 50 : narrow ? 66 : 88;
  return { x, y, w: Math.min(w, narrow ? 240 : 320), h, compact };
}

// ---- placement --------------------------------------------------------------------------------------------------------------
export interface PlaceCtx {
  stage: Size;
  transform: PlateTransform;
  anchors: Anchors;
  cls: LayoutClass;
  lip: number;
  /** Rectangles no pin may touch: the title chip, the docked gauge. */
  obstacles: Rect[];
  /** Measured sizes replace the estimates. */
  sizes?: Partial<Record<PinKey, Size>>;
  margin?: number;
}

export interface PlacedPin {
  key: PinKey;
  box: Rect;
  /** Distance moved along the leader, px (0 when it stayed where it was first put). */
  moved: number;
  /** The anchor in stage px (the leader's far end). */
  anchorAt: Pt;
  /** True when no free spot existed and the pin was left at its clamped first position (the tests assert this never happens). */
  forced: boolean;
}

export interface Placement {
  placed: PlacedPin[];
  dropped: PinKey[];
  /** The lowest y a pin may reach (pin bottom): stage height - lip - 8. */
  floor: number;
}

const GAP = 4;
/**
 * On a phone the Battery and Grid pills (never dropped: they carry safety information) keep this many px clear of the two pieces of equipment they speak about, the battery cabinet and
 * the pylon, so a pill never lies on its equipment. The corner slot of the Battery pill is where the cabinet stands in a phone's crop, so before this rule it covered it. 15 px: the
 * widest clearance at which both pills still fit side by side on a 360 px phone with their estimated sizes (the real, measured sizes replace the estimates once drawn).
 */
export const ANCHOR_KEEP_OUT = 15;
const KEEP_OUT_ANCHORS = ["battery_cabinet", "pylon_light"] as const;
const STEPS = [0, 6, -6, 12, -12, 18, -18, 24, -24];

const clamp = (v: number, lo: number, hi: number): number => (lo > hi ? lo : Math.max(lo, Math.min(hi, v)));

/** First (preferred) position of a pin: anchor-relative on mid and wide stages, a corner slot on a phone. */
function firstBox(p: PinSpec, size: Size, anchorAt: Pt, ctx: PlaceCtx, area: Rect, chip: Rect | null): Rect {
  const { w, h } = size;
  const left = area.x;
  const right = area.x + area.w - w;
  const top = area.y;
  const bottom = area.y + area.h - h;
  if (ctx.cls === "narrow") {
    switch (p.key) {
      case "solar":
      case "forecast":
        return { x: right, y: top, w, h };
      case "grid":
        return { x: right, y: bottom, w, h };
      case "battery":
        return { x: left, y: bottom, w, h };
      case "home":
        return { x: left, y: clamp((chip ? chip.y + chip.h + GAP * 2 : top + 60) , top, bottom), w, h };
    }
  }
  switch (p.key) {
    case "home":
      return { x: clamp(anchorAt.x - w / 2, left, right), y: clamp(anchorAt.y + 14, top, bottom), w, h };
    case "solar":
      return { x: clamp(anchorAt.x - w / 2, left, right), y: clamp(anchorAt.y - h - 46, top, bottom), w, h };
    case "forecast":
      // K1 (F8): 26 px higher than the Solar pin's spot, so that its foot clears the top edge of the array it speaks about (it lay across the array's top corner at a laptop width)
      return { x: clamp(anchorAt.x - w / 2, left, right), y: clamp(anchorAt.y - h - 72, top, bottom), w, h };
    case "battery":
      return { x: clamp(anchorAt.x - w / 2, left, right), y: clamp(anchorAt.y + 30, top, bottom), w, h };
    case "grid":
      return { x: clamp(anchorAt.x - w - 20, left, right), y: clamp(anchorAt.y + 8, top, bottom), w, h };
  }
}

export function placePins(specs: PinSpec[], ctx: PlaceCtx): Placement {
  const m = ctx.margin ?? 8;
  const floor = ctx.stage.h - ctx.lip - PIN_FOOT_GAP;
  const area: Rect = { x: m, y: m, w: ctx.stage.w - 2 * m, h: Math.max(0, floor - m) };
  const placed: PlacedPin[] = [];
  const dropped: PinKey[] = [];
  const chip = ctx.obstacles[0] ?? null;
  const ordered = [...specs].sort((a, b) => PIN_PRIORITY[b.key] - PIN_PRIORITY[a.key]);
  const blockers = (): Rect[] => [...ctx.obstacles, ...placed.map((q) => q.box)];
  const keepOut: Rect[] = ctx.cls === "narrow" ? KEEP_OUT_ANCHORS.map((k) => { const a = toStage(ctx.transform, ctx.anchors[k]); return { x: a.x - ANCHOR_KEEP_OUT, y: a.y - ANCHOR_KEEP_OUT, w: 2 * ANCHOR_KEEP_OUT, h: 2 * ANCHOR_KEEP_OUT }; }) : [];
  const free = (r: Rect, clear = false): boolean => r.x >= area.x && r.y >= area.y && r.x + r.w <= area.x + area.w && r.y + r.h <= area.y + area.h && !blockers().some((b) => rectsOverlap(r, b, GAP)) && !(clear && keepOut.some((k) => rectsOverlap(r, k)));

  for (const p of ordered) {
    const size = ctx.sizes?.[p.key] ?? estimatePinSize(p, ctx.cls);
    const anchorAt = toStage(ctx.transform, ctx.anchors[p.anchor]);
    const base = firstBox(p, size, anchorAt, ctx, area, chip);
    // the leader runs from the anchor to the pin centre; moving along it slides the pin towards or away from its equipment
    const c = centre(base);
    let ux = c.x - anchorAt.x;
    let uy = c.y - anchorAt.y;
    const len = Math.hypot(ux, uy);
    if (len < 1e-6) {
      ux = 0;
      uy = -1;
    } else {
      ux /= len;
      uy /= len;
    }
    let hit: PlacedPin | null = null;
    // Battery and Grid (never dropped) stay clear of the equipment on a phone; if that leaves no place at all they take the old place rather than vanish
    const clear = p.key === "battery" || p.key === "grid";
    for (const d of STEPS) {
      const box = { ...base, x: base.x + ux * d, y: base.y + uy * d };
      if (free(box, clear)) {
        hit = { key: p.key, box, moved: Math.abs(d), anchorAt, forced: false };
        break;
      }
    }
    if (!hit && !DROP_ORDER.includes(p.key) && p.key !== "forecast") {
      // Battery and Grid carry safety information and are never dropped: search the free area for the spot nearest the first position. A phone looks first for a spot clear of the
      // equipment; with none it searches again without that wish (the old behaviour), so a pill is never forced onto another pill because of it.
      const nearest = (strict: boolean): { box: Rect; d: number } | null => {
        let best: Rect | null = null;
        let bestD = Infinity;
        for (let y = area.y; y + size.h <= area.y + area.h + 0.001; y += 4) {
          for (let x = area.x; x + size.w <= area.x + area.w + 0.001; x += 4) {
            const r = { x, y, w: size.w, h: size.h };
            if (!free(r, strict)) continue;
            const d = Math.hypot(x - base.x, y - base.y);
            if (d < bestD) {
              bestD = d;
              best = r;
            }
          }
        }
        return best ? { box: best, d: bestD } : null;
      };
      const found = nearest(clear) ?? (clear ? nearest(false) : null);
      hit = found ? { key: p.key, box: found.box, moved: found.d, anchorAt, forced: false } : { key: p.key, box: { ...base, x: clamp(base.x, area.x, area.x + area.w - size.w), y: clamp(base.y, area.y, area.y + area.h - size.h) }, moved: 0, anchorAt, forced: true };
    }
    if (hit) placed.push(hit);
    else dropped.push(p.key);
  }
  return { placed, dropped, floor };
}

/**
 * `chrome.pins`: the pins a page asks for. A subset only: every other pin is left out, EXCEPT a grid pin that reports an outage or a
 * reading that cannot be read (its tone is then alert or warn): that is safety information and is never hidden by a page setting.
 */
export function selectPins(specs: PinSpec[], wanted: readonly PinKey[] | undefined): PinSpec[] {
  if (!wanted) return specs;
  return specs.filter((p) => wanted.includes(p.key) || (p.key === "grid" && (p.tone === "alert" || p.tone === "warn")));
}

/** Text of the Battery pin level ring (kept here so the view stays text-free). */
export const ringLabel = (pct: number): string => fill(COPY.ringLabel, { pct: Math.round(pct) });
/** The accessible name of the Battery pin level ring (the render rig's gauge-label check: a ring carries its own label). */
export const ringAria = (pct: number): string => fill(COPY.ringAria, { pct: Math.round(pct) });
