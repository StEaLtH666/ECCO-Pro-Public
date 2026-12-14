// The 270 degree tick gauge of the Gentle screen (UI_SPEC 3.3.4 "Gauge", components.css section 24) and the compact ring of the Home dock.
// Pure: numbers in, an SVG string out. Geometry is the specification's proof page (spec/tools/make_proof.py `gauge()`), ported.
//
//   arc          270 degrees from 135 to 405 (clockwise from the lower left over the top to the lower right), radius 86 on a 220 grid
//   track, fill  one `path` each, `pathLength="100"`: the fill is drawn by the stylesheet's dasharray `var(--ecco-p) 100` (the number is
//                also set inline on the path, so the string stands alone)
//   ticks        51, one every 2 points, a major one every 10, the ones at or below the level lit
//   target       a flag at `target`
//   predicted    a dotted arc from the level to min(predicted, target); a prediction below the target ends LEFT of the flag
//   level null   the track only (the caller prints "--" in the label): no fill, no ticks lit, no predicted arc
// Never a percent-complete (data map G1): the arc is the battery level against the target, nothing else.
import { esc } from "../../../ecco-design/src/text.ts";

export const GAUGE_GRID = 220;
const CX = 110;
const CY = 110;
const R = 86;
const A0 = 135;
const A1 = 405;

const f1 = (n: number): string => n.toFixed(1);
const clamp = (p: number): number => Math.min(100, Math.max(0, p));

export const isPct = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** The point at `p` percent along the arc, at radius `rad`. */
export function arcPoint(p: number, rad: number): { x: number; y: number } {
  const a = ((A0 + (A1 - A0) * (clamp(p) / 100)) * Math.PI) / 180;
  return { x: CX + rad * Math.cos(a), y: CY + rad * Math.sin(a) };
}

/** An SVG path along the arc from `p0` to `p1` percent. */
export function arcPath(p0: number, p1: number, rad: number = R): string {
  const a = arcPoint(p0, rad);
  const b = arcPoint(p1, rad);
  const large = (clamp(p1) - clamp(p0)) * 2.7 > 180 ? 1 : 0;
  return `M${f1(a.x)} ${f1(a.y)} A${rad} ${rad} 0 ${large} 1 ${f1(b.x)} ${f1(b.y)}`;
}

