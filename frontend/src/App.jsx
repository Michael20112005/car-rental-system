import { Link, Navigate, Route, Routes } from 'react-router';
import { RequireRole, SessionProvider } from './app/session.jsx';
import Layout from './components/Layout.jsx';
import { PageTitle } from './components/ui.jsx';
import AdminCars from './routes/AdminCars.jsx';
import AdminCustomers from './routes/AdminCustomers.jsx';
import AdminRentals from './routes/AdminRentals.jsx';
import AdminReports from './routes/AdminReports.jsx';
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
      <Route path="admin">
        <Route index element={<Navigate replace to="/admin/rentals" />} />
        <Route path="cars" element={<RequireRole role="ADMIN"><AdminCars /></RequireRole>} />
        <Route path="customers" element={<RequireRole role="ADMIN"><AdminCustomers /></RequireRole>} />
        <Route path="rentals" element={<RequireRole role="ADMIN"><AdminRentals /></RequireRole>} />
        <Route path="reports" element={<RequireRole role="ADMIN"><AdminReports /></RequireRole>} />
      </Route>
      <Route path="*" element={<div className="stack">
        <PageTitle intro="Перевірте адресу або поверніться на головну.">Сторінку не знайдено</PageTitle>
        <Link className="button" to="/">На головну</Link>
      </div>} />
    </Route>
  </Routes></SessionProvider>;
}
