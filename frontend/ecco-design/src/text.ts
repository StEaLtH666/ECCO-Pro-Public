// Plain-text helpers shared by the design modules (pure). The product text rule (R1 contract 1.4, UI_SPEC 5): plain ASCII, at most
// 200 characters, British English, no exclamation marks.
export const MAX_TEXT = 200;

/** True when every character is printable ASCII (space to tilde). */
export const isPlainAscii = (s: string): boolean => /^[\x20-\x7e]*$/.test(s);

/**
 * Plain ASCII, one line, bounded. A sentence that came from an entity is never trusted to be short or clean: anything outside
 * printable ASCII becomes a space, runs of blanks collapse, and an over-long text is cut with three dots.
 */
export function clean(s: unknown, max: number = MAX_TEXT): string {
  const t = String(s === null || s === undefined ? "" : s)
    .replace(/[^\x20-\x7e]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  return t.length > max ? `${t.slice(0, Math.max(0, max - 3))}...` : t;
}

/** Escape text for an HTML text or attribute position (the views build strings for sprite and icon helpers only; Lit escapes its own). */
export function esc(s: unknown): string {
  return String(s === null || s === undefined ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}
