# Доказові матеріали P08

Кадри отримано 6 грудня 2026 року у Microsoft Edge 158.0.4370.61 під час виконання сценаріїв з окремою SQLite-базою. Код інтерфейсу відповідає коміту `9a5cee7786fd2333eb9a7d44a322e3e644d4e3f5`. Захоплення сторінок виконано через Playwright при 1366 × 900. Для форм входу й реєстрації кадровано порожні краї. Вивід SQLite отримано з реальних запитів у режимі читання і відкрито в Edge. [Межі Computer Use та результати D1–D6](../ACCEPTANCE_TEST.md)

Посилання на вимоги використовують ідентифікатори матриці §2 проєктного плану. М — методичка варіанта №19, с. 13–14, а §3 п. 8 визначає вимогу до доказів. [Матриця вимог](../PROJECT_PLAN.md#2-матриця-трасування-вимог)

| PNG | Рекомендований підпис рисунка | Що видно | Вимога | Сценарій | Маршрут | GoF |
| --- | --- | --- | --- | --- | --- | --- |
| [01_home.png](screenshots/01_home.png) | Головна сторінка пункту прокату | Перехід до каталогу й входу | G06 | D1 | `/` | — |
| [02_catalog.png](screenshots/02_catalog.png) | Каталог автомобілів та фільтри доступності | Марка, модель, рік, тип, ставка та фізична зайнятість | F01–F03 | D2 | `/cars` | — |
| [03_registration.png](screenshots/03_registration.png) | Форма реєстрації клієнта | ПІБ, адреса, телефон, email та вимоги до пароля | F04 | D1 | `/register` | — |
| [04_login.png](screenshots/04_login.png) | Вхід до системи прокату | Початкова форма автентифікації | G06, G07 | D1 | `/login` | — |
| [05_standard_pricing.png](screenshots/05_standard_pricing.png) | Стандартний тариф на шість днів | Пропозиція Hyundai Tucson зі ставкою, вартістю й заставою | F10, F12 | D2 | `/cars/4` | Strategy |
| [06_long_term_pricing.png](screenshots/06_long_term_pricing.png) | Довгостроковий тариф на сім днів | Той самий автомобіль з іншим тарифом | F10, F12 | D2 | `/cars/4` | Strategy |
| [07_customer_account.png](screenshots/07_customer_account.png) | Історія завершеної угоди в кабінеті клієнта | Події №12, розрахунок і повне повернення застави | F05, F06, F11 | D4 | `/account?rentalId=12` | State |
| [08_rental_requested.png](screenshots/08_rental_requested.png) | Запит на прокат у черзі адміністратора | Обидві заявки клієнта, деталі №11 та дозволені дії | F05, F06, F08 | D3 | `/admin/rentals?status=REQUESTED&carId=4&rentalId=11` | State |
| [09_rental_confirmed.png](screenshots/09_rental_confirmed.png) | Підтверджене бронювання | Стан CONFIRMED та доступна видача №12 | F06–F08 | D3, D4 | `/admin/rentals?rentalId=12` | State |
| [10_rental_issue.png](screenshots/10_rental_issue.png) | Оформлення видачі й підтвердження застави | Опис огляду та сума отриманої застави | F07, F10 | D4 | `/admin/rentals?rentalId=12` | Facade |
| [11_rental_active.png](screenshots/11_rental_active.png) | Активний прокат та внесена застава | Фактична видача, залишок застави і команда повернення | F07, F10 | D4 | `/admin/rentals?rentalId=12` | State |
| [12_rental_return.png](screenshots/12_rental_return.png) | Форма повернення з оцінкою пошкодження | Обрана категорія та пояснення для №13 | F09, F13 | D5 | `/admin/rentals?rentalId=13` | Facade |
| [13_rental_penalty.png](screenshots/13_rental_penalty.png) | Нарахований штраф за стан автомобіля | 38 400,00 ₴ і розподіл на зарахування та доплату | F13 | D5 | `/admin/rentals?rentalId=13` | Facade |
| [14_rental_settlement.png](screenshots/14_rental_settlement.png) | Остаточний розрахунок зі штрафом | Підтвердження прокату й окремої доплати | F10, F13, F15 | D5 | `/admin/rentals?rentalId=13` | Facade |
| [15_rental_completed.png](screenshots/15_rental_completed.png) | Завершена угода після розрахунку | Стан COMPLETED, сплачений штраф і нульові залишки | F06, F09, F13 | D5 | `/admin/rentals?rentalId=13` | State |
| [16_admin_cars.png](screenshots/16_admin_cars.png) | Редагування автомобіля в автопарку | Закупівельна вартість, добова ставка і стан Mazda 2 | F01–F03, G07 | D6 | `/admin/cars` з вибраним авто | — |
| [17_admin_customers.png](screenshots/17_admin_customers.png) | Пошук клієнта та редагування профілю | Вигадані контакти, статус і перехід до угод | F04, F05, G07 | D6 | `/admin/customers` з фільтром і вибраним клієнтом | — |
| [18_occupancy_report.png](screenshots/18_occupancy_report.png) | Звіт зайнятості автопарку | Підсумок, години, смуги, фізичні та операційні стани, «Немає даних» | F14 | D6 | `/admin/reports` | Factory Method |
| [19_finance_report.png](screenshots/19_finance_report.png) | Звіт про дохід і рух застав | Всі підсумкові суми й видимі колонки розбивки за авто | F15 | D6 | `/admin/reports?tab=finance` | Factory Method |
| [20_database.png](screenshots/20_database.png) | Перевірка SQLite і проводок двох угод | Результати PRAGMA, сім проводок і рядок штрафу з реальної БД | F10, F11, F13, F15, G05, G11 | D4–D6 | Вивід запитів SQLite | Facade |
