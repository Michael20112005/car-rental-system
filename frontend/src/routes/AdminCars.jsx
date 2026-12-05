import { useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useResource } from '../api/useResource.js';
import { useSession } from '../app/session.jsx';
import { Alert, Check, Confirm, Empty, Field, Money, PageTitle, Pager, QueryForm, Result, SelectField,
  Status, Success, Table, fleetStatuses } from '../components/ui.jsx';
import { kyivDate, minorInput, timeLabel, toMinor } from '../utils/format.js';
import { CarTypeFilter, PhysicalStatus, carTypeLabel } from './Catalog.jsx';

const textFields = [
  ['inventoryCode', 'Інвентарний код', 40], ['brand', 'Марка', 80], ['model', 'Модель', 80], ['carType', 'Тип', 50],
];
const costs = [['acquisitionCostMinor', 'Вартість придбання, грн'], ['baseDailyRateMinor', 'Базова ставка за добу, грн']];

function CarEditor({ car, onSaved, refresh }) {
  const session = useSession();
  const [status, setStatus] = useState(car?.operationalStatus);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const restricted = status === 'ARCHIVED';
  const changedStatus = car && status !== car.operationalStatus;
  const year = kyivDate().slice(0, 4);
  async function save(event) {
    event.preventDefault();
    setError(null);
    const values = new FormData(event.currentTarget);
    const body = Object.fromEntries(textFields.map(([key]) => [key, values.get(key).trim()]));
    body.modelYear = Number(values.get('modelYear'));
    for (const [key] of costs) {
      const minor = toMinor(values.get(key));
      if (minor === null || minor < 100) {
        setError({ message: 'Перевірте введену суму.', fields: { [key]: 'Вкажіть суму від 1 грн із точністю до копійок.' } });
        return;
      }
      body[key] = minor;
    }
    if (changedStatus) body.operationalStatus = status;
    if (car) {
      for (const key of Object.keys(body)) {
        if (body[key] === car[key]) delete body[key];
      }
      if (!Object.keys(body).length) {
        setError(new Error('Внесіть зміни перед збереженням.'));
        return;
      }
    }
    setBusy(true);
    try {
      const result = await session.write(car ? `/cars/${car.id}` : '/cars', body, { method: car ? 'PATCH' : 'POST' });
      onSaved(result.id, car ? 'Дані автомобіля оновлено.' : 'Автомобіль додано до автопарку.');
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }
  return <section className="panel stack">
    <div className="inline-heading">
      <h2>{car ? `Редагування · ${car.brand} ${car.model}` : 'Новий автомобіль'}</h2>
      {car && <Status value={car.operationalStatus} />}
    </div>
    {car?.archivedAt && <p className="muted">Архівовано {timeLabel(car.archivedAt)}.</p>}
    {error && <Alert error={error} retry={error.status === 409 ? refresh : undefined} />}
    <form className="stack" onSubmit={save}>
      <div className="form-grid">
        {textFields.map(([key, label, maxLength]) => <Field key={key} label={label} name={key}
          maxLength={maxLength} defaultValue={car?.[key] || ''} required disabled={busy} error={error} />)}
        <Field label="Рік випуску" name="modelYear" type="number" min="1900" max={year}
          defaultValue={car?.modelYear || ''} required disabled={busy} error={error} />
        {costs.map(([key, label]) => <Field key={key} label={label} name={key} inputMode="decimal" maxLength={20}
          defaultValue={minorInput(car?.[key])} required disabled={busy} error={error} />)}
        {car && <SelectField name="operationalStatus" label="Операційний стан" choices={fleetStatuses} value={status}
          disabled={busy || car.operationalStatus === 'ARCHIVED'} error={error} onChange={(event) => setStatus(event.target.value)} />}
      </div>
      {changedStatus && <Confirm key={status}><Check required label={restricted
        ? 'Підтверджую остаточне архівування автомобіля' : `Підтверджую зміну стану: ${fleetStatuses[status]}`} /></Confirm>}
      <button className={`button ${changedStatus && restricted ? 'danger' : ''}`} disabled={busy}>
        {busy ? 'Зберігаємо…' : car ? 'Зберегти зміни' : 'Додати автомобіль'}
      </button>
    </form>
  </section>;
}

export default function AdminCars() {
  const [params, setParams] = useSearchParams();
  const [revision, setRevision] = useState(0);
  const [notice, setNotice] = useState('');
  const selected = params.get('carId');
  const editing = selected && selected !== 'new';
  const query = Object.fromEntries(['brand', 'carType', 'modelYear', 'operationalStatus', 'page'].map((key) => [key, params.get(key) || '']));
  const list = useResource('/cars', { ...query, pageSize: 10 }, revision);
  const details = useResource(editing ? `/cars/${encodeURIComponent(selected)}` : null, undefined, revision);
  const refresh = () => setRevision((value) => value + 1);
  function href(key, value) {
    const next = new URLSearchParams(params);
    next.set(key, value);
    return `?${next}`;
  }
  function saved(id, message) {
    setParams(href('carId', id).slice(1), { replace: true });
    setNotice(message);
    refresh();
  }
  return <>
    <PageTitle intro="Переглядайте й редагуйте автомобілі, ставки та операційні стани."
      action={<Link className="button" to={href('carId', 'new')}>Додати авто</Link>}>Автопарк</PageTitle>
    <QueryForm keep={['carId']}>
      <Field label="Марка" name="brand" maxLength={80} defaultValue={query.brand} />
      <CarTypeFilter value={query.carType} />
      <Field label="Рік випуску" name="modelYear" type="number" min="1900" max={kyivDate().slice(0, 4)} defaultValue={query.modelYear} />
      <SelectField label="Операційний стан" name="operationalStatus" choices={fleetStatuses} all="Усі стани" defaultValue={query.operationalStatus} />
    </QueryForm>
    <Success>{notice}</Success>
    {selected === 'new' && <CarEditor key="new" onSaved={saved} refresh={refresh} />}
    <Result resource={list} retry={refresh}>{(data) => <section className="panel stack">
      <div className="inline-heading"><h2>Автомобілі</h2><span className="muted">Усього: {data.total}</span></div>
      {data.items.length ? <Table label="Автопарк" headers={['ID · Код', 'Автомобіль', 'Тип · Рік', 'Вартість придбання', 'Ставка за добу', 'Стан', 'Фізична зайнятість']}>
        {data.items.map((car) => <tr key={car.id} className={String(car.id) === selected ? 'selected-row' : undefined}>
          <th scope="row"><Link to={href('carId', car.id)} aria-label={`Редагувати ${car.brand} ${car.model}`}>№{car.id} · {car.inventoryCode}</Link></th>
          <td>{car.brand} {car.model}</td><td>{carTypeLabel(car.carType)} · {car.modelYear}</td>
          <td><Money minor={car.acquisitionCostMinor} /></td><td><Money minor={car.baseDailyRateMinor} /></td>
          <td><Status value={car.operationalStatus} /></td><td><PhysicalStatus occupied={car.currentlyOccupied} /></td>
        </tr>)}
      </Table> : <Empty>Автомобілів за цими фільтрами немає.</Empty>}
      <Pager data={data} onPage={(page) => setParams(href('page', page).slice(1))} />
    </section>}</Result>
    {editing && <Result resource={details} retry={refresh}>{(car) => <CarEditor key={`${car.id}:${revision}`} car={car} onSaved={saved} refresh={refresh} />}</Result>}
  </>;
}
