function commandSlot(path, payload) {
  return path === '/rentals' ? `${path}/car/${payload.carId}` : path;
}

function journalSlot(userId, path, payload) {
  return `car-rental:command:${userId}:${commandSlot(path, payload)}`;
}

export function pendingRentalRequest(userId, carId) {
  if (!userId) return null;
  try {
    return JSON.parse(sessionStorage.getItem(journalSlot(userId, '/rentals', { carId })))?.payload || null;
  } catch {
    return null;
  }
}

export function requestRejected(error) {
  return error.status >= 400 && error.status < 500 &&
    ![401, 408, 429].includes(error.status) && error.code !== 'csrf_failed';
}

export function createCommandRunner(send, uuid = () => crypto.randomUUID(), journal) {
  const pending = new Map();
  return async (path, payload) => {
    const signature = JSON.stringify(Object.keys(payload).sort().map((key) => [key, payload[key]]));
    const slot = commandSlot(path, payload);
    const previous = pending.get(slot);
    if (previous?.busy) return;
    const attempt = { signature, busy: true };
    pending.set(slot, attempt);
    let entry;
    try {
      entry = await journal?.(path, signature, payload);
      attempt.key = previous?.signature === signature && previous.key ? previous.key : entry?.key || uuid();
      entry?.save(attempt.key);
      const receipt = await send(path, payload, attempt.key);
      pending.delete(slot);
      entry?.save(null);
      return receipt;
    } catch (error) {
      attempt.busy = false;
      if (path === '/rentals' && requestRejected(error)) {
        pending.delete(slot);
        entry?.save(null);
      }
      throw error;
    }
  };
}

export function tabCommandJournal(userId) {
  return async (path, signature, payload) => {
    try {
      const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(signature));
      const fingerprint = Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
      const slot = journalSlot(userId, path, payload);
      const recorded = JSON.parse(sessionStorage.getItem(slot));
      return {
        key: recorded?.fingerprint === fingerprint ? recorded.key : undefined,
        save(key) {
          try {
            if (key) sessionStorage.setItem(slot, JSON.stringify({
              fingerprint, key, ...(path === '/rentals' ? { payload } : {}),
            }));
            else sessionStorage.removeItem(slot);
          } catch {
            // The in-memory attempt still covers retries when storage is unavailable.
          }
        },
      };
    } catch {
      return undefined;
    }
  };
}

export function rentalActions(detail, admin) {
  const commands = admin ? ['confirm', 'cancel', 'issue', 'return', 'settle'] : ['cancel'];
  return commands.filter((command) => detail.availableActions?.includes(command));
}

export function customerReturnTo(value) {
  if (!value) return '/account';
  const candidate = value.split('?')[0];
  return /^\/cars\/[1-9]\d*$/.test(candidate) && !/[\\\u0000-\u001f\u007f]/.test(value) ? value : '/account';
}
