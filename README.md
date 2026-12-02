# Beauty Space — система онлайн-запису до майстра краси

**Beauty Space** — вебзастосунок для онлайн-запису клієнтів до одного майстра краси. Клієнти можуть переглядати послуги, вибирати доступний час, створювати та скасовувати свої записи. Майстер керує профілем, послугами, робочим графіком і бронюваннями, зокрема створює записи вручну.

Проєкт інтегровано в межах **лабораторної роботи №5 «Інтеграція компонентів та управління залежностями»**: Vue Frontend взаємодіє з Django REST API, яке зберігає дані в PostgreSQL. Розгорнуту версію перевірено в AWS.

## Посилання

- **Вебсайт:** https://main.d2s7zzr23pu32.amplifyapp.com
- **Django API (приклад відкритого endpoint):** https://beauty-space-api-kpi.duckdns.org/api/bookings/window/?format=json

> Демонстраційний сайт використовує реальну базу даних: створені через інтерфейс записи зберігаються.

## Технології

| Компонент | Технології |
| --- | --- |
| Frontend | Vue 3, JavaScript, Vite, Vue Router, Bootstrap, Font Awesome |
| Backend | Python, Django, Django REST Framework, Token Authentication |
| База даних | PostgreSQL, Psycopg |
| Розгортання Frontend | AWS Amplify Hosting |
| Розгортання Backend | AWS Elastic Beanstalk (Python, Gunicorn, Nginx) |
| Керована БД | Amazon RDS for PostgreSQL |
| Фотографії майстра | Приватний Amazon S3 bucket, тимчасові підписані посилання |
| Захист конфігурації | AWS IAM, AWS Systems Manager Parameter Store, HTTPS (Let's Encrypt) |
| Спільна розробка | Git, GitHub, Visual Studio Code |

## Архітектура

```text
Користувач у браузері
        |
        | HTTPS
        v
Vue SPA — AWS Amplify
        |
        | HTTPS / REST API
        v
Django REST Framework — AWS Elastic Beanstalk
        |                         |
        | SQL / TLS               | Фото майстра
        v                         v
PostgreSQL — Amazon RDS     Amazon S3 (private)
```

**Frontend** відповідає за інтерфейс і перевірку введення; **Backend** перевіряє права доступу й правила бронювання; **PostgreSQL** зберігає користувачів, послуги, графіки та записи. Самі фотографії зберігаються в S3, а в базі даних — посилання на них.

## Структура проєкту

```text
beauty-booking-system/
├── backend/
│   ├── config/             
│   ├── users/              
│   ├── services/          
│   ├── schedules/           
│   ├── bookings/          
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example  
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── router/
│   │   ├── services/
│   │   ├── views/
│   │   └── assets/
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

Додаткові файли AWS-розгортання можуть зберігатися локально й передаватися в Elastic Beanstalk окремим ZIP-архівом; вони не потребують публікації секретних значень у GitHub.

## Основні можливості

**Клієнт:**
- реєстрація та вхід;
- перегляд профілю майстра, послуг і їхньої вартості;
- вибір дати й доступного часу;
- онлайн-бронювання та перегляд власних записів;
- скасування власного запису зі звільненням відповідного часового інтервалу.

**Майстер:**
- вхід до окремого кабінету;
- редагування профілю та фотографії;
- додавання та редагування послуг;
- налаштування тижневого графіка й окремих дат;
- перегляд бронювань клієнтів;
- створення ручних записів для клієнтів без облікового запису.

**Бізнес-правила:**
- онлайн-запис доступний у межах визначеного вікна — **28 днів** (налаштовується);
- зайняті часові інтервали не можна забронювати вдруге;
- дата та час мають відповідати графіку роботи майстра;
- в БД дозволено лише одного користувача з роллю `MASTER`.

## Локальний запуск (Windows)

### Передумови

- Python і `pip` (версія, сумісна з `backend/requirements.txt`);
- PostgreSQL;
- Node.js відповідної версії (`^22.18.0` або `>=24.12.0);
- npm, Git.

Клонування репозиторію:

```cmd
git clone https://github.com/zaplitna-anna/beauty-booking-system.git
cd beauty-booking-system
```

### 1. PostgreSQL

Створіть локальну базу `beauty_booking_db` та користувача БД із правами на неї. Не підключайте локальні тести до робочої RDS-бази.

### 2. Django Backend

У першому терміналі **CMD** у корені репозиторію:

