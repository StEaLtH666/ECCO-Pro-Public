// What the shell may send. It calls NO service (isAllowedCall is the constant false): its only controls are navigation links.
// Its one network message is the read-only websocket resolve of a plate the YAML names (private build, UI_SPEC 3.1.6).
// Every message passes isAllowedWs; anything else is dropped (test/guard.test.ts hand-builds bad ones).

export interface WsMessage {
  type: string;
  media_content_id?: string;
  expires?: number;
}

/** The shell never calls a Home Assistant service. */
export function isAllowedCall(_call: unknown): false {
  return false;
}

const WS_KEYS = new Set(["type", "media_content_id", "expires"]);
export const MAX_EXPIRES_S = 24 * 3600;

/** Exactly a media_source/resolve_media of one of the configured media ids (optionally with a bounded `expires`). */
export function isAllowedWs(msg: unknown, configuredMediaIds: readonly string[]): boolean {
  if (!msg || typeof msg !== "object" || Array.isArray(msg)) return false;
  const m = msg as Record<string, unknown>;
  if (Object.keys(m).some((k) => !WS_KEYS.has(k))) return false;
  if (m.type !== "media_source/resolve_media") return false;
  if (typeof m.media_content_id !== "string" || !configuredMediaIds.includes(m.media_content_id)) return false;
  if (m.expires !== undefined && !(typeof m.expires === "number" && m.expires > 0 && m.expires <= MAX_EXPIRES_S)) return false;
  return true;
}
