# 📅 Schedule Bot (ВМЛ)

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MaxAPI](https://img.shields.io/badge/MaxAPI-168DE2?style=for-the-badge&logo=messenger&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![Alembic](https://img.shields.io/badge/Alembic-00A98F?style=for-the-badge&logo=alembic&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup-4CAF50?style=for-the-badge)
![Poetry](https://img.shields.io/badge/Poetry-60A5FA?style=for-the-badge&logo=poetry&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-FCC21B?style=for-the-badge&logo=ruff&logoColor=black)
![Mypy](https://img.shields.io/badge/mypy-checked-1f425f?style=for-the-badge)
![Sentry](https://img.shields.io/badge/Sentry-362D59?style=for-the-badge&logo=sentry&logoColor=white)

## 📌 Описание

**Schedule Bot** - бот для платформы MAX, предназначенный для удобного просмотра школьного расписания Вятского многопрофильного лицея (ВМЛ).

Бот позволяет быстро получать актуальную информацию о занятиях и заменах, не заходя на сайт школы.

⚠️ Проект является неофициальным и не связан с администрацией лицея.

## 📊 Статистика и качество

🚀 Ботом уже пользуется **27+ человек**

🧪 **Покрытие кода тестами:** 81%

🛠 **Качество кода:** проверка Ruff (линтинг) и Mypy (статическая типизация)

📡 **Мониторинг:** интеграция с Sentry для отслеживания ошибок в реальном времени

🔄 **CI/CD:** автоматическое тестирование и линтинг при каждом Push через GitHub Actions

## 📋 Требования

- Python 3.14
- Docker & Docker Compose
- MAX Bot Token
- MAX ID для административного доступа

## 🎯 Возможности

- 📅 Просмотр расписания (сегодня, завтра, на неделю)
- 📍 Определение кабинета текущего урока
- ⏳ Подсчёт времени до следующего звонка
- 🔔 Уведомления об изменениях и заменах в расписании
- 💬 Отправка отзывов и предложений
- ⚙️ Установка класса по умолчанию
- ⚡ Кэширование данных для быстрого доступа

## 🛠 Администрирование и управление

Закрытая административная панель вызывается командой `/admin` и скрыта из общего меню.

**Возможности:**

- 📈 **Статистика:** количество пользователей и распределение по классам
- 📩 **Управление отзывами:** просмотр, удаление и ответы пользователям
- 📢 **Рассылка классу:** отправка сообщений пользователям определённого класса
- 📢 **Общая рассылка:** отправка сообщений всем пользователям
- 🔐 **Безопасность:** доступ защищён проверкой MAX ID

**Настройка доступа:** укажите свой ID в `.env`:

```env
ADMIN_ID=your_max_id
```

## 🧠 Архитектура

Бот самостоятельно получает и обрабатывает данные расписания со школьного сайта, используя BeautifulSoup.

Redis используется для кэширования данных и оптимизации скорости ответов. Бот отслеживает изменения в расписании и уведомляет пользователей об актуальных заменах.

PostgreSQL обеспечивает хранение пользовательских данных, а SQLAlchemy и Alembic отвечают за работу с базой данных и управление миграциями.

Для мониторинга и отслеживания ошибок используется Sentry.

Взаимодействие с платформой MAX реализовано с помощью библиотеки **MaxAPI**.

## ⚙️ Переменные окружения

```env
# MAX
TOKEN=your_max_bot_token
ADMIN_ID=your_max_id

# База данных
DB_NAME="schedule_db"
DB_PORT=5432
DB_USER="postgres"
DB_PASSWORD="123"

# Мониторинг (опционально)
SENTRY_DSN=https://your_sentry_dsn
```

## 🚀 Запуск проекта

```bash
git clone https://github.com/ksredkin/schedule-bot.git
cd schedule-bot
cp .env.example .env
docker compose up --build
```

**Настройка:** перед запуском отредактируйте `.env`, указав токен MAX-бота, свой MAX ID и параметры подключения к базе данных.

## 📌 Пример ответа бота

```text
🗓️ Расписание на сегодня (среда):

1. 📊 Вероятность и статистика — 08:00-08:40 | каб. 226

2. 🚀 Физика — 08:50-09:30 | каб. 122

3. 🧮 Алгебра — 09:40-10:20 | каб. 226

4. 🌍 География — 10:40-11:20 | каб. 125

5. 🇷🇺 Русский язык — 11:30-12:10 | каб. 133

6. 📚 Литература — 12:20-13:00 | каб. 133

7. 🏛️ История — 13:10-13:50 | каб. 223
```

## ⭐ Примечание

Проект создан в учебных целях и для решения реальной задачи - упрощения доступа учеников ВМЛ к школьному расписанию.

Если проект оказался полезным - буду рад ⭐ на GitHub! 🚀