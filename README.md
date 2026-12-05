# Car Rental System

Система прокату автомобілів, варіант №19 курсової роботи з дисципліни «Документування програмного забезпечення та шаблони проектування», Національний університет «Львівська політехніка».

На P04 доступні REST API реєстрації, входу й виходу, сесії з CSRF-захистом, публічний каталог, адміністративне керування автопарком і профілями клієнтів. React показує стан з’єднання. Операції прокату, тарифи, застави, штрафи, звіти й основні вебсторінки належать наступним етапам. [Проєктний план](docs/PROJECT_PLAN.md)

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

Запустіть backend і frontend в окремих терміналах із кореня репозиторію.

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

## Тести й збірка

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

Збірка записується у `frontend/dist/`. Для розгортання їй потрібен той самий origin із маршрутом `/api`, спрямованим на Flask. Vite proxy налаштований для локальної розробки.
