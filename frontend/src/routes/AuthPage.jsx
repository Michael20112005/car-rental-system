import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router';
import { useSession } from '../app/session.jsx';
import { Alert, Field, Loading, PageTitle } from '../components/ui.jsx';
import { customerReturnTo } from '../utils/commands.js';

export default function AuthPage({ register = false }) {
  const session = useSession();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const returnTo = customerReturnTo(params.get('returnTo'));
  const otherQuery = returnTo === '/account' ? '' : `?returnTo=${encodeURIComponent(returnTo)}`;
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const destination = (user) => user.role === 'ADMIN' ? '/admin/rentals' : returnTo;

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const body = Object.fromEntries(new FormData(event.currentTarget));
    try {
      const user = await session.authenticate(register ? '/auth/register' : '/auth/login', body);
      navigate(destination(user), { replace: true });
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  if (session.loading) return <Loading>Перевіряємо сесію…</Loading>;
  if (session.user) return <Navigate replace to={destination(session.user)} />;
  return <div className="auth">
    <PageTitle intro={register ? 'Створіть обліковий запис, щоб подати заявку на прокат.' : 'Увійдіть до свого облікового запису.'}>
      {register ? 'Реєстрація' : 'Вхід'}
    </PageTitle>
    {session.error ? <Alert error={session.error} retry={() => session.refresh()} /> :
      <form className="panel stack" onSubmit={submit}>
        {error && <Alert error={error} />}
        {register && <>
          <Field name="fullName" label="ПІБ" autoComplete="name" maxLength={160} required error={error} />
          <Field name="address" label="Адреса" autoComplete="street-address" maxLength={300} required error={error} />
          <Field name="phone" label="Телефон" type="tel" autoComplete="tel" required error={error} />
        </>}
        <Field label="Електронна пошта" name="email" type="email" autoComplete="email" maxLength={254} required error={error} />
        <Field label="Пароль" name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'}
          minLength={register ? 12 : undefined} maxLength={256} required error={error}
          hint={register ? '12–256 символів. Пароль має містити принаймні один символ, відмінний від пробілу.' : undefined} />
        <button type="submit" className="button" disabled={busy}>
          {busy ? 'Зачекайте…' : register ? 'Зареєструватися' : 'Увійти'}
        </button>
        <p className="muted">{register ? 'Вже маєте обліковий запис? ' : 'Потрібен обліковий запис? '}
          <Link to={(register ? '/login' : '/register') + otherQuery}>{register ? 'Увійти' : 'Зареєструватися'}</Link>
        </p>
      </form>}
  </div>;
}
