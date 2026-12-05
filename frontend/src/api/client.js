export async function getHealth(signal) {
  const response = await fetch('/api/v1/health', {
    headers: { Accept: 'application/json' },
    signal,
  });

  if (!response.ok) throw new Error(`Health request failed (${response.status})`);

  const data = await response.json();
  if (data?.status !== 'ok') throw new Error('Invalid health response');

  return data;
}

export class ApiError extends Error {
  constructor(message, { status, code, fields = {} } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.fields = fields;
  }
}

export function apiPath(path, query = {}) {
  const params = new URLSearchParams();
  Object.entries(query).forEach(([key, value]) => {
    if (value !== '' && value != null) params.set(key, value);
  });
  return `/api/v1${path}${params.size ? `?${params}` : ''}`;
}

export async function request(path, { method = 'GET', query, body, csrfToken, key, signal } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (csrfToken && method !== 'GET') headers['X-CSRF-Token'] = csrfToken;
  if (key) headers['Idempotency-Key'] = key;
  let response;
  try {
    response = await fetch(path.startsWith('/api/v1/') ? path : apiPath(path, query), {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal,
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new ApiError('Немає зв’язку із сервером. Перевірте з’єднання і повторіть дію.', { code: 'network_error' });
  }
  if (response.status === 204) return null;
  let data;
  try {
    data = await response.json();
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    if (response.ok) throw new ApiError('Відповідь сервера перервано або пошкоджено.', { code: 'invalid_response' });
  }
  if (!response.ok) {
    throw new ApiError(data?.error?.message || `Запит завершився помилкою (HTTP ${response.status}).`, {
      status: response.status, code: data?.error?.code, fields: data?.error?.fields,
    });
  }
  return data;
}
