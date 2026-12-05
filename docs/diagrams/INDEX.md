# Фінальні діаграми системи прокату

Модель звірено з базовим комітом `2ca9b266be41ca036ecf5ac4964ce2f6c559b1ad`. Варіант №19 і додатки А та В методички визначають предметну область, склад матеріалів і спосіб позначення патернів. Основні рисунки доповнюють одне одного. Номери рисунків визначаються під час верстки пояснювальної записки. [Інвентар P09](../FINAL_AUDIT.md#15-інвентар-для-uml-p10)

| Діаграма | Рекомендований підпис рисунка | Місце у записці | Джерело | SVG | PNG |
| --- | --- | --- | --- | --- | --- |
| Use Case | Варіанти використання системи прокату автомобілів | Аналіз вимог і ролей | [Python](source/draw_models.py#L92) | [SVG](svg/use_case.svg) | [PNG](png/use_case.png) |
| Загальна UML | Загальна UML-діаграма класів системи прокату | Проєктування та опис GoF | [Python](source/draw_models.py#L142) | [SVG](svg/class_diagram.svg) | [PNG](png/class_diagram.png) |
| ER | ER-діаграма бази даних SQLite | Проєктування сховища | [Python](source/draw_models.py#L260) | [SVG](svg/er_diagram.svg) | [PNG](png/er_diagram.png) |
| Послідовність | Послідовність видачі автомобіля із внесенням застави | Реалізація сценарію видачі | [PlantUML](source/sequence_issue.puml) | [SVG](svg/sequence_issue.svg) | [PNG](png/sequence_issue.png) |

## Варіанти використання

Гість відкриває каталог, перевіряє доступність, отримує розрахунок, реєструється або входить. Клієнт також подає заявку, бачить власні угоди з історією та підсумками, скасовує заявку чи бронювання та виходить. Повторне звернення заповнює нову заявку за даними попередньої. Захищені операції потребують сесії з відповідною роллю, а клієнтські дії обмежено власними угодами. [Маршрути React](../../frontend/src/App.jsx) · [Деталі авто](../../frontend/src/routes/CarDetails.jsx) · [Кабінет](../../frontend/src/routes/RentalsPage.jsx) · [Правила доступу](../../backend/app/application/access.py)

Адміністратор веде автопарк і клієнтів, керує угодами й формує два звіти. Підтвердження переводить заявку в бронювання. Видача вимагає підтвердження застави, а приймання містить оцінку стану. Якщо є пошкодження, сценарій приймання розширюється нарахуванням штрафу. Остаточний розрахунок врегульовує заставу і закриває угоду. Обов’язкові частини позначені `«include»`, умовний штраф — `«extend»`. На захисті можна провести одну угоду від заявки до розрахунку й показати, які дії бачить кожна роль. Рисунок покриває Use Case, яку методичка просить пояснити в записці. [Угоди адміністратора](../../frontend/src/routes/AdminRentals.jsx) · [Видача та приймання](../../backend/app/application/handover.py) · [Розрахунок](../../backend/app/application/settlement.py) · [Звіти](../../backend/app/api/reports.py)

## Загальна UML і GoF

React звертається до REST-функцій Flask. Прикладний шар використовує доменні класи й відкриває сеанси через `Database`, а мапінги SQLAlchemy зберігають сутності в SQLite. UML показує основні атрибути та методи, а ER доповнює її всіма вісьмома зв’язками через зовнішні ключі, зокрема прив’язкою подій і проводок до користувача. [Доменні моделі](../../backend/app/domain/models.py) · [ORM-мапінги](../../backend/app/persistence/mappings.py) · [Транзакції](../../backend/app/persistence/transactions.py)

| Патерн | Колір P01 | Що пояснити на захисті |
| --- | --- | --- |
| Strategy | `#DCEBFF` | `PricingService` вибирає `StandardPricing` або `LongTermPricing`, делегує обчислення за контрактом `PricingStrategy` і повертає `Quote`. [Код](../../backend/app/domain/pricing.py) |
| State | `#DEF2DF` | `Rental` є контекстом і відновлює поточну поведінку за збереженим статусом через `STATES`. Спільні екземпляри станів доступні кільком угодам. [Контекст](../../backend/app/domain/models.py#L117) · [Стани](../../backend/app/domain/rental_states.py) |
| Factory Method | `#F4DECF` | `ReportCreator.generate()` викликає `create_report()` і передає період у `Report.build()`. Кожен конкретний Creator створює свій звіт. [Створювачі](../../backend/app/application/report_creators.py) · [Продукти](../../backend/app/application/reports.py) · [Запити](../../backend/app/persistence/report_queries.py) |
| Facade | `#EADCF8` | `RentalFacade` координує доступ, транзакцію, тариф, перевірку доступності, видачу й розрахунок. Тариф визначає Strategy, а переходи виконує `Rental` через State. [Фасад](../../backend/app/application/rental_facade.py) · [Функції доступності](../../backend/app/application/availability.py) |

Пунктирний зв’язок із порожнім трикутником означає структурну реалізацію `Protocol`. Суцільний зв’язок із порожнім трикутником показує наслідування. Звичайний пунктир зі стрілкою показує залежність. Ролі записані стереотипами, тому їх можна розрізнити при чорно-білому друці. Кольорове виділення учасників відповідає підходу додатка В. [Приклади для захисту](../FINAL_AUDIT.md#5-gof-патерни)

У додатку записки можна використати три збільшені фрагменти. Усі три експортуються з того самого SVG-опису загальної UML через межі перегляду.

| Рекомендований підпис фрагмента | SVG | PNG |
| --- | --- | --- |
| Strategy та Facade у підсистемі прокату | [SVG](svg/class_tariffs_and_facade.svg) | [PNG](png/class_tariffs_and_facade.png) |
| Доменні класи та State | [SVG](svg/class_domain_and_state.svg) | [PNG](png/class_domain_and_state.png) |
| Factory Method у підсистемі звітів | [SVG](svg/class_report_factory.svg) | [PNG](png/class_report_factory.png) |

## Таблиці SQLite

Вісім обов’язкових FK посилаються на батьківський рядок з боку дочірнього. Кількість дочірніх рядків у зворотному напрямку показано нижче. Усі вісім зв’язків мають `ON DELETE RESTRICT`, що захищає посилання з історії й фінансових записів. [Оголошення схеми](../../backend/app/persistence/schema.py) · [Мапінги](../../backend/app/persistence/mappings.py)

| Батьківська таблиця | Дочірній зовнішній ключ | Дочірніх рядків |
| --- | --- | --- |
| `users` | `customers.user_id` | 0..1 |
| `customers` | `rentals.customer_id` | 0..* |
| `cars` | `rentals.car_id` | 0..* |
| `rentals` | `rental_events.rental_id` | 0..* |
| `users` | `rental_events.actor_user_id` | 0..* |
| `rentals` | `penalties.rental_id` | 0..1 |
| `rentals` | `financial_transactions.rental_id` | 0..* |
| `users` | `financial_transactions.actor_user_id` | 0..* |

Унікальними є `users.email`, `customers.user_id`, `cars.inventory_code`, `rental_events(actor_user_id, idempotency_key)`, `penalties.rental_id` і `financial_transactions(rental_id, kind)`. Частковий унікальний індекс дозволяє одну угоду зі статусом `ACTIVE` на автомобіль. Дати й час мають оголошений тип `TEXT` з ISO-представленням, а гроші — `INTEGER` у копійках. У Python конвертери відновлюють `date` та `datetime`. `VARCHAR(n)` на рисунку — оголошений тип переліку значень у схемі SQLite. [Типи зберігання](../../backend/app/persistence/types.py) · [Обмеження та базові фінанси](../FINAL_AUDIT.md#10-база-даних-та-er-інвентар)

Для компактності рисунок показує ключі й основні поля. `users` також зберігає хеш пароля, `customers` — контакт та ознаку блокування, `cars` — характеристики й тариф. `rentals` містить знімок умов, дати, описи стану та версію. У `rental_events` зберігаються статуси до і після дії та дані повтору, а у `penalties` і `financial_transactions` — деталі нарахувань і проводок. На захисті варто пояснити, що сервіс додає подію `REQUEST` при створенні угоди, хоча схема дозволяє угоду з нулем подій. Застава відображається в угоді та фінансових проводках. Рисунок доповнює опис бази даних, передбачений методичкою. [Повна схема](../../backend/app/persistence/schema.py) · [Фінансові сценарії](../RENTAL_WORKFLOW.md#гроші-транзакція-й-повтори)

## Послідовність видачі

Адміністратор вводить опис стану й підтверджує заставу. `IssueCar` використовує `RentalCommands.submit`, а `SessionProvider.runCommand` надсилає `POST /rentals/{id}/issue` з ключем ідемпотентності та CSRF-токеном. REST-функція `issue` делегує фасаду. `BEGIN IMMEDIATE` виконується перед читанням угоди, прав, попередньої події та доступності в транзакції запису. Збіг ключа й команди повертає попередню квитанцію. [Форма](../../frontend/src/routes/AdminRentals.jsx#L10) · [Надсилання](../../frontend/src/components/RentalCommands.jsx#L30) · [Сесія](../../frontend/src/app/session.jsx) · [REST](../../backend/app/api/rentals.py#L147) · [Фасад](../../backend/app/application/rental_facade.py#L76)

За нової дозволеної команди `HandoverService.issue` звіряє резерв і фізичну доступність, `SettlementService.record_deposit` додає проводку до поточного сеансу, а `Rental.issue` делегує перехід у `ACTIVE` класу `ConfirmedState`. Запис стану, проводки та `RentalEvent` фіксує один `COMMIT`. Помилка всередині транзакції викликає `ROLLBACK`. Перевірки CSRF, сесії або формату можуть відхилити запит раніше. Учасник Database на схемі об’єднує менеджер транзакції, ORM-сеанс та SQLite. На захисті варто простежити місце GRASP Controller, спільну транзакцію та повтор запиту. Це додаткова схема для пояснення реалізації сценарію. [Транзакція](../../backend/app/persistence/transactions.py#L32) · [Видача](../../backend/app/application/handover.py#L42) · [Застава](../../backend/app/application/settlement.py#L31) · [Стан](../../backend/app/domain/rental_states.py#L51)

## Вставлення в A4

Для Word доступні PNG на білому фоні. Використовуйте пропорційне масштабування з такими розмірами, вимкніть стискання зображень і застосуйте стиль шаблону `Рисунок` до підпису. Під рисунки з великим числом зв’язків підходять альбомні розділи або додатки. Для полів із методички 30 мм зліва і 10 мм справа корисна ширина становить 170 мм у книжковій і 257 мм в альбомній орієнтації.

| Рисунок | Орієнтація й ширина | Фактична ширина PNG | Ефективна роздільність |
| --- | --- | --- | --- |
| Use Case, загальна UML | Альбомна · 225 мм | 3300 px | 373 ppi |
| ER | Альбомна · 230 мм | 3300 px | 364 ppi |
| Послідовність | Книжкова · 168 мм | 3300 px | 499 ppi |
| Strategy і Facade, домен і State | Альбомна · 248 мм | 3300 px | 338 ppi |
| Factory Method | Книжкова · 112 мм | 1700 px | 386 ppi |

Загальна UML зберігає цілісну архітектуру, а три фрагменти збільшують імена, атрибути й методи для читання на папері. Перевірка на копії DOCX-шаблону підтвердила фізичні розміри вставок. Вигляд перевірено за окремою PDF-пробою A4 із такими самими розмірами. Після верстки записки варто звірити розбиття на сторінки, підписи й номери у Word.

## Повторний рендеринг

`draw_models.py` використовує стандартну бібліотеку Python і фіксоване компонування Use Case, UML та ER. Послідовність генерує PlantUML 1.2026.10 з локального JAR. Sharp 0.35.5 раструє SVG. Сценарій використовує `.venv` із README, Java та Node.js. Для того самого компонування потрібні шрифти Arial та Arial Narrow. JAR і Sharp можна розташувати поза репозиторієм. [PlantUML у Maven Central](https://central.sonatype.com/artifact/net.sourceforge.plantuml/plantuml/1.2026.10) · [Запуск проєкту](../../README.md#локальний-запуск) · [Сценарій рендеру](render.ps1)

```powershell
.\docs\diagrams\render.ps1 -PlantUmlJar 'C:\tools\plantuml-1.2026.10.jar' -SharpModule 'C:\tools\node_modules\sharp'
```

Для P11 доступні місцеві оригінали методички та DOCX-шаблону в `materials/`, проєктний план, приклади ООП, GRASP, SOLID і фінансів, протокол приймання та 20 доказових PNG. Реквізити титулу і нумерацію рисунків потрібно отримати під час підготовки записки. [План](../PROJECT_PLAN.md) · [Аудит і приклади](../FINAL_AUDIT.md) · [Протокол приймання](../ACCEPTANCE_TEST.md) · [Доказові PNG](../evidence/INDEX.md) · [Репозиторій GitHub](https://github.com/Michael20112005/car-rental-system)
