import { useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useResource } from '../api/useResource.js';
import { useSession } from '../app/session.jsx';
import { Alert, Badge, Check, Confirm, Empty, Field, PageTitle, Pager, QueryForm, Result, SelectField,
  Success, Table } from '../components/ui.jsx';

const contactFields = [['fullName', 'ПІБ', 160], ['address', 'Адреса', 300], ['phone', 'Телефон', 40]];

function Activation({ active }) {
  return <Badge tone={active ? 'success' : 'neutral'}>{active ? 'Активний' : 'Деактивований'}</Badge>;
}

function CustomerEditor({ customer, onSaved, refresh }) {
  const session = useSession();
  const [active, setActive] = useState(customer.isActive);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const changed = customer.isActive !== active;

  async function save(event) {
    event.preventDefault();
    setError(null);
    const values = new FormData(event.currentTarget);
    const body = {};
    for (const [key] of contactFields) {
      const value = values.get(key).trim();
      if (value !== customer[key]) body[key] = value;
    }
    if (changed) body.isActive = active;
    if (!Object.keys(body).length) {
      setError(new Error('Внесіть зміни перед збереженням.'));
      return;
    }
    setBusy(true);
    try {
      await session.write(`/customers/${customer.id}`, body, { method: 'PATCH' });
      onSaved();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }
  return <section className="panel stack">
    <div className="inline-heading"><h2>Профіль клієнта №{customer.id}</h2><Activation active={customer.isActive} /></div>
    <p>{customer.email}</p>
    <Link to={`/admin/rentals?customerId=${customer.id}`}>Угоди цього клієнта →</Link>
    {error && <Alert error={error} retry={error.status === 409 ? refresh : undefined} />}
    <form className="stack" onSubmit={save}>
      <div className="form-grid">
        {contactFields.map(([key, label, maxLength]) => <Field key={key} name={key} label={label} maxLength={maxLength}
          type={key === 'phone' ? 'tel' : 'text'} defaultValue={customer[key]} disabled={busy} required error={error} />)}
        <SelectField name="isActive" label="Доступ до облікового запису" choices={{ true: 'Активний', false: 'Деактивований' }}
          value={String(active)} disabled={busy} error={error} onChange={(event) => setActive(event.target.value === 'true')} />
      </div>
      {changed && <Confirm key={String(active)}><Check required
        label={active ? 'Підтверджую повторну активацію' : 'Підтверджую деактивацію клієнта'} /></Confirm>}
      <button className="button" disabled={busy}>{busy ? 'Зберігаємо…' : 'Зберегти профіль'}</button>
    </form>
  </section>;
}

export default function AdminCustomers() {
  const [params, setParams] = useSearchParams();
  const [revision, setRevision] = useState(0);
  const [saved, setSaved] = useState(false);
  const selected = params.get('customerId');
  const query = { q: params.get('q'), active: params.get('active'), page: params.get('page'), pageSize: 10 };
  const list = useResource('/customers', query, revision);
  const details = useResource(selected ? `/customers/${encodeURIComponent(selected)}` : null, undefined, revision);
  const refresh = () => setRevision((value) => value + 1);
  function href(key, value) {
    const next = new URLSearchParams(params);
    next.set(key, value);
    return `?${next}`;
  }
  return <>
    <PageTitle intro="Знаходьте клієнтів, оновлюйте контакти й відкривайте їхні угоди.">Клієнти</PageTitle>
    <QueryForm keep={['customerId']}>
      <Field label="Пошук за ПІБ, email або телефоном" name="q" type="search" maxLength={160} defaultValue={query.q || ''} />
      <SelectField label="Активність" name="active" all="Усі клієнти" choices={{ true: 'Активні', false: 'Деактивовані' }}
        defaultValue={query.active || ''} />
    </QueryForm>
    <Success>{saved && 'Профіль клієнта збережено.'}</Success>
    <Result resource={list} retry={refresh}>{(data) => <section className="panel stack">
      <div className="inline-heading"><h2>Список клієнтів</h2><span className="muted">Усього: {data.total}</span></div>
      {data.items.length ? <Table label="Клієнти" headers={['ID', 'ПІБ', 'Електронна пошта', 'Телефон', 'Стан']}>
        {data.items.map((customer) => <tr key={customer.id} className={String(customer.id) === selected ? 'selected-row' : undefined}>
          <td>№{customer.id}</td><th scope="row"><Link to={href('customerId', customer.id)}>{customer.fullName}</Link></th>
          <td>{customer.email}</td><td>{customer.phone}</td><td><Activation active={customer.isActive} /></td>
        </tr>)}
      </Table> : <Empty>Клієнтів за цими фільтрами немає.</Empty>}
      <Pager data={data} onPage={(page) => setParams(href('page', page).slice(1))} />
    </section>}</Result>
    {selected && <Result resource={details} retry={refresh}>{(customer) => <CustomerEditor key={`${customer.id}:${revision}`}
      customer={customer} refresh={refresh} onSaved={() => { setSaved(true); refresh(); }} />}</Result>}
  </>;
}
