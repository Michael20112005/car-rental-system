import { useId } from 'react';
import { Link, useSearchParams } from 'react-router';
import { money } from '../utils/format.js';

export const rentalStatuses = {
  REQUESTED: 'Очікує підтвердження', CONFIRMED: 'Заброньовано', ACTIVE: 'У прокаті',
  RETURNED: 'Повернено', COMPLETED: 'Завершено', CANCELLED: 'Скасовано',
};
export const fleetStatuses = {
  READY: 'Готовий до прокату', MAINTENANCE: 'На обслуговуванні', ARCHIVED: 'Архівний',
};
const tone = {
  REQUESTED: 'warning', CONFIRMED: 'info', ACTIVE: 'info', RETURNED: 'warning', COMPLETED: 'success',
  CANCELLED: 'neutral', READY: 'success', MAINTENANCE: 'warning', ARCHIVED: 'neutral',
};
export const conditions = { GOOD: 'Справний', MINOR_DAMAGE: 'Незначне пошкодження', MAJOR_DAMAGE: 'Суттєве пошкодження' };
export const strategies = { STANDARD: 'Стандартний', LONG_TERM: 'Довгостроковий' };

export function Status({ value }) {
  return <Badge tone={tone[value]}>{rentalStatuses[value] || fleetStatuses[value] || value || '—'}</Badge>;
}
export function Badge({ tone = 'neutral', children }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
export function Money({ minor }) {
  return <span className="money">{money(minor)}</span>;
}
export function Loading({ children = 'Завантажуємо дані…' }) {
  return <div className="notice" role="status">{children}</div>;
}
export function Alert({ error, retry, children }) {
  return <div className="notice notice-error" role="alert">
    <div>{error?.message || children}</div>
    {error?.status === 401 && <Link to="/login">Увійти знову</Link>}
    {error?.code === 'csrf_failed' && <div>Перевірте сесію та повторіть дію.</div>}
    {retry && <button type="button" className="button secondary small" onClick={retry}>
      {error?.status === 409 ? 'Оновити дані' : 'Повторити завантаження'}
    </button>}
  </div>;
}
export function Result({ resource, retry, children }) {
  if (resource.loading) return <Loading />;
  if (resource.error) return <Alert error={resource.error} retry={retry} />;
  return resource.data ? children(resource.data) : null;
}
export function Empty({ children }) {
  return <div className="notice">{children}</div>;
}
export function Success({ children }) {
  return children ? <div className="notice notice-success" role="status">{children}</div> : null;
}
export function PageTitle({ children, intro, action }) {
  return <div className="page-title"><div><h1>{children}</h1>{intro && <p>{intro}</p>}</div>{action}</div>;
}
export function Field({ label, name, error, hint, as: Control = 'input', children, ...props }) {
  const fieldError = typeof error === 'string' ? error : error?.fields?.[name];
  const description = fieldError || hint;
  const id = useId();
  return <div className="field">
    <label htmlFor={id}>{label}</label>
    <Control id={id} name={name} aria-invalid={fieldError ? 'true' : undefined}
      aria-describedby={description ? `${id}-description` : undefined} {...props}>{children}</Control>
    {description && <small id={`${id}-description`} className={fieldError ? 'field-error' : ''}>{description}</small>}
  </div>;
}
export function SelectField({ choices, all, ...props }) {
  return <Field as="select" {...props}>
    {all && <option value="">{all}</option>}
    {Object.entries(choices).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
  </Field>;
}
export function Check({ label, name, error, ...props }) {
  const description = error?.fields?.[name];
  return <label className="check">
    <input type="checkbox" name={name} {...props} />
    <span>{label}{description && <small className="field-error">{description}</small>}</span>
  </label>;
}
export function Confirm({ children }) {
  return <fieldset className="confirmation"><legend>Підтвердження</legend>{children}</fieldset>;
}
export function Pager({ data, onPage }) {
  const pages = Math.max(1, Math.ceil(data.total / data.pageSize));
  if (pages === 1 && data.page === 1) return null;
  return <nav className="pager" aria-label="Пагінація">
    <button type="button" className="button secondary small" disabled={data.page <= 1}
      onClick={() => onPage(data.page - 1)}>Назад</button>
    <span>Сторінка {data.page} / {pages}</span>
    <button type="button" className="button secondary small" disabled={data.page >= pages}
      onClick={() => onPage(data.page + 1)}>Далі</button>
  </nav>;
}
export function QueryForm({ children, defaults = {}, keep = [] }) {
  const [params, setParams] = useSearchParams();
  const formKey = [...params].filter(([key]) => key !== 'page' && !keep.includes(key)).toString();
  function apply(event) {
    event.preventDefault();
    const next = Object.fromEntries(keep.filter((key) => params.has(key)).map((key) => [key, params.get(key)]));
    for (const [key, value] of new FormData(event.currentTarget)) {
      if (value.trim()) next[key] = value.trim();
    }
    setParams(next);
  }
  return <form className="panel filters" key={formKey} onSubmit={apply}>
    <div className="filter-fields">{children}</div>
    <div className="actions">
      <button className="button" type="submit">Застосувати</button>
      <button className="button secondary" type="button" onClick={(event) => {
        event.currentTarget.form.reset();
        setParams(defaults);
      }}>Скинути</button>
    </div>
  </form>;
}
export function Table({ headers, children, label }) {
  return <div className="table-scroll" tabIndex={0} role="region" aria-label={label}>
    <table><thead><tr>{headers.map((heading) => <th key={heading} scope="col">{heading}</th>)}</tr></thead>
      <tbody>{children}</tbody>
    </table>
  </div>;
}
export function Facts({ entries }) {
  return <dl className="facts">{entries.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>;
}
