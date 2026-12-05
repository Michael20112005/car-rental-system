import { useEffect, useState } from 'react';
import { getHealth } from './api/client.js';

const messages = {
  loading: 'Перевіряємо зв’язок із сервером…',
  ready: 'Сервер відповідає',
  error: 'Не вдалося отримати відповідь від сервера',
};

export default function App() {
  const [status, setStatus] = useState('loading');

  useEffect(() => {
    const controller = new AbortController();

    getHealth(controller.signal)
      .then(() => setStatus('ready'))
      .catch(() => {
        if (!controller.signal.aborted) setStatus('error');
      });

    return () => controller.abort();
  }, []);

  return (
    <main>
      <h1>Car Rental System</h1>
      <p>Система прокату автомобілів</p>
      <p className={`status ${status}`} role="status">{messages[status]}</p>
    </main>
  );
}
