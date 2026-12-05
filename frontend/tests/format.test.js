import { describe, expect, it } from 'vitest';
import { addDays, dateLabel, kyivDate, minorInput, money, toMinor } from '../src/utils/format.js';

describe('minor units', () => {
  it('preserves cents at the safe integer boundary and formats negative balances', () => {
    expect(money(Number.MAX_SAFE_INTEGER).replace(/\s/g, '')).toBe('90071992547409,91₴');
    expect(money(-5)).toBe('−0,05 ₴');
    expect(money(null)).toBe('—');
    expect(toMinor(minorInput(Number.MAX_SAFE_INTEGER))).toBe(Number.MAX_SAFE_INTEGER);
  });

  it('accepts decimal separators and rejects fractional cents or unsafe amounts', () => {
    expect(toMinor('19,99')).toBe(1999);
    expect(toMinor('19.9')).toBe(1990);
    expect(toMinor('90071992547409.92')).toBeNull();
    expect(toMinor('1.001')).toBeNull();
    expect(toMinor('1e3')).toBeNull();
  });
});

it('uses the Kyiv calendar and displays date-only fields without a timezone shift', () => {
  expect(kyivDate(new Date('2026-07-15T21:30:00Z'))).toBe('2026-07-16');
  expect(kyivDate(new Date('2026-01-15T21:30:00Z'))).toBe('2026-01-15');
  expect(dateLabel('2026-07-16')).toBe('16.07.2026');
  expect(addDays('2028-02-28', 2)).toBe('2028-03-01');
});
