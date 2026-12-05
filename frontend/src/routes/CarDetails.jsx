import { useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router';
import { useResource } from '../api/useResource.js';
import { useSession } from '../app/session.jsx';
import { Alert, Badge, Facts, Field, Money, PageTitle, Result, strategies } from '../components/ui.jsx';
import { addDays, dateLabel, kyivDate } from '../utils/format.js';
import { pendingRentalRequest, requestRejected } from '../utils/commands.js';
import { CarArt, PhysicalStatus, carTypeLabel } from './Catalog.jsx';

function RentalQuote({ car, recoveryOnly = false }) {
  const session = useSession();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const today = kyivDate();
  const validDate = (value) => /^\d{4}-\d{2}-\d{2}$/.test(value || '') && Number.isFinite(Date.parse(value));
  const initialStart = validDate(params.get('startDate')) ? params.get('startDate') : today;
  const [startDate, setStart] = useState(initialStart);
  const [endDate, setEnd] = useState(validDate(params.get('endDate')) ? params.get('endDate') : addDays(initialStart, 1));
  const [requestQuote, setRequestQuote] = useState(null);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [lastAttempt, setLastAttempt] = useState(null);
  const sending = useRef(false);
  const owner = session.user?.role === 'CUSTOMER' ? session.user.id : null;
  const pending = owner && (pendingRentalRequest(owner, car.id)
    || (lastAttempt?.owner === owner ? lastAttempt.payload : null));
  const quote = useResource(requestQuote ? '/rentals/quote' : null, requestQuote || undefined, revision);
  const returnTo = `/cars/${car.id}?${new URLSearchParams({ startDate, endDate })}`;
  const loginTo = `/login?returnTo=${encodeURIComponent(returnTo)}`;

  function calculate(start, end) {
    setError(null);
    setRequestQuote({ carId: car.id, startDate: start, endDate: end });
    setRevision((value) => value + 1);
  }
  function clearQuote() {
    setRequestQuote(null);
    setError(null);
  }
  function preset(days) {
    const start = validDate(startDate) && startDate >= today ? startDate : today;
    const end = addDays(start, days);
    setStart(start);
    setEnd(end);
    calculate(start, end);
  }
  function submitQuote() {
    if (pending || !quote.data?.available || !requestQuote) return;
    const { plannedRentalMinor, depositDueMinor } = quote.data;
    if (![car.id, plannedRentalMinor, depositDueMinor].every(Number.isSafeInteger)) {
      setError(new Error('Отримані суми або ідентифікатор перевищують допустиму точність.'));
      return;
    }
    return send({ ...requestQuote, expectedRentalMinor: plannedRentalMinor, expectedDepositMinor: depositDueMinor });
  }
  async function send(payload) {
    if (sending.current || !owner) return;
    sending.current = true;
    setBusy(true);
    setError(null);
    setLastAttempt({ owner, payload });
    try {
      const receipt = await session.runCommand('/rentals', payload);
      if (receipt) {
        setLastAttempt(null);
        navigate(`/account?rentalId=${receipt.rentalId}`, { state: { requested: true } });
      }
    } catch (failure) {
      if (requestRejected(failure)) setLastAttempt(null);
      if (failure.status === 409) setRequestQuote(null);
      setError(failure);
    } finally {
      sending.current = false;
      setBusy(false);
    }
  }

  return <section className="panel stack">
    <h2>Розрахунок прокату</h2>
    {pending && <div className="notice notice-warning" role="status">
      <strong>Потрібно перевірити попередню заявку</strong>
      <p>Дати {dateLabel(pending.startDate)} – {dateLabel(pending.endDate)}. Повтор використає попередньо погоджені суми.</p>
      <button type="button" className="button" disabled={busy} onClick={() => send(pending)}>
        {busy ? 'Перевіряємо…' : 'Повторити попередню заявку'}
      </button>
    </div>}
    {!recoveryOnly && <form className="stack" onSubmit={(event) => { event.preventDefault(); calculate(startDate, endDate); }}>
      <div className="form-grid">
        <Field label="Дата видачі" name="startDate" type="date" min={today} value={startDate} required disabled={busy}
          error={quote.error} onChange={(event) => { setStart(event.target.value); clearQuote(); }} />
        <Field label="Дата повернення" name="endDate" type="date" min={validDate(startDate) ? addDays(startDate, 1) : today}
          value={endDate} error={quote.error} required disabled={busy} onChange={(event) => { setEnd(event.target.value); clearQuote(); }} />
      </div>
      <div className="actions">
        <button className="button" disabled={busy}>Розрахувати</button>
        <button className="button secondary" type="button" disabled={busy} onClick={() => preset(6)}>6 днів</button>
        <button className="button secondary" type="button" disabled={busy} onClick={() => preset(7)}>7 днів</button>
      </div>
    </form>}
    {error && <Alert error={error}>{error.message}</Alert>}
    {error?.status === 409 && <p className="muted">Повторіть розрахунок для актуальної доступності та вартості.</p>}
    <Result resource={quote} retry={() => calculate(startDate, endDate)}>{(data) => <div className="quote-result stack">
      <div className="inline-heading">
        <h3>Пропозиція прокату</h3>
        <Badge tone={data.available ? 'success' : 'warning'}>{data.available ? 'Доступний на ці дати' : 'Недоступний на ці дати'}</Badge>
      </div>
      <Facts entries={[
        ['Тривалість', data.days], ['Тариф', strategies[data.strategy] || data.strategy],
        ['Погоджена добова ставка', <Money minor={data.dailyRateMinor} />],
        ['Планова вартість', <Money minor={data.plannedRentalMinor} />], ['Застава', <Money minor={data.depositDueMinor} />],
      ]} />
      {data.available && !session.loading && <div className="actions">
        {session.user?.role === 'CUSTOMER'
          ? !pending && <button type="button" className="button" disabled={busy} onClick={submitQuote}>Подати заявку</button>
          : !session.user && <Link className="button" to={loginTo}>Увійти, щоб подати заявку</Link>}
      </div>}
    </div>}</Result>
  </section>;
}

export default function CarDetails() {
  const { id } = useParams();
  const { user } = useSession();
  const [revision, setRevision] = useState(0);
  const car = useResource(`/cars/${encodeURIComponent(id)}`, undefined, revision);
  const recoverHidden = car.error?.status === 404 && pendingRentalRequest(user?.id, Number(id));
  return <>
    <Link className="back-link" to="/cars">← До каталогу</Link>
    <Result resource={car} retry={() => setRevision((value) => value + 1)}>{(data) => <>
      <PageTitle intro={`${carTypeLabel(data.carType)} · ${data.modelYear}`}>{data.brand} {data.model}</PageTitle>
      <div className="details-grid">
        <div className="panel car-profile">
          <CarArt />
          <div className="card-body stack">
            <div><strong><Money minor={data.baseDailyRateMinor} /></strong><p className="muted">Базова ставка за добу</p></div>
            <div className="badges"><PhysicalStatus occupied={data.currentlyOccupied} /></div>
          </div>
        </div>
        <RentalQuote key={data.id} car={data} />
      </div>
    </>}</Result>
    {recoverHidden && <RentalQuote key={id} car={{ id: Number(id) }} recoveryOnly />}
  </>;
}
