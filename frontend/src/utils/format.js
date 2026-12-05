const whole = new Intl.NumberFormat('uk-UA');
const kyivCalendar = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Kyiv', year: 'numeric', month: '2-digit', day: '2-digit',
});
const kyivClock = new Intl.DateTimeFormat('uk-UA', {
  timeZone: 'Europe/Kyiv', dateStyle: 'short', timeStyle: 'short',
});

export function money(minor) {
  if (!Number.isSafeInteger(minor)) return '—';
  const integer = BigInt(minor);
  const absolute = integer < 0n ? -integer : integer;
  return `${integer < 0n ? '−' : ''}${whole.format(absolute / 100n)},${String(absolute % 100n).padStart(2, '0')} ₴`;
}

export function toMinor(value) {
  const match = String(value).trim().match(/^(\d+)(?:[,.](\d{1,2}))?$/);
  if (!match) return null;
  const result = BigInt(match[1]) * 100n + BigInt((match[2] || '').padEnd(2, '0'));
  return result <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(result) : null;
}

export function minorInput(minor) {
  if (!Number.isSafeInteger(minor)) return '';
  const digits = String(minor).padStart(3, '0');
  return `${digits.slice(0, -2)},${digits.slice(-2)}`;
}

export function kyivDate(now = new Date()) {
  const parts = Object.fromEntries(kyivCalendar.formatToParts(now).map(({ type, value }) => [type, value]));
  return `${parts.year}-${parts.month}-${parts.day}`;
}

export function addDays(date, days) {
  const calendar = new Date(`${date}T00:00:00Z`);
  calendar.setUTCDate(calendar.getUTCDate() + days);
  return calendar.toISOString().slice(0, 10);
}

export function dateLabel(value) {
  return value ? value.split('-').reverse().join('.') : '—';
}

export function timeLabel(value) {
  return value ? kyivClock.format(new Date(value)) : '—';
}
