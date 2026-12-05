import { afterEach, expect, it, vi } from 'vitest';
import { ApiError } from '../src/api/client.js';
import { createCommandRunner, customerReturnTo, pendingRentalRequest, rentalActions, tabCommandJournal } from '../src/utils/commands.js';

afterEach(() => vi.unstubAllGlobals());

it('reuses the same key and payload after an interrupted response', async () => {
  const failure = new ApiError('Перервано', { code: 'network_error' });
  const send = vi.fn().mockRejectedValueOnce(failure).mockResolvedValue({ rentalId: 3 });
  const uuid = vi.fn().mockReturnValueOnce('first').mockReturnValueOnce('second');
  const run = createCommandRunner(send, uuid);
  const payload = { reason: 'Зміна планів' };
  await expect(run('/rentals/3/cancel', payload)).rejects.toBe(failure);
  await expect(run('/rentals/3/cancel', { ...payload })).resolves.toEqual({ rentalId: 3 });
  expect(send.mock.calls).toEqual([
    ['/rentals/3/cancel', payload, 'first'], ['/rentals/3/cancel', payload, 'first'],
  ]);
  expect(uuid).toHaveBeenCalledTimes(1);
});

it('blocks concurrent dispatch and uses a new key for changed parameters', async () => {
  let fail;
  const send = vi.fn().mockImplementationOnce(() => new Promise((_, reject) => { fail = reject; })).mockResolvedValue({});
  const uuid = vi.fn().mockReturnValueOnce('first').mockReturnValueOnce('second');
  const run = createCommandRunner(send, uuid);
  const first = run('/rentals/3/cancel', { reason: 'А' });
  await expect(run('/rentals/3/cancel', { reason: 'А' })).resolves.toBeUndefined();
  const failure = new ApiError('Недоступно', { status: 503 });
  fail(failure);
  await expect(first).rejects.toBe(failure);
  await run('/rentals/3/cancel', { reason: 'Б' });
  expect(send.mock.calls).toEqual([
    ['/rentals/3/cancel', { reason: 'А' }, 'first'], ['/rentals/3/cancel', { reason: 'Б' }, 'second'],
  ]);
});

it('restores an uncertain command after reload without storing its payload', async () => {
  const data = new Map();
  vi.stubGlobal('sessionStorage', {
    getItem: (key) => data.get(key) || null,
    setItem: (key, value) => data.set(key, value),
    removeItem: (key) => data.delete(key),
  });
  const error = new ApiError('З’єднання перервано');
  const send = vi.fn().mockRejectedValueOnce(error).mockResolvedValue({ rentalId: 4 });
  const path = '/rentals/4/cancel';
  const payload = { reason: 'Приватна примітка' };
  const first = createCommandRunner(send, () => 'first', tabCommandJournal(7));
  await expect(first(path, payload)).rejects.toBe(error);
  expect([...data.values()].join('')).not.toContain(payload.reason);
  const afterReload = createCommandRunner(send, () => 'second', tabCommandJournal(7));
  await expect(afterReload(path, payload)).resolves.toEqual({ rentalId: 4 });
  expect(send).toHaveBeenLastCalledWith(path, payload, 'first');
  expect(data.size).toBe(0);
});

it('recovers the original rental request across reload and scopes it to the customer and car', async () => {
  const data = new Map();
  vi.stubGlobal('sessionStorage', {
    getItem: (key) => data.get(key) || null,
    setItem: (key, value) => data.set(key, value),
    removeItem: (key) => data.delete(key),
  });
  const payload = {
    carId: 9, startDate: '2026-12-06', endDate: '2026-12-07',
    expectedRentalMinor: 182400, expectedDepositMinor: 5850000,
  };
  const send = vi.fn().mockRejectedValueOnce(new ApiError('Немає зв’язку')).mockResolvedValue({ rentalId: 12 });
  const initial = createCommandRunner(send, () => 'original', tabCommandJournal(4));
  await expect(initial('/rentals', payload)).rejects.toThrow('Немає зв’язку');
  expect(pendingRentalRequest(4, 10)).toBeNull();
  expect(pendingRentalRequest(5, 9)).toBeNull();
  const restarted = createCommandRunner(send, () => 'fresh', tabCommandJournal(4));
  await expect(restarted('/rentals', pendingRentalRequest(4, 9))).resolves.toEqual({ rentalId: 12 });
  expect(send).toHaveBeenLastCalledWith('/rentals', payload, 'original');
  expect(pendingRentalRequest(4, 9)).toBeNull();
});

it('renders only server-provided actions allowed for the current interface', () => {
  const detail = { status: 'CONFIRMED', availableActions: ['cancel', 'issue', 'edit'] };
  expect(rentalActions(detail, false)).toEqual(['cancel']);
  expect(rentalActions(detail, true)).toEqual(['cancel', 'issue']);
  expect(rentalActions({ status: 'REQUESTED', availableActions: [] }, true)).toEqual([]);
});

it('allows only known customer return paths', () => {
  expect(customerReturnTo('/cars/12?startDate=2026-12-05')).toBe('/cars/12?startDate=2026-12-05');
  for (const external of ['//example.test', 'https://example.test', '/cars/4/../../admin', '/\\example.test', '/admin/rentals']) {
    expect(customerReturnTo(external)).toBe('/account');
  }
});
