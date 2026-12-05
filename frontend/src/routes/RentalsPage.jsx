import { useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router';
import { useResource } from '../api/useResource.js';
import RentalCommands from '../components/RentalCommands.jsx';
import RentalDetails from '../components/RentalDetails.jsx';
import { Empty, Field, Money, PageTitle, Pager, QueryForm, Result, SelectField, Status, Success, Table, rentalStatuses } from '../components/ui.jsx';
import { dateLabel } from '../utils/format.js';

export default function RentalsPage({ admin = false, extraForms }) {
  const [params, setParams] = useSearchParams();
  const location = useLocation();
  const [revision, setRevision] = useState(0);
  const [saved, setSaved] = useState(false);
  const selected = params.get('rentalId');
  const path = selected ? `/rentals/${encodeURIComponent(selected)}` : null;
  const query = { status: params.get('status'), page: params.get('page'), pageSize: 10 };
  if (admin) {
    query.carId = params.get('carId');
    query.customerId = params.get('customerId');
  }
  const list = useResource('/rentals', query, revision);
  const detail = useResource(path, undefined, revision);
  const refresh = () => setRevision((value) => value + 1);
  function selectKey(name, value) {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value);
    else next.delete(name);
    if (name === 'status') next.delete('page');
    setParams(next);
  }
  function detailsLink(id) {
    const next = new URLSearchParams(params);
    next.set('rentalId', id);
    return `?${next}`;
  }

  return <>
    <PageTitle intro={admin ? 'Керуйте заявками, видачею, поверненням і розрахунками.' : 'Переглядайте статус і розрахунки за своїми угодами.'}
      action={!admin && <Link className="button" to="/cars">Обрати авто <span aria-hidden="true">→</span></Link>}>
      {admin ? 'Угоди прокату' : 'Мій кабінет'}
    </PageTitle>
    {admin && <div className="switcher" aria-label="Вибір черги">
      <button type="button" aria-pressed={!query.status} onClick={() => selectKey('status', '')}>Усі угоди</button>
      <button type="button" aria-pressed={query.status === 'REQUESTED'} onClick={() => selectKey('status', 'REQUESTED')}>Черга заявок</button>
    </div>}
    <QueryForm keep={['rentalId']}>
      <SelectField label="Статус угоди" name="status" choices={rentalStatuses} all="Усі статуси" defaultValue={query.status || ''} />
      {admin && <>
        <Field label="ID автомобіля" name="carId" inputMode="numeric" pattern="[0-9]+" defaultValue={query.carId || ''} />
        <Field label="ID клієнта" name="customerId" inputMode="numeric" pattern="[0-9]+" defaultValue={query.customerId || ''} />
      </>}
    </QueryForm>
    <Success>{saved ? 'Дію збережено. Стан угоди оновлено.' : location.state?.requested ? 'Заявку на прокат подано.' : null}</Success>
    <Result resource={list} retry={refresh}>{(data) => <section className="panel stack">
      <div className="inline-heading"><h2>{admin && query.status === 'REQUESTED' ? 'Черга заявок' : 'Список угод'}</h2><span className="muted">Усього: {data.total}</span></div>
      {data.items.length ? <Table label="Список угод" headers={[
        'Угода', 'Автомобіль', ...(admin ? ['Клієнт'] : []), 'Погоджені дати', 'Планова вартість', 'Статус',
      ]}>
        {data.items.map((item) => <tr key={item.id} className={String(item.id) === selected ? 'selected-row' : undefined}>
          <th scope="row"><Link to={detailsLink(item.id)} aria-current={String(item.id) === selected ? 'true' : undefined}>№{item.id}</Link></th>
          <td>{item.car.brand} {item.car.model}</td>
          {admin && <td>№{item.customerId}</td>}
          <td>{dateLabel(item.plannedStartDate)} – {dateLabel(item.expectedReturnDate)}</td>
          <td><Money minor={item.plannedRentalMinor} /></td><td><Status value={item.status} /></td>
        </tr>)}
      </Table> : <Empty>Угод за цими фільтрами немає.</Empty>}
      <Pager data={data} onPage={(page) => selectKey('page', page)} />
    </section>}</Result>
    {path && <Result resource={detail} retry={refresh}>{(item) => <RentalDetails key={item.id} detail={item} path={path}
      revision={revision} refresh={refresh} admin={admin}>
      <RentalCommands detail={item} path={path} admin={admin} extraForms={extraForms} refresh={refresh}
        onSuccess={() => { setSaved(true); refresh(); }} />
    </RentalDetails>}</Result>}
  </>;
}
