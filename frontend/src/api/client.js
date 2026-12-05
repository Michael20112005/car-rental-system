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
