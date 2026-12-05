import { useRef, useState } from 'react';
import { useSession } from '../app/session.jsx';
import { Alert, Check, Confirm, Field } from './ui.jsx';
import { rentalActions } from '../utils/commands.js';

const labels = {
  confirm: 'Підтвердити бронювання', cancel: 'Скасувати угоду', issue: 'Видати автомобіль',
  return: 'Прийняти повернення', settle: 'Завершити розрахунок',
};

function CancelFields({ error }) {
  return <>
    <Field as="textarea" name="reason" label="Причина скасування" required maxLength={500} rows={3} error={error} />
    <Confirm><Check label="Підтверджую скасування угоди" required /></Confirm>
  </>;
}

export default function RentalCommands({ detail, path, admin, onSuccess, refresh, extraForms }) {
  const [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const sending = useRef(false);
  const session = useSession();
  const allowed = rentalActions(detail, admin);
  const command = allowed.includes(selected) ? selected : null;
  const form = command === 'cancel' ? { Fields: CancelFields, payload: (values) => ({ reason: values.get('reason').trim() }) }
    : extraForms?.[command];
  if (!allowed.length) return null;

  async function submit(event) {
    event.preventDefault();
    if (sending.current || !form) return;
    const payload = form.payload(new FormData(event.currentTarget), detail);
    sending.current = true;
    setBusy(true);
    setError(null);
    try {
      const receipt = await session.runCommand(`${path}/${command}`, payload);
      if (receipt) {
        setSelected(null);
        onSuccess();
      }
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
      sending.current = false;
    }
  }

  return <section className="subsection stack">
    <h3>Доступні дії</h3>
    <div className="actions">
      {allowed.map((action) => <button key={action} type="button" aria-pressed={action === command}
        className={`button ${action === command ? '' : 'secondary'}`} disabled={busy}
        onClick={() => { setSelected(action === command ? null : action); setError(null); }}>{labels[action]}</button>)}
    </div>
    {form && <form className="command-box stack" key={command} onSubmit={submit}>
      {error && <Alert error={error} retry={error.status === 409 ? refresh : undefined} />}
      <fieldset className="command-fields stack" disabled={busy}>
        <form.Fields error={error} detail={detail} />
        <button className={`button ${command === 'cancel' ? 'danger' : ''}`} type="submit" disabled={busy}>
          {busy ? 'Виконуємо…' : labels[command]}
        </button>
      </fieldset>
    </form>}
  </section>;
}
