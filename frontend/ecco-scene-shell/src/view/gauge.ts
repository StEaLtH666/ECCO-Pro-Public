// The 270 degree tick gauge (UI_SPEC 3.3.4 "Gauge", components.css section 24), drawn by the shell ON the scene while the Gentle
// dock child supplies a model. TEMPORARY duplicate of ecco-charging-card/src/view/gauge.ts (lane A): the geometry is fixed by the
// specification; switch to the import when that file exists. Pure string builder, unit-tested for geometry.
//   arc 135 to 405 degrees, pathLength 100 on track, fill and predicted arc, 51 ticks (every 2 points, major every 10, the ones at
//   or below the level lit), the target as a flag, the predicted arc from the level to min(predicted, target) dotted.
// A level of null draws the track only and "--": a number is never invented.

export interface GaugeModel {
  level: number | null;
  target: number | null;
  predicted: number | null;
  /** Caption under the figure ("23 points to go"). */
  caption: string;
  /** Text equivalent: what, how much, target, prediction. */
  ariaLabel: string;
}

export const GAUGE_START_DEG = 135;
export const GAUGE_END_DEG = 405;
export const GAUGE_TICKS = 51;
const CX = 110;
const CY = 110;
const R = 86;

const rad = (d: number): number => (d * Math.PI) / 180;
const f1 = (n: number): string => (Math.round(n * 10) / 10).toFixed(1);
const clampPct = (p: number): number => Math.max(0, Math.min(100, p));

/** Point on radius `r` at `pct` (0 to 100) of the 270 degree sweep. */
export function gaugePoint(pct: number, r: number): { x: number; y: number } {
  const a = rad(GAUGE_START_DEG + ((GAUGE_END_DEG - GAUGE_START_DEG) * clampPct(pct)) / 100);
  return { x: CX + r * Math.cos(a), y: CY + r * Math.sin(a) };
}

export function gaugeArc(p0: number, p1: number, r: number): string {
  const a = gaugePoint(p0, r);
  const b = gaugePoint(p1, r);
  const large = (p1 - p0) * 2.7 > 180 ? 1 : 0;
  return `M${f1(a.x)} ${f1(a.y)} A${r} ${r} 0 ${large} 1 ${f1(b.x)} ${f1(b.y)}`;
}

export interface GaugeParts {
  svg: string;
  valueText: string;
  /** Tick count lit (ticks at or below the level). */
  lit: number;
}

export function gaugeSvg(m: Pick<GaugeModel, "level" | "target" | "predicted">): GaugeParts {
  const level = m.level === null || !Number.isFinite(m.level) ? null : clampPct(m.level);
  const target = m.target === null || !Number.isFinite(m.target) ? null : clampPct(m.target);
  const predicted = m.predicted === null || !Number.isFinite(m.predicted) ? null : clampPct(m.predicted);
  const parts: string[] = [];
  let lit = 0;
  for (let i = 0; i < GAUGE_TICKS; i++) {
    const p = i * 2;
    const major = p % 10 === 0;
    const a = gaugePoint(p, R + 9);
    const b = gaugePoint(p, R + (major ? 20 : 15));
    const isLit = level !== null && p <= level;
    if (isLit) lit += 1;
    parts.push(`<line class="ecco-gauge__tick" x1="${f1(a.x)}" y1="${f1(a.y)}" x2="${f1(b.x)}" y2="${f1(b.y)}"${major ? " data-major" : ""}${isLit ? " data-lit" : ""}/>`);
  }
  parts.push(`<path class="ecco-gauge__track" d="${gaugeArc(0, 100, R)}" pathLength="100"/>`);
  if (level !== null && predicted !== null && predicted > level) {
    const end = target === null ? predicted : Math.min(predicted, target);
    if (end > level) parts.push(`<path class="ecco-gauge__pred" d="${gaugeArc(level, end, R)}" pathLength="100"/>`);
  }
  if (level !== null) parts.push(`<path class="ecco-gauge__fill" d="${gaugeArc(0, 100, R)}" pathLength="100" style="--ecco-p:${f1(level)}"/>`);
  if (target !== null) {
    const t = gaugePoint(target, R);
    const bx = gaugePoint(target, R + 26);
    parts.push(
      `<line class="ecco-gauge__flag-line" x1="${f1(t.x)}" y1="${f1(t.y)}" x2="${f1(bx.x - 6)}" y2="${f1(bx.y)}"/>` +
        `<rect class="ecco-gauge__flag-box" x="${f1(bx.x - 8)}" y="${f1(bx.y - 11)}" width="30" height="22" rx="11"/>` +
        `<text class="ecco-gauge__flag-text" x="${f1(bx.x + 7)}" y="${f1(bx.y)}">${Math.round(target)}</text>`,
    );
  }
  return { svg: `<svg viewBox="0 0 220 220" aria-hidden="true" focusable="false">${parts.join("")}</svg>`, valueText: level === null ? "--" : String(Math.round(level)), lit };
}
