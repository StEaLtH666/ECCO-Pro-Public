// Stacked-layout decisions of the card: which rows the folded sections hold, and when a section opens by itself.
// Pure functions over the values the card already resolved (core/status.ts); nothing here reads an entity or draws.
// The rules keep every alarm visible: a section that holds something needing attention is never closed.

import { formatClockMinutes, formatPercent } from "./format.ts";
import type { HealthView, OnOff, ReserveRuntime, SessionView, Tone, TouView } from "./status.ts";

// ---------------------------------------------------------------------------
// System and diagnostics: when it opens by itself

export interface SessionInput {
  /** Short name used in the summary, e.g. "Free Power". */
  name: string;
  view: SessionView;
}

export interface AttentionInput {
  health: HealthView;
  gridConnected: OnOff;
  sessions: SessionInput[];
}

export interface SystemAttention {
  /** True when something needs the owner's eye: the section is then held open. */
  open: boolean;
  tone: Tone;
  /** Short word for the closed summary bar. */
  word: string;
  /** Every reason, most serious first. */
  reasons: string[];
}

/**
 * Health FAILED, DEGRADED or a WARNING that is not the routine clock correction, an attention sensor, a grid disconnect and a Free Power or
 * Dump session that is active, starting or failed hold the section open. A routine clock correction (counted healthy by resolveHealth) does not.
 * Unknown health is shown as a word but does not force the section open: it is "no information", not an alarm. When only some sensors
 * are unreadable the closed bar says "N unknown" (muted) rather than "All healthy", so a monitoring gap is never hidden behind a green word.
 */
export function systemAttention(i: AttentionInput): SystemAttention {
  const reasons: Array<{ text: string; tone: Tone }> = [];
  const h = i.health;
  if (h.failed.length > 0 || h.attention.length > 0) reasons.push({ text: "Attention", tone: "alert" });
  if (i.gridConnected === "off") reasons.push({ text: "Grid disconnected", tone: "alert" });
  for (const s of i.sessions) {
    if (s.view.phase === "failed") reasons.push({ text: `${s.name} failed`, tone: "alert" });
  }
  if (h.degraded.length > 0) reasons.push({ text: "Degraded", tone: "warn" });
  if (h.warning.length > 0) reasons.push({ text: "Check", tone: "warn" });
  for (const s of i.sessions) {
    if (s.view.phase === "active") reasons.push({ text: `${s.name} active`, tone: "accent" });
    else if (s.view.phase === "starting") reasons.push({ text: `${s.name} starting`, tone: "accent" });
  }
  if (reasons.length === 0) {
    if (h.grade === "UNKNOWN") return { open: false, tone: "muted", word: "Health unknown", reasons: [] };
    // Some, but not all, health sensors cannot be read: a monitoring gap is not "All healthy" (the open body counts them as not healthy).
    // It stays a word, not an alarm, so the section is not forced open.
    if (h.unknown.length > 0) {
      const n = h.unknown.length;
      return { open: false, tone: "muted", word: h.notes.length > 0 ? `${n} unknown · ${h.notes.join(", ")}` : `${n} unknown`, reasons: [] };
    }
    return { open: false, tone: "ok", word: h.notes.length > 0 ? `All healthy · ${h.notes.join(", ")}` : "All healthy", reasons: [] };
  }
  const tone = reasons.some((r) => r.tone === "alert") ? "alert" : reasons.some((r) => r.tone === "warn") ? "warn" : "accent";
  return { open: true, tone, word: reasons.slice(0, 2).map((r) => r.text).join(" · "), reasons: reasons.map((r) => r.text) };
}

/** A section is open while it needs attention or the owner opened it. */
export function sectionOpen(attention: boolean, ownerOpened: boolean): boolean {
  return attention || ownerOpened;
}

// ---------------------------------------------------------------------------
// Which rows the System section carries

/** Free Power and Dump rows only while there is something to say: a session is active, starting, armed or failed (or its state cannot be read). */
export function sessionRowShown(view: SessionView, configured: boolean): boolean {
  if (view.phase === "active" || view.phase === "starting" || view.phase === "armed" || view.phase === "failed") return true;
  return view.phase === "unknown" && configured;
}

/** The time-to-reserve row only when the Battery pill is not already showing it (the pill shows it while discharging or at reserve). */
export function reserveRowShown(rt: ReserveRuntime | undefined): boolean {
  return !!rt && rt.status !== "discharging" && rt.status !== "at_reserve";
}

/** Health as one line; null when no health sensor is configured. */
export function healthLine(h: HealthView): string | null {
  if (h.sensorCount === 0) return null;
  const bad = h.failed.length + h.degraded.length + h.warning.length + h.unknown.length;
  return `${Math.max(0, h.sensorCount - bad)} of ${h.sensorCount} subsystems healthy`;
}

export interface InfoRow {
  label: string;
  value: string;
  note?: string;
}

/** The inverter's own schedule right now, as ONE row: "Slot 1", "00:30-05:30 · Grid · 100 %". Unknown stays unknown. */
export function scheduleRow(tou: TouView, chargeSource: string | undefined, targetPct: number | null): InfoRow {
  if (tou.slot === null || tou.startMin === null || tou.endMin === null) return { label: "Inverter schedule now", value: "--", note: tou.sub };
  const src = chargeSource && chargeSource !== "unknown" && chargeSource !== "unavailable" ? chargeSource : null;
  const parts = [`${formatClockMinutes(tou.startMin)}–${formatClockMinutes(tou.endMin)}`];
  if (src) parts.push(src);
  if (targetPct !== null) parts.push(formatPercent(targetPct));
  return { label: "Inverter schedule now", value: tou.value, note: parts.join(" · ") };
}

// ---------------------------------------------------------------------------
// Today

/** The closed Today bar's one-line summary. A missing figure is left out, never replaced. */
export function todaySummary(solar: string | null, load: string | null, sharePct: string | null): string {
  const parts: string[] = [];
  if (solar) parts.push(`Solar ${solar}`);
  if (load) parts.push(`Home ${load}`);
  if (sharePct) parts.push(`${sharePct} from solar`);
  return parts.join(" · ");
}

export interface ForecastLine {
  value: string;
  sub: string;
  known: boolean;
}

/** The solar forecast for today, shared by the side layout's tile and the Today section's row. `fmt` is the card's energy formatter. */
export function forecastLine(fcToday: number | null, fcRemaining: number | null, pvToday: number | null, todayConfigured: boolean, fmt: (v: number | null) => string): ForecastLine {
  const sub =
    fcRemaining !== null
      ? `${fmt(fcRemaining)} still expected` + (pvToday !== null ? ` · ${fmt(pvToday)} so far` : "")
      : pvToday !== null
        ? `${fmt(pvToday)} generated so far`
        : todayConfigured
          ? "Remaining forecast unavailable"
          : "No forecast entity configured";
  return { value: fmt(fcToday), sub, known: fcToday !== null };
}
