import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiPath, getHealth, request } from '../src/api/client.js';

afterEach(() => vi.unstubAllGlobals());

describe('getHealth', () => {
  it('requests the relative API path and returns the health contract', async () => {
    const fetchMock = vi.fn().mockResolvedValue(Response.json({ status: 'ok' }));
    vi.stubGlobal('fetch', fetchMock);
    const { signal } = new AbortController();

    await expect(getHealth(signal)).resolves.toEqual({ status: 'ok' });
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/health', expect.objectContaining({
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal,
    }));
  });

  it('rejects an HTTP error from the API', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 503 })));

    await expect(getHealth()).rejects.toThrow('503');
  });

  it('rejects JSON outside the health contract', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ status: 'unknown' })));

    await expect(getHealth()).rejects.toThrow('Invalid health response');
  });
});

describe('request', () => {
  it('encodes query fields and omits empty values', () => {
    expect(apiPath('/customers', { q: 'Іван +', active: false, page: 2, carId: null, status: '' }))
      .toBe('/api/v1/customers?q=%D0%86%D0%B2%D0%B0%D0%BD+%2B&active=false&page=2');
  });

  it('handles 204 without reading JSON and sends CSRF and command headers', async () => {
    const response = new Response(null, { status: 204 });
    const parse = vi.spyOn(response, 'json');
    const fetchMock = vi.fn().mockResolvedValue(response);
    vi.stubGlobal('fetch', fetchMock);
    await expect(request('/rentals/3/cancel', {
      method: 'POST', body: { reason: 'Зміна планів' }, csrfToken: 'csrf', key: 'command',
    })).resolves.toBeNull();
    expect(parse).not.toHaveBeenCalled();
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/rentals/3/cancel', expect.objectContaining({
      method: 'POST', body: JSON.stringify({ reason: 'Зміна планів' }),
      headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-CSRF-Token': 'csrf', 'Idempotency-Key': 'command' },
    }));
  });

  it('exposes structured errors and reports interrupted responses', async () => {
    const error = { code: 'validation_error', message: 'Перевірте дані.', fields: { brand: 'Вкажіть марку.' } };
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(Response.json({ error }, { status: 422 }))
      .mockResolvedValueOnce(new Response('{', { status: 200 }))
      .mockRejectedValueOnce(new TypeError('Connection interrupted')));
    await expect(request('/cars')).rejects.toMatchObject({ status: 422, ...error });
    await expect(request('/cars')).rejects.toMatchObject({ code: 'invalid_response' });
    await expect(request('/cars')).rejects.toMatchObject({ code: 'network_error' });
  });
});
