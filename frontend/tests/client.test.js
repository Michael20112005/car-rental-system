import { afterEach, describe, expect, it, vi } from 'vitest';
import { getHealth } from '../src/api/client.js';

afterEach(() => vi.unstubAllGlobals());

describe('getHealth', () => {
  it('requests the relative API path and returns the health contract', async () => {
    const fetchMock = vi.fn().mockResolvedValue(Response.json({ status: 'ok' }));
    vi.stubGlobal('fetch', fetchMock);
    const { signal } = new AbortController();

    await expect(getHealth(signal)).resolves.toEqual({ status: 'ok' });
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/health', {
      headers: { Accept: 'application/json' },
      signal,
    });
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
