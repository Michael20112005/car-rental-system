import { Link, Route, Routes } from 'react-router';
import { RequireRole, SessionProvider } from './app/session.jsx';
import Layout from './components/Layout.jsx';
import { PageTitle } from './components/ui.jsx';
import AuthPage from './routes/AuthPage.jsx';
import CarDetails from './routes/CarDetails.jsx';
import Catalog from './routes/Catalog.jsx';
import Home from './routes/Home.jsx';
import RentalsPage from './routes/RentalsPage.jsx';

export default function App() {
  return <SessionProvider><Routes>
    <Route element={<Layout />}>
      <Route index element={<Home />} />
      <Route path="cars" element={<Catalog />} />
      <Route path="cars/:id" element={<CarDetails />} />
      <Route path="login" element={<AuthPage key="login" />} />
      <Route path="register" element={<AuthPage key="register" register />} />
      <Route path="account" element={<RequireRole role="CUSTOMER"><RentalsPage /></RequireRole>} />
      <Route path="*" element={<div className="stack">
        <PageTitle intro="Перевірте адресу або поверніться на головну.">Сторінку не знайдено</PageTitle>
        <Link className="button" to="/">На головну</Link>
      </div>} />
    </Route>
  </Routes></SessionProvider>;
}
