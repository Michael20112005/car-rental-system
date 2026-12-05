import { useEffect, useRef, useState } from 'react';
import { apiPath, request } from './client.js';
import { useSession } from '../app/session.jsx';

export function useResource(path, query, revision = 0) {
  const url = path ? apiPath(path, query) : null;
  const [state, setState] = useState({});
  const session = useSession();
  const currentSession = useRef(session);
  currentSession.current = session;
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    request(url, { signal: controller.signal })
      .then((data) => {
        if (!controller.signal.aborted) setState({ url, revision, data });
      })
      .catch((error) => {
        if (controller.signal.aborted) return;
        setState({ url, revision, error });
        if (error.status === 401 && currentSession.current.user) currentSession.current.refresh();
      });
    return () => controller.abort();
  }, [url, revision]);
  if (!url) return {};
  return state.url === url && state.revision === revision ? state : { loading: true };
}
