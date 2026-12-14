// Shared parts of the probes (UI_SPEC 6.3). A probe result has exactly three statuses, and "pass" is never a default:
//   pass  - at least one thing was checked and nothing offended;
//   fail  - at least one offender (or the probe itself broke: an error is a failure, never a skip);
//   n/a   - nothing in the page was there to check (a page without a shell has no pins); the reason says what was missing.
export const STATUS = Object.freeze({ PASS: 'pass', FAIL: 'fail', NA: 'n/a' });

export function verdict({ id, title, checked, offenders, notes = [], measured = null, naReason = null }) {
  let status;
  if (offenders.length) status = STATUS.FAIL;
  else if (!checked) status = STATUS.NA;
  else status = STATUS.PASS;
  return { id, title, status, checked, offenders: offenders.slice(0, 200), offenderCount: offenders.length, notes, measured, naReason: status === STATUS.NA ? (naReason || 'nothing to check on this page') : null };
}
export const errorVerdict = (id, title, err) => ({ id, title, status: STATUS.FAIL, checked: 0, offenders: [{ path: 'probe', kinds: ['probe-error'], message: String((err && err.message) || err) }], offenderCount: 1, notes: ['the probe itself failed; an error is never a pass'], measured: null, naReason: null });

// WCAG 2.x
const chan = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
export const luminance = ([r, g, b]) => 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b);
export function contrastRatio(a, b) {
  const la = luminance(a), lb = luminance(b);
  const hi = Math.max(la, lb), lo = Math.min(la, lb);
  return (hi + 0.05) / (lo + 0.05);
}
/** Composite a foreground colour of alpha `a` over a backdrop colour. */
export const composite = (fg, a, bg) => fg.map((v, i) => v * a + bg[i] * (1 - a));

/** The viewport classes of the scroll budget (UI_SPEC 4.2 and 6.2). */
export const sizeClass = (w) => (w < 600 ? 'phone' : w < 1200 ? 'tablet' : w < 1900 ? 'desktop' : 'wall');

/** Lip of the shell by its own width (UI_SPEC R5): narrow below 640 is 44 px, mid 640 to 999 is 52 px, wide from 1000 has no lip. */
export function lipFor(shellWidth) { return shellWidth < 640 ? 44 : shellWidth < 1000 ? 52 : 0; }

export const rectsOverlap = (a, b, tol = 1) => a.x + tol < b.x + b.w && b.x + tol < a.x + a.w && a.y + tol < b.y + b.h && b.y + tol < a.y + a.h;
