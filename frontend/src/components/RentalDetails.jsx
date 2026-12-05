import { useEffect, useRef } from 'react';
import { Link } from 'react-router';
import { useResource } from '../api/useResource.js';
import { dateLabel, timeLabel } from '../utils/format.js';
import { Badge, Empty, Facts, Money, Result, Status, conditions, strategies } from './ui.jsx';

const eventLabels = {
  REQUEST: 'Подано заявку', CONFIRM: 'Підтверджено бронювання', CANCEL: 'Скасовано',
  ISSUE: 'Видано автомобіль', RETURN: 'Прийнято автомобіль', SETTLE: 'Проведено розрахунок',
};

export function SettlementFacts({ data }) {
  return <Facts entries={[
    ['Оплачувані дні', data.billableDays], ['Плата за прокат', <Money minor={data.rentalPaymentMinor} />],
    ['Штраф', <Money minor={data.penaltyMinor} />], ['Зарахування застави', <Money minor={data.depositAppliedMinor} />],
    ['Повернення застави', <Money minor={data.depositRefundMinor} />],
    ['Окрема доплата штрафу', <Money minor={data.penaltyCashMinor} />],
    ['Отримано за прокат', <Money minor={data.rentalReceivedMinor} />],
  ]} />;
}

export default function RentalDetails({ detail, path, revision, refresh, admin, children }) {
  const heading = useRef(null);
  const deposit = useResource(`${path}/deposit`, undefined, revision);
  const penalty = useResource(`${path}/penalty`, undefined, revision);
  useEffect(() => {
    const target = heading.current;
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: 'start' });
  }, []);
  return <section className="panel rental-detail stack" aria-labelledby="rental-detail-heading">
    <div className="inline-heading"><h2 id="rental-detail-heading" ref={heading} tabIndex={-1}>Угода №{detail.id} · {detail.car.brand} {detail.car.model}</h2><Status value={detail.status} /></div>
    {admin && <Link to={`/admin/customers?customerId=${detail.customerId}`}>Профіль клієнта №{detail.customerId}</Link>}
    {detail.warnings.map((warning) => <div key={warning.code} className="notice notice-warning" role="status">{warning.message}</div>)}
    <Facts entries={[
      ['Погоджена видача', dateLabel(detail.plannedStartDate)], ['Погоджене повернення', dateLabel(detail.expectedReturnDate)],
      ['Фактична видача', timeLabel(detail.issuedAt)], ['Фактичне повернення', timeLabel(detail.returnedAt)],
      ['Планові дні', detail.plannedDays], ['Тариф', strategies[detail.strategy] || detail.strategy],
      ['Погоджена добова ставка', <Money minor={detail.dailyRateMinor} />],
      ['Планова вартість', <Money minor={detail.plannedRentalMinor} />],
      ['Прострочення, днів', detail.isOverdue ? <Badge tone="warning">{detail.overdueDays}</Badge> : detail.overdueDays],
    ]} />
    {(detail.issueConditionNote || detail.returnCondition) && <Facts entries={[
      ['Стан під час видачі', detail.issueConditionNote || '—'],
      ['Стан під час повернення', conditions[detail.returnCondition] || '—'],
      ['Примітка про повернення', detail.returnConditionNote || '—'],
    ]} />}
    <section className="subsection stack">
      <h3>Застава</h3>
      <Result resource={deposit} retry={refresh}>{(data) => <Facts entries={[
        ['Погоджено', <Money minor={data.expectedMinor} />], ['Отримано', <Money minor={data.receivedMinor} />],
        ['Повернено', <Money minor={data.refundedMinor} />], ['Зараховано', <Money minor={data.appliedMinor} />],
        ['Залишок', <Money minor={data.balanceMinor} />],
      ]} />}</Result>
    </section>
    <section className="subsection stack">
      <h3>Штраф</h3>
      <Result resource={penalty} retry={refresh}>{({ penalty: data }) => data ? <Facts entries={[
        ['Нараховано', <Money minor={data.amountMinor} />], ['Сплачено', <Money minor={data.paidMinor} />],
        ['Залишок', <Money minor={data.balanceMinor} />], ['Опис пошкодження', data.description || '—'],
      ]} /> : <p className="muted">Штраф не нараховано.</p>}</Result>
    </section>
    {detail.settlement && <section className="subsection stack"><h3>Остаточний розрахунок</h3><SettlementFacts data={detail.settlement} /></section>}
    {children}
    <section className="subsection stack">
      <h3>Історія подій</h3>
      {detail.events.length ? <ol className="history">
        {detail.events.map((event) => <li key={event.id}>
          <strong>{eventLabels[event.action] || event.action}</strong>
          <time dateTime={event.recordedAt}>{timeLabel(event.recordedAt)}</time>
          <div className="badges">{event.fromStatus && <><Status value={event.fromStatus} /><span aria-hidden="true">→</span></>}<Status value={event.toStatus} /></div>
          {event.note && <p>{event.note}</p>}
        </li>)}
      </ol> : <Empty>Подій ще немає.</Empty>}
    </section>
  </section>;
}
