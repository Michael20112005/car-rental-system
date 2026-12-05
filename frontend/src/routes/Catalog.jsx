import { Link, useSearchParams } from 'react-router';
import { useId, useState } from 'react';
import { useResource } from '../api/useResource.js';
import { Badge, Empty, Field, Money, PageTitle, Pager, QueryForm, Result } from '../components/ui.jsx';
import { kyivDate } from '../utils/format.js';

const typeLabels = {
  SEDAN: 'Седан', HATCHBACK: 'Хетчбек', WAGON: 'Універсал', SUV: 'Кросовер',
  VAN: 'Мікроавтобус', CITY_CAR: 'Міський автомобіль',
};

export const carTypeLabel = (value) => typeLabels[value] || value;

export function CarTypeFilter({ value }) {
  const id = useId();
  return <>
    <Field label="Тип" name="carType" defaultValue={value} placeholder="Наприклад, SUV" list={id} maxLength={50} />
    <datalist id={id}>{Object.entries(typeLabels).map(([code, label]) =>
      <option key={code} value={code} label={label} />)}</datalist>
  </>;
}

export function CarArt() {
  return <div className="car-art" aria-hidden="true">
    <svg viewBox="0 0 280 100" fill="none">
      <path d="M20 84h240" stroke="#d6e0ee" strokeWidth="2" strokeLinecap="round" />
      <path d="M31 69V57c0-5 3-8 8-10l21-6 21-21c5-5 11-8 19-8h66c10 0 17 4 24 11l24 19 27 9c6 2 9 6 9 11v7c0 5-4 9-9 9H40c-5 0-9-4-9-9Z" fill="#dbe7f6" stroke="#3b5681" strokeWidth="2.5" />
      <path d="m78 42 16-17c2-2 5-3 8-3h27v20H78Zm61 0V22h25c6 0 11 2 16 6l16 14h-57Z" fill="#a8c4e4" stroke="#3b5681" strokeWidth="2" strokeLinejoin="round" />
      <path d="M229 57h15M35 54h14m93 1h10" stroke="#3b5681" strokeWidth="2.5" strokeLinecap="round"/>
      <circle cx="77" cy="77" r="14" fill="#30496e" /><circle cx="77" cy="77" r="6" fill="#c9daef" />
      <circle cx="207" cy="77" r="14" fill="#30496e" /><circle cx="207" cy="77" r="6" fill="#c9daef" />
    </svg>
  </div>;
}

export function PhysicalStatus({ occupied }) {
  return <Badge tone={occupied ? 'warning' : 'neutral'}>{occupied ? 'Зараз у прокаті' : 'Зараз не видано'}</Badge>;
}

function CarCard({ car, startDate, endDate }) {
  const period = startDate && endDate;
  const query = period ? `?${new URLSearchParams({ startDate, endDate })}` : '';
  return <article className="car-card">
    <CarArt />
    <div className="card-body">
      <p className="muted car-meta">{carTypeLabel(car.carType)} · {car.modelYear}</p>
      <h2>{car.brand} {car.model}</h2>
      <div className="badges">
        <Badge tone={car.available ? 'success' : 'warning'}>
          {period ? (car.available ? 'Доступний на ці дати' : 'Недоступний на ці дати')
            : (car.available ? 'Доступний сьогодні' : 'Недоступний сьогодні')}
        </Badge>
        <PhysicalStatus occupied={car.currentlyOccupied} />
      </div>
      <div className="card-bottom">
        <div><strong><Money minor={car.baseDailyRateMinor} /></strong><small>за добу · базова ставка</small></div>
        <Link to={`/cars/${car.id}${query}`} className="button secondary small" aria-label={`Деталі ${car.brand} ${car.model}`}>Деталі <span aria-hidden="true">→</span></Link>
      </div>
    </div>
  </article>;
}

export default function Catalog() {
  const [params, setParams] = useSearchParams();
  const [revision, setRevision] = useState(0);
  const keys = ['brand', 'carType', 'modelYear', 'startDate', 'endDate'];
  const query = Object.fromEntries(keys.map((key) => [key, params.get(key) || '']));
  const today = kyivDate();
  const cars = useResource('/cars', { ...query, page: params.get('page'), pageSize: 9 }, revision);
  function onPage(page) {
    setParams({ ...Object.fromEntries([...params].filter(([key]) => keys.includes(key))), page });
  }
  return <>
    <PageTitle intro="Підберіть автомобіль і перевірте, чи доступний він на потрібні дати.">Каталог автомобілів</PageTitle>
    <QueryForm>
      <Field label="Марка" name="brand" defaultValue={query.brand} placeholder="Наприклад, Toyota" maxLength={80} />
      <CarTypeFilter value={query.carType} />
      <Field label="Рік випуску" name="modelYear" type="number" min="1900" max={today.slice(0, 4)} defaultValue={query.modelYear} />
      <Field label="Дата видачі" name="startDate" type="date" min={today} defaultValue={query.startDate} />
      <Field label="Дата повернення" name="endDate" type="date" min={today} defaultValue={query.endDate} />
    </QueryForm>
    <Result resource={cars} retry={() => setRevision((value) => value + 1)}>{(data) => <>
      <p className="result-count">Знайдено автомобілів: <strong>{data.total}</strong></p>
      {data.items.length === 0 ? <Empty>Автомобілів не знайдено. Змініть або скиньте фільтри.</Empty> :
        <div className="car-grid">{data.items.map((car) => <CarCard key={car.id} car={car} {...query} />)}</div>}
      <Pager data={data} onPage={onPage} />
    </>}</Result>
  </>;
}
