import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { Navigate, useLocation } from 'react-router';
import { request } from '../api/client.js';
import { Alert, Loading } from '../components/ui.jsx';
import { createCommandRunner, customerReturnTo, tabCommandJournal } from '../utils/commands.js';

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
  const [session, setSession] = useState({ loading: true });
  const current = useRef(session);
  const version = useRef(0);
  const refreshTask = useRef(null);
  const runner = useRef(null);
  function update(next) {
    if (current.current.user?.id !== next.user?.id) runner.current = null;
    current.current = next;
    setSession(next);
  }
  function refresh(signal) {
    if (!signal && refreshTask.current) return refreshTask.current;
    const attempt = ++version.current;
    const task = request('/auth/session', { signal }).then((data) => {
      if (attempt === version.current) update(data);
    }).catch((error) => {
      if (attempt === version.current && error.name !== 'AbortError') update({ error });
    }).finally(() => {
      if (refreshTask.current === task) refreshTask.current = null;
    });
    refreshTask.current = task;
    return task;
  }
  useEffect(() => {
    const controller = new AbortController();
    refresh(controller.signal);
    return () => controller.abort();
  }, []);

  async function write(path, body, { method = 'POST', key } = {}) {
    try {
      return await request(path, { method, body, csrfToken: current.current.csrfToken, key });
    } catch (error) {
      if (error.code === 'csrf_failed' || (error.status === 401 && current.current.user)) await refresh();
      throw error;
    }
  }
  async function authenticate(path, body) {
    const data = await write(path, body);
    version.current += 1;
    update(data);
    return data.user;
  }
  async function logout(onSignedOut) {
    await write('/auth/logout');
    refreshTask.current = null;
    update({ loading: true });
    onSignedOut();
    await refresh();
  }
  function runCommand(path, body) {
    runner.current ??= createCommandRunner(
      (target, payload, key) => write(target, payload, { key }),
      undefined,
      tabCommandJournal(current.current.user?.id),
    );
    return runner.current(path, body);
  }

  return <SessionContext.Provider value={{ ...session, refresh, write, authenticate, logout, runCommand }}>
    {children}
  </SessionContext.Provider>;
}

export const useSession = () => useContext(SessionContext);

export function RequireRole({ role, children }) {
  const session = useSession();
  const location = useLocation();
  if (session.loading) return <Loading>Перевіряємо сесію…</Loading>;
  if (session.error) return <Alert error={session.error} retry={() => session.refresh()} />;
  if (!session.user) return <Navigate replace to={`/login?returnTo=${encodeURIComponent(customerReturnTo(location.pathname + location.search))}`} />;
  if (session.user.role !== role) return <Alert>Ця сторінка недоступна для вашої ролі.</Alert>;
  return children;
}
