import { useState } from 'react';
import { Check, Confirm, Field, SelectField, conditions } from '../components/ui.jsx';
import { money } from '../utils/format.js';
import RentalsPage from './RentalsPage.jsx';

function ConfirmBooking() {
  return <Confirm><Check required label="Підтверджую бронювання автомобіля на погоджені дати" /></Confirm>;
}

function IssueCar({ detail, error }) {
  return <>
    <Field label="Опис стану авто під час видачі" name="conditionNote" as="textarea" required maxLength={500} rows={3} error={error} />
    <Confirm><Check name="depositReceived" label={`Отримано заставу ${money(detail.depositDueMinor)}`} required error={error} /></Confirm>
  </>;
}

function ReturnCar({ error }) {
  const [condition, setCondition] = useState('GOOD');
  return <>
    <SelectField label="Стан авто під час повернення" name="condition" choices={conditions}
      value={condition} onChange={(event) => setCondition(event.target.value)} error={error} />
    <Field name="conditionNote" label={condition === 'GOOD' ? 'Примітка про повернення' : 'Опис пошкодження'}
      as="textarea" rows={3} maxLength={500} required={condition !== 'GOOD'} error={error} />
  </>;
}

const payments = [
  ['rentalPaymentReceived', 'rentalPaymentMinor', 'Отримано плату за прокат'],
  ['depositRefunded', 'depositRefundMinor', 'Повернено заставу'],
  ['penaltyPaymentReceived', 'penaltyCashMinor', 'Отримано окрему доплату штрафу'],
];

function SettleRental({ detail, error }) {
  return <Confirm>{payments.filter(([, amount]) => detail.settlement?.[amount] > 0).map(([name, amount, label]) =>
    <Check key={name} name={name} label={`${label} · ${money(detail.settlement[amount])}`} required error={error} />
  )}</Confirm>;
}

const forms = {
  confirm: { Fields: ConfirmBooking, payload: () => ({}) },
  issue: { Fields: IssueCar, payload: (values) => ({
    conditionNote: values.get('conditionNote').trim(), depositReceived: values.has('depositReceived'),
  }) },
  return: { Fields: ReturnCar, payload: (values) => ({
    condition: values.get('condition'), conditionNote: values.get('conditionNote').trim() || null,
  }) },
  settle: { Fields: SettleRental, payload: (values, detail) => Object.fromEntries(
    payments.map(([field, amount]) => [field, detail.settlement?.[amount] > 0 && values.has(field)]),
  ) },
};

export default function AdminRentals() {
  return <RentalsPage admin extraForms={forms} />;
}
