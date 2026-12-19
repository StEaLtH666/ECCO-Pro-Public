// "See the inverter schedule" (UI5 lane C): the slot editor is another card on the same Settings page. This finds it, wherever it sits in the page's shadow trees, so the button can
// scroll it into view. Reading and scrolling only: it changes nothing, writes nothing and presses nothing. When the card is not on the page the caller opens the settings page instead.

/** The slice of a DOM node this search needs (a real node, or a small fake in a test). */
export interface NodeLike {
  shadowRoot?: NodeLike | null;
  children?: ArrayLike<NodeLike> | null;
  localName?: string;
  scrollIntoView?: (opts?: unknown) => void;
}

/** The first element called `tag` below `root`, looking through open shadow roots; null when there is none. Bounded: it gives up at `maxNodes` nodes. */
export function findDeep(root: NodeLike | null | undefined, tag: string, maxNodes = 20000): NodeLike | null {
  if (!root) return null;
  const stack: NodeLike[] = [root];
  let seen = 0;
  while (stack.length > 0 && seen < maxNodes) {
    const node = stack.pop() as NodeLike;
    seen += 1;
    if (node.localName === tag) return node;
    if (node.shadowRoot) stack.push(node.shadowRoot);
    const kids = node.children;
    if (kids) for (let i = kids.length - 1; i >= 0; i -= 1) stack.push(kids[i] as NodeLike);
  }
  return null;
}

/** Scroll the slot editor card into view. True when it was found on this page. */
export function showSlotEditor(root: NodeLike | null | undefined, tag = "ecco-tou-settings-card"): boolean {
  const el = findDeep(root, tag);
  if (!el || typeof el.scrollIntoView !== "function") return false;
  el.scrollIntoView({ behavior: "smooth", block: "start" });
  return true;
}
