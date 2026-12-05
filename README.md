# Car Rental System

Система прокату автомобілів, варіант №19 курсової роботи з дисципліни «Документування програмного забезпечення та шаблони проектування», Національний університет «Львівська політехніка».

На P07 React-інтерфейс охоплює каталог, розрахунок тарифу, реєстрацію, вхід, кабінет клієнта, адміністративне керування автопарком, клієнтами й угодами та два звіти. Угоду можна провести від заявки до фінального розрахунку через сайт. [Посібник з інтерфейсу](docs/UI_GUIDE.md) · [Проєктний план](docs/PROJECT_PLAN.md)

Приймання P08 охопило реєстрацію, тарифи, підтвердження й скасування, два повні прокати, адміністративні операції та звіти. Для захисту підготуйте окрему базу й відкрийте сайт у двох профілях браузера. [Демонстраційний запуск](docs/UI_GUIDE.md#запуск-у-день-захисту) · [Протокол P08](docs/ACCEPTANCE_TEST.md) · [Скриншоти](docs/evidence/INDEX.md)

Аудит P09 зіставляє вимоги варіанта №19 з кодом, REST, тестами й доказами. P10 містить чотири фінальні діаграми з вихідними схемами, зображеннями для записки й командами рендерингу. [Остаточний аудит](docs/FINAL_AUDIT.md) · [Фінальні діаграми](docs/diagrams/INDEX.md)

## Середовище

Для відтворення використовуйте Python 3.13, Node.js 22.12+ у гілці 22, npm 10+ і Git. Перевірена конфігурація — Python 3.13.17, Node.js 22.23.5, npm 10.9.9. Backend використовує Flask, Werkzeug, SQLAlchemy та SQLite зі стандартної бібліотеки Python. Frontend використовує React, React Router, Vite, JavaScript, JSX і CSS. За тести відповідають pytest і Vitest.

## Встановлення

Команди PowerShell виконуйте з кореня репозиторію.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
```

За недоступності `py` викличте встановлений Python 3.13 за його повним шляхом з аргументами `-m venv .venv`. Команди нижче використовують інтерпретатор `.venv` без активації оболонки. Для залежностей виконання backend окремо використовуйте `backend/requirements.txt`.

## Локальний запуск

Підготуйте SQLite та встановіть змінні сесії в терміналі Flask. Запустіть backend і frontend в окремих терміналах із кореня репозиторію.

```powershell
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app run --host 127.0.0.1 --port 5000
```

```powershell
npm.cmd --prefix frontend run dev
```

Відкрийте [стартову сторінку](http://127.0.0.1:5173/). Прямий [health endpoint Flask](http://127.0.0.1:5000/api/v1/health) та [той самий маршрут через Vite](http://127.0.0.1:5173/api/v1/health) повертають `{"status":"ok"}`.

Якщо порт Flask зайнятий, задайте інший у команді Flask та перед запуском Vite встановіть `$env:CAR_RENTAL_API_TARGET` на відповідну loopback-адресу. Порт Vite можна змінити аргументом `-- --port 5174` після `run dev`.

Для сесій у тому самому PowerShell перед запуском Flask згенеруйте випадковий ключ. Перша команда присвоює значення змінній процесу без виведення ключа в консоль.

```powershell
$env:CAR_RENTAL_SECRET_KEY = & .\.venv\Scripts\python.exe -c 'from secrets import token_urlsafe; print(token_urlsafe(32))'
$env:CAR_RENTAL_COOKIE_SECURE = 'false'  # Лише для HTTP на loopback
```

Для HTTPS залиште `CAR_RENTAL_COOKIE_SECURE=true` за замовчуванням. Відсутній або некоректний ключ дає `503 configuration_unavailable` для auth і захищених операцій. Публічний каталог, health і Flask CLI доступні без сесії. Змінні задаються для поточного процесу й успадковуються Flask. [Шаблон змінних](.env.example)

## Сторінки й ролі

| Доступ | Маршрути |
| --- | --- |
| Публічний | `/` головна, `/cars` каталог, `/cars/:id` картка й розрахунок |
| Гість | `/login` вхід, `/register` реєстрація клієнта |
| CUSTOMER | `/account` власні угоди, історія, застава, штраф і скасування |
| ADMIN | `/admin/cars` автопарк, `/admin/customers` клієнти, `/admin/rentals` угоди, `/admin/reports` звіти |

`/admin` відкриває сторінку угод. React Router відновлює маршрут після оновлення, а `GET /auth/session` відновлює роль із cookie Flask. Після створення адміністратора зареєструйте клієнта на `/register`, оберіть готовий автомобіль і подайте заявку. Увійдіть адміністратором, підтвердьте бронювання, внесіть факт отримання застави під час видачі, оформіть повернення і проведіть розрахунок. Для видачі в день демонстрації оберіть сьогоднішню дату за Києвом. [Покроковий сценарій](docs/UI_GUIDE.md)

`frontend/src/App.jsx` містить маршрути, `routes/` — сторінки, `components/` — спільні елементи й форми угоди, `app/session.jsx` — сесію і перевірку ролі, `api/` — запити та читання ресурсів, `utils/` — форматування і повтор команд, `styles.css` — спільні стилі. Запити до `/api/v1` ідуть через Vite proxy, у JSON записах передається `X-CSRF-Token`. Flask перевіряє роль і права на кожну операцію.

## Локальна SQLite

Типовий файл — `instance/car-rental.sqlite3`. Для окремого файла перед запуском команд установіть `$env:CAR_RENTAL_DATABASE_PATH = 'instance/інша.sqlite3'`. Відносні шляхи обчислюються від поточного каталогу. Для повернення до типового шляху скористайтеся `Remove-Item Env:CAR_RENTAL_DATABASE_PATH`. Бази й журнали ігноруються Git. Flask відкладає підключення до моменту звернення до даних.

```powershell
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app init-db
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app create-admin --email admin@example.test
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app seed-demo
```

Для власного адміністратора підставте свій локальний email. Команда запитає прихований пароль і підтвердження та збереже хеш scrypt. `init-db` використовує `create_all`, тому повторний запуск зберігає дані й не мігрує вже наявні таблиці. `seed-demo` додає шість демонстраційних авто за інвентарними кодами й залишає наявні записи без змін. Для тестів використовуються окремі тимчасові SQLite-файли.

| Таблиця | Призначення |
| --- | --- |
| `users` | Облікові записи, хеші паролів і ролі |
| `customers` | Контакти клієнта, один профіль на обліковий запис |
| `cars` | Автопарк, вартість, добова ставка й операційний стан |
| `rentals` | Звернення та угоди, планові й фактичні дати, знімок тарифу |
| `rental_events` | Історія дій, їхній виконавець і ключ повтору команди |
| `penalties` | Оцінена сума штрафу, до одного запису на угоду |
| `financial_transactions` | Журнал проведених сум у копійках. Застава визначається зі знімка угоди й записів журналу |

## REST API, ролі та сесії

Маршрути мають префікс `/api/v1`. Гість може переглядати каталог, запитувати гостьовий токен і зареєструватися або увійти. Реєстрація створює роль `CUSTOMER`. Роль `ADMIN` надається локальною CLI-командою `create-admin`. Адміністратор керує картками авто й клієнтів та бачить внутрішні поля автопарку.

```powershell
$api = 'http://127.0.0.1:5000/api/v1'
$guest = Invoke-RestMethod "$api/auth/session" -SessionVariable rentalSession
$demoPassword = & .\.venv\Scripts\python.exe -c 'from secrets import token_urlsafe; print(token_urlsafe(18))'
$profile = @{ email = 'client@example.test'; password = $demoPassword; fullName = 'Тестовий Клієнт'; address = 'Тестова адреса'; phone = '+380000000000' }
$account = Invoke-RestMethod "$api/auth/register" -Method Post -ContentType 'application/json' `
  -WebSession $rentalSession -Headers @{ 'X-CSRF-Token' = $guest.csrfToken } -Body ($profile | ConvertTo-Json)
Invoke-RestMethod "$api/cars?page=1&pageSize=10" -WebSession $rentalSession
Invoke-RestMethod "$api/auth/logout" -Method Post -WebSession $rentalSession `
  -Headers @{ 'X-CSRF-Token' = $account.csrfToken }
```

Приклад реєструє вигаданий профіль. Для окремого середовища спочатку задайте `CAR_RENTAL_DATABASE_PATH` і запустіть `init-db`. Для входу використайте `POST /auth/login` із `email`, `password`, гостьовою cookie і заголовком `X-CSRF-Token`.

- Flask підписує cookie `HttpOnly`, `SameSite=Lax` зі строком дії 8 годин. Роль і `is_active` перевіряються в SQLite. Якщо сервер виявляє деактивацію, він очищає сесію поточного клієнта.
- Для `POST` і `PATCH` беріть CSRF-токен із поточної сесії. Вхід і реєстрація повертають новий токен, після виходу його видає наступний `GET /auth/session`. Відповіді API мають `Cache-Control: no-store`. У браузері використовуйте один origin, з Vite — проксі `/api`.
- Підписана cookie зберігається на клієнті. Вихід очищає cookie цього клієнта. Невилучена копія може діяти до завершення строку, зокрема після повторної активації, якщо сервер не отримував її, поки обліковий запис був вимкнений.
- Каталог підтримує `brand`, `carType`, `modelYear`, `startDate`, `endDate`, `page`, `pageSize`, для адміністратора також `operationalStatus`. Без періоду `available` описує можливість прокату зараз. З періодом це прогноз за календарем, окреме `currentlyOccupied` показує фізичну видачу.
- Списки клієнтів підтримують `q` за іменем, email чи телефоном, `active`, `page`, `pageSize`. Профіль може змінити адміністратор через `PATCH /customers/{id}`. Деактивація зберігає історію угод.
- Помилки мають `error.code`, `error.message` і за потреби `error.fields`. Максимальний обсяг JSON — 16 КіБ. Якщо SQLite вичерпала очікування блокування запису, API повертає `503 database_busy` і `Retry-After`. Журнал запитів сервера розробки вимкнено, щоб пошукові параметри з контактами не потрапляли до журналу.

## Прокат через REST

Усі шляхи мають префікс `/api/v1`. Для кожної команди `POST` нижче потрібні cookie, `X-CSRF-Token` та новий UUID у `Idempotency-Key`. Якщо команда вже виконалася, повторіть її з тим самим ключем і даними, щоб отримати початкову квитанцію без повторного запису. Повтор із зміненим payload чи шляхом повертає `409`.

| Операція | Доступ і дані |
| --- | --- |
| `GET /rentals/quote` | Публічний розрахунок за `carId`, `startDate`, `endDate`. Дати у `YYYY-MM-DD`, строк 1–90 днів. |
| `POST /rentals` | `CUSTOMER`. Передайте ті самі дати та ID, значення `plannedRentalMinor` як `expectedRentalMinor` і `depositDueMinor` як `expectedDepositMinor`. `201` повертає `Location` угоди. |
| `GET /rentals`, `GET /rentals/{id}` | Власні угоди клієнта або всі угоди адміністратора. Список підтримує `status`, `page`, `pageSize`, для адміністратора також `customerId`, `carId`. |
| `POST /rentals/{id}/confirm` | `ADMIN`. Порожнє тіло або `{}`. Підтвердження створює резерв. |
| `POST /rentals/{id}/cancel` | Власник або `ADMIN`. `reason`. Доступно до видачі. |
| `POST /rentals/{id}/issue` | `ADMIN`. `conditionNote`, `depositReceived: true`. Видача на заплановану локальну дату. |
| `POST /rentals/{id}/return` | `ADMIN`. `condition` зі значень `GOOD`, `MINOR_DAMAGE`, `MAJOR_DAMAGE`, `conditionNote` обов’язкове для пошкодження. |
| `POST /rentals/{id}/settle` | `ADMIN`. `rentalPaymentReceived`, `depositRefunded`, `penaltyPaymentReceived` підтверджуються відповідно до ненульових сум. |
| `GET /rentals/{id}/deposit`, `GET /rentals/{id}/penalty` | Власник або `ADMIN`. Суми, залишки та фактичні записи. |

Для демонстрації одного дня виберіть `READY` авто й задайте поточну дату `Europe/Kyiv` як `startDate`. Наступний календарний день підходить як `endDate`, навіть якщо прийняти автомобіль у той самий день. Після видачі й приймання у стані `GOOD` розрахунок потребує `rentalPaymentReceived: true` і `depositRefunded: true`. Суми передаються в копійках. Застава в публічній пропозиції дає приблизне уявлення про вартість придбання через погоджений відсоток.

Strategy розраховує тариф, State керує переходами, Facade координує ціни, доступність, стан і фінансовий журнал у транзакції. Проводки симулюють платежі. [Карта реалізації та підготовка до захисту](docs/RENTAL_WORKFLOW.md)

## Звіти та демонстраційна БД

`GET /api/v1/reports/occupancy` і `GET /api/v1/reports/finance` доступні активному адміністратору. Обидва приймають `from` і `to` як дати `YYYY-MM-DD` та необов’язковий `carId`. Період `[from, to)` задається в `Europe/Kyiv`, має тривалість 1–366 днів і починається сьогодні або раніше. `asOf` фіксується один раз у UTC. Майбутня частина періоду не додає фактичних показників.

Для демонстрації з кореня репозиторію створіть новий файл. Команда виводить рекомендовані дати звіту. Після її виконання спрямуйте Flask на цей файл і створіть адміністратора для демонстрації.

```powershell
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app seed-report-demo --database instance/report-demo.sqlite3
$env:CAR_RENTAL_DATABASE_PATH = 'instance/report-demo.sqlite3'
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app create-admin --email admin@example.test
```

Демобаза має шість авто та три демонстраційні угоди. Дві завершені з поверненням застави, зокрема одна зі штрафом, і одна активна з відкритою заставою. Внутрішні облікові записи сценарію вимкнено. Наявний цільовий файл зберігається при повторному виклику. Звичайний `seed-demo` наповнює автопарк. Увійдіть окремим адміністратором і відкрийте `/admin/reports`. Обидва звіти за замовчуванням включають рекомендований демоперіод. Для нового повного циклу зареєструйте клієнта через сайт.

Після запуску Flask із локальним ключем сесії увійдіть адміністратором. Наприклад, для демобази, створеної 6 грудня 2026 року:

```powershell
$api = 'http://127.0.0.1:5000/api/v1'
$guest = Invoke-RestMethod "$api/auth/session" -SessionVariable reportSession
$credential = Get-Credential -UserName 'admin@example.test' -Message 'Адміністратор демобази'
$loginBody = @{ email = $credential.UserName; password = $credential.GetNetworkCredential().Password }
Invoke-RestMethod "$api/auth/login" -Method Post -ContentType 'application/json' -WebSession $reportSession `
  -Headers @{ 'X-CSRF-Token' = $guest.csrfToken } -Body ($loginBody | ConvertTo-Json) | Out-Null
Invoke-RestMethod "$api/reports/occupancy?from=2026-11-20&to=2026-12-07" -WebSession $reportSession
Invoke-RestMethod "$api/reports/finance?from=2026-11-20&to=2026-12-07&carId=1" -WebSession $reportSession
```

- **Зайнятість.** `occupiedSeconds` — довжина об’єднання фактичних інтервалів прокату в звітному періоді й межах обліку авто. `fleetSeconds` — час на обліку. У JSON також є `occupiedHours`, `fleetHours` та `occupancyPercent`, округлені до сотих. За нульового знаменника частка дорівнює `null`. `operationalStatus` і `currentlyOccupied` в `items` показують стан під час формування звіту. Підсумок використовує суми секунд. 36 годин із 72 дають 50%, а разом з іншим авто з 24 годинами на обліку і без прокату — 37,5%.
- **Фінанси.** `items` і `totals` містять `rentalRevenueMinor`, `depositReceivedMinor`, `depositRefundedMinor`, `depositAppliedMinor`, `penaltyReceivedMinor`, `penaltyRevenueMinor`, `totalRevenueMinor`, `openingDepositBalanceMinor` і `closingDepositBalanceMinor`. Джерело — проведені записи журналу, `currency` — `UAH`. Дохід складається з оплати прокату, зарахувань застави й прямих оплат штрафу. Заключний залишок застави дорівнює початковому плюс внески мінус повернення й зарахування. Для P05-D дохід 9 452 грн, для P05-E — 29 796 грн. Обидві угоди мають нульовий кінцевий залишок.
- `items` включає архівні авто та авто без операцій. При `carId` підсумок стосується вибраного автомобіля. Грошові значення передаються цілими копійками в межах `Number.MAX_SAFE_INTEGER`. Перевищення дає `422 report_amount_range`. [Factory Method у коді](docs/RENTAL_WORKFLOW.md#factory-method--створення-звіту)

## Тести й збірка

Тести P05 використовують тимчасові SQLite-бази й контрольований годинник. Для запуску лише тестів прокату виконайте `.\.venv\Scripts\python.exe -m pytest backend/tests/test_rental_domain.py backend/tests/test_rental_workflow.py backend/tests/test_rental_api.py` з кореня репозиторію.

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend audit
```

Збірка записується у `frontend/dist/`. Для розгортання їй потрібен той самий origin із маршрутом `/api`, спрямованим на Flask, і поверненням `index.html` для маршрутів React. Vite proxy налаштований для локальної розробки.
