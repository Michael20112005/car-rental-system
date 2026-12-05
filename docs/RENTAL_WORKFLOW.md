# Цикл прокату · карта для захисту

Варіант №19 вимагає фіксувати повторні звернення, дати видачі та очікуваного повернення, вносити заставу до видачі, повертати її після належного повернення та нараховувати штраф за пошкодження. Клієнт подає заявку з картки авто, адміністратор веде угоду від підтвердження до розрахунку в панелі. [Варіант №19, с. 13–14](../materials/kursova_DPZSP.pdf#page=13) · [Екрани та сценарій](UI_GUIDE.md)

## Шлях однієї угоди

1. Клієнт отримує `GET /rentals/quote` з ціною, заставою й доступністю на дати. `POST /rentals` ще раз перевіряє доступність і погоджені суми, створює `REQUESTED` та знімок ставки, року і вартості авто. Повторні звернення зберігаються в угодах того самого профілю.
2. Адміністратор підтверджує `REQUESTED`, якщо авто готове й період вільний. `CONFIRMED` резервує період. Власник або адміністратор може скасувати угоду до видачі. Пропущена дата видачі звільняє календарний резерв, а запит лишається в історії.
3. У день видачі адміністратор підтверджує внесок, документує стан і переводить угоду в `ACTIVE`. Наступне бронювання може бути суміжним, а фізична видача чекає фактичного повернення попереднього авто.
4. Під час приймання сервер записує фактичну дату, оцінку й штраф за наявності, потім установлює `RETURNED`. Звичайний знос належить до `GOOD`. Пошкоджене авто переходить у `MAINTENANCE`. Авто в належному стані звільняється для наступної видачі одразу після приймання.
5. Адміністратор підтверджує ненульові платежі та необхідне повернення застави. Сервер проводить суми й завершує угоду в `COMPLETED`. Клієнт бачить свою історію, заставу та штраф. Адміністратор може переглянути всі угоди.

## Strategy · вибір тарифу

Один компонент розраховує пропозицію за одним із двох взаємозамінних алгоритмів. Контекст `PricingService`, контракт `PricingStrategy`, реалізації `StandardPricing` і `LongTermPricing` та результат `Quote` містяться в [domain/pricing.py](../backend/app/domain/pricing.py). Покажіть `PricingService.quote()` і обидва конкретні `quote()`.

```python
strategy: PricingStrategy = LongTermPricing() if days >= 7 else StandardPricing()
return strategy.quote(car, start_date, days)
```

Кожен тариф використовує базову ставку авто, вік і тривалість. Довгостроковий тариф додатково множить вікову ставку на `0,90`, округлення виконується наприкінці. На `/cars/:id` натисніть «6 днів» і «7 днів» для одного авто. Еталон для року 2022 із базою 1 000 грн/доба у 2026 році дає **920 грн/доба за 6 днів** і **828 грн/доба за 7 днів**. Зміна ціни в каталозі впливає на нові запити, а створена угода використовує свій знімок. [Фактичні тарифи демонстрації](ACCEPTANCE_TEST.md#тарифи-та-фінансові-проводки)

## State · поведінка угоди

Команда має різне значення залежно від поточного стану. `Rental` є контекстом і делегує дію `RentalState`. Учасники — `RequestedState`, `ConfirmedState`, `ActiveState`, `ReturnedState`, `ClosedState`. Збережений статус вибирає об’єкт стану після завантаження угоди з БД. [Контекст Rental](../backend/app/domain/models.py), [класи станів](../backend/app/domain/rental_states.py)

```python
def record_return(self, returned_at: datetime, condition: ReturnCondition,
                  condition_note: str | None) -> None:
    self.state.record_return(self, returned_at, condition, condition_note)
```

Покажіть `Rental.record_return()` і `ActiveState.record_return()`, який перевіряє дати, фіксує оцінку та переводить угоду в `RETURNED`. У `/admin/rentals` кнопка «Прийняти повернення» з’являється після видачі. Спроба прямого виклику повернення у `CONFIRMED` дає `409 invalid_transition`. `ClosedState` обслуговує обидва кінцеві стани.

## Facade · одна команда для складеної дії

`RentalFacade` дає контролеру єдину точку входу до ціни, доступності, станів і фінансів. Покажіть `RentalFacade.issue()`, спільний `_execute()` та `HandoverService.issue()`. Фасад відкриває транзакцію, перевіряє актора й повтор, передає роботу підсистемі та додає подію. [RentalFacade](../backend/app/application/rental_facade.py), [HandoverService](../backend/app/application/handover.py)

```python
self.settlement.record_deposit(db, rental, actor_id, now, deposit_received)
rental.issue(now, condition_note)
```

На адмінсторінці достатньо однієї дії «Видати автомобіль» із підтвердженим внеском. Перед видачею `HandoverService` перевіряє доступність, `SettlementService` додає внесок, а `Rental` передає фіксацію видачі об’єктові стану. Під час створення запиту той самий фасад викликає `PricingService`. Так Strategy працює з ціною, State — з поведінкою угоди, Facade — з послідовністю викликів.

## Гроші, транзакція й повтори

`DEPOSIT_RECEIVED` фіксує внесену заставу як зобов’язання. `Penalty` фіксує нарахування при фізичному поверненні. Пізніше `SettlementService` додає `RENTAL_RECEIVED` та потрібні `DEPOSIT_REFUNDED`, `DEPOSIT_APPLIED`, `PENALTY_RECEIVED`. Утримана частина застави погашає штраф як `DEPOSIT_APPLIED`. Для доходу враховуються оплата прокату, зарахування застави в рахунок штрафу і пряма доплата штрафу. [SettlementService](../backend/app/application/settlement.py)

`BEGIN IMMEDIATE` дає одній команді перевірити стан, доступність, ключ повтору й записати результат без втручання іншого записувача. Помилка після змін, наприклад під час вставки події, відкочує також угоду й проводки. Заголовок `Idempotency-Key` має бути UUID. Для того самого користувача, ключа і нормалізованої команди API повертає квитанцію з `rental_events`, навіть якщо угода вже змінила стан. Під іншу команду потрібен новий ключ. Суми беруться з угоди, а підтвердження адміністратора симулюють реальний розрахунок.

## Що показати на прикладах коду

| Принцип | Приклад у реалізації |
| --- | --- |
| GRASP Information Expert | `Rental.billable_days()` використовує власні планові й фактичні дати. |
| GRASP Creator | `RentalFacade._create_request()` має перевіреного клієнта, автомобіль та пропозицію, потрібні для створення `Rental`. |
| GRASP Controller | `api/rentals.py` приймає команду, перевіряє форму й викликає метод фасаду. |
| GRASP Low Coupling | `domain/pricing.py` і `domain/rental_states.py` працюють з Python-об’єктами без HTTP чи SQL. |
| GRASP High Cohesion | `HandoverService` відповідає за фізичну передачу, `SettlementService` — за нараховані й проведені суми. |
| SOLID SRP | Зміна ставки стосується `PricingStrategy`, а зміна форми відповіді — `api/rental_views.py`. |
| SOLID OCP | Контракт стратегії дозволяє підключити ще один алгоритм. Для нього потрібно розширити правило вибору в `PricingService`. |
| SOLID LSP | Дві стратегії приймають однакові аргументи й повертають `Quote` у копійках. Це перевіряє `test_both_strategies_take_same_arguments_and_round_once`. |
| SOLID ISP | `PricingStrategy` містить лише `quote()`. Тарифний клас має тільки контракт розрахунку. |
| SOLID DIP | `create_app()` передає фасаду БД і годинник, а `PricingService` використовує `PricingStrategy`. Для SQLite фасад працює з конкретним `Database`, тому DIP на цьому боці застосовано частково. |
| DRY | `RentalFacade._execute()` обробляє ключі для всіх шести команд, а `calendar_conflict_exists()` працює для каталогу, підтвердження та видачі. |
| KISS | Одна транзакція на команду, один SQLite-файл, цілі копійки й простий облік. |
| YAGNI | Підтвердження платежів надає адміністратор. Для повторів використовується вже наявний журнал подій. |
| Separation of Concerns | API перевіряє запит, фасад координує сценарій, домен визначає формули та стан, SQLAlchemy відповідає за збереження. |

Почніть підготовку з `PricingService.quote()`, `Rental.record_return()` і `RentalFacade.issue()`. Потім перегляньте еталонні тести `test_reference_quotes_a_and_b` та `test_reference_settlements_record_exact_amounts`. [Проєктний план](PROJECT_PLAN.md)

## Factory Method · створення звіту

Factory Method делегує підкласам створення конкретного звіту. Обидва маршрути використовують спільний порядок перевірки доступу, дат і транзакції читання. `Report` — Product, `OccupancyReport` і `FinanceReport` — Concrete Product з власним `build()`. `ReportCreator` — Creator зі спільним `generate()`, а `OccupancyReportCreator` і `FinanceReportCreator` — Concrete Creator із перевизначеним `create_report()`. [Фабричні методи](../backend/app/application/report_creators.py), [продукти звітності](../backend/app/application/reports.py)

Для захисту викличте `GET /reports/occupancy` і `GET /reports/finance` як адміністратор на демобазі. Простежте шлях у [контролері](../backend/app/api/reports.py) до `generate()`, далі до `create_report()` і відповідного `build()`. У зайнятості `build()` обрізає та об’єднує фактичні інтервали. У фінансах `build()` групує проводки і переносить попередній залишок застави. Strategy вибирає алгоритм тарифікації. Factory Method вибирає тип створюваного звіту через підклас Creator.

У звітах **OCP** видно у можливості додати Creator і Product до спільного процесу. **LSP** підтримують обидва продукти з контрактом `Report.build()`. **SRP** розподіляє агрегацію між двома продуктами. **GRASP Controller** видно в двох маршрутах, які передають запит Creator. **DRY** забезпечує один `generate()` для меж і транзакції, а **KISS** — прямі вибірки з SQLite та підрахунки в Python.
