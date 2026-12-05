export function createCommandRunner(send, uuid = () => crypto.randomUUID(), journal) {
  const pending = new Map();
  return async (path, payload) => {
    const signature = JSON.stringify(Object.keys(payload).sort().map((key) => [key, payload[key]]));
    const previous = pending.get(path);
    if (previous?.busy) return;
    const attempt = { signature, busy: true };
    pending.set(path, attempt);
    try {
      const entry = await journal?.(path, signature);
      attempt.key = previous?.signature === signature && previous.key ? previous.key : entry?.key || uuid();
      entry?.save(attempt.key);
      const receipt = await send(path, payload, attempt.key);
      pending.delete(path);
      entry?.save(null);
      return receipt;
    } catch (error) {
      attempt.busy = false;
      throw error;
    }
  };
}

export function tabCommandJournal(userId) {
  return async (path, signature) => {
    try {
      const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(signature));
      const fingerprint = Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('');
      const slot = `car-rental:command:${userId}:${path}`;
      const recorded = JSON.parse(sessionStorage.getItem(slot));
      return {
        key: recorded?.fingerprint === fingerprint ? recorded.key : undefined,
        save(key) {
          try {
            if (key) sessionStorage.setItem(slot, JSON.stringify({ fingerprint, key }));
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
