# Car Rental System

Система прокату автомобілів, варіант №19 курсової роботи з дисципліни «Документування програмного забезпечення та шаблони проектування», Національний університет «Львівська політехніка».

У P02 доступні Flask API з перевіркою стану, стартова сторінка React з індикатором з’єднання, smoke-тести та збірка Vite. За [проєктним планом](docs/PROJECT_PLAN.md) наступні етапи додадуть SQLite-схему, облікові записи, каталог, угоди прокату, застави, штрафи та звіти.

## Середовище

Для відтворення використовуйте Python 3.13, Node.js 22.12+ у гілці 22, npm 10+ і Git. Перевірювана конфігурація курсового проєкту — Python 3.13.17, Node.js 22.23.5, npm 10.9.9. Backend використовує Flask і Werkzeug, передбачені для наступного етапу SQLAlchemy і SQLite зі стандартної бібліотеки Python. Frontend використовує React, React Router, Vite, JavaScript, JSX і CSS. За тести відповідають pytest і Vitest.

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

Backend читає `CAR_RENTAL_SECRET_KEY` зі змінних оточення процесу та передає його у Flask як `SECRET_KEY`. Для health перевірки він необов’язковий. [.env.example](.env.example) документує назву змінної. У PowerShell значення передається через `$env:CAR_RENTAL_SECRET_KEY` перед запуском Flask. Автоматичного читання файлу `.env` цей фундамент не потребує.

## Тести й збірка

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

Збірка записується у `frontend/dist/`. Для розгортання їй потрібен той самий origin із маршрутом `/api`, спрямованим на Flask. Vite proxy налаштований для локальної розробки.
