# Car Rental System

Система прокату автомобілів, варіант №19 курсової роботи з дисципліни «Документування програмного забезпечення та шаблони проектування», Національний університет «Львівська політехніка».

На P03 доступні Flask health API, стартова сторінка React з індикатором з’єднання, початкова схема SQLite, локальні CLI-команди та демоавтопарк. Наступні етапи додадуть вебавтентифікацію, каталог, операції прокату, застави, штрафи та звіти. [Проєктний план](docs/PROJECT_PLAN.md)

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

Backend читає `CAR_RENTAL_SECRET_KEY` з оточення процесу і передає його у Flask як `SECRET_KEY`. Health працює й без ключа. Змінні з [.env.example](.env.example) задавайте вручну через `$env:` у PowerShell.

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

## Тести й збірка

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

Збірка записується у `frontend/dist/`. Для розгортання їй потрібен той самий origin із маршрутом `/api`, спрямованим на Flask. Vite proxy налаштований для локальної розробки.