```cmd
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

У файлі `backend/.env` заповніть власні локальні значення (не додавайте цей файл у Git):

```dotenv
DB_NAME=beauty_booking_db
DB_USER=postgres
DB_PASSWORD=YOUR_LOCAL_DATABASE_PASSWORD
DB_HOST=localhost
DB_PORT=5432
DJANGO_SECRET_KEY=YOUR_UNIQUE_RANDOM_DJANGO_SECRET
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
BOOKING_WINDOW_DAYS=28
```

Створіть унікальний випадковий Django secret key для локального середовища. Не використовуйте секрет із продакшн AWS.

Застосуйте міграції та запустіть сервер:

```cmd
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py runserver
```

Backend: http://127.0.0.1:8000/

### 3. Vue Frontend

У **другому терміналі**, з кореня репозиторію:

```cmd
cd frontend
npm ci
npm run dev
```

Frontend: адреса, яку покаже Vite, зазвичай http://localhost:5173/.

Для конфігурації API застосовується змінна Vite `VITE_API_BASE_URL` (у середовищі AWS Amplify вона вказує на HTTPS Backend). Для локальної розробки використовуйте адресу `http://127.0.0.1:8000/api` згідно з актуальною реалізацією API-клієнта. Якщо у локальній копії значення задається через `.env.local`, створіть `frontend/.env.local` з рядком:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

Перевірка production-збірки:

```cmd
npm run build
```

> Якщо `npm ci` виявить неузгодженість `package.json` і `package-lock.json`, синхронізуйте залежності через `npm install`, перевірте зміни lockfile та повторіть збірку.

## Тестування та інтеграційна перевірка

Автоматичні Django-тести локально:

```cmd
cd backend
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test
```

Під час інтеграційної роботи зафіксовано успішне виконання **автоматичних тестів Django**. Проводилися також ручні перевірки розгорнутого вебзастосунку:

| Сценарій | Перевірений результат |
| --- | --- |
| Реєстрація і вхід клієнта | Успішно |
| Авторизація майстра | Успішно |
| Додавання послуги | Послуга з'являється в каталозі |
| Збереження графіка | Доступні часові слоти відповідають графіку |
| Створення онлайн-запису | Запис відображається в кабінетах клієнта й майстра |
| Повторне бронювання зайнятого часу | Зайнятий слот не доступний |
| Скасування бронювання | Час знову доступний |
| Ручний запис майстром | Запис зберігається й займає час |
| Валідація телефону | Некоректний формат не можна зберегти |
| Завантаження фото | Файл доступний через приватний S3 за підписаним URL |
| Повторне розгортання Backend | API, HTTPS та фото працюють після оновлення |

## Нефункціональні вимоги й безпека

- **HTTPS:** браузер звертається до Frontend і Django API через HTTPS; для API налаштовано сертифікат Let's Encrypt.
- **Паролі:** використовуються стандартні механізми Django для криптографічного хешування й перевірки паролів; відкриті паролі в БД не зберігаються.
- **Контроль доступу:** сервер розрізняє `CLIENT` та `MASTER`. Клієнт отримує лише власні записи; майстер отримує доступ до операцій керування бронюваннями відповідно до ролі.
- **Захист секретів:** чутливі параметри продакшн-середовища зберігаються у AWS Systems Manager Parameter Store й передаються через IAM-роль, а не в публічному коді.
- **База даних:** Amazon RDS не має бути публічно доступною; доступ обмежується мережевими правилами AWS.
- **Резервні копії:** для Amazon RDS увімкнено автоматичне резервне копіювання, вікно 03:24–03:54 UTC, період зберігання - **1 день**. 
- **Фотографії:** Amazon S3 bucket приватний (Block Public Access увімкнено), перегляд здійснюється через тимчасові підписані посилання.

## Розгортання на AWS

Розгортання виконано в регіоні **Europe (Frankfurt), `eu-central-1`**:

1. PostgreSQL розміщено в Amazon RDS.
2. Django Backend розгорнуто в AWS Elastic Beanstalk, де Nginx проксіює запити до Gunicorn.
3. Vue Frontend збирається командою `npm run build` у AWS Amplify із коренем застосунку `frontend` та вихідною папкою `dist`.
4. Frontend підключається до Django REST API через `VITE_API_BASE_URL=https://beauty-space-api-kpi.duckdns.org/api`.
5. Для браузерних запитів налаштовано CORS для домену Amplify.
6. Для зображень використовується приватний Amazon S3; доступ надає IAM-роль EC2.
7. Налаштовано HTTPS та автоматичну спробу продовження сертифіката.

Розгортання Backend у межах роботи виконувалося **окремим ZIP-архівом через Elastic Beanstalk**, без публікації локальних конфігурацій AWS у GitHub.


## Розподіл обов'язків у команді

| Учасниця | Напрям |
| --- | --- |
| Анна Заплітна | Backend: Django, REST API, бізнес-логіка |
| Вікторія Волошко | PostgreSQL, тестування та перевірка даних |
| Варвара Гладун | Frontend: Vue, інтерфейс і взаємодія з API |

