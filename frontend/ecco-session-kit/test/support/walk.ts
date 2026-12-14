// A tiny, DOM-free reader of Lit templates, for view tests that run in node. It turns a TemplateResult into a tree of elements with their static
// attributes, their BOUND attributes (`?disabled`, `.value`, `@click`, plain bindings) and their text, so a test can read what a view prints, find
// a control by its `data-act`, ask whether it is disabled and call its handler. It renders nothing and loads no DOM; a binding it cannot place
// throws, so a view that outgrows it fails loudly instead of passing by accident.
//
// Not a browser: it proves STRUCTURE and TEXT and the handlers, not layout, styling or event dispatch. Those are UNPROVEN offline.

interface Lit {
  _$litType$: number;
  strings: readonly string[];
  values: readonly unknown[];
}

const isTemplate = (v: unknown): v is Lit => typeof v === "object" && v !== null && "_$litType$" in (v as object) && Array.isArray((v as Lit).strings);
const isDirective = (v: unknown): v is { _$litDirective$: unknown; values: unknown[] } => typeof v === "object" && v !== null && "_$litDirective$" in (v as object);

export interface El {
  tag: string;
  /** static and bound plain attributes, as strings */
  attrs: Record<string, string>;
  /** bound `?name` booleans, `.name` properties and `@name` listeners, by their prefixed name */
  bound: Record<string, unknown>;
  children: (El | string)[];
  parent: El | null;
}

const VOID = new Set(["input", "br", "img", "hr", "meta", "link"]);
const esc = (s: string): string => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const unesc = (s: string): string => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");

class Builder {
  html = "";
  bound: unknown[] = [];

  private inTag(): boolean {
    return this.html.lastIndexOf("<") > this.html.lastIndexOf(">");
  }

  add(v: unknown): void {
    if (v === null || v === undefined || v === false || v === true) {
      if (this.inTag()) this.html += this.sentinel(v);
      return;
    }
    if (this.inTag()) {
      this.html += this.sentinel(v);
      return;
    }
    if (isTemplate(v)) return this.template(v);
    if (isDirective(v)) {
      const raw = v.values[0];
      this.html += typeof raw === "string" ? raw : "";
      return;
    }
    if (typeof v === "symbol") return; // `nothing`
    if (Array.isArray(v)) {
      for (const x of v) this.add(x);
      return;
    }
    if (typeof v === "string" || typeof v === "number") {
      this.html += esc(String(v));
      return;
    }
    if (typeof v === "function") throw new Error("a function was bound outside an attribute");
    if (typeof (v as { [Symbol.iterator]?: unknown })[Symbol.iterator] === "function") {
      for (const x of v as Iterable<unknown>) this.add(x);
      return;
    }
    throw new Error(`cannot place value ${String(v)}`);
  }

  private sentinel(v: unknown): string {
    this.bound.push(v);
    return `\u0001${this.bound.length - 1}\u0001`;
  }

  template(t: Lit): void {
    t.strings.forEach((s, i) => {
      this.html += s;
      if (i < t.values.length) this.add(t.values[i]);
    });
  }
}

const SENT = /\u0001(\d+)\u0001/;

export function render(t: unknown): El {
  const b = new Builder();
  b.add(t);
  const root: El = { tag: "#root", attrs: {}, bound: {}, children: [], parent: null };
  let cur = root;
  const re = /<(\/)?([a-zA-Z][\w-]*)((?:[^>"']|"[^"]*"|'[^']*')*?)(\/)?>|([^<]+)/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(b.html)) !== null) {
    if (m[5] !== undefined) {
      cur.children.push(unesc(m[5]));
      continue;
    }
    const closing = m[1] === "/";
    const tag = (m[2] as string).toLowerCase();
    if (closing) {
      let n: El | null = cur;
      while (n && n.tag !== tag) n = n.parent;
      if (n && n.parent) cur = n.parent;
      continue;
    }
    const el: El = { tag, attrs: {}, bound: {}, children: [], parent: cur };
    const attrRe = /([?.@]?[\w:-]+)(?:=(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?/g;
    let a: RegExpExecArray | null;
    const attrText = m[3] ?? "";
    while ((a = attrRe.exec(attrText)) !== null) {
      const name = a[1] as string;
      const raw = a[2] ?? a[3] ?? a[4];
      const s = raw === undefined ? undefined : SENT.exec(raw);
      if (name.startsWith("?") || name.startsWith(".") || name.startsWith("@")) {
        if (!s) throw new Error(`binding ${name} has no value`);
        el.bound[name] = b.bound[Number(s[1])];
      } else if (s && raw === s[0]) {
        const v = b.bound[Number(s[1])];
        if (typeof v === "symbol") continue; // Lit's `nothing`: the attribute is absent
        el.attrs[name] = v === undefined || v === null || v === false ? "" : String(v);
      } else el.attrs[name] = raw === undefined ? "" : raw.replace(/\u0001(\d+)\u0001/g, (_x, n: string) => String(b.bound[Number(n)]));
    }
    cur.children.push(el);
    if (!VOID.has(tag) && !m[4]) cur = el;
  }
  return root;
}

export function all(el: El, pred: (e: El) => boolean = () => true): El[] {
  const out: El[] = [];
  const go = (e: El): void => {
    for (const c of e.children) {
      if (typeof c === "string") continue;
      if (pred(c)) out.push(c);
      go(c);
    }
  };
  go(el);
  return out;
}

export const byAct = (el: El, act: string): El | null => all(el, (e) => e.attrs["data-act"] === act)[0] ?? null;
export const byData = (el: El, name: string, value?: string): El[] => all(el, (e) => name in e.attrs && (value === undefined || e.attrs[name] === value));

/** The text of an element and everything under it, blanks collapsed. */
export function text(el: El | string): string {
  if (typeof el === "string") return el.replace(/\s+/g, " ").trim();
  return el.children.map((c) => (typeof c === "string" ? c : text(c))).join(" ").replace(/\s+/g, " ").trim();
}

/** True when the element is disabled by a `?disabled` binding or a static `disabled`. */
export const isDisabled = (el: El): boolean => el.bound["?disabled"] === true || "disabled" in el.attrs;

/** Call a listener of an element with a fake event whose target carries `value` and any other properties given (for example `{ open: true }`). */
export function fire(el: El, event: string, value?: string, props: Record<string, unknown> = {}): void {
  const h = el.bound[`@${event}`];
  if (typeof h !== "function") throw new Error(`no @${event} listener on <${el.tag}>`);
  (h as (e: unknown) => void)({ target: { value, ...props }, type: event, preventDefault() {} });
}

/** Every visible text node of a tree, one string each (for the copy lint and the safety-sentence counts). */
export function texts(el: El): string[] {
  const out: string[] = [];
  const go = (e: El): void => {
    for (const c of e.children) {
      if (typeof c === "string") {
        const t = c.replace(/\s+/g, " ").trim();
        if (t) out.push(t);
      } else go(c);
    }
  };
  go(el);
  return out;
}

/** The accessible names the tree offers on its controls: text of buttons, aria-label of inputs. */
export const controlNames = (el: El): string[] =>
  all(el, (e) => e.tag === "button" || e.tag === "input").map((e) => (e.tag === "input" ? e.attrs["aria-label"] ?? "" : e.attrs["aria-label"] || text(e)));
