export function createCommandRunner(send, uuid = () => crypto.randomUUID()) {
  const pending = new Map();
  return async (path, payload) => {
    const signature = JSON.stringify(Object.keys(payload).sort().map((key) => [key, payload[key]]));
    const previous = pending.get(path);
    if (previous?.busy) return;
    const attempt = { signature, key: previous?.signature === signature ? previous.key : uuid(), busy: true };
    pending.set(path, attempt);
    try {
      const receipt = await send(path, payload, attempt.key);
      pending.delete(path);
      return receipt;
    } catch (error) {
      attempt.busy = false;
      if (error.status && error.status < 500 && error.status !== 408) pending.delete(path);
      throw error;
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
