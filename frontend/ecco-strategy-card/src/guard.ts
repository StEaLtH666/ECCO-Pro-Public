// The call guard. This card is read-only: it never calls a Home Assistant service, presses a button, writes a helper or sends a
// message. `isAllowedCall` is the constant false, and the card has no code path that could emit a call; test/guard.test.ts proves both
// (a hand-built service call, a button press and a websocket write are all refused, and the sources contain no call API).
// The only things the card does besides reading hass.states are two READ-ONLY messages through the Weather and Solar card's reader
// (weather/subscribe_forecast), and one browser navigation when the owner taps the "Open strategy" link.

/** Always false: the Strategy card allows no call of any kind. */
export function isAllowedCall(_call: unknown): boolean {
  return false;
}

/** The only websocket message type the card may send (the forecast subscription of the Weather and Solar card's reader). */
export const READ_ONLY_MESSAGES: readonly string[] = ["weather/subscribe_forecast"];
