import { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router';
import { useSession } from '../app/session.jsx';
import { Alert } from './ui.jsx';

const publicLinks = [['/', 'Головна'], ['/cars', 'Каталог']];
const adminLinks = [['/admin/cars', 'Автопарк'], ['/admin/customers', 'Клієнти'],
  ['/admin/rentals', 'Угоди'], ['/admin/reports', 'Звіти']];

export default function Layout() {
  const session = useSession();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const role = session.user?.role;
  const admin = role === 'ADMIN';
  const links = admin ? adminLinks : publicLinks;
  async function signOut() {
    setBusy(true);
    setError(null);
    try {
      await session.logout(() => navigate('/', { replace: true }));
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }
  return <>
    <a className="skip" href="#main">До вмісту</a>
    <header className="site-header">
      <div className="shell header-row">
        <Link className="brand" to={admin ? '/admin/rentals' : '/'}>
          <span className="brand-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
              <path d="m4 11 2-5h12l2 5M4 19v-2m16 2v-2M3 17h18v-5l-2-1H5l-2 1zm3-3h2m8 0h2" />
            </svg>
          </span>
          Car Rental System
        </Link>
        <nav className="main-nav" aria-label="Головна навігація">
          {links.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'}>{label}</NavLink>)}
          {role === 'CUSTOMER' && <NavLink to="/account">Кабінет</NavLink>}
        </nav>
        <div className="nav-account">
          {!session.loading && (role
            ? <button type="button" className="nav-button" onClick={signOut} disabled={busy}>Вийти</button>
            : <><NavLink to="/login">Увійти</NavLink><NavLink className="nav-button" to="/register">Реєстрація</NavLink></>)}
        </div>
      </div>
    </header>
    <main className="shell main" id="main">
      {error && <Alert error={error} />}
      <Outlet />
    </main>
    <footer className="site-footer"><div className="shell footer-row"><strong>Car Rental System</strong><span>Курсовий проєкт · Львівська політехніка</span></div></footer>
  </>;
}
