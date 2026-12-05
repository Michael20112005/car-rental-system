import { useId, useState } from 'react';
import { useSearchParams } from 'react-router';
import { useResource } from '../api/useResource.js';
import { Empty, Facts, Field, Money, PageTitle, QueryForm, Result, Status, Table } from '../components/ui.jsx';
import { addDays, dateLabel, kyivDate, timeLabel } from '../utils/format.js';
import { PhysicalStatus } from './Catalog.jsx';

const numeric = new Intl.NumberFormat('uk-UA', { maximumFractionDigits: 2 });
const financeColumns = [
  ['totalRevenueMinor', 'Зафіксований дохід'], ['rentalRevenueMinor', 'Дохід від прокату'],
  ['penaltyRevenueMinor', 'Дохід від штрафів'], ['depositReceivedMinor', 'Отримані застави'],
  ['depositRefundedMinor', 'Повернені застави'], ['depositAppliedMinor', 'Зараховані застави'],
  ['penaltyReceivedMinor', 'Прямі платежі штрафів'], ['openingDepositBalanceMinor', 'Початковий залишок застав'],
  ['closingDepositBalanceMinor', 'Кінцевий залишок застав'],
];

function OccupancyPercent({ value }) {
  if (value === null) return <span className="muted">Немає даних</span>;
  return <div className="occupancy">
    <strong>{numeric.format(value)} %</strong>
    <span className="occupancy-track" aria-hidden="true"><span style={{ width: `${value}%` }} /></span>
  </div>;
}

function CarHeading({ item }) {
  return <><strong>{item.brand} {item.model}</strong><br /><small className="muted">{item.inventoryCode}</small></>;
}

function OccupancyReport({ data }) {
  const { totals } = data;
  return <>
    <section className="panel stack">
      <h2>Підсумок зайнятості</h2>
      <Facts entries={[
        ['Загальна зайнятість', <OccupancyPercent value={totals.occupancyPercent} />],
        ['На обліку, год', numeric.format(totals.fleetHours)], ['Фактичний прокат, год', numeric.format(totals.occupiedHours)],
      ]} />
    </section>
    <section className="panel stack">
      <h2>Зайнятість за автомобілями</h2>
      {data.items.length ? <Table label="Зайнятість за автомобілями"
        headers={['Автомобіль', 'На обліку, год', 'Фактичний прокат, год', 'Зайнятість', 'Операційний стан', 'Фізична зайнятість']}>
        {data.items.map((item) => <tr key={item.carId}>
          <th scope="row"><CarHeading item={item} /></th>
          <td>{numeric.format(item.fleetHours)}</td><td>{numeric.format(item.occupiedHours)}</td>
          <td><OccupancyPercent value={item.occupancyPercent} /></td>
          <td><Status value={item.operationalStatus} /></td><td><PhysicalStatus occupied={item.currentlyOccupied} /></td>
        </tr>)}
      </Table> : <Empty>Автомобілів у звіті немає.</Empty>}
    </section>
  </>;
}

function FinanceReport({ data }) {
  return <>
    <section className="panel stack">
      <h2>Підсумок фінансів</h2>
      <Facts entries={financeColumns.map(([key, label]) => [label, <Money minor={data.totals[key]} />])} />
    </section>
    <section className="panel stack finance-table">
      <h2>Фінанси за автомобілями</h2>
      {data.items.length ? <Table label="Фінанси за автомобілями" headers={['Автомобіль', ...financeColumns.map(([, label]) => label)]}>
        {data.items.map((item) => <tr key={item.carId}>
          <th scope="row"><CarHeading item={item} /></th>
          {financeColumns.map(([key]) => <td key={key}><Money minor={item[key]} /></td>)}
        </tr>)}
      </Table> : <Empty>Автомобілів у звіті немає.</Empty>}
    </section>
  </>;
}

export default function AdminReports() {
  const [params, setParams] = useSearchParams();
  const [revision, setRevision] = useState(0);
  const carsListId = useId();
  const cars = useResource('/cars', { pageSize: 100 });
  const today = kyivDate();
  const defaults = { from: addDays(today, -30), to: addDays(today, 1) };
  const tab = params.get('tab') === 'finance' ? 'finance' : 'occupancy';
  const filters = { from: params.get('from') || defaults.from, to: params.get('to') || defaults.to, carId: params.get('carId') || '' };
  const report = useResource(`/reports/${tab}`, filters, revision);
  function selectTab(value) {
    const next = new URLSearchParams(params);
    next.set('tab', value);
    setParams(next);
  }

  return <>
    <PageTitle intro="Порівняйте використання автопарку та фінансові операції за вибраний період.">Звіти</PageTitle>
    <div className="switcher" aria-label="Види звітів">
      <button type="button" aria-pressed={tab === 'occupancy'} onClick={() => selectTab('occupancy')}>Зайнятість автомобілів</button>
      <button type="button" aria-pressed={tab === 'finance'} onClick={() => selectTab('finance')}>Фінансові показники</button>
    </div>
    <QueryForm keep={['tab']} defaults={{ tab }}>
      <Field label="Початок періоду" name="from" type="date" max={today} defaultValue={filters.from} required error={report.error} />
      <Field label="Кінець періоду" name="to" type="date" defaultValue={filters.to} required error={report.error}
        hint="Кінцева дата не входить у період [from, to)." />
      <Field label="Автомобіль" name="carId" inputMode="numeric" pattern="[0-9]+" list={carsListId} defaultValue={filters.carId}
        placeholder="Увесь автопарк" error={report.error} hint="Оберіть підказку або введіть ID з автопарку." />
      <datalist id={carsListId}>{cars.data?.items.map((car) =>
        <option key={car.id} value={car.id} label={`${car.brand} ${car.model} · ${car.inventoryCode}`} />)}</datalist>
    </QueryForm>
    <Result resource={report} retry={() => setRevision((value) => value + 1)}>{(data) => <>
      <div className="inline-heading report-meta">
        <p>Період: {dateLabel(data.from)} – {dateLabel(data.to)} (без кінцевої дати)</p>
        <p>Сформовано: <time dateTime={data.asOf}>{timeLabel(data.asOf)}</time> · Київ</p>
      </div>
      {tab === 'finance' ? <FinanceReport data={data} /> : <OccupancyReport data={data} />}
    </>}</Result>
  </>;
}
