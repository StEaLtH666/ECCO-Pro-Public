// Test support: bundle the real card element with esbuild (node platform, into the OS temp dir, which the lane sets to its scratch folder) so a
// test can construct it and call render() WITHOUT a browser DOM. Lit's node build supplies the HTMLElement / customElements shims; render()
// returns a TemplateResult, which `flatten` turns into markup text. The bundle uses the same strip-core plugin as the real build.
import { build } from "esbuild";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { stripCorePlugin } from "../../tools/strip-core-plugin.mjs";

export const ROOT = resolve(import.meta.dirname, "..", "..");

export interface CardInstance {
  render(): unknown;
  setConfig(c: unknown): void;
  hass?: unknown;
  now: () => number;
  freePowerSlot: unknown;
  dropped: unknown[];
  send(call: unknown): boolean;
  cardModel: { hero: Record<string, unknown> } | null;
  gaugeModel: unknown;
  [k: string]: unknown;
}
export type CardClass = (new () => CardInstance) & { defaultSlot: unknown };

export async function loadCardClass(entry = "src/ecco-charging-card.ts"): Promise<CardClass> {
  const g = globalThis as Record<string, unknown>;
  g.window = g.window ?? { dispatchEvent: () => true };
  const dir = mkdtempSync(join(tmpdir(), "ecco-charging-"));
  const outfile = join(dir, "card.mjs");
  await build({
    entryPoints: [join(ROOT, entry)],
    alias: { lit: join(ROOT, "node_modules", "lit") }, // the session kit's panel stylesheet imports lit from the kit's folder: one Lit for all
    outfile,
    bundle: true,
    format: "esm",
    platform: "node",
    conditions: ["node"],
    target: ["node24"],
    logLevel: "silent",
    plugins: [stripCorePlugin()],
    tsconfigRaw: { compilerOptions: { experimentalDecorators: true, useDefineForClassFields: false } },
  });
  const mod = (await import(pathToFileURL(outfile).href)) as Record<string, unknown>;
  return mod.EccoChargingCard as CardClass;
}

const NOTHING = "";

/**
 * Markup text of a Lit TemplateResult tree, as the browser would write it: an attribute binding is quoted, a boolean binding (?disabled) is the
 * bare word or nothing, and a property or event binding (.value, @click) is dropped. Lit `nothing`, null and false are "".
 */
export function flatten(v: unknown): string {
  if (v === null || v === undefined || v === false || v === true) return NOTHING;
  if (typeof v === "string" || typeof v === "number") return String(v);
  if (typeof v === "function") return "[fn]";
  if (Array.isArray(v)) return v.map(flatten).join("");
  const o = v as { strings?: readonly string[]; values?: unknown[]; _$litDirective$?: unknown };
  if (o && o._$litDirective$ && Array.isArray(o.values)) return o.values.map(flatten).join("");
  if (o && o.strings && o.values) {
    let out = "";
    const vals = o.values;
    o.strings.forEach((str, i) => {
      let s = str;
      if (i >= vals.length) {
        out += s;
        return;
      }
      const val = vals[i];
      const bool = /\s\?([\w-]+)=$/.exec(s);
      const drop = /\s[@.][\w-]+=$/.exec(s);
      if (bool) {
        out += s.slice(0, bool.index) + (val ? ` ${bool[1]}` : "");
      } else if (drop) {
        out += s.slice(0, drop.index);
      } else if (/=$/.test(s) && typeof val !== "object") {
        out += s + `"${flatten(val)}"`;
      } else {
        out += s + flatten(val);
      }
    });
    return out;
  }
  return NOTHING;
}

/** The visible text of markup: tags removed, entities of the few characters Lit never escapes left alone, blanks collapsed. */
export function textOf(markup: string): string {
  return markup
    .replace(/<style[\s\S]*?<\/style>/g, " ")
    .replace(/<symbol[\s\S]*?<\/symbol>/g, " ")
    .replace(/<[^>]*>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

export interface Handler {
  attr: string;
  /** The static text of the tag the handler is bound in (up to the binding), so a test can find "data-skip" or "data-sheet-save". */
  tag: string;
  fn: (e?: unknown) => void;
}

/** Every function bound in a template (and in the templates nested in it), with the attribute and the tag it is bound to. */
export function handlersOf(v: unknown, out: Handler[] = []): Handler[] {
  if (Array.isArray(v)) {
    for (const x of v) handlersOf(x, out);
    return out;
  }
  const o = v as { strings?: readonly string[]; values?: unknown[] } | null;
  if (o && o.strings && o.values) {
    let acc = "";
    o.strings.forEach((str, i) => {
      acc += str;
      const lt = acc.lastIndexOf("<");
      if (lt > 0) acc = acc.slice(lt);
      if (i >= (o.values as unknown[]).length) return;
      const val = (o.values as unknown[])[i];
      if (typeof val === "function") {
        const m = /(@[a-z-]+)=$/.exec(acc);
        out.push({ attr: m ? (m[1] as string) : "?", tag: acc, fn: val as (e?: unknown) => void });
      } else {
        handlersOf(val, out);
        acc += "\u00a7";
      }
    });
  }
  return out;
}

/** The handler bound in a tag that carries `marker` (for example "data-skip") on `attr` (default "@click"). */
export function handlerFor(v: unknown, marker: string, attr = "@click"): Handler | undefined {
  return handlersOf(v).find((h) => h.attr === attr && h.tag.includes(marker));
}
