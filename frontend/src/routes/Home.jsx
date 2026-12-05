import { Link } from 'react-router';
import { useSession } from '../app/session.jsx';
import hero from '../assets/carpathian-drive.jpg';

export default function Home() {
  const { user, loading } = useSession();
  const account = user?.role === 'ADMIN' ? '/admin/rentals' : '/account';
  return <>
    <section className="hero">
      <div className="hero-copy">
        <span className="eyebrow">Прокат автомобілів</span>
        <h1>Авто в прокат<br />на ваші дати</h1>
        <p>Перевірте доступність автомобіля, дізнайтеся вартість і розмір застави та подайте заявку онлайн.</p>
        <div className="actions">
          <Link className="button" to="/cars">Переглянути каталог <span aria-hidden="true">→</span></Link>
          {!loading && <Link className="button secondary" to={user ? account : '/login'}>
            {user ? (user.role === 'ADMIN' ? 'Панель адміністратора' : 'Мій кабінет') : 'Увійти'}
          </Link>}
        </div>
      </div>
      <figure className="hero-image">
        <img src={hero} width="1300" height="975" alt="Темно-синій автомобіль на гірській дорозі в Карпатах" />
      </figure>
    </section>
    <section className="home-steps" aria-labelledby="steps-title">
      <h2 id="steps-title">Як оформити прокат</h2>
      <div className="step-grid">
        <div><h3>Оберіть автомобіль</h3><p>У каталозі можна відфільтрувати авто за маркою, типом, роком і датами.</p></div>
        <div><h3>Перевірте вартість</h3><p>На картці авто розрахуйте вартість прокату й заставу для обраного періоду.</p></div>
        <div><h3>Подайте заявку</h3><p>Стежте за підтвердженням, датами й розрахунками у своєму кабінеті.</p></div>
      </div>
    </section>
  </>;
}
