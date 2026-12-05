# P09 — Остаточний аудит архітектури та коду

## 1. Загальний стан

**PASS для програмної частини варіанта №19.** Аудит 6 грудня 2026 року виконано від коміту `efdefcc0ecb9e25d5680da4bcf14f659e0e7eb86`. Перед роботою `main` збігався з віддаленою гілкою і містив 13 комітів. Підтверджено 10 екранів React, 25 операцій REST включно з health, 7 таблиць SQLite, 4 GoF-патерни, 153 тести pytest, 15 тестів Vitest, 6 сценаріїв P08 і 20 доказових PNG. P09 оновлює документацію. [Маршрути React](../frontend/src/App.jsx#L15) · [Приймання P08](ACCEPTANCE_TEST.md) · [Доказові матеріали](evidence/INDEX.md)

Джерела вимог — методичка §1, варіант №19 на с. 13–14, §3 та додатки А і В, локальний DOCX-шаблон і рішення P01. Додаток А показує орієнтовну популярність GoF. Додаток В демонструє кольорове позначення ролей у діаграмі. Шаблон визначає структуру записки та стиль «Рисунок» для скриншотів і підписів. [Матриця P01](PROJECT_PLAN.md#2-матриця-трасування-вимог) · [Опис локальних джерел і шаблону](PROJECT_PLAN.md#1-аналіз-методички-та-шаблону)

## 2. Матриця виконання вимог

REST-шляхи подано відносно `/api/v1`. **М** — методичка, **П** — уточнення проєкту. Докази D1–D6 належать P08. Статус **NOT APPLICABLE** у рядках майбутніх артефактів стосується меж P09.

| ID, джерело | Вимога | Реалізація | REST, екран | Доказ | Статус |
| --- | --- | --- | --- | --- | --- |
| F01 · М | Облік автопарку | [`fleet.list_cars`, `create_car`, `update_car`](../backend/app/application/fleet.py#L17) | `GET/POST /cars`, `PATCH /cars/{id}`, `/admin/cars` | [D6, створення й архів](ACCEPTANCE_TEST.md#сценарії-d1d6) | PASS |
| F02 · М, П | Марка, модель, тип, рік і вартість | [`Car`](../backend/app/domain/models.py#L80) | `GET /cars`, `/cars`, `/admin/cars` | [Каталог](evidence/screenshots/02_catalog.png) · [Форма авто](evidence/screenshots/16_admin_cars.png) | PASS |
| F03 · М, П | Закупівельна вартість та окрема добова ставка | [`CAR_FIELDS`](../backend/app/api/cars.py#L20) · [`car_json`](../backend/app/api/cars.py#L42) | `GET/PATCH /cars/{id}`, `/admin/cars` | [Ціна та ставка](evidence/screenshots/16_admin_cars.png) | PASS |
| F04 · М | Реєстрація з ПІБ, адресою й телефоном | [`register_customer`](../backend/app/application/auth.py#L21) · [`Customer`](../backend/app/domain/models.py#L71) | `POST /auth/register`, `/register` | [D1, реєстрація і відмови](ACCEPTANCE_TEST.md#сценарії-d1d6) | PASS |
| F05 · М | Повторні звернення клієнта | [`list_rentals`](../backend/app/application/rental_queries.py#L30) | `POST/GET /rentals`, `/account` | [Дві заявки клієнта](evidence/screenshots/08_rental_requested.png) | PASS |
| F06 · М, П | Фіксація запитів та історії переходів | [`RentalFacade._execute`](../backend/app/application/rental_facade.py#L76) · [`RentalEvent`](../backend/app/domain/models.py#L158) | `GET /rentals/{id}`, `/account`, `/admin/rentals` | [Історія угоди](evidence/screenshots/07_customer_account.png) | PASS |
| F07 · М | Дата фактичної видачі | [`ConfirmedState.issue`](../backend/app/domain/rental_states.py#L51) | `POST /rentals/{id}/issue`, `/admin/rentals` | [Активна угода](evidence/screenshots/11_rental_active.png) | PASS |
| F08 · М | Очікувана дата повернення | [`Rental.expected_return_date`](../backend/app/domain/models.py#L95) | `POST /rentals`, `GET /rentals/{id}`, `/cars/:id`, `/account` | [Погоджені дати](evidence/screenshots/09_rental_confirmed.png) | PASS |
| F09 · М, П | Фактичне повернення | [`ActiveState.record_return`](../backend/app/domain/rental_states.py#L67) | `POST /rentals/{id}/return`, `/admin/rentals` | [Завершена угода](evidence/screenshots/15_rental_completed.png) | PASS |
| F10 · М | Застава перед видачею | [`HandoverService.issue`](../backend/app/application/handover.py#L42) · [`SettlementService.record_deposit`](../backend/app/application/settlement.py#L31) | `POST /rentals/{id}/issue`, `/admin/rentals` | [Форма видачі](evidence/screenshots/10_rental_issue.png) | PASS |
| F11 · М | Повне повернення застави за належного стану | [`SettlementService.settle`](../backend/app/application/settlement.py#L46) | `POST /rentals/{id}/settle`, `GET /rentals/{id}/deposit`, `/admin/rentals`, `/account` | [Проводки угоди №12](evidence/screenshots/20_database.png) | PASS |
| F12 · М | Тариф за авто, роком і тривалістю | [`PricingService.quote`](../backend/app/domain/pricing.py#L48) | `GET /rentals/quote`, `/cars/:id` | [6 днів](evidence/screenshots/05_standard_pricing.png) · [7 днів](evidence/screenshots/06_long_term_pricing.png) | PASS |
| F13 · М | Штраф за пошкодження | [`PenaltyPolicy.assess`](../backend/app/domain/penalties.py#L8) · [`HandoverService.record_return`](../backend/app/application/handover.py#L50) | `POST /rentals/{id}/return`, `GET /rentals/{id}/penalty`, `/admin/rentals` | [Штраф і покриття](evidence/screenshots/13_rental_penalty.png) | PASS |
| F14 · М | Звіт зайнятості | [`OccupancyReport.build`](../backend/app/application/reports.py#L57) | `GET /reports/occupancy`, `/admin/reports` | [Години й відсотки](evidence/screenshots/18_occupancy_report.png) | PASS |
| F15 · М | Фінансовий звіт | [`FinanceReport.build`](../backend/app/application/reports.py#L102) | `GET /reports/finance`, `/admin/reports` | [Підсумки і розбивка](evidence/screenshots/19_finance_report.png) · §14 | PASS |
| G01 · М | Аналіз предметної області та Use Case | [Ролі й чернетка Use Case](PROJECT_PLAN.md#14-попередні-uml-діаграми) | Гість, клієнт і адміністратор | D1–D6, остаточна діаграма P10 | PASS |
| G02 · М | Архітектура, діаграма класів та ролі GoF | §3, §5 і §15 цього аудиту | Операції прокату і звітів | Код та інвентар підтверджують архітектуру. Фінальна UML належить P10. | PASS |
| G03 · М | GoF та їх взаємодія | Чотири наскрізні шляхи у §5 | `GET /rentals/quote`, `POST /rentals/{id}/issue`, обидва звіти | D2, D4–D6 | PASS |
| G04 · М, рекомендація | Архітектурні принципи | §3, §6–8 | Наскрізний сценарій видачі | Реальні приклади та межі SOLID | PASS |
| G05 · М | Постійне збереження | [`schema.py`](../backend/app/persistence/schema.py) · [`Database`](../backend/app/persistence/transactions.py#L13) | Операції створення й читання сутностей | [Мапінг після відкриття БД](../backend/tests/test_database.py#L115) · PRAGMA | PASS |
| G06 · М | REST і користувацький UI | [`api`](../backend/app/api/__init__.py#L14) · [`App`](../frontend/src/App.jsx#L15) | 25 операцій, 10 екранів | [D1–D6](ACCEPTANCE_TEST.md) | PASS |
| G07 · М, рекомендація та П | Клієнтська й адміністративна частини | [`RequireRole`](../frontend/src/app/session.jsx#L76) · [серверні перевірки](../backend/app/api/security.py#L58) | `/account`, усі `/admin/*` | D1, D6 | PASS |
| G08 · М | Стек, GitHub, історія та запуск | [README](../README.md) · [Lock-файл](../frontend/package-lock.json) | `GET /health`, `/` | 13 початкових комітів, повторний запуск P09 | PASS |
| G09 · М, П | Титул, завдання, розділи, джерела й підсумкова записка | [План записки](PROJECT_PLAN.md#17-попередній-зміст-пояснювальної-записки) | — | Записка належить P11. | NOT APPLICABLE |
| G10 · М, рекомендація та П | Додаткові ER і Sequence | Чернетки P01 та інвентар §15 | Видача `POST /rentals/{id}/issue` | Фінальні схеми належать P10. | NOT APPLICABLE |
| G11 · М, П | Пояснення коду, UI, БД і тести | [Карта коду](RENTAL_WORKFLOW.md) · [Індекс PNG](evidence/INDEX.md) | Сторінки й операції у D1–D6 | 20 кадрів, протокол і результати §14 | PASS |

Звернення у F05–F06 — це подана заявка та її подальші події, пов’язані з `Customer`. Перегляди каталогу, відвідування сайту й фізичні візити без заявки перебувають поза цим обліком. Обов’язкова реєстрація стосується створення заявки. Публічний каталог і попередня ціна доступні гостю. [Перевірка повторних звернень і власника](../backend/tests/test_rental_api.py#L126)

## 3. Архітектура

На логічному рівні є три частини. React — клієнт, монолітний Flask — сервер застосунку, SQLite — сховище. Всередині Flask виділено HTTP-адаптери, прикладні сценарії, доменні правила та збереження. Vite проксіює `/api` на Flask під час розробки. [Vite](../frontend/vite.config.js) · [Збирання застосунку](../backend/app/__init__.py#L10)

| Частина | Відповідальність, залежності та межі |
| --- | --- |
| React | Маршрути, форми, сесія, показ відповідей. `RentalCommands` використовує `availableActions`, `AdminReports` читає `totals`, ціни надходять із quote. Гроші форматуються в `format.js`, форма передає підтвердження. [Команди](../frontend/src/components/RentalCommands.jsx#L18) · [Звіти](../frontend/src/routes/AdminReports.jsx#L53) · [Формат](../frontend/src/utils/format.js) |
| Flask API | Blueprints, сесія, CSRF, перевірка входу, нормалізація параметрів, серіалізація та HTTP-помилки. REST-обробник передає типізовані значення фасаду. [Blueprint](../backend/app/api/__init__.py#L14) · [Валідація](../backend/app/api/validation.py#L9) |
| Application | Фасад і сервіси оркеструють стан, платежі, облік і звіти. Каталог і клієнти використовують функції та SQLAlchemy `Session`. Звітні продукти звертаються до функцій `report_queries`. Залежність від конкретного `Database` і `Session` видима. [Фасад](../backend/app/application/rental_facade.py#L42) · [Запити звітів](../backend/app/persistence/report_queries.py#L12) |
| Domain | Єдині dataclass-сутності, стани, тарифи, штраф і арифметика копійок. Правила між кількома записами перевіряє прикладний шар за транзакційним знімком. Локальний імпорт `STATES` у `Rental.state` відкладає взаємне посилання модулів до виклику. [Моделі](../backend/app/domain/models.py#L95) · [Стан](../backend/app/domain/rental_states.py#L10) |
| Persistence та SQLite | Імперативний мапінг прив’язує ті самі доменні об’єкти до таблиць. `Database.transaction` керує транзакціями, SQLite тримає FK, CHECK та унікальність. Робочі REST-сценарії використовують цей самий мапінг. [Мапінги](../backend/app/persistence/mappings.py#L7) · [Транзакції](../backend/app/persistence/transactions.py#L32) |

**Шлях команди видачі.** `IssueCar` показує суму застави й збирає опис стану та `depositReceived`. `RentalCommands.submit` → `SessionProvider.runCommand` → `request` надсилають `POST /rentals/{id}/issue` з CSRF та UUID. Flask перевіряє роль, поля і хеш нормалізованої команди. `RentalFacade.issue` передає її в `_execute`, який у `BEGIN IMMEDIATE` повторно перевіряє права, знаходить угоду, шукає квитанцію і перевіряє стан. `HandoverService.issue` перевіряє резерв та фізичну наявність, `SettlementService.record_deposit` додає внесок, `Rental.issue` через `ConfirmedState.issue` установлює час і `ACTIVE`. Фасад записує подію, після чого транзакція фіксує все разом. UI перечитує деталі. [Форма](../frontend/src/routes/AdminRentals.jsx#L10) · [Клієнт](../frontend/src/app/session.jsx#L60) · [REST](../backend/app/api/rentals.py#L147) · [Фасад](../backend/app/application/rental_facade.py#L76) · [Передавання](../backend/app/application/handover.py#L42)

Імпорти шарів відповідають цьому поділу. Прикладний шар має свідомий зв’язок із SQLAlchemy. У React `useResource` просить контекст відновити сесію після 401. Спільні поля, пагінація, деталі угоди й команди перевикористовуються в ролях. Статична перевірка 39 модулів Python і 20 модулів React/JS не виявила циклів імпорту верхнього рівня. [Спільні компоненти](../frontend/src/components/ui.jsx) · [Читання ресурсів](../frontend/src/api/useResource.js)

## 4. Приклади ООП

| Поняття | Код і пояснення |
| --- | --- |
| Інкапсуляція | `Rental.issue` і `record_return` дають сценарію спосіб змінити угоду через правила стану. Конкретний стан перевіряє час і заповнює узгоджений набір полів. Атрибути Python доступні для ORM, тож інваріанти захищає шлях операції в застосунку. [Rental](../backend/app/domain/models.py#L147) · [ConfirmedState](../backend/app/domain/rental_states.py#L51) |
| Абстракція | `PricingStrategy.quote` описує розрахунок через `Car`, дату й дні та повертає `Quote`. Розрахункові кроки залишаються в реалізації. [Контракт](../backend/app/domain/pricing.py#L21) |
| Наслідування | `OccupancyReportCreator` і `FinanceReportCreator` використовують спільний `ReportCreator.generate` й перевизначають `create_report`. [Creator і підкласи](../backend/app/application/report_creators.py#L15) |
| Поліморфізм | Виклик `strategy.quote(...)` у `PricingService.quote` запускає один із двох алгоритмів з однаковою формою результату. [Вибір стратегії](../backend/app/domain/pricing.py#L47) |
| Композиція | `RentalFacade.__init__` створює `PricingService`, `SettlementService` і `HandoverService`. Handover використовує вже створений Settlement і отримує `PenaltyPolicy`. [Конструктор](../backend/app/application/rental_facade.py#L42) |

## 5. GoF-патерни

**Strategy · поведінковий · PASS.** Змінює алгоритм оцінки за тривалістю. `PricingService.quote` перевіряє 1–90 днів, обирає `StandardPricing` чи `LongTermPricing` від 7 днів і делегує `PricingStrategy.quote`. Обидва отримують ті самі валідні аргументи і повертають `Quote` в копійках. REST quote й підрахунок при `_create_request` використовують цей самий сервіс. Окремі тіла алгоритмів спрощують перевірку вікового та довгострокового множників. Правило вибору нового тарифу змінюватиметься в контексті. Для захисту натиснути «6 днів» і «7 днів» на тій самій картці. [Контракт і DTO](../backend/app/domain/pricing.py#L13) · [Реалізації](../backend/app/domain/pricing.py#L35) · [Вибір](../backend/app/domain/pricing.py#L47) · [Створення заявки](../backend/app/application/rental_facade.py#L114) · [Взаємозамінність у тесті](../backend/tests/test_rental_domain.py#L37)

**State · поведінковий · PASS.** `Rental` як Context делегує дозволи й поведінку `RentalState`. `RequestedState` дозволяє підтвердження й скасування, `ConfirmedState` — видачу й скасування, `ActiveState` — повернення, `ReturnedState` — розрахунок, `ClosedState` обслуговує COMPLETED та CANCELLED. `RentalStatus` позначає код у БД. `Rental.state` за цим кодом вибирає об’єкт, який виконує дію або відхиляє її. Права й календарні передумови залишаються в application. Перевага — локальні правила переходів і зрозумілі тести. Додавання стану охоплює клас, код, таблицю `STATES` і узгоджені обмеження. Для захисту пройти видачу й повернення, подивитися зміну дозволених дій та історію. [Context](../backend/app/domain/models.py#L117) · [Стани](../backend/app/domain/rental_states.py#L10) · [Конкретні класи](../backend/app/domain/rental_states.py#L38) · [Відновлення зі SQLite](../backend/tests/test_rental_domain.py#L88) · [Активна угода](evidence/screenshots/11_rental_active.png)

**Facade · структурний · PASS.** `RentalFacade` дає API методи `quote`, `request`, `confirm`, `cancel`, `issue`, `record_return`, `settle`. Шість команд проходять через `_execute`, де сконцентровано доступ, дедуплікацію, транзакцію й подію. `PricingService` рахує ціну, `availability.py` і `pickup_problem` перевіряють можливість видачі, `HandoverService` координує фізичну передачу, `PenaltyPolicy` оцінює пошкодження, `SettlementService` проводить кошти, об’єкти State змінюють статус. Один HTTP-виклик покриває складену атомарну дію. Нові команди потребують адаптації диспетчера; залежності фасаду конкретні. Для захисту показати кнопку видачі, а після неї часову позначку, внесок і подію. [Методи](../backend/app/application/rental_facade.py#L42) · [Транзакція](../backend/app/application/rental_facade.py#L76) · [Делегування](../backend/app/application/rental_facade.py#L134) · [Відкат](../backend/tests/test_rental_workflow.py#L108) · [Форма видачі](evidence/screenshots/10_rental_issue.png)

**Factory Method · породжувальний · PASS.** `ReportCreator.generate` однаково виконує авторизацію, фіксацію `asOf` і вибір даних, потім викликає `self.create_report().build(...)` через контракт `Report`. `OccupancyReportCreator.create_report` створює `OccupancyReport`, `FinanceReportCreator.create_report` — `FinanceReport`. Два HTTP-маршрути отримують свої Creator із `create_app`. Проста фабрика централізувала б вибір продукту у функції за його типом. Тут політика створення розміщена в поліморфному методі підкласів. Перевага — спільний процес читання й різні агрегації. Для нового виду потрібні Product, Creator і підключення маршруту. Для захисту перемкнути дві вкладки звітів з однаковими датами. [Creator і методи](../backend/app/application/report_creators.py#L15) · [Product](../backend/app/application/reports.py#L29) · [Зайнятість](../backend/app/application/reports.py#L56) · [Фінанси](../backend/app/application/reports.py#L101) · [REST](../backend/app/api/reports.py#L14) · [Використання продукту в тесті](../backend/tests/test_reports.py#L44)

## 6. GRASP

| Принцип | Визначення | Реальний фрагмент і обґрунтування |
| --- | --- | --- |
| Information Expert | Доручити дію об’єкту, який має потрібні дані. | `Rental.billable_days` використовує `self.planned_days`, `issued_at`, `returned_at` і повертає `max(...)`. Дати угоди вже належать Rental. [Код](../backend/app/domain/models.py#L130) |
| Creator | Створення доручити тому, хто має дані ініціалізації або координує життєвий цикл. | `RentalFacade._create_request` готує підтвердженого клієнта, авто й погоджену пропозицію, потім `Rental(...)` і `db.add(rental)`. [Код](../backend/app/application/rental_facade.py#L114) |
| Controller | Прийняти системну подію й делегувати сценарій. | Flask-функція `issue` читає дозволені поля й передає `invoke(facade().issue, ...)`. [Код](../backend/app/api/rentals.py#L147) |
| Low Coupling | Зменшити кількість залежностей між відповідальностями. | `return strategy.quote(car, start_date, days)` працює з доменними типами. UI залежить від JSON-контракту, ORM окремо мапує домен. [Домен](../backend/app/domain/pricing.py#L48) · [Мапінг](../backend/app/persistence/mappings.py#L7) |
| High Cohesion | Тримати в компоненті тісно пов’язані операції. | `HandoverService` обробляє фізичну передачу; його `record_deposit(...)` переходить у сервіс грошових проводок. [Handover](../backend/app/application/handover.py#L37) · [Settlement](../backend/app/application/settlement.py#L30) |

## 7. SOLID

| Принцип | Визначення і приклад | Межа |
| --- | --- | --- |
| S · SRP | Компонент має одну причину змінитися. `SettlementService` відповідає за фінансові проводки, `settlement_json` формує REST-подання. [Сервіс](../backend/app/application/settlement.py#L30) · [JSON](../backend/app/api/rental_views.py#L65) | **PASS на рівні модулів.** `_execute` має кілька кроків однієї транзакційної відповідальності. |
| O · OCP | Нову поведінку переважно додають розширенням. Інший Product/Creator може використовувати наявний `generate`. [Creator](../backend/app/application/report_creators.py#L20) | **PARTIAL.** Нову стратегію треба під’єднати в політику `PricingService.quote`. Новий звіт потребує реєстрації маршруту. |
| L · LSP | Заміна реалізації зберігає обіцяні передумови й форму результату. Обидві стратегії прийняли однакові `Car/date/days`, повернули `Quote` з перевіреними ставкою, плановою сумою і заставою. [Тест](../backend/tests/test_rental_domain.py#L37) | **PASS для перевіреного контракту.** Тарифи дають різні значення за визначеними правилами. Для State відмова належить спільному контракту недоступної операції. |
| I · ISP | Клієнт залежить від потрібної операції. `PricingStrategy` має `quote`, `Report` — `build`. [PricingStrategy](../backend/app/domain/pricing.py#L21) · [Report](../backend/app/application/reports.py#L29) | **PARTIAL.** Спільний інтерфейс State містить усі п’ять переходів, частина реалізацій успадковує відмови. Контракт звіту також містить SQLAlchemy `Session`. |
| D · DIP | Високорівнева політика спирається на потрібні їй контракти. Сервіс ціни звертається до `PricingStrategy`, Creator — до `Report`, годинник передається як `Callable`. [Ціна](../backend/app/domain/pricing.py#L47) · [Creator](../backend/app/application/report_creators.py#L15) | **PARTIAL.** `create_app` ін’єктує конкретний `Database`. Прикладні сервіси та звіти працюють з SQLAlchemy напряму. Ін’єкція конкретної залежності спрощує збирання і тестування. |

## 8. DRY, KISS, YAGNI та SoC

| Принцип | Фактичний приклад |
| --- | --- |
| DRY | `calendar_conflict_exists` застосовується в каталозі й перед підтвердженням та видачею. Загальна валідація в `payload/query`. [Календар](../backend/app/application/availability.py#L37) · [REST](../backend/app/api/validation.py#L9) |
| KISS | Один пункт, один SQLite-файл, цілі копійки, календарні дні, явні кнопки й один транзакційний шлях. [Транзакції](../backend/app/persistence/transactions.py#L32) · [Оплачувані дні](../backend/app/domain/models.py#L130) |
| YAGNI | Журнал `rental_events` уже обліковує історію й квитанції повтору. Платіжні факти вводить оператор у межах однієї дії. [Подія](../backend/app/application/rental_facade.py#L105) · [Форма розрахунку](../frontend/src/routes/AdminRentals.jsx#L26) |
| SoC | Сервер обчислює підсумок, API формує JSON, UI відображає суму, форматер додає гривні. [Агрегат](../backend/app/application/reports.py#L86) · [REST](../backend/app/api/reports.py#L33) · [UI](../frontend/src/routes/AdminReports.jsx#L56) |

## 9. Бізнес-логіка та фінанси

| Інваріант | Реалізація і перевірка |
| --- | --- |
| Один календарний резерв і одна фізична видача | Інтервали `[start, end)`, `booking_problem` і `BEGIN IMMEDIATE` серіалізують перевірку. Можливість видати автомобіль додатково перевіряє фактичну наявність. Частковий унікальний індекс обмежує ACTIVE до одного на авто. [Календар](../backend/app/application/availability.py#L37) · [Дві паралельні операції](../backend/tests/test_rental_workflow.py#L146) · [Індекс](../backend/tests/test_database.py#L197) |
| Стани, застава та історія атомарні | `HandoverService.issue` фіксує підтверджений внесок перед переходом в ACTIVE. Фасад зберігає подію в тій самій транзакції. [Дві видачі](../backend/tests/test_rental_workflow.py#L192) · [Відкат після помилки вставки події](../backend/tests/test_rental_workflow.py#L108) |
| Погоджені ціни та прострочення | Знімки року, ставок, закупівлі, коду тарифу й версії фіксуються при REQUEST. Штраф використовує знімок закупівлі. Оплачувані дні — максимум плану і фактичних календарних днів у Києві. Прострочення обчислюється від очікуваного повернення. [Знімки](../backend/app/application/rental_facade.py#L114) · [Оплачувані дні](../backend/app/domain/models.py#L130) · [Історичні дані API](../backend/tests/test_rental_api.py#L68) |
| Штраф, застава, завершення | `GOOD` повертає повний внесок. `MINOR_DAMAGE` і `MAJOR_DAMAGE` потребують опису, змінюють стан авто та нараховують штраф. Розрахунок вимагає підтвердження ненульових дій. Унікальність `(rental_id, kind)` обмежує дубль проводки. [Політика](../backend/app/domain/penalties.py#L8) · [Розрахунок](../backend/app/application/settlement.py#L39) · [Точні сценарії C–E](../backend/tests/test_rental_workflow.py#L69) |
| Агрегати звітів | Зайнятість об’єднує фізичні інтервали в межах обліку і `asOf`, підсумок зважений за секундами. Фінанси групують проводки за періодом. Формула доходу `RENTAL_RECEIVED + DEPOSIT_APPLIED + PENALTY_RECEIVED`. Отримана застава збільшує залишок, а `DEPOSIT_APPLIED` один раз входить у дохід від штрафів і зменшує залишок. [Зайнятість](../backend/tests/test_reports.py#L76) · [Фінанси й межі періоду](../backend/tests/test_reports.py#L128) |

Еталони P05/P06 у новому прогоні: C — дохід 5 796 грн і повне повернення 20 000 грн. D — дохід 9 452 грн, повернення 18 000 грн і зарахування 2 000 грн. E — дохід 29 796 грн, зарахування 20 000 грн і доплата 4 000 грн. P08 зафіксував інші погоджені ціни на Hyundai та Volkswagen, у тому числі 38 400 грн штрафу з доплатою 6 400 грн. На окремій базі P09 REST і SQL звірено з дохідним підсумком 18 001,40 грн і залишком застав 38 000,00 грн. [Суми P08](ACCEPTANCE_TEST.md#тарифи-та-фінансові-проводки) · [Тести звітності](../backend/tests/test_reports.py#L128)

## 10. База даних та ER-інвентар

У всіх таблиць PK `id` типу INTEGER. Усі наведені FK обов’язкові та з `ON DELETE RESTRICT`. Множинність дочірніх рядків з боку батька починається з нуля. [DDL](../backend/app/persistence/schema.py#L28) · [Мапінги](../backend/app/persistence/mappings.py#L9)

| Таблиця | FK / кардинальність | Унікальність, індекси й основні обмеження |
| --- | --- | --- |
| `users` | Батьківська для профілю, подій і проводок актора | Unique `email`, нормалізована адреса, роль, прапорець активності, хеш і UTC. |
| `customers` | `user_id → users.id`, User 1 ↔ 0..1 Customer | Unique `user_id`, непорожні ПІБ, адреса, телефон. |
| `cars` | Батьківська для угод | Unique `inventory_code`, грошові межі, допустимий рік, статус архіву узгоджений з `archived_at`. |
| `rentals` | `customer_id → customers.id`, `car_id → cars.id`, кожен батько 1 ↔ 0..* Rental | `ix_rentals_customer_created`, `ix_rentals_car_status_period`, `uq_rentals_active_car` лише для ACTIVE. Інтервал 1–90 днів, знімки, стан і фізичні дати узгоджені. |
| `rental_events` | `rental_id → rentals.id`, `actor_user_id → users.id`, кожен батько 1 ↔ 0..* Event | Unique `(actor_user_id, idempotency_key)`, `ix_rental_events_rental_id`, історія в порядку ID, причина CANCEL. |
| `penalties` | `rental_id → rentals.id`, Rental 1 ↔ 0..1 Penalty | Unique `rental_id`, додатна сума й версія політики. |
| `financial_transactions` | `rental_id → rentals.id`, `actor_user_id → users.id`, кожен батько 1 ↔ 0..* Transaction | Unique `(rental_id, kind)`, `ix_financial_transactions_posted_rental`, тип, додатні цілі копійки, UTC. |

Часові мітки UTC і дати календаря зберігаються як канонічний текст, суми як INTEGER. FK увімкнено на кожному з’єднанні. Індекс ACTIVE доповнює транзакційну перевірку. Перетин CONFIRMED перевіряється сервісом в `BEGIN IMMEDIATE`. [Типи](../backend/app/persistence/types.py) · [З’єднання](../backend/app/persistence/transactions.py#L39) · [Тест фактичної схеми](../backend/tests/test_database.py#L72)

## 11. Безпека локальної навчальної системи

| Контроль | Реалізація й перевірка |
| --- | --- |
| Паролі й сесії | Werkzeug `scrypt`, серверна нормалізація email, загальна відмова входу. Підписана cookie Flask `HttpOnly`, `SameSite=Lax`, `Secure` за замовчуванням і термін 8 годин. `Secure=false` документовано для loopback HTTP. [Облікові записи](../backend/app/application/auth.py#L21) · [Конфігурація](../backend/app/config.py#L14) · [Тести cookie](../backend/tests/test_auth_api.py#L146) |
| CSRF, ролі й власник | Вхід видає новий CSRF токен. Записи вимагають збігу токена заголовка і сесії. Сервіси читають актуальні роль і `is_active`; приватну угоду можуть читати адміністратор і власник. [CSRF](../backend/app/api/security.py#L58) · [Доступ](../backend/app/application/access.py#L10) · [Власник](../backend/app/application/rental_queries.py#L22) · [Повторна перевірка ролі](../backend/tests/test_fleet_customers_api.py#L81) |
| Поля, SQL і помилки | Дозволені поля JSON, перевірки календаря, розмірів, цілих сум, параметризовані вирази SQLAlchemy. Службові поля не приймаються із клієнтської форми. API дає структуровану помилку та `no-store`, журнал не виводить тіла запитів. [Валідація](../backend/app/api/validation.py#L9) · [Вибірки](../backend/app/persistence/report_queries.py#L19) · [Помилки](../backend/app/api/errors.py#L54) · [Кеш](../backend/app/api/__init__.py#L27) |
| Секрети | Ключ створюється локально в змінній процесу, `.env`, SQLite й матеріали виключає Git. Cookie та токени у докази не потрапили. [Налаштування](../.env.example) · [Ігнорування](../.gitignore) |
| Ідемпотентність | UUID та SHA-256 нормалізованих даних у REST. Фасад шукає квитанцію за актором і ключем перед створенням заявки або переходом. Після невизначеної відповіді React зберігає початкові дати, суми й UUID REQUEST для того самого клієнта, машини й вкладки. Для інших команд збережено відбиток і ключ, а UI перечитує свіжу угоду після квитанції. [REST](../backend/app/api/rentals.py#L51) · [Квитанція](../backend/app/application/rental_facade.py#L76) · [Журнал вкладки](../frontend/src/utils/commands.js#L23) · [Відновлення картки](../frontend/src/routes/CarDetails.jsx#L122) |

У новій перевірці P09 Flask реально прийняв REQUEST. Edge перервав доставку відповіді, після чого в тій самій вкладці виконано вихід, вхід іншого клієнта й повторний вхід початкового клієнта. Адміністратор змінив тариф і архівував авто. Після оновлення картки повтор мав той самий UUID і початковий JSON, а відповідь містила початковий ID. Кабінет і історія підтвердили одну заявку та одну подію REQUEST. Інший клієнт у цій вкладці не отримав дії відновлення чужої заявки.

## 12. Що студенту пояснити насамперед

| Принцип або патерн | Файл | Клас / метод | Пояснення для викладача |
| --- | --- | --- | --- |
| Strategy, OCP, LSP, ISP | [pricing.py](../backend/app/domain/pricing.py#L47) | `PricingService.quote` | При 7 днях делегує іншому алгоритму за тим самим контрактом, поріг залишається в контексті. |
| State, Information Expert | [models.py](../backend/app/domain/models.py#L117) | `Rental.state`, `billable_days` | Код відновлює поведінку, а кількість днів бере з полів угоди. |
| Controller, Facade, Creator | [rentals.py](../backend/app/api/rentals.py#L147) · [rental_facade.py](../backend/app/application/rental_facade.py#L76) | `issue`, `RentalFacade._execute`, `_create_request` | REST передає команду, фасад координує атомарний запис та створює заявку зі знімка. |
| High Cohesion, SRP | [settlement.py](../backend/app/application/settlement.py#L30) | `SettlementService.settle` | Проводки зосереджені в одному сервісі, REST-подання виконує окремий код. |
| Factory Method, DRY | [report_creators.py](../backend/app/application/report_creators.py#L20) | `ReportCreator.generate`, `create_report` | Один процес читання виконує два різні продукти через перевизначення фабричного методу. |
| Low Coupling, DIP, SoC | [модулі ціни](../backend/app/domain/pricing.py#L21) · [create_app](../backend/app/__init__.py#L10) | `PricingStrategy.quote`, `create_app` | Контракт розрахунку незалежний від HTTP. Збирання передає конкретний Database, що позначає межу DIP. |
| KISS, YAGNI | [transactions.py](../backend/app/persistence/transactions.py#L32) · [rental_facade.py](../backend/app/application/rental_facade.py#L105) | `Database.transaction`, `RentalFacade._execute` | Одна транзакція, один журнал для історії й повторів. |

Найскладніші місця випливають із предметної області: атомарна видача, різні рухи застави, два способи оцінки зайнятості, повтор після збою. Для захисту достатньо послідовно показати картку авто, одну угоду з видачею й розрахунком, дві вкладки звітів і рядки журналу.

## 13. Знайдені зауваження й виправлення

| Пріоритет | Причина | Зміна й перевірка |
| --- | --- | --- |
| Low | План між P01 і P08 згадував відсутні `ports.py`, `RentalStore`, `AvailabilityService` і клас контролера як чинну архітектуру. | Текстові розділи описують функції Flask, модуль доступності, конкретний `Database` і межу DIP. Посилання звірено з фактичними модулями. UML-чернетка позначена як проєктна. [План](PROJECT_PLAN.md#7-архітектура-та-безпека) |
| Low | Карта захисту ще називала робочі сторінки майбутніми. Один inline-приклад у README мав зайвий символ перед шляхом Python. | Указано робочі екрани, назви команд, сценарії тарифу та перевірені команди. [Карта прокату](RENTAL_WORKFLOW.md) · [README](../README.md) |

Підтверджених Critical, High чи Medium, які потребували зміни продукту, аудит не виявив. Програмний код, тести та доказові PNG залишено у версії P08.

## 14. Нові перевірки P09

| Перевірка | Вихідний прогін | Фінальний результат |
| --- | --- | --- |
| Backend | 153 passed | 153 passed |
| Frontend | 15 passed | 15 passed |
| Збірка і залежності | — | `npm run build` пройшов, `pip check` без порушень, `npm audit` — 0 вразливостей |
| README і REST | — | `seed-report-demo` створив окрему БД і відхилив повтор без зміни її SHA-256. Створено синтетичного адміністратора, Flask і скрипт Vite запущено на loopback, health повернув 200 обома шляхами. Пораховано 25 операцій. |
| SQLite | — | SQLite 3.50.4, 7 таблиць, `integrity_check=ok`, `foreign_key_check` — 0 рядків. Дев’ять фінансових підсумків демобази підтверджено. |
| Edge 158.0.4370.61 | — | Незалежний сценарій відновлення після повторного входу, зміни ціни та архівування пройшов. Перевірка повідомлень застосунку, винятків і HTTP 5xx дала 0 помилок. |
| Доказові матеріали та Git | — | Переглянуто всі 20 PNG, перевірено 274 локальні посилання. Форми паролів порожні, записи клієнта навчальні. `git diff --check` пройшов. |

Середовище Python 3.13.17, Node 22.23.5 і npm 10.9.9. Встановлені Flask 3.1.3, SQLAlchemy 2.0.59, Werkzeug 3.1.9, pytest 9.2.0, React 19.3.1, React Router 7.18.7, Vite 8.4.1 і Vitest 5.1.2 збігаються з відповідними файлами версій. Під час першого контрольного запуску перевірки пройшли, але драйвер залишив відкритим read-only з’єднання з тимчасовою SQLite. Повтор з явним закриттям вийшов із кодом 0. [Python](../backend/requirements-dev.txt) · [Frontend](../frontend/package-lock.json)

## 15. Інвентар для UML P10

| Група | Класи, ключові атрибути, методи та зв’язки |
| --- | --- |
| Основні сутності | `User` (email, role, is_active), `Customer` (user_id, full_name, address, phone), `Car` (inventory_code, model_year, операційний стан, закупівля, ставка), `Rental` (FK, знімки, планові й фактичні дати, status, issue/return/settle). `RentalEvent` (actor, action, ключ і відбиток), `Penalty` (сума, версія), `FinancialTransaction` (kind, amount, actor, posted_at). Асоціації й кратності наведено в §10. [Моделі](../backend/app/domain/models.py#L61) |
| Strategy і State | `PricingService → PricingStrategy`, структурні реалізації `StandardPricing` і `LongTermPricing`, результат `Quote`. `Rental → RentalState` через `state`, наслідування п’ятьма класами станів. `STATES` містить спільні об’єкти станів, тому зв’язок з Rental є залежністю через вибір. [Ціна](../backend/app/domain/pricing.py#L13) · [State](../backend/app/domain/rental_states.py#L10) |
| Facade і сервіси | `RentalFacade` (database, clock, pricing, handover, settlement) створює прикладні сервіси. `HandoverService` (settlement, penalty_policy) отримує посилання на той самий `SettlementService`. Додати `PenaltyPolicy.assess`, `SettlementService.calculate/settle`, службові `CommandIdentity`, `Receipt) і `Settlement`. [Facade](../backend/app/application/rental_facade.py#L25) · [Handover](../backend/app/application/handover.py#L37) · [Settlement](../backend/app/application/settlement.py#L12) |
| Factory Method | `ReportCreator` (database, clock, generate, create_report) і два підкласи. `Report.build` структурно реалізують `OccupancyReport` та `FinanceReport`. `ReportPeriod` (start, end, as_of, cutoff). Показати залежність кожного підкласу від свого продукту та продуктів від запитів читання. [Creator](../backend/app/application/report_creators.py#L15) · [Report](../backend/app/application/reports.py#L19) |
| API, середовище і збереження | Показати `Database` (path, engine, initialize, transaction), модулі `fleet`, `customers`, `auth`, `availability`, `rental_queries`, `report_queries` як залежності або пакети. Blueprints і React-компоненти є модулями або функціями. Для загальної UML достатньо показати межу клієнта й REST-адаптерів. [Database](../backend/app/persistence/transactions.py#L13) · [Composition root](../backend/app/__init__.py#L10) |

Кардинальності беруться з FK і unique у §10. Події й проводки посилаються на актора. Вони належать угоді за даними, а ORM використовує `RESTRICT` і зберігає історію. Для UML це аргумент на користь явно підписаних асоціацій. Кольори GoF визначити в легенді P10. Внутрішні класи Flask, React та SQLAlchemy лишаються деталями бібліотек.

## 16. Залишкові обмеження

- Підписана сесія Flask зберігає клієнтські дані з перевіркою цілісності. Окремого серверного реєстру для відкликання конкретного екземпляра cookie немає. Актуальні права залежать від БД, деактивація блокує наступний захищений запит. Захист налаштовано для локального навчального запуску.
- Невизначена заявка відновлюється в тій самій вкладці та під тим самим клієнтом. Втрата `sessionStorage`, новий профіль або повторне використання origin для іншої БД виходять за межі перевіреного відновлення браузера. Серверна гарантія прив’язана до того самого актора, ключа й нормалізованої команди.
- SQLite серіалізує записи. Звітність збирає агрегати на сервері в межах 1–366 днів. Занадто велика фінансова сума звіту чи розрахунку дає контрольовану відмову. Оплата й повернення застави — навчальний облік підтверджень адміністратора. [Ліміт розрахунку](../backend/tests/test_rental_workflow.py#L223) · [Безпечні межі звітів](../backend/tests/test_reports.py#L163)

## 17. Готовність до P10

Програмна частина перевірена й готова бути базою для P10. Інвентар містить фактичні класи, зв’язки та точки входу. Пріоритет для студента — зрозуміти `PricingService.quote`, `Rental.state`, шлях від `RentalFacade.issue` до проводки й події та `ReportCreator.generate`. Остаточні UML, ER та матеріали записки мають спиратися на цю версію коду, протокол P08 і зазначені межі системи.