export interface GaugeTick {
  at: number;
  major: boolean;
  lit: boolean;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface GaugeGeometry {
  level: number | null;
  target: number | null;
  /** Where the dotted arc ends: min(predicted, target), or null when there is no arc. */
  predictedEnd: number | null;
  ticks: GaugeTick[];
  track: string;
  fill: string | null;
  predicted: string | null;
  flag: { line: { x1: number; y1: number; x2: number; y2: number }; box: { x: number; y: number; width: number; height: number }; text: { x: number; y: number }; label: string } | null;
}

export function gaugeGeometry(level: number | null, target: number | null, predicted: number | null): GaugeGeometry {
  const lv = isPct(level) ? clamp(level) : null;
  const tg = isPct(target) && target > 0 ? clamp(target) : null;
  const ticks: GaugeTick[] = [];
  for (let i = 0; i <= 50; i += 1) {
    const at = i * 2;
    const major = at % 10 === 0;
    const a = arcPoint(at, R + 9);
    const b = arcPoint(at, R + (major ? 20 : 15));
    ticks.push({ at, major, lit: lv !== null && at <= lv, x1: a.x, y1: a.y, x2: b.x, y2: b.y });
  }
  let predictedEnd: number | null = null;
  if (lv !== null && isPct(predicted)) {
    const end = tg === null ? clamp(predicted) : Math.min(clamp(predicted), tg);
    if (end > lv) predictedEnd = end;
  }
  let flag: GaugeGeometry["flag"] = null;
  if (tg !== null) {
    const t = arcPoint(tg, R);
    const b = arcPoint(tg, R + 26);
    flag = {
      line: { x1: t.x, y1: t.y, x2: b.x - 6, y2: b.y },
      box: { x: b.x - 8, y: b.y - 11, width: 30, height: 22 },
      text: { x: b.x + 7, y: b.y },
      label: String(Math.round(tg)),
    };
  }
  return {
    level: lv,
    target: tg,
    predictedEnd,
    ticks,
    track: arcPath(0, 100),
    fill: lv !== null && lv > 0 ? arcPath(0, 100) : null,
    predicted: lv !== null && predictedEnd !== null ? arcPath(lv, predictedEnd) : null,
    flag,
  };
}

/**
 * The gauge SVG. `size` is the CSS size the wrapper gives it (`--ecco-gauge-size`); the drawing is always on the 220 grid, so it is only
 * recorded as `data-size` (the wrapper sets the pixels). The label in the middle is the wrapper's, not part of the SVG.
 */
export function gaugeSvg(level: number | null, target: number | null, predicted: number | null, size: number = GAUGE_GRID): string {
  const g = gaugeGeometry(level, target, predicted);
  const parts: string[] = [];
  for (const t of g.ticks) {
    parts.push(`<line class="ecco-gauge__tick" x1="${f1(t.x1)}" y1="${f1(t.y1)}" x2="${f1(t.x2)}" y2="${f1(t.y2)}"${t.major ? " data-major" : ""}${t.lit ? " data-lit" : ""}/>`);
  }
  parts.push(`<path class="ecco-gauge__track" d="${g.track}" pathLength="100"/>`);
  if (g.predicted !== null && g.level !== null && g.predictedEnd !== null) {
    parts.push(`<path class="ecco-gauge__pred" d="${g.predicted}" pathLength="${f1(g.predictedEnd - g.level)}"/>`);
  }
  if (g.fill !== null && g.level !== null) parts.push(`<path class="ecco-gauge__fill" d="${g.fill}" pathLength="100" style="--ecco-p:${f1(g.level)}"/>`);
  if (g.flag) {
    const fl = g.flag;
    parts.push(
      `<line class="ecco-gauge__flag-line" x1="${f1(fl.line.x1)}" y1="${f1(fl.line.y1)}" x2="${f1(fl.line.x2)}" y2="${f1(fl.line.y2)}"/>` +
        `<rect class="ecco-gauge__flag-box" x="${f1(fl.box.x)}" y="${f1(fl.box.y)}" width="${fl.box.width}" height="${fl.box.height}" rx="11"/>` +
        `<text class="ecco-gauge__flag-text" x="${f1(fl.text.x)}" y="${f1(fl.text.y)}">${esc(fl.label)}</text>`,
    );
  }
  return `<svg viewBox="0 0 ${GAUGE_GRID} ${GAUGE_GRID}" data-size="${Math.round(size)}" aria-hidden="true" focusable="false">${parts.join("")}</svg>`;
}

// ---- the compact ring of the Home dock (components.css section 9 and 24 "ring extras") -------------------------------------------------

const RING_R = 21;
const RING_C = 24;

/** The compact ring: track, a dotted predicted arc and the fill, plus a tick at the target. The svg is rotated by the stylesheet. */
export function ringSvg(level: number | null, target: number | null, predicted: number | null): string {
  const lv = isPct(level) ? clamp(level) : null;
  const tg = isPct(target) && target > 0 ? clamp(target) : null;
  const parts: string[] = [`<circle class="ecco-ring__track" cx="${RING_C}" cy="${RING_C}" r="${RING_R}" pathLength="100"/>`];
  if (lv !== null && isPct(predicted) && predicted > lv) {
    const end = tg === null ? clamp(predicted) : Math.min(clamp(predicted), tg);
    if (end > lv) parts.push(`<circle class="ecco-ring__pred" cx="${RING_C}" cy="${RING_C}" r="${RING_R}" pathLength="100" style="--ecco-p:${f1(lv)};--ecco-pred:${f1(end)}"/>`);
  }
  if (lv !== null && lv > 0) parts.push(`<circle class="ecco-ring__fill" cx="${RING_C}" cy="${RING_C}" r="${RING_R}" pathLength="100" style="--ecco-p:${f1(lv)}"/>`);
  if (tg !== null) {
    const a = (tg / 100) * 2 * Math.PI;
    const x1 = RING_C + (RING_R - 3) * Math.cos(a);
    const y1 = RING_C + (RING_R - 3) * Math.sin(a);
    const x2 = RING_C + (RING_R + 3) * Math.cos(a);
    const y2 = RING_C + (RING_R + 3) * Math.sin(a);
    parts.push(`<line class="tick" x1="${f1(x1)}" y1="${f1(y1)}" x2="${f1(x2)}" y2="${f1(y2)}"/>`);
  }
  return `<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">${parts.join("")}</svg>`;
}
