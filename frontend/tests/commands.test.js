import { expect, it, vi } from 'vitest';
import { ApiError } from '../src/api/client.js';
import { createCommandRunner, customerReturnTo, rentalActions } from '../src/utils/commands.js';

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
