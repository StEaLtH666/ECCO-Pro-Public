// Navigation links: the shell's only "controls". A plain left click on a tile or link navigates inside Home Assistant (pushState and
// the frontend's own location-changed event, as HA's navigate() does); anything else (middle click, modifier keys) is left to the
// browser. The href comes from validated configuration (a dashboard path), never from entity text.

export interface ClickLike {
  button?: number;
  metaKey?: boolean;
  ctrlKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  defaultPrevented?: boolean;
}

export function plainLeftClick(ev: ClickLike): boolean {
  return (ev.button ?? 0) === 0 && !ev.metaKey && !ev.ctrlKey && !ev.shiftKey && !ev.altKey && !ev.defaultPrevented;
}

export interface NavEnv {
  pushState(url: string): void;
  dispatch(name: string, detail: unknown): void;
}

export const SAFE_PATH = /^[A-Za-z0-9_./-]{1,120}$/;

/** Returns true when it navigated. A path that is not a plain dashboard path is refused. */
export function navigateTo(href: string, env: NavEnv): boolean {
  if (!SAFE_PATH.test(href) || href.includes("..") || href.startsWith("//")) return false;
  env.pushState(href);
  env.dispatch("location-changed", { replace: false });
  return true;
}

export function browserNavEnv(): NavEnv {
  return {
    pushState: (url) => history.pushState(null, "", url),
    dispatch: (name, detail) => window.dispatchEvent(new CustomEvent(name, { detail })),
  };
}
