const UNIT_SECONDS = {
  h: 60 * 60,
  m: 60,
  s: 1,
};

/**
 * Convert a duration such as "15m" into seconds.
 *
 * Known limitation for the integration exercise:
 * composite values such as "1h30m" are not supported yet.
 */
export function parseDuration(value) {
  const input = value.trim();
  const match = /^(\d+)([hms])$/.exec(input);

  if (!match) {
    throw new Error(`Invalid duration: ${value}`);
  }

  const amount = Number.parseInt(match[1], 10);
  return amount * UNIT_SECONDS[match[2]];
}
