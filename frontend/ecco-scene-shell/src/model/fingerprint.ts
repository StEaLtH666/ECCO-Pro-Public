// The render gate (UI_SPEC 3.0.6, the fix of design-system finding F4): the shell re-renders only when the state OBJECT of one of the
// entities it reads has changed. Home Assistant replaces a state object whenever the entity changes, so identity is the test.
// TEMPORARY local copy of the idea; lane D's ecco-design/src/fingerprint.ts replaces it.

export type RefList = ReadonlyArray<unknown>;

export function stateRefs(states: Record<string, unknown> | undefined, ids: readonly string[]): RefList {
  return ids.map((id) => (states ? states[id] : undefined));
}

export function refsChanged(prev: RefList | null, next: RefList): boolean {
  if (prev === null || prev.length !== next.length) return true;
  for (let i = 0; i < next.length; i++) if (prev[i] !== next[i]) return true;
  return false;
}
