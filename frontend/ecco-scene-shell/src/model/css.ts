// CSS value helpers.

/** A url("...") value for a custom property: quotes, backslashes and line breaks are escaped. */
export function cssUrl(u: string): string {
  return `url("${u.replace(/["\\\n\r]/g, (c) => `\\${c.charCodeAt(0).toString(16)} `)}")`;
}
